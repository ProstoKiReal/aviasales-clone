package postgres

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"

	"github.com/google/uuid"
	"github.com/jackc/pgx/v5"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

type SettingsRepo struct {
	q Querier
}

func (r *SettingsRepo) GetByUserID(
	ctx context.Context,
	userID uuid.UUID,
) (*notifications.Settings, error) {
	const query = `
		SELECT user_id, email_enabled, telegram_enabled, telegram_chat_id, categories, created_at, updated_at
		FROM user_notification_settings
		WHERE user_id = $1`

	var (
		settings   notifications.Settings
		categories []byte
	)
	err := r.q.QueryRow(ctx, query, userID).Scan(
		&settings.UserID,
		&settings.EmailEnabled,
		&settings.TelegramEnabled,
		&settings.TelegramChatID,
		&categories,
		&settings.CreatedAt,
		&settings.UpdatedAt,
	)
	if errors.Is(err, pgx.ErrNoRows) {
		return nil, notifications.ErrSettingsNotFound
	}
	if err != nil {
		return nil, fmt.Errorf("get notification settings: %w", err)
	}
	if err := json.Unmarshal(categories, &settings.Categories); err != nil {
		return nil, fmt.Errorf("unmarshal notification categories: %w", err)
	}
	settings.Normalize()
	return &settings, nil
}

func (r *SettingsRepo) UpsertDefault(ctx context.Context, userID uuid.UUID) error {
	const query = `
		INSERT INTO user_notification_settings (user_id)
		VALUES ($1)
		ON CONFLICT (user_id) DO NOTHING`
	if _, err := r.q.Exec(ctx, query, userID); err != nil {
		return fmt.Errorf("upsert default notification settings: %w", err)
	}
	return nil
}

func (r *SettingsRepo) Save(ctx context.Context, settings *notifications.Settings) error {
	settings.Normalize()
	const query = `
		UPDATE user_notification_settings
		SET email_enabled = $2,
		    telegram_enabled = $3,
		    telegram_chat_id = $4,
		    categories = $5,
		    updated_at = $6
		WHERE user_id = $1`
	if _, err := r.q.Exec(
		ctx, query,
		settings.UserID,
		settings.EmailEnabled,
		settings.TelegramEnabled,
		settings.TelegramChatID,
		settings.Categories,
		settings.UpdatedAt,
	); err != nil {
		return fmt.Errorf("save notification settings: %w", err)
	}
	return nil
}

func (r *SettingsRepo) LinkTelegram(ctx context.Context, userID uuid.UUID, chatID int64) error {
	const query = `
		UPDATE user_notification_settings
		SET telegram_chat_id = $2,
		    telegram_enabled = TRUE,
		    updated_at = NOW()
		WHERE user_id = $1`
	if _, err := r.q.Exec(ctx, query, userID, chatID); err != nil {
		return fmt.Errorf("link telegram chat: %w", err)
	}
	return nil
}
