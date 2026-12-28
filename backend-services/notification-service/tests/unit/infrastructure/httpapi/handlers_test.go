package httpapi_test

import (
	"context"
	"encoding/json"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/google/uuid"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/usecases"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/httpapi"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/tests/testutil"
)

const (
	wantDefaultListLimit = 20
	wantMaxListLimit     = 100
)

type errorBody struct {
	Code    string `json:"code"`
	Message string `json:"message"`
}

type errorResponse struct {
	Error errorBody `json:"error"`
}

type settingsResponse struct {
	UserID          uuid.UUID       `json:"user_id"`
	EmailEnabled    bool            `json:"email_enabled"`
	TelegramEnabled bool            `json:"telegram_enabled"`
	TelegramLinked  bool            `json:"telegram_linked"`
	TelegramChatID  *int64          `json:"telegram_chat_id"`
	Categories      map[string]bool `json:"categories"`
	CreatedAt       time.Time       `json:"created_at"`
	UpdatedAt       time.Time       `json:"updated_at"`
}

type notificationResponse struct {
	ID        uuid.UUID         `json:"id"`
	UserID    uuid.UUID         `json:"user_id"`
	Type      string            `json:"type"`
	Category  string            `json:"category"`
	Channel   string            `json:"channel"`
	Recipient string            `json:"recipient"`
	Payload   map[string]string `json:"payload"`
	Status    string            `json:"status"`
	Error     string            `json:"error,omitempty"`
	CreatedAt time.Time         `json:"created_at"`
}

type notificationsResponse struct {
	Notifications []notificationResponse `json:"notifications"`
	Limit         int                    `json:"limit"`
	Offset        int                    `json:"offset"`
}

type telegramLinkResponse struct {
	Code        string    `json:"code"`
	BotUsername string    `json:"bot_username"`
	Link        string    `json:"link"`
	ExpiresAt   time.Time `json:"expires_at"`
}

func newTestRouter(repos *testutil.FakeRepos, botUsername string) http.Handler {
	logger := slog.New(slog.NewTextHandler(io.Discard, nil))
	handlers := httpapi.NewHandlers(httpapi.Deps{
		Tx:                  repos,
		Logger:              logger,
		GetSettings:         &usecases.GetSettings{},
		UpdateSettings:      &usecases.UpdateSettings{},
		ListNotifications:   &usecases.ListNotifications{},
		CreateTelegramLink:  usecases.NewCreateTelegramLink(15 * time.Minute),
		TelegramBotUsername: botUsername,
	})
	return httpapi.NewRouter(handlers, logger)
}

func doRequest(router http.Handler, method, path, body, userID string) *httptest.ResponseRecorder {
	var reader io.Reader
	if body != "" {
		reader = strings.NewReader(body)
	}
	req := httptest.NewRequest(method, path, reader)
	if userID != "" {
		req.Header.Set("X-User-Id", userID)
	}
	rec := httptest.NewRecorder()
	router.ServeHTTP(rec, req)
	return rec
}

func decodeError(t *testing.T, rec *httptest.ResponseRecorder) errorResponse {
	t.Helper()
	var resp errorResponse
	if err := json.Unmarshal(rec.Body.Bytes(), &resp); err != nil {
		t.Fatalf("decode error response: %v (body=%s)", err, rec.Body.String())
	}
	return resp
}

func TestPing(t *testing.T) {
	router := newTestRouter(testutil.NewFakeRepos(), "")
	rec := doRequest(router, http.MethodGet, "/api/v1/dev/ping", "", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("status = %d, want 200", rec.Code)
	}
	if !strings.Contains(rec.Body.String(), `"pong"`) {
		t.Fatalf("unexpected body: %s", rec.Body.String())
	}
}

func TestAuthRequired(t *testing.T) {
	router := newTestRouter(testutil.NewFakeRepos(), "")

	for name, header := range map[string]string{
		"missing header": "",
		"invalid uuid":   "not-a-uuid",
	} {
		t.Run(name, func(t *testing.T) {
			rec := doRequest(router, http.MethodGet, "/api/v1/notifications/settings", "", header)
			if rec.Code != http.StatusUnauthorized {
				t.Fatalf("status = %d, want 401", rec.Code)
			}
			if resp := decodeError(t, rec); resp.Error.Code != "unauthorized" {
				t.Fatalf("error code = %q", resp.Error.Code)
			}
		})
	}
}

