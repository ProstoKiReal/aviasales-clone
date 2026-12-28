package postgres

import (
	"context"
	"encoding/json"
	"fmt"

	"github.com/google/uuid"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

type LogsRepo struct {
	q Querier
}

func (r *LogsRepo) Create(ctx context.Context, n *notifications.Notification) error {
	const query = `
		INSERT INTO sent_notifications
		    (id, user_id, type, category, channel, recipient, payload, status, error, created_at)
		VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)`
	payload := n.Payload
	if payload == nil {
		payload = map[string]string{}
	}
	if _, err := r.q.Exec(
		ctx, query,
		n.ID,
		n.UserID,
		n.Type,
		n.Category,
		n.Channel,
		n.Recipient,
		payload,
		n.Status,
		n.Error,
		n.CreatedAt,
	); err != nil {
		return fmt.Errorf("create notification log: %w", err)
	}
	return nil
}

func (r *LogsRepo) ListByUserID(
	ctx context.Context,
	userID uuid.UUID,
	limit, offset int,
) ([]notifications.Notification, error) {
	const query = `
		SELECT id, user_id, type, category, channel, recipient, payload, status, error, created_at
		FROM sent_notifications
		WHERE user_id = $1
		ORDER BY created_at DESC, id
		LIMIT $2 OFFSET $3`

	rows, err := r.q.Query(ctx, query, userID, limit, offset)
	if err != nil {
		return nil, fmt.Errorf("list notification log: %w", err)
	}
	defer rows.Close()

	result := make([]notifications.Notification, 0, limit)
	for rows.Next() {
		var (
			n       notifications.Notification
			payload []byte
		)
		if err := rows.Scan(
			&n.ID,
			&n.UserID,
			&n.Type,
			&n.Category,
			&n.Channel,
			&n.Recipient,
			&payload,
			&n.Status,
			&n.Error,
			&n.CreatedAt,
		); err != nil {
			return nil, fmt.Errorf("scan notification log: %w", err)
		}
		if err := json.Unmarshal(payload, &n.Payload); err != nil {
			return nil, fmt.Errorf("unmarshal notification payload: %w", err)
		}
		result = append(result, n)
	}
	if err := rows.Err(); err != nil {
		return nil, fmt.Errorf("iterate notification log: %w", err)
	}
	return result, nil
}
