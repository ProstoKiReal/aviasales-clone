package usecases

import (
	"context"
	"crypto/rand"
	"encoding/base64"
	"time"

	"github.com/google/uuid"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

type ListNotifications struct{}

func (uc *ListNotifications) Execute(
	ctx context.Context,
	repos ports.Repos,
	userID uuid.UUID,
	limit, offset int,
) ([]notifications.Notification, error) {
	if limit <= 0 || limit > 100 {
		limit = 20
	}
	if offset < 0 {
		offset = 0
	}
	return repos.Logs().ListByUserID(ctx, userID, limit, offset)
}

type TelegramLink struct {
	Code      string
	ExpiresAt time.Time
}

type CreateTelegramLink struct {
	ttl time.Duration
	now func() time.Time
}

func NewCreateTelegramLink(ttl time.Duration) *CreateTelegramLink {
	return &CreateTelegramLink{
		ttl: ttl,
		now: func() time.Time { return time.Now().UTC() },
	}
}

func (uc *CreateTelegramLink) Execute(
	ctx context.Context,
	repos ports.Repos,
	userID uuid.UUID,
) (*TelegramLink, error) {
	code, err := generateLinkCode()
	if err != nil {
		return nil, err
	}
	expiresAt := uc.now().Add(uc.ttl)
	if err := repos.Links().Create(ctx, code, userID, expiresAt); err != nil {
		return nil, err
	}
	return &TelegramLink{Code: code, ExpiresAt: expiresAt}, nil
}

type LinkTelegram struct{}

func (uc *LinkTelegram) Execute(
	ctx context.Context,
	repos ports.Repos,
	code string,
	chatID int64,
) error {
	if code == "" {
		return notifications.ErrLinkCodeInvalid
	}
	userID, err := repos.Links().Consume(ctx, code)
	if err != nil {
		return err
	}
	if err := repos.Settings().UpsertDefault(ctx, userID); err != nil {
		return err
	}
	return repos.Settings().LinkTelegram(ctx, userID, chatID)
}

func generateLinkCode() (string, error) {
	buf := make([]byte, 12)
	if _, err := rand.Read(buf); err != nil {
		return "", err
	}
	return base64.RawURLEncoding.EncodeToString(buf), nil
}
