package postgres_test

import (
	"context"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"testing"
	"time"

	"github.com/google/uuid"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	tc "github.com/testcontainers/testcontainers-go"
	pgcontainer "github.com/testcontainers/testcontainers-go/modules/postgres"
	"github.com/testcontainers/testcontainers-go/wait"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/usecases"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/config"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/postgres"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/tests/testutil"
)

func startPostgres(t *testing.T) (*postgres.DB, config.PostgresConfig) {
	t.Helper()

	if testing.Short() {
		t.Skip("integration test requires Docker (skipped in -short mode)")
	}
	tc.SkipIfProviderIsNotHealthy(t)

	ctx := context.Background()
	ctr, err := pgcontainer.Run(ctx, "postgres:18-alpine",
		pgcontainer.WithDatabase("notification_test"),
		pgcontainer.WithUsername("postgres"),
		pgcontainer.WithPassword("postgres"),
		tc.WithWaitStrategy(
			wait.ForLog("database system is ready to accept connections").
				WithOccurrence(2).
				WithStartupTimeout(90*time.Second),
		),
	)
	require.NoError(t, err)
	t.Cleanup(func() {
		if err := ctr.Terminate(context.Background()); err != nil {
			t.Logf("terminate postgres container: %v", err)
		}
	})

	host, err := ctr.Host(ctx)
	require.NoError(t, err)
	port, err := ctr.MappedPort(ctx, "5432/tcp")
	require.NoError(t, err)

	cfg := config.PostgresConfig{
		Host:     host,
		Port:     port.Port(),
		User:     "postgres",
		Password: "postgres",
		Name:     "notification_test",
		SSLMode:  "disable",
	}
	require.NoError(t, postgres.Migrate(cfg.DSN()))

	db, err := postgres.Open(ctx, cfg)
	require.NoError(t, err)
	t.Cleanup(db.Close)

	return db, cfg
}

