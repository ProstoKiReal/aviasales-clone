package usecases

import (
	"context"
	"errors"
	"log/slog"
	"strconv"
	"time"

	"github.com/google/uuid"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

const (
	defaultSendAttempts = 3
	defaultRetryDelay   = 500 * time.Millisecond
)

type SendNotification struct {
	email    ports.EmailSender
	telegram ports.TelegramSender
	renderer *Renderer
	logger   *slog.Logger

	attempts   int
	retryDelay time.Duration
}

func NewSendNotification(
	email ports.EmailSender,
	telegram ports.TelegramSender,
	renderer *Renderer,
	logger *slog.Logger,
) *SendNotification {
	return &SendNotification{
		email:      email,
		telegram:   telegram,
		renderer:   renderer,
		logger:     logger,
		attempts:   defaultSendAttempts,
		retryDelay: defaultRetryDelay,
	}
}

type SendNotificationInput struct {
	UserID     uuid.UUID
	Type       notifications.Type
	Category   notifications.Category
	Email      string
	Payload    map[string]string
	ForceEmail bool
}

func (uc *SendNotification) Execute(ctx context.Context, repos ports.Repos, in SendNotificationInput) error {
	settings, err := uc.getSettings(ctx, repos, in.UserID)
	if err != nil {
		return err
	}

	entry := &notifications.Notification{
		ID:        uuid.New(),
		UserID:    in.UserID,
		Type:      in.Type,
		Category:  in.Category,
		Payload:   in.Payload,
		CreatedAt: time.Now().UTC(),
	}

	channel, allowed := settings.ResolveChannel(in.Category)
	if in.ForceEmail && settings.IsCategoryEnabled(in.Category) {
		channel = notifications.ChannelEmail
		allowed = true
	}
	if channel == notifications.ChannelTelegram && uc.telegram == nil {
		channel = notifications.ChannelEmail
		allowed = in.Category.Locked() || settings.EmailEnabled
	}
	if !allowed {
		entry.Status = notifications.StatusSkipped
		uc.logger.InfoContext(ctx, "notification skipped by user settings",
			"user_id", in.UserID, "type", in.Type, "category", in.Category)
		return repos.Logs().Create(ctx, entry)
	}

	rendered, err := uc.renderer.Render(in.Type, in.Payload)
	if err != nil {
		return err
	}

	entry.Channel = channel
	sendErr := uc.send(ctx, channel, in, settings, rendered, entry)

	if sendErr != nil {
		entry.Status = notifications.StatusFailed
		entry.Error = sendErr.Error()
		uc.logger.WarnContext(ctx, "notification send failed",
			"user_id", in.UserID, "type", in.Type, "channel", channel, "error", sendErr)
	} else {
		entry.Status = notifications.StatusSent
		uc.logger.InfoContext(ctx, "notification sent",
			"user_id", in.UserID, "type", in.Type, "channel", channel)
	}

	return repos.Logs().Create(ctx, entry)
}

func (uc *SendNotification) send(
	ctx context.Context,
	channel notifications.Channel,
	in SendNotificationInput,
	settings *notifications.Settings,
	rendered Rendered,
	entry *notifications.Notification,
) error {
	switch channel {
	case notifications.ChannelTelegram:
		chatID := *settings.TelegramChatID
		entry.Recipient = strconv.FormatInt(chatID, 10)
		return uc.withRetry(ctx, func() error {
			return uc.telegram.SendMessage(ctx, chatID, rendered.Text)
		})
	case notifications.ChannelEmail:
		entry.Recipient = in.Email
		if in.Email == "" {
			return errors.New("recipient email is empty")
		}
		return uc.withRetry(ctx, func() error {
			return uc.email.Send(ctx, in.Email, rendered.Subject, rendered.Text)
		})
	default:
		return errors.New("unknown channel " + string(channel))
	}
}

func (uc *SendNotification) withRetry(ctx context.Context, fn func() error) error {
	attempts := uc.attempts
	if attempts <= 0 {
		attempts = 1
	}
	var err error
	for attempt := 1; attempt <= attempts; attempt++ {
		if err = fn(); err == nil {
			return nil
		}
		if attempt == attempts {
			break
		}
		select {
		case <-ctx.Done():
			return err
		case <-time.After(uc.retryDelay * time.Duration(attempt)):
		}
	}
	return err
}

func (uc *SendNotification) getSettings(
	ctx context.Context,
	repos ports.Repos,
	userID uuid.UUID,
) (*notifications.Settings, error) {
	settings, err := repos.Settings().GetByUserID(ctx, userID)
	if err == nil {
		return settings, nil
	}
	if !errors.Is(err, notifications.ErrSettingsNotFound) {
		return nil, err
	}
	if err := repos.Settings().UpsertDefault(ctx, userID); err != nil {
		return nil, err
	}
	return repos.Settings().GetByUserID(ctx, userID)
}
