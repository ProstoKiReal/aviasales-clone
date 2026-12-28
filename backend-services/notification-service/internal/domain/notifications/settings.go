package notifications

import (
	"time"

	"github.com/google/uuid"
)

type Channel string

const (
	ChannelEmail    Channel = "email"
	ChannelTelegram Channel = "telegram"
)

type Category string

const (
	CategoryAuth Category = "auth"
)

func AllCategories() []Category {
	return []Category{CategoryAuth}
}

func (c Category) Valid() bool {
	for _, known := range AllCategories() {
		if c == known {
			return true
		}
	}
	return false
}

func (c Category) Locked() bool {
	return c == CategoryAuth
}

func DefaultCategories() map[Category]bool {
	categories := make(map[Category]bool, len(AllCategories()))
	for _, c := range AllCategories() {
		categories[c] = true
	}
	return categories
}

type Settings struct {
	UserID          uuid.UUID
	EmailEnabled    bool
	TelegramEnabled bool
	TelegramChatID  *int64
	Categories      map[Category]bool
	CreatedAt       time.Time
	UpdatedAt       time.Time
}

func DefaultSettings(userID uuid.UUID) *Settings {
	now := time.Now().UTC()
	return &Settings{
		UserID:       userID,
		EmailEnabled: true,
		Categories:   DefaultCategories(),
		CreatedAt:    now,
		UpdatedAt:    now,
	}
}

func (s *Settings) Normalize() {
	if s.Categories == nil {
		s.Categories = DefaultCategories()
	}
	for _, c := range AllCategories() {
		if c.Locked() {
			s.Categories[c] = true
		}
	}
}

func (s *Settings) TelegramLinked() bool {
	return s.TelegramChatID != nil
}

func (s *Settings) IsCategoryEnabled(c Category) bool {
	if c.Locked() {
		return true
	}
	enabled, ok := s.Categories[c]
	if !ok {
		return true
	}
	return enabled
}

func (s *Settings) ResolveChannel(c Category) (Channel, bool) {
	if !c.Locked() && !s.IsCategoryEnabled(c) {
		return "", false
	}
	if s.TelegramEnabled && s.TelegramLinked() {
		return ChannelTelegram, true
	}
	if c.Locked() || s.EmailEnabled {
		return ChannelEmail, true
	}
	return "", false
}

func (s *Settings) SetCategory(c Category, enabled bool) error {
	if !c.Valid() {
		return ErrUnknownCategory
	}
	if c.Locked() && !enabled {
		return ErrAuthNotificationsLocked
	}
	if s.Categories == nil {
		s.Categories = DefaultCategories()
	}
	s.Categories[c] = enabled
	s.Normalize()
	return nil
}

func (s *Settings) SetEmailEnabled(enabled bool) {
	s.EmailEnabled = enabled
}

func (s *Settings) SetTelegramEnabled(enabled bool) error {
	if enabled && !s.TelegramLinked() {
		return ErrTelegramNotLinked
	}
	s.TelegramEnabled = enabled
	return nil
}

func (s *Settings) LinkTelegram(chatID int64) {
	id := chatID
	s.TelegramChatID = &id
	s.TelegramEnabled = true
}
