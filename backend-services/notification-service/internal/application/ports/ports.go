package ports

import (
	"context"
	"errors"
	"time"

	"github.com/google/uuid"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

const (
	QueueUserRegistered   = "user.registered"
	QueueAuthOTPRequested = "auth.otp_requested"
)

var ErrInvalidMessage = errors.New("invalid message payload")

type EventMessage struct {
	ID    string
	Queue string
	Body  []byte
}

type SettingsRepository interface {
	GetByUserID(ctx context.Context, userID uuid.UUID) (*notifications.Settings, error)
	UpsertDefault(ctx context.Context, userID uuid.UUID) error
	Save(ctx context.Context, settings *notifications.Settings) error
	LinkTelegram(ctx context.Context, userID uuid.UUID, chatID int64) error
}

type NotificationLogRepository interface {
	Create(ctx context.Context, notification *notifications.Notification) error
	ListByUserID(ctx context.Context, userID uuid.UUID, limit, offset int) ([]notifications.Notification, error)
}

type InboxRepository interface {
	Claim(ctx context.Context, messageID, consumer string) (bool, error)
}

type TelegramLinkRepository interface {
	Create(ctx context.Context, code string, userID uuid.UUID, expiresAt time.Time) error
	Consume(ctx context.Context, code string) (uuid.UUID, error)
}

type Repos interface {
	Settings() SettingsRepository
	Logs() NotificationLogRepository
	Inbox() InboxRepository
	Links() TelegramLinkRepository
}

type TxManager interface {
	InTx(ctx context.Context, fn func(ctx context.Context, repos Repos) error) error
}

type EmailSender interface {
	Send(ctx context.Context, to, subject, text string) error
}

type TelegramSender interface {
	SendMessage(ctx context.Context, chatID int64, text string) error
}
