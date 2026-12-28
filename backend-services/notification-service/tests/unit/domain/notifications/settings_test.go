package notifications_test

import (
	"errors"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
	"testing"

	"github.com/google/uuid"
)

func TestDefaultSettings(t *testing.T) {
	userID := uuid.New()
	s := notifications.DefaultSettings(userID)

	if s.UserID != userID {
		t.Fatalf("user_id = %v, want %v", s.UserID, userID)
	}
	if !s.EmailEnabled {
		t.Error("email must be enabled by default")
	}
	if s.TelegramEnabled {
		t.Error("telegram must be disabled by default")
	}
	if !s.IsCategoryEnabled(notifications.CategoryAuth) {
		t.Error("auth category must be enabled by default")
	}
	if s.TelegramLinked() {
		t.Error("telegram must not be linked by default")
	}
}

func TestResolveChannel(t *testing.T) {
	chatID := int64(42)

	tests := []struct {
		name        string
		settings    *notifications.Settings
		category    notifications.Category
		wantChannel notifications.Channel
		wantAllowed bool
	}{
		{
			name:        "auth defaults to email",
			settings:    notifications.DefaultSettings(uuid.New()),
			category:    notifications.CategoryAuth,
			wantChannel: notifications.ChannelEmail,
			wantAllowed: true,
		},
		{
			name: "auth ignores disabled email and falls back to email",
			settings: func() *notifications.Settings {
				s := notifications.DefaultSettings(uuid.New())
				s.EmailEnabled = false
				return s
			}(),
			category:    notifications.CategoryAuth,
			wantChannel: notifications.ChannelEmail,
			wantAllowed: true,
		},
		{
			name: "auth prefers telegram when enabled and linked",
			settings: func() *notifications.Settings {
				s := notifications.DefaultSettings(uuid.New())
				s.TelegramEnabled = true
				s.TelegramChatID = &chatID
				return s
			}(),
			category:    notifications.CategoryAuth,
			wantChannel: notifications.ChannelTelegram,
			wantAllowed: true,
		},
		{
			name: "auth uses email when telegram enabled but not linked",
			settings: func() *notifications.Settings {
				s := notifications.DefaultSettings(uuid.New())
				s.TelegramEnabled = true
				return s
			}(),
			category:    notifications.CategoryAuth,
			wantChannel: notifications.ChannelEmail,
			wantAllowed: true,
		},
		{
			name: "auth uses email when telegram linked but disabled",
			settings: func() *notifications.Settings {
				s := notifications.DefaultSettings(uuid.New())
				s.TelegramChatID = &chatID
				return s
			}(),
			category:    notifications.CategoryAuth,
			wantChannel: notifications.ChannelEmail,
			wantAllowed: true,
		},
		{
			name: "disabled non-auth category is skipped even with telegram on",
			settings: func() *notifications.Settings {
				s := notifications.DefaultSettings(uuid.New())
				s.Categories["promo"] = false
				s.TelegramEnabled = true
				s.TelegramChatID = &chatID
				return s
			}(),
			category:    "promo",
			wantAllowed: false,
		},
		{
			name: "non-auth category with both channels off is skipped",
			settings: func() *notifications.Settings {
				s := notifications.DefaultSettings(uuid.New())
				s.EmailEnabled = false
				return s
			}(),
			category:    "promo",
			wantAllowed: false,
		},
		{
			name:        "non-auth category uses email when enabled",
			settings:    notifications.DefaultSettings(uuid.New()),
			category:    "promo",
			wantChannel: notifications.ChannelEmail,
			wantAllowed: true,
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			channel, allowed := tt.settings.ResolveChannel(tt.category)
			if allowed != tt.wantAllowed {
				t.Fatalf("allowed = %v, want %v", allowed, tt.wantAllowed)
			}
			if channel != tt.wantChannel {
				t.Fatalf("channel = %q, want %q", channel, tt.wantChannel)
			}
		})
	}
}

func TestSetCategory(t *testing.T) {
	s := notifications.DefaultSettings(uuid.New())

	if err := s.SetCategory(notifications.CategoryAuth, false); !errors.Is(err, notifications.ErrAuthNotificationsLocked) {
		t.Fatalf("err = %v, want notifications.ErrAuthNotificationsLocked", err)
	}
	if !s.IsCategoryEnabled(notifications.CategoryAuth) {
		t.Fatal("auth category must stay enabled")
	}
	if err := s.SetCategory("unknown", true); !errors.Is(err, notifications.ErrUnknownCategory) {
		t.Fatalf("err = %v, want notifications.ErrUnknownCategory", err)
	}
}

func TestNormalizeForcesLockedCategories(t *testing.T) {
	s := notifications.DefaultSettings(uuid.New())
	s.Categories[notifications.CategoryAuth] = false

	s.Normalize()

	if !s.Categories[notifications.CategoryAuth] {
		t.Fatal("Normalize must force auth category to true")
	}
}

func TestTelegramLinking(t *testing.T) {
	s := notifications.DefaultSettings(uuid.New())

	if err := s.SetTelegramEnabled(true); !errors.Is(err, notifications.ErrTelegramNotLinked) {
		t.Fatalf("err = %v, want notifications.ErrTelegramNotLinked", err)
	}

	s.LinkTelegram(777)
	if !s.TelegramLinked() || !s.TelegramEnabled {
		t.Fatal("LinkTelegram must store chat id and enable telegram")
	}
	if *s.TelegramChatID != 777 {
		t.Fatalf("chat id = %d, want 777", *s.TelegramChatID)
	}

	if err := s.SetTelegramEnabled(false); err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if s.TelegramEnabled || !s.TelegramLinked() {
		t.Fatal("disabling telegram must keep chat link")
	}
	if err := s.SetTelegramEnabled(true); err != nil {
		t.Fatalf("re-enabling linked telegram failed: %v", err)
	}
}
