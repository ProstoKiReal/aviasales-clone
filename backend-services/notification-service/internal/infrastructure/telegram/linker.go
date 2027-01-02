package telegram

import (
	"context"
	"errors"
	"log/slog"
	"strings"
	"time"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

const (
	pollTimeoutSec = 25
	pollErrorDelay = 3 * time.Second
)

type LinkHandler func(ctx context.Context, code string, chatID int64) error

type Linker struct {
	client *Client
	logger *slog.Logger
	link   LinkHandler
}

func NewLinker(client *Client, logger *slog.Logger, link LinkHandler) *Linker {
	return &Linker{client: client, logger: logger, link: link}
}

func (l *Linker) Run(ctx context.Context) {
	l.logger.InfoContext(ctx, "telegram linker started")

	var offset int64
	for {
		if ctx.Err() != nil {
			return
		}
		updates, err := l.client.GetUpdates(ctx, offset, pollTimeoutSec)
		if err != nil {
			if ctx.Err() != nil {
				return
			}
			l.logger.WarnContext(ctx, "telegram getUpdates failed", "error", err)
			if !sleepContext(ctx, pollErrorDelay) {
				return
			}
			continue
		}
		for _, update := range updates {
			if update.UpdateID >= offset {
				offset = update.UpdateID + 1
			}
			l.handleUpdate(ctx, update)
		}
	}
}

func (l *Linker) handleUpdate(ctx context.Context, update Update) {
	if update.Message == nil || update.Message.Text == "" {
		return
	}
	text := strings.TrimSpace(update.Message.Text)
	if !strings.HasPrefix(text, "/start") {
		return
	}
	chatID := update.Message.Chat.ID

	code, ok := parseStartCode(text)
	if !ok {
		l.reply(ctx, chatID, "Чтобы привязать Telegram, перейдите по ссылке из настроек уведомлений.")
		return
	}

	if err := l.link(ctx, code, chatID); err != nil {
		if errors.Is(err, notifications.ErrLinkCodeInvalid) {
			l.reply(ctx, chatID, "Код привязки недействителен или истёк. Сгенерируйте новую ссылку в настройках уведомлений.")
			return
		}
		l.logger.ErrorContext(ctx, "telegram link failed", "chat_id", chatID, "error", err)
		return
	}

	l.logger.InfoContext(ctx, "telegram chat linked", "chat_id", chatID)
	l.reply(ctx, chatID, "Telegram привязан к аккаунту. Уведомления будут приходить сюда.")
}

func (l *Linker) reply(ctx context.Context, chatID int64, text string) {
	if err := l.client.SendMessage(ctx, chatID, text); err != nil {
		l.logger.WarnContext(ctx, "telegram reply failed", "chat_id", chatID, "error", err)
	}
}

func parseStartCode(text string) (string, bool) {
	fields := strings.Fields(text)
	if len(fields) < 2 {
		return "", false
	}
	cmd := fields[0]
	if cmd != "/start" && !strings.HasPrefix(cmd, "/start@") {
		return "", false
	}
	return fields[1], true
}

func sleepContext(ctx context.Context, d time.Duration) bool {
	timer := time.NewTimer(d)
	defer timer.Stop()
	select {
	case <-ctx.Done():
		return false
	case <-timer.C:
		return true
	}
}