func TestPostgresIntegration(t *testing.T) {
	db, cfg := startPostgres(t)
	ctx := context.Background()

	t.Run("migrations are idempotent", func(t *testing.T) {
		require.NoError(t, postgres.Migrate(cfg.DSN()))
	})

	t.Run("settings repository", func(t *testing.T) {
		userID := uuid.New()

		err := db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			_, err := repos.Settings().GetByUserID(ctx, userID)
			return err
		})
		require.ErrorIs(t, err, notifications.ErrSettingsNotFound)

		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			return repos.Settings().UpsertDefault(ctx, userID)
		}))
		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			return repos.Settings().UpsertDefault(ctx, userID)
		}))

		var settings *notifications.Settings
		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			var err error
			settings, err = repos.Settings().GetByUserID(ctx, userID)
			return err
		}))
		require.NotNil(t, settings)
		assert.Equal(t, userID, settings.UserID)
		assert.True(t, settings.EmailEnabled)
		assert.False(t, settings.TelegramEnabled)
		assert.Nil(t, settings.TelegramChatID)
		assert.True(t, settings.IsCategoryEnabled(notifications.CategoryAuth))
		assert.False(t, settings.CreatedAt.IsZero())
		assert.False(t, settings.UpdatedAt.IsZero())

		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			settings.EmailEnabled = false
			settings.Categories[notifications.CategoryAuth] = false
			settings.UpdatedAt = time.Now().UTC()
			return repos.Settings().Save(ctx, settings)
		}))

		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			var err error
			settings, err = repos.Settings().GetByUserID(ctx, userID)
			return err
		}))
		assert.False(t, settings.EmailEnabled)
		assert.True(t, settings.IsCategoryEnabled(notifications.CategoryAuth), "Normalize must keep auth enabled")

		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			return repos.Settings().LinkTelegram(ctx, userID, 987654321)
		}))
		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			var err error
			settings, err = repos.Settings().GetByUserID(ctx, userID)
			return err
		}))
		assert.True(t, settings.TelegramEnabled)
		require.NotNil(t, settings.TelegramChatID)
		assert.Equal(t, int64(987654321), *settings.TelegramChatID)
	})

	t.Run("notification log repository", func(t *testing.T) {
		userID := uuid.New()
		otherUserID := uuid.New()
		baseTime := time.Now().UTC().Truncate(time.Microsecond)

		created := make([]*notifications.Notification, 0, 3)
		for i := 0; i < 3; i++ {
			n := &notifications.Notification{
				ID:        uuid.New(),
				UserID:    userID,
				Type:      notifications.TypeOTP,
				Category:  notifications.CategoryAuth,
				Channel:   notifications.ChannelEmail,
				Recipient: fmt.Sprintf("user%d@example.com", i),
				Payload:   map[string]string{"otp_code": fmt.Sprintf("%06d", i)},
				Status:    notifications.StatusSent,
				CreatedAt: baseTime.Add(time.Duration(i) * time.Second),
			}
			created = append(created, n)
			require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
				return repos.Logs().Create(ctx, n)
			}))
		}
		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			return repos.Logs().Create(ctx, &notifications.Notification{
				ID:        uuid.New(),
				UserID:    otherUserID,
				Type:      notifications.TypeOTP,
				Category:  notifications.CategoryAuth,
				Channel:   notifications.ChannelEmail,
				Recipient: "other@example.com",
				Status:    notifications.StatusSent,
				CreatedAt: baseTime,
			})
		}))

		var all []notifications.Notification
		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			var err error
			all, err = repos.Logs().ListByUserID(ctx, userID, 10, 0)
			return err
		}))
		require.Len(t, all, 3)
		assert.Equal(t, created[2].ID, all[0].ID, "newest entries must come first")
		assert.Equal(t, created[1].ID, all[1].ID)
		assert.Equal(t, created[0].ID, all[2].ID)
		assert.Equal(t, map[string]string{"otp_code": "000002"}, all[0].Payload)
		assert.Equal(t, "user2@example.com", all[0].Recipient)

		var page []notifications.Notification
		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			var err error
			page, err = repos.Logs().ListByUserID(ctx, userID, 2, 1)
			return err
		}))
		require.Len(t, page, 2)
		assert.Equal(t, created[1].ID, page[0].ID)
		assert.Equal(t, created[0].ID, page[1].ID)

		nilPayloadEntry := &notifications.Notification{
			ID:        uuid.New(),
			UserID:    uuid.New(),
			Type:      notifications.TypeOTP,
			Category:  notifications.CategoryAuth,
			Channel:   notifications.ChannelTelegram,
			Payload:   nil,
			Status:    notifications.StatusFailed,
			Error:     "telegram is down",
			CreatedAt: baseTime,
		}
		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			return repos.Logs().Create(ctx, nilPayloadEntry)
		}))
		var got []notifications.Notification
		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			var err error
			got, err = repos.Logs().ListByUserID(ctx, nilPayloadEntry.UserID, 10, 0)
			return err
		}))
		require.Len(t, got, 1)
		assert.NotNil(t, got[0].Payload)
		assert.Empty(t, got[0].Payload)
		assert.Equal(t, "telegram is down", got[0].Error)
	})

	t.Run("inbox repository deduplicates messages", func(t *testing.T) {
		claim := func(messageID, consumer string) bool {
			var claimed bool
			require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
				var err error
				claimed, err = repos.Inbox().Claim(ctx, messageID, consumer)
				return err
			}))
			return claimed
		}

		assert.True(t, claim("msg-1", "user.registered"))
		assert.False(t, claim("msg-1", "user.registered"))
		assert.True(t, claim("msg-1", "auth.otp_requested"), "same id in another queue is a different message")
		assert.True(t, claim("msg-2", "user.registered"))
	})

	t.Run("telegram link codes are one-time and expire", func(t *testing.T) {
		userID := uuid.New()
		future := time.Now().UTC().Add(10 * time.Minute)

		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			return repos.Links().Create(ctx, "code-ok", userID, future)
		}))

		var consumedUser uuid.UUID
		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			var err error
			consumedUser, err = repos.Links().Consume(ctx, "code-ok")
			return err
		}))
		assert.Equal(t, userID, consumedUser)

		err := db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			_, err := repos.Links().Consume(ctx, "code-ok")
			return err
		})
		require.ErrorIs(t, err, notifications.ErrLinkCodeInvalid)

		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			return repos.Links().Create(ctx, "code-expired", userID, time.Now().UTC().Add(-time.Minute))
		}))
		err = db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			_, err := repos.Links().Consume(ctx, "code-expired")
			return err
		})
		require.ErrorIs(t, err, notifications.ErrLinkCodeInvalid)

		err = db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			_, err := repos.Links().Consume(ctx, "does-not-exist")
			return err
		})
		require.ErrorIs(t, err, notifications.ErrLinkCodeInvalid)
	})

	t.Run("transactions roll back on error", func(t *testing.T) {
		userID := uuid.New()
		boom := errors.New("boom")

		err := db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			require.NoError(t, repos.Settings().UpsertDefault(ctx, userID))
			claimed, err := repos.Inbox().Claim(ctx, "rolled-back", "consumer")
			require.NoError(t, err)
			require.True(t, claimed)
			return boom
		})
		require.ErrorIs(t, err, boom)

		err = db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			_, err := repos.Settings().GetByUserID(ctx, userID)
			return err
		})
		require.ErrorIs(t, err, notifications.ErrSettingsNotFound)

		var claimed bool
		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			var err error
			claimed, err = repos.Inbox().Claim(ctx, "rolled-back", "consumer")
			return err
		}))
		assert.True(t, claimed)
	})

	t.Run("event use cases work against real repositories", func(t *testing.T) {
		logger := slog.New(slog.NewTextHandler(io.Discard, nil))
		email := &testutil.FakeEmailSender{}
		telegram := &testutil.FakeTelegramSender{}
		sender := usecases.NewSendNotification(
			email,
			telegram,
			usecases.NewRenderer("https://front.example/verify-email?token={token}"),
			logger,
		)
		handleRegistered := &usecases.HandleUserRegistered{Tx: db, Send: sender, Logger: logger}
		handleOTP := &usecases.HandleOTPRequested{Tx: db, Send: sender, Logger: logger}

		userID := uuid.New()
		body := []byte(fmt.Sprintf(
			`{"user_id":%q,"email":"neo@example.com","username":"neo","verification_token":"tok-123"}`,
			userID,
		))
		msg := ports.EventMessage{ID: "evt-1", Queue: ports.QueueUserRegistered, Body: body}
		require.NoError(t, handleRegistered.Execute(ctx, msg))
		require.NoError(t, handleRegistered.Execute(ctx, msg), "duplicate must be acked without side effects")

		require.Len(t, email.Sent, 1)
		assert.Equal(t, "neo@example.com", email.Sent[0].To)
		assert.Contains(t, email.Sent[0].Text, "token=tok-123")

		var settings *notifications.Settings
		var logs []notifications.Notification
		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			var err error
			settings, err = repos.Settings().GetByUserID(ctx, userID)
			if err != nil {
				return err
			}
			logs, err = repos.Logs().ListByUserID(ctx, userID, 10, 0)
			return err
		}))
		require.NotNil(t, settings)
		assert.True(t, settings.EmailEnabled)
		require.Len(t, logs, 1)
		assert.Equal(t, notifications.TypeEmailVerification, logs[0].Type)
		assert.Equal(t, notifications.StatusSent, logs[0].Status)

		tgUserID := uuid.New()
		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			if err := repos.Settings().UpsertDefault(ctx, tgUserID); err != nil {
				return err
			}
			return repos.Settings().LinkTelegram(ctx, tgUserID, 555777)
		}))
		otpBody := []byte(fmt.Sprintf(
			`{"user_id":%q,"email":"trinity@example.com","otp_code":"424242"}`,
			tgUserID,
		))
		require.NoError(t, handleOTP.Execute(ctx, ports.EventMessage{
			ID:    "otp-evt-1",
			Queue: ports.QueueAuthOTPRequested,
			Body:  otpBody,
		}))
		require.Len(t, telegram.Sent, 1)
		assert.Equal(t, int64(555777), telegram.Sent[0].ChatID)
		assert.Contains(t, telegram.Sent[0].Text, "424242")
		assert.Len(t, email.Sent, 1, "OTP must not be duplicated to email")

		require.NoError(t, db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			var err error
			logs, err = repos.Logs().ListByUserID(ctx, tgUserID, 10, 0)
			return err
		}))
		require.Len(t, logs, 1)
		assert.Equal(t, notifications.ChannelTelegram, logs[0].Channel)
		assert.Equal(t, "555777", logs[0].Recipient)
		assert.Equal(t, notifications.StatusSent, logs[0].Status)
	})
}
