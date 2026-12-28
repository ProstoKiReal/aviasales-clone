package httpapi

import (
	"log/slog"
	"net/http"
)

func NewRouter(h *Handlers, logger *slog.Logger) http.Handler {
	mux := http.NewServeMux()

	mux.HandleFunc("GET /api/v1/dev/ping", h.Ping)
	mux.Handle("GET /api/v1/notifications/settings", Auth(http.HandlerFunc(h.GetSettings)))
	mux.Handle("PATCH /api/v1/notifications/settings", Auth(http.HandlerFunc(h.UpdateSettings)))
	mux.Handle("POST /api/v1/notifications/telegram/link", Auth(http.HandlerFunc(h.CreateTelegramLink)))
	mux.Handle("GET /api/v1/notifications", Auth(http.HandlerFunc(h.ListNotifications)))
	mux.HandleFunc("/", h.NotFound)

	return RequestLog(logger, Recovery(logger, mux))
}