func TestGetSettings_CreatesDefaults(t *testing.T) {
	repos := testutil.NewFakeRepos()
	router := newTestRouter(repos, "")
	userID := uuid.NewString()

	rec := doRequest(router, http.MethodGet, "/api/v1/notifications/settings", "", userID)
	if rec.Code != http.StatusOK {
		t.Fatalf("status = %d, want 200 (body=%s)", rec.Code, rec.Body.String())
	}

	var resp settingsResponse
	if err := json.Unmarshal(rec.Body.Bytes(), &resp); err != nil {
		t.Fatalf("decode response: %v", err)
	}
	if resp.UserID.String() != userID {
		t.Fatalf("user_id = %s, want %s", resp.UserID, userID)
	}
	if !resp.EmailEnabled || resp.TelegramEnabled || resp.TelegramLinked {
		t.Fatalf("unexpected defaults: %+v", resp)
	}
	if !resp.Categories["auth"] {
		t.Fatalf("auth category must be enabled: %+v", resp.Categories)
	}
	if repos.SettingsSnapshot(uuid.MustParse(userID)) == nil {
		t.Fatal("settings must be persisted")
	}
}

func TestPatchSettings(t *testing.T) {
	userID := uuid.NewString()

	t.Run("auth cannot be disabled", func(t *testing.T) {
		router := newTestRouter(testutil.NewFakeRepos(), "")
		rec := doRequest(router, http.MethodPatch, "/api/v1/notifications/settings",
			`{"categories":{"auth":false}}`, userID)
		if rec.Code != http.StatusUnprocessableEntity {
			t.Fatalf("status = %d, want 422 (body=%s)", rec.Code, rec.Body.String())
		}
		if resp := decodeError(t, rec); resp.Error.Code != "auth_notifications_locked" {
			t.Fatalf("error code = %q", resp.Error.Code)
		}
	})

	t.Run("email can be disabled", func(t *testing.T) {
		router := newTestRouter(testutil.NewFakeRepos(), "")
		rec := doRequest(router, http.MethodPatch, "/api/v1/notifications/settings",
			`{"email_enabled":false}`, userID)
		if rec.Code != http.StatusOK {
			t.Fatalf("status = %d, want 200 (body=%s)", rec.Code, rec.Body.String())
		}
		var resp settingsResponse
		if err := json.Unmarshal(rec.Body.Bytes(), &resp); err != nil {
			t.Fatalf("decode response: %v", err)
		}
		if resp.EmailEnabled {
			t.Fatal("email_enabled must be false")
		}
	})

	t.Run("telegram cannot be enabled without link", func(t *testing.T) {
		router := newTestRouter(testutil.NewFakeRepos(), "")
		rec := doRequest(router, http.MethodPatch, "/api/v1/notifications/settings",
			`{"telegram_enabled":true}`, userID)
		if rec.Code != http.StatusUnprocessableEntity {
			t.Fatalf("status = %d, want 422 (body=%s)", rec.Code, rec.Body.String())
		}
		if resp := decodeError(t, rec); resp.Error.Code != "telegram_not_linked" {
			t.Fatalf("error code = %q", resp.Error.Code)
		}
	})

	t.Run("unknown field rejected", func(t *testing.T) {
		router := newTestRouter(testutil.NewFakeRepos(), "")
		rec := doRequest(router, http.MethodPatch, "/api/v1/notifications/settings",
			`{"unknown":true}`, userID)
		if rec.Code != http.StatusBadRequest {
			t.Fatalf("status = %d, want 400 (body=%s)", rec.Code, rec.Body.String())
		}
		if resp := decodeError(t, rec); resp.Error.Code != "invalid_request" {
			t.Fatalf("error code = %q", resp.Error.Code)
		}
	})

	t.Run("empty body rejected", func(t *testing.T) {
		router := newTestRouter(testutil.NewFakeRepos(), "")
		rec := doRequest(router, http.MethodPatch, "/api/v1/notifications/settings", "", userID)
		if rec.Code != http.StatusBadRequest {
			t.Fatalf("status = %d, want 400", rec.Code)
		}
	})
}

