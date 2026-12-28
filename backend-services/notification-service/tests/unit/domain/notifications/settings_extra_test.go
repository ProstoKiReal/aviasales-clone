package notifications_test

import (
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
	"testing"

	"github.com/google/uuid"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
)

func TestNormalize_NilCategoriesGetDefaults(t *testing.T) {
	t.Parallel()

	s := &notifications.Settings{UserID: uuid.New(), Categories: nil}
	s.Normalize()

	assert.Equal(t, notifications.DefaultCategories(), s.Categories)
	assert.True(t, s.Categories[notifications.CategoryAuth])
}

func TestIsCategoryEnabled_UnknownCategoryDefaultsToEnabled(t *testing.T) {
	t.Parallel()

	s := notifications.DefaultSettings(uuid.New())
	assert.True(t, s.IsCategoryEnabled(notifications.Category("promo")))
	assert.True(t, s.IsCategoryEnabled(notifications.CategoryAuth))
}

func TestSetCategory_Additional(t *testing.T) {
	t.Parallel()

	s := notifications.DefaultSettings(uuid.New())
	require.NoError(t, s.SetCategory(notifications.CategoryAuth, true))
	assert.True(t, s.IsCategoryEnabled(notifications.CategoryAuth))

	err := s.SetCategory(notifications.CategoryAuth, false)
	require.ErrorIs(t, err, notifications.ErrAuthNotificationsLocked)
	assert.True(t, s.IsCategoryEnabled(notifications.CategoryAuth))

	err = s.SetCategory("unknown", false)
	require.ErrorIs(t, err, notifications.ErrUnknownCategory)
}

func TestSetEmailEnabled(t *testing.T) {
	t.Parallel()

	s := notifications.DefaultSettings(uuid.New())
	s.SetEmailEnabled(false)
	assert.False(t, s.EmailEnabled)
	s.SetEmailEnabled(true)
	assert.True(t, s.EmailEnabled)
}
