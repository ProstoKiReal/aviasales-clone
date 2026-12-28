package postgres

import (
	"context"
	"errors"
	"fmt"
	"time"

	"github.com/google/uuid"
	"github.com/jackc/pgx/v5"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

type LinksRepo struct {
	q Querier
}

func (r *LinksRepo) Create(
	ctx context.Context,
	code string,
	userID uuid.UUID,
	expiresAt time.Time,
) error {
	const query = `
		INSERT INTO telegram_link_codes (code, user_id, expires_at)
		VALUES ($1, $2, $3)`
	if _, err := r.q.Exec(ctx, query, code, userID, expiresAt); err != nil {
		return fmt.Errorf("create telegram link code: %w", err)
	}
	return nil
}

func (r *LinksRepo) Consume(ctx context.Context, code string) (uuid.UUID, error) {
	const query = `
		UPDATE telegram_link_codes
		SET used_at = NOW()
		WHERE code = $1 AND used_at IS NULL AND expires_at > NOW()
		RETURNING user_id`

	var userID uuid.UUID
	err := r.q.QueryRow(ctx, query, code).Scan(&userID)
	if errors.Is(err, pgx.ErrNoRows) {
		return uuid.Nil, notifications.ErrLinkCodeInvalid
	}
	if err != nil {
		return uuid.Nil, fmt.Errorf("consume telegram link code: %w", err)
	}
	return userID, nil
}