func TestCreateTelegramLink(t *testing.T) {
	userID := uuid.NewString()

	t.Run("returns deep link", func(t *testing.T) {
		repos := testutil.NewFakeRepos()
		router := newTestRouter(repos, "aviasales_bot")

		rec := doRequest(router, http.MethodPost, "/api/v1/notifications/telegram/link", "", userID)
		if rec.Code != http.StatusCreated {
			t.Fatalf("status = %d, want 201 (body=%s)", rec.Code, rec.Body.String())
		}
		var resp telegramLinkResponse
		if err := json.Unmarshal(rec.Body.Bytes(), &resp); err != nil {
			t.Fatalf("decode response: %v", err)
		}
		if resp.Code == "" || resp.BotUsername != "aviasales_bot" {
			t.Fatalf("unexpected response: %+v", resp)
		}
		wantLink := "https://t.me/aviasales_bot?start=" + resp.Code
		if resp.Link != wantLink {
			t.Fatalf("link = %q, want %q", resp.Link, wantLink)
		}
		if !repos.HasLinkCode(resp.Code) {
			t.Fatal("link code must be stored")
		}
	})

	t.Run("bot not configured", func(t *testing.T) {
		router := newTestRouter(testutil.NewFakeRepos(), "")
		rec := doRequest(router, http.MethodPost, "/api/v1/notifications/telegram/link", "", userID)
		if rec.Code != http.StatusServiceUnavailable {
			t.Fatalf("status = %d, want 503", rec.Code)
		}
		if resp := decodeError(t, rec); resp.Error.Code != "telegram_not_configured" {
			t.Fatalf("error code = %q", resp.Error.Code)
		}
	})
}

func TestListNotifications(t *testing.T) {
	repos := testutil.NewFakeRepos()
	router := newTestRouter(repos, "")
	userID := uuid.MustParse(uuid.NewString())

	entry := &notifications.Notification{
		ID:        uuid.New(),
		UserID:    userID,
		Type:      notifications.TypeOTP,
		Category:  notifications.CategoryAuth,
		Channel:   notifications.ChannelEmail,
		Recipient: "user@example.com",
		Payload:   map[string]string{"otp_code": "123"},
		Status:    notifications.StatusSent,
		CreatedAt: time.Now().UTC(),
	}
	if err := repos.Logs().Create(context.Background(), entry); err != nil {
		t.Fatalf("seed log: %v", err)
	}

	rec := doRequest(router, http.MethodGet, "/api/v1/notifications?limit=500", "", userID.String())
	if rec.Code != http.StatusOK {
		t.Fatalf("status = %d, want 200 (body=%s)", rec.Code, rec.Body.String())
	}
	var resp notificationsResponse
	if err := json.Unmarshal(rec.Body.Bytes(), &resp); err != nil {
		t.Fatalf("decode response: %v", err)
	}
	if resp.Limit != wantMaxListLimit || resp.Offset != 0 {
		t.Fatalf("pagination = %d/%d, want %d/0", resp.Limit, resp.Offset, wantMaxListLimit)
	}
	if len(resp.Notifications) != 1 || resp.Notifications[0].Status != "sent" {
		t.Fatalf("unexpected notifications: %+v", resp.Notifications)
	}
}

func TestNotFound(t *testing.T) {
	router := newTestRouter(testutil.NewFakeRepos(), "")
	rec := doRequest(router, http.MethodGet, "/api/v1/unknown", "", "")
	if rec.Code != http.StatusNotFound {
		t.Fatalf("status = %d, want 404", rec.Code)
	}
	if resp := decodeError(t, rec); resp.Error.Code != "not_found" {
		t.Fatalf("error code = %q", resp.Error.Code)
	}
}
