package postgres

import (
	"context"
	"fmt"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/config"
)

type Querier interface {
	Exec(ctx context.Context, sql string, arguments ...any) (pgconn.CommandTag, error)
	Query(ctx context.Context, sql string, args ...any) (pgx.Rows, error)
	QueryRow(ctx context.Context, sql string, args ...any) pgx.Row
}

type DB struct {
	pool *pgxpool.Pool
}

func Open(ctx context.Context, cfg config.PostgresConfig) (*DB, error) {
	pool, err := pgxpool.New(ctx, cfg.DSN())
	if err != nil {
		return nil, fmt.Errorf("create pgx pool: %w", err)
	}
	if err := pool.Ping(ctx); err != nil {
		pool.Close()
		return nil, fmt.Errorf("ping postgres: %w", err)
	}
	return &DB{pool: pool}, nil
}

func (db *DB) Close() {
	db.pool.Close()
}

func (db *DB) InTx(ctx context.Context, fn func(ctx context.Context, repos ports.Repos) error) error {
	tx, err := db.pool.Begin(ctx)
	if err != nil {
		return fmt.Errorf("begin tx: %w", err)
	}
	defer func() { _ = tx.Rollback(ctx) }()

	if err := fn(ctx, newRepos(tx)); err != nil {
		return err
	}
	if err := tx.Commit(ctx); err != nil {
		return fmt.Errorf("commit tx: %w", err)
	}
	return nil
}

type repos struct {
	settings *SettingsRepo
	logs     *LogsRepo
	inbox    *InboxRepo
	links    *LinksRepo
}

func newRepos(q Querier) *repos {
	return &repos{
		settings: &SettingsRepo{q: q},
		logs:     &LogsRepo{q: q},
		inbox:    &InboxRepo{q: q},
		links:    &LinksRepo{q: q},
	}
}

func (r *repos) Settings() ports.SettingsRepository    { return r.settings }
func (r *repos) Logs() ports.NotificationLogRepository { return r.logs }
func (r *repos) Inbox() ports.InboxRepository          { return r.inbox }
func (r *repos) Links() ports.TelegramLinkRepository   { return r.links }
