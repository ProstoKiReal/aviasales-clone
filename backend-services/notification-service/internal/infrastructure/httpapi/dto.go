package httpapi

import (
	"time"

	"github.com/google/uuid"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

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

func toSettingsResponse(s *notifications.Settings) settingsResponse {
	categories := make(map[string]bool, len(s.Categories))
	for c, enabled := range s.Categories {
		categories[string(c)] = enabled
	}
	return settingsResponse{
		UserID:          s.UserID,
		EmailEnabled:    s.EmailEnabled,
		TelegramEnabled: s.TelegramEnabled,
		TelegramLinked:  s.TelegramLinked(),
		TelegramChatID:  s.TelegramChatID,
		Categories:      categories,
		CreatedAt:       s.CreatedAt,
		UpdatedAt:       s.UpdatedAt,
	}
}

type updateSettingsRequest struct {
	EmailEnabled    *bool           `json:"email_enabled"`
	TelegramEnabled *bool           `json:"telegram_enabled"`
	Categories      map[string]bool `json:"categories"`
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

func toNotificationResponse(n notifications.Notification) notificationResponse {
	return notificationResponse{
		ID:        n.ID,
		UserID:    n.UserID,
		Type:      string(n.Type),
		Category:  string(n.Category),
		Channel:   string(n.Channel),
		Recipient: n.Recipient,
		Payload:   n.Payload,
		Status:    string(n.Status),
		Error:     n.Error,
		CreatedAt: n.CreatedAt,
	}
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

type errorBody struct {
	Code    string `json:"code"`
	Message string `json:"message"`
}

type errorResponse struct {
	Error errorBody `json:"error"`
}
