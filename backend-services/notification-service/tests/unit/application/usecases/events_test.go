package usecases_test

import (
	"context"
	"errors"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/usecases"
	"testing"
	"time"

	"github.com/google/uuid"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/tests/testutil"
)

func TestHandleOTPRequested_InvalidPayload(t *testing.T) {
	t.Parallel()

	h := &usecases.HandleOTPRequested{
		Tx:     testutil.NewFakeRepos(),
		Send:   newTestSendNotification(&testutil.FakeEmailSender{}, nil),
		Logger: testLogger(),
	}

	userID := uuid.NewString()
	cases := map[string]string{
		"broken json":       `{`,
		"invalid user id":   `{"user_id":"nope","email":"a@b.c","otp_code":"1"}`,
		"empty email":       `{"user_id":"` + userID + `","email":"","otp_code":"1"}`,
		"missing otp code":  `{"user_id":"` + userID + `","email":"a@b.c"}`,
		"missing user id":   `{"email":"a@b.c","otp_code":"1"}`,
		"missing otp code2": `{"user_id":"` + userID + `","email":"a@b.c","otp_code":""}`,
	}

	for name, body := range cases {
		t.Run(name, func(t *testing.T) {
			t.Parallel()
			err := h.Execute(context.Background(), ports.EventMessage{
				ID:    uuid.NewString(),
				Queue: ports.QueueAuthOTPRequested,
				Body:  []byte(body),
			})
			require.Error(t, err)
			assert.ErrorIs(t, err, ports.ErrInvalidMessage)
		})
	}
}

func TestHandleUserRegistered_InboxAlreadyClaimed(t *testing.T) {
	t.Parallel()

	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	userID := uuid.New()
	body := []byte(`{"user_id":"` + userID.String() + `","email":"a@b.c","verification_token":"tok"}`)

	claimed, err := repos.Inbox().Claim(ctx, "dup-msg", ports.QueueUserRegistered)
	require.NoError(t, err)
	require.True(t, claimed)

	email := &testutil.FakeEmailSender{}
	h := &usecases.HandleUserRegistered{
		Tx:     repos,
		Send:   newTestSendNotification(email, nil),
		Logger: testLogger(),
	}
	err = h.Execute(ctx, ports.EventMessage{ID: "dup-msg", Queue: ports.QueueUserRegistered, Body: body})
	require.NoError(t, err)
	assert.Empty(t, email.Sent)
	assert.Empty(t, repos.LogsSnapshot())
	assert.Nil(t, repos.SettingsSnapshot(userID))
}

type failingRepos struct {
	ports.Repos
	err error
}

func (f failingRepos) Settings() ports.SettingsRepository { return failingSettingsRepo{err: f.err} }

type failingSettingsRepo struct {
	ports.SettingsRepository
	err error
}

func (f failingSettingsRepo) GetByUserID(context.Context, uuid.UUID) (*notifications.Settings, error) {
	return nil, f.err
}

func TestGetSettings_PropagatesRepositoryError(t *testing.T) {
	t.Parallel()

	repoErr := errors.New("database is unavailable")
	repos := failingRepos{Repos: testutil.NewFakeRepos(), err: repoErr}

	_, err := (&usecases.GetSettings{}).Execute(context.Background(), repos, uuid.New())
	require.Error(t, err)
	assert.ErrorIs(t, err, repoErr)
}

func TestUpdateSettings_PropagatesSaveError(t *testing.T) {
	t.Parallel()

	repoErr := errors.New("save failed")
	repos := failingRepos{Repos: testutil.NewFakeRepos(), err: repoErr}

	_, err := (&usecases.UpdateSettings{}).Execute(context.Background(), repos, uuid.New(), usecases.UpdateSettingsInput{})
	require.Error(t, err)
	assert.ErrorIs(t, err, repoErr)
}

func TestCreateTelegramLink_TTL(t *testing.T) {
	t.Parallel()

	repos := testutil.NewFakeRepos()
	before := time.Now()
	uc := usecases.NewCreateTelegramLink(10 * time.Minute)

	link, err := uc.Execute(context.Background(), repos, uuid.New())
	after := time.Now()
	require.NoError(t, err)
	assert.NotEmpty(t, link.Code)
	assert.False(t, link.ExpiresAt.Before(before.Add(10*time.Minute)))
	assert.False(t, link.ExpiresAt.After(after.Add(10*time.Minute)))
	assert.True(t, repos.HasLinkCode(link.Code))
}

func TestLinkTelegram_EmptyCode(t *testing.T) {
	t.Parallel()

	err := (&usecases.LinkTelegram{}).Execute(context.Background(), testutil.NewFakeRepos(), "", 1)
	require.Error(t, err)
	assert.ErrorIs(t, err, notifications.ErrLinkCodeInvalid)
}

func TestListNotifications_PaginationBounds(t *testing.T) {
	t.Parallel()

	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	userID := uuid.New()

	entry := &notifications.Notification{
		ID:        uuid.New(),
		UserID:    userID,
		Type:      notifications.TypeOTP,
		Category:  notifications.CategoryAuth,
		Channel:   notifications.ChannelEmail,
		Recipient: "a@b.c",
		Status:    notifications.StatusSent,
		CreatedAt: time.Now().UTC(),
	}
	require.NoError(t, repos.Logs().Create(ctx, entry))

	uc := &usecases.ListNotifications{}

	items, err := uc.Execute(ctx, repos, userID, 0, -5)
	require.NoError(t, err)
	require.Len(t, items, 1)

	items, err = uc.Execute(ctx, repos, userID, 1000, 0)
	require.NoError(t, err)
	require.Len(t, items, 1)
}
