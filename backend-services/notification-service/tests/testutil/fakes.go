package testutil

import (
	"context"
	"sync"
	"time"

	"github.com/google/uuid"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

type FakeRepos struct {
	mu       sync.Mutex
	settings map[uuid.UUID]*notifications.Settings
	logs     []notifications.Notification
	inbox    map[string]bool
	links    map[string]FakeLink
}

type FakeLink struct {
	UserID    uuid.UUID
	ExpiresAt time.Time
	Used      bool
}

func NewFakeRepos() *FakeRepos {
	return &FakeRepos{
		settings: make(map[uuid.UUID]*notifications.Settings),
		inbox:    make(map[string]bool),
		links:    make(map[string]FakeLink),
	}
}

func (f *FakeRepos) InTx(ctx context.Context, fn func(ctx context.Context, repos ports.Repos) error) error {
	return fn(ctx, f)
}

func (f *FakeRepos) Settings() ports.SettingsRepository    { return FakeSettingsRepo{f: f} }
func (f *FakeRepos) Logs() ports.NotificationLogRepository { return FakeLogsRepo{f: f} }
func (f *FakeRepos) Inbox() ports.InboxRepository          { return FakeInboxRepo{f: f} }
func (f *FakeRepos) Links() ports.TelegramLinkRepository   { return FakeLinksRepo{f: f} }

type FakeSettingsRepo struct {
	f *FakeRepos
}

func (r FakeSettingsRepo) GetByUserID(_ context.Context, userID uuid.UUID) (*notifications.Settings, error) {
	r.f.mu.Lock()
	defer r.f.mu.Unlock()
	s, ok := r.f.settings[userID]
	if !ok {
		return nil, notifications.ErrSettingsNotFound
	}
	return s, nil
}

func (r FakeSettingsRepo) UpsertDefault(_ context.Context, userID uuid.UUID) error {
	r.f.mu.Lock()
	defer r.f.mu.Unlock()
	if _, ok := r.f.settings[userID]; !ok {
		r.f.settings[userID] = notifications.DefaultSettings(userID)
	}
	return nil
}

func (r FakeSettingsRepo) Save(_ context.Context, settings *notifications.Settings) error {
	r.f.mu.Lock()
	defer r.f.mu.Unlock()
	r.f.settings[settings.UserID] = settings
	return nil
}

func (r FakeSettingsRepo) LinkTelegram(_ context.Context, userID uuid.UUID, chatID int64) error {
	r.f.mu.Lock()
	defer r.f.mu.Unlock()
	s, ok := r.f.settings[userID]
	if !ok {
		return notifications.ErrSettingsNotFound
	}
	s.LinkTelegram(chatID)
	return nil
}

type FakeLogsRepo struct {
	f *FakeRepos
}

func (r FakeLogsRepo) Create(_ context.Context, n *notifications.Notification) error {
	r.f.mu.Lock()
	defer r.f.mu.Unlock()
	r.f.logs = append(r.f.logs, *n)
	return nil
}

func (r FakeLogsRepo) ListByUserID(
	_ context.Context,
	userID uuid.UUID,
	limit, offset int,
) ([]notifications.Notification, error) {
	r.f.mu.Lock()
	defer r.f.mu.Unlock()
	filtered := make([]notifications.Notification, 0, len(r.f.logs))
	for i := len(r.f.logs) - 1; i >= 0; i-- {
		if r.f.logs[i].UserID == userID {
			filtered = append(filtered, r.f.logs[i])
		}
	}
	if offset >= len(filtered) {
		return []notifications.Notification{}, nil
	}
	filtered = filtered[offset:]
	if limit < len(filtered) {
		filtered = filtered[:limit]
	}
	return filtered, nil
}

type FakeInboxRepo struct {
	f *FakeRepos
}

func (r FakeInboxRepo) Claim(_ context.Context, messageID, consumer string) (bool, error) {
	r.f.mu.Lock()
	defer r.f.mu.Unlock()
	key := consumer + ":" + messageID
	if r.f.inbox[key] {
		return false, nil
	}
	r.f.inbox[key] = true
	return true, nil
}

type FakeLinksRepo struct {
	f *FakeRepos
}

func (r FakeLinksRepo) Create(_ context.Context, code string, userID uuid.UUID, expiresAt time.Time) error {
	r.f.mu.Lock()
	defer r.f.mu.Unlock()
	r.f.links[code] = FakeLink{UserID: userID, ExpiresAt: expiresAt}
	return nil
}

func (r FakeLinksRepo) Consume(_ context.Context, code string) (uuid.UUID, error) {
	r.f.mu.Lock()
	defer r.f.mu.Unlock()
	link, ok := r.f.links[code]
	if !ok || link.Used || !link.ExpiresAt.After(time.Now()) {
		return uuid.Nil, notifications.ErrLinkCodeInvalid
	}
	link.Used = true
	r.f.links[code] = link
	return link.UserID, nil
}

func (f *FakeRepos) LogsSnapshot() []notifications.Notification {
	f.mu.Lock()
	defer f.mu.Unlock()
	out := make([]notifications.Notification, len(f.logs))
	copy(out, f.logs)
	return out
}

func (f *FakeRepos) SettingsSnapshot(userID uuid.UUID) *notifications.Settings {
	f.mu.Lock()
	defer f.mu.Unlock()
	return f.settings[userID]
}

func (f *FakeRepos) PutSettings(s *notifications.Settings) {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.settings[s.UserID] = s
}

func (f *FakeRepos) HasLinkCode(code string) bool {
	f.mu.Lock()
	defer f.mu.Unlock()
	_, ok := f.links[code]
	return ok
}

type SentEmail struct {
	To      string
	Subject string
	Text    string
}

type FakeEmailSender struct {
	mu       sync.Mutex
	Sent     []SentEmail
	Err      error
	Attempts int
}

func (f *FakeEmailSender) Send(_ context.Context, to, subject, text string) error {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.Attempts++
	if f.Err != nil {
		return f.Err
	}
	f.Sent = append(f.Sent, SentEmail{To: to, Subject: subject, Text: text})
	return nil
}

type SentMessage struct {
	ChatID int64
	Text   string
}

type FakeTelegramSender struct {
	mu   sync.Mutex
	Sent []SentMessage
	Err  error
}

func (f *FakeTelegramSender) SendMessage(_ context.Context, chatID int64, text string) error {
	f.mu.Lock()
	defer f.mu.Unlock()
	if f.Err != nil {
		return f.Err
	}
	f.Sent = append(f.Sent, SentMessage{ChatID: chatID, Text: text})
	return nil
}
