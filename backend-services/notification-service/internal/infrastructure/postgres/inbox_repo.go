package postgres

import (
	"context"
	"fmt"
)

type InboxRepo struct {
	q Querier
}

func (r *InboxRepo) Claim(ctx context.Context, messageID, consumer string) (bool, error) {
	const query = `
		INSERT INTO inbox_messages (message_id, consumer)
		VALUES ($1, $2)
		ON CONFLICT (message_id, consumer) DO NOTHING`
	tag, err := r.q.Exec(ctx, query, messageID, consumer)
	if err != nil {
		return false, fmt.Errorf("claim inbox message: %w", err)
	}
	return tag.RowsAffected() > 0, nil
}
