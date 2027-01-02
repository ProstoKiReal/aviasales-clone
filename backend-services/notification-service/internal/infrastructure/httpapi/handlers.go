package httpapi

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"net/url"
	"strconv"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/usecases"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

const (
	defaultListLimit = 20
	maxListLimit     = 100
	maxRequestBody   = 1 << 20
)

type Deps struct {
	Tx                  ports.TxManager
	Logger              *slog.Logger
	GetSettings         *usecases.GetSettings
	UpdateSettings      *usecases.UpdateSettings
	ListNotifications   *usecases.ListNotifications
	CreateTelegramLink  *usecases.CreateTelegramLink
	TelegramBotUsername string
}

type Handlers struct {
	deps Deps
}

func NewHandlers(deps Deps) *Handlers {
	return &Handlers{deps: deps}
}

func (h *Handlers) Ping(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, http.StatusOK, map[string]string{"message": "pong"})
}

func (h *Handlers) NotFound(w http.ResponseWriter, _ *http.Request) {
	writeError(w, http.StatusNotFound, "not_found", "route not found")
}

func (h *Handlers) GetSettings(w http.ResponseWriter, r *http.Request) {
	userID, ok := userIDFromContext(r.Context())
	if !ok {
		writeError(w, http.StatusUnauthorized, "unauthorized", "missing user id")
		return
	}

	var response settingsResponse
	err := h.deps.Tx.InTx(r.Context(), func(ctx context.Context, repos ports.Repos) error {
		settings, err := h.deps.GetSettings.Execute(ctx, repos, userID)
		if err != nil {
			return err
		}
		response = toSettingsResponse(settings)
		return nil
	})
	if err != nil {
		h.internalError(w, r, "get settings", err)
		return
	}
	writeJSON(w, http.StatusOK, response)
}

func (h *Handlers) UpdateSettings(w http.ResponseWriter, r *http.Request) {
	userID, ok := userIDFromContext(r.Context())
	if !ok {
		writeError(w, http.StatusUnauthorized, "unauthorized", "missing user id")
		return
	}

	var req updateSettingsRequest
	if err := decodeJSON(r, &req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid_request", err.Error())
		return
	}

	input := usecases.UpdateSettingsInput{
		EmailEnabled:    req.EmailEnabled,
		TelegramEnabled: req.TelegramEnabled,
	}
	if req.Categories != nil {
		input.Categories = make(map[notifications.Category]bool, len(req.Categories))
		for name, enabled := range req.Categories {
			input.Categories[notifications.Category(name)] = enabled
		}
	}

	var response settingsResponse
	err := h.deps.Tx.InTx(r.Context(), func(ctx context.Context, repos ports.Repos) error {
		settings, err := h.deps.UpdateSettings.Execute(ctx, repos, userID, input)
		if err != nil {
			return err
		}
		response = toSettingsResponse(settings)
		return nil
	})
	if err != nil {
		switch {
		case errors.Is(err, notifications.ErrAuthNotificationsLocked):
			writeError(w, http.StatusUnprocessableEntity, "auth_notifications_locked", err.Error())
		case errors.Is(err, notifications.ErrTelegramNotLinked):
			writeError(w, http.StatusUnprocessableEntity, "telegram_not_linked", err.Error())
		case errors.Is(err, notifications.ErrUnknownCategory):
			writeError(w, http.StatusUnprocessableEntity, "unknown_category", err.Error())
		default:
			h.internalError(w, r, "update settings", err)
		}
		return
	}
	writeJSON(w, http.StatusOK, response)
}

func (h *Handlers) ListNotifications(w http.ResponseWriter, r *http.Request) {
	userID, ok := userIDFromContext(r.Context())
	if !ok {
		writeError(w, http.StatusUnauthorized, "unauthorized", "missing user id")
		return
	}

	limit, offset := parsePagination(r)

	var items []notifications.Notification
	err := h.deps.Tx.InTx(r.Context(), func(ctx context.Context, repos ports.Repos) error {
		var err error
		items, err = h.deps.ListNotifications.Execute(ctx, repos, userID, limit, offset)
		return err
	})
	if err != nil {
		h.internalError(w, r, "list notifications", err)
		return
	}

	response := notificationsResponse{
		Notifications: make([]notificationResponse, 0, len(items)),
		Limit:         limit,
		Offset:        offset,
	}
	for _, n := range items {
		response.Notifications = append(response.Notifications, toNotificationResponse(n))
	}
	writeJSON(w, http.StatusOK, response)
}

func (h *Handlers) CreateTelegramLink(w http.ResponseWriter, r *http.Request) {
	userID, ok := userIDFromContext(r.Context())
	if !ok {
		writeError(w, http.StatusUnauthorized, "unauthorized", "missing user id")
		return
	}
	if h.deps.TelegramBotUsername == "" {
		writeError(w, http.StatusServiceUnavailable, "telegram_not_configured", "telegram bot is not configured")
		return
	}

	var link *usecases.TelegramLink
	err := h.deps.Tx.InTx(r.Context(), func(ctx context.Context, repos ports.Repos) error {
		var err error
		link, err = h.deps.CreateTelegramLink.Execute(ctx, repos, userID)
		return err
	})
	if err != nil {
		h.internalError(w, r, "create telegram link", err)
		return
	}

	writeJSON(w, http.StatusCreated, telegramLinkResponse{
		Code:        link.Code,
		BotUsername: h.deps.TelegramBotUsername,
		Link:        fmt.Sprintf("https://t.me/%s?start=%s", h.deps.TelegramBotUsername, url.QueryEscape(link.Code)),
		ExpiresAt:   link.ExpiresAt,
	})
}

func (h *Handlers) internalError(w http.ResponseWriter, r *http.Request, action string, err error) {
	h.deps.Logger.ErrorContext(r.Context(), "http handler failed", "action", action, "method", r.Method, "path", r.URL.Path, "error", err)
	writeError(w, http.StatusInternalServerError, "internal_error", "internal server error")
}

func parsePagination(r *http.Request) (limit, offset int) {
	q := r.URL.Query()
	limit = defaultListLimit
	if raw := q.Get("limit"); raw != "" {
		if v, err := strconv.Atoi(raw); err == nil && v > 0 {
			limit = min(v, maxListLimit)
		}
	}
	if raw := q.Get("offset"); raw != "" {
		if v, err := strconv.Atoi(raw); err == nil && v > 0 {
			offset = v
		}
	}
	return limit, offset
}

func decodeJSON(r *http.Request, dst any) error {
	dec := json.NewDecoder(io.LimitReader(r.Body, maxRequestBody))
	dec.DisallowUnknownFields()

	if err := dec.Decode(dst); err != nil {
		if errors.Is(err, io.EOF) {
			return errors.New("request body is required")
		}
		return err
	}
	if err := dec.Decode(&struct{}{}); !errors.Is(err, io.EOF) {
		return errors.New("request body must contain a single JSON object")
	}
	return nil
}

func writeJSON(w http.ResponseWriter, status int, payload any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(payload)
}

func writeError(w http.ResponseWriter, status int, code, message string) {
	writeJSON(w, status, errorResponse{Error: errorBody{Code: code, Message: message}})
}
