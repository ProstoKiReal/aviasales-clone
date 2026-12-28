package usecases_test

import (
	"context"
	"errors"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/usecases"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"github.com/google/uuid"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/mock"
	"github.com/stretchr/testify/require"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/tests/testutil"
)

type mockEmailSender struct {
	mock.Mock
}

func (m *mockEmailSender) Send(ctx context.Context, to, subject, text string) error {
	args := m.Called(ctx, to, subject, text)
	return args.Error(0)
}

type mockTelegramSender struct {
	mock.Mock
}

func (m *mockTelegramSender) SendMessage(ctx context.Context, chatID int64, text string) error {
	args := m.Called(ctx, chatID, text)
	return args.Error(0)
}

func TestSendNotification_UsesMockedChannels(t *testing.T) {
	t.Parallel()

	ctx := context.Background()
	userID := uuid.New()
	repos := testutil.NewFakeRepos()
	settings := notifications.DefaultSettings(userID)
	settings.LinkTelegram(4242)
	repos.PutSettings(settings)

	email := &mockEmailSender{}
	telegram := &mockTelegramSender{}
	telegram.
		On("SendMessage", mock.Anything, int64(4242), mock.MatchedBy(func(text string) bool {
			return strings.Contains(text, "112233")
		})).Return(nil).Once()

	uc := usecases.NewSendNotification(
		email,
		telegram,
		usecases.NewRenderer("http://front.example/verify?token={token}"),
		testLogger(),
	)

	err := uc.Execute(ctx, repos, usecases.SendNotificationInput{
		UserID:   userID,
		Type:     notifications.TypeOTP,
		Category: notifications.CategoryAuth,
		Email:    "user@example.com",
		Payload:  map[string]string{"otp_code": "112233"},
	})
	require.NoError(t, err)

	telegram.AssertExpectations(t)
	email.AssertNotCalled(t, "Send", mock.Anything, mock.Anything, mock.Anything, mock.Anything)
}

func TestSendNotification_RetriesThenSucceeds(t *testing.T) {
	t.Parallel()

	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	userID := uuid.New()

	email := &mockEmailSender{}
	var calls atomic.Int32
	email.On("Send", mock.Anything, "user@example.com", "Код подтверждения", mock.Anything).
		Run(func(_ mock.Arguments) { calls.Add(1) }).
		Return(errors.New("temporary smtp error")).Once()
	email.On("Send", mock.Anything, "user@example.com", "Код подтверждения", mock.Anything).
		Run(func(_ mock.Arguments) { calls.Add(1) }).
		Return(nil).Once()

	uc := usecases.NewSendNotification(
		email,
		nil,
		usecases.NewRenderer("http://front.example/verify?token={token}"),
		testLogger(),
	)

	err := uc.Execute(ctx, repos, usecases.SendNotificationInput{
		UserID:   userID,
		Type:     notifications.TypeOTP,
		Category: notifications.CategoryAuth,
		Email:    "user@example.com",
		Payload:  map[string]string{"otp_code": "777"},
	})
	require.NoError(t, err)
	assert.Equal(t, int32(2), calls.Load())

	logs := repos.LogsSnapshot()
	require.Len(t, logs, 1)
	assert.Equal(t, notifications.StatusSent, logs[0].Status)
	assert.Equal(t, notifications.ChannelEmail, logs[0].Channel)
	assert.Empty(t, logs[0].Error)
}

func TestSendNotification_TelegramRetriesAndLogsFailure(t *testing.T) {
	t.Parallel()

	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	userID := uuid.New()
	settings := notifications.DefaultSettings(userID)
	settings.LinkTelegram(77)
	repos.PutSettings(settings)

	email := &mockEmailSender{}
	telegram := &mockTelegramSender{}
	telegram.On("SendMessage", mock.Anything, int64(77), mock.Anything).
		Return(errors.New("telegram is down")).Times(3)

	uc := usecases.NewSendNotification(
		email,
		telegram,
		usecases.NewRenderer("http://front.example/verify?token={token}"),
		testLogger(),
	)

	err := uc.Execute(ctx, repos, usecases.SendNotificationInput{
		UserID:   userID,
		Type:     notifications.TypeOTP,
		Category: notifications.CategoryAuth,
		Email:    "user@example.com",
		Payload:  map[string]string{"otp_code": "1"},
	})
	require.NoError(t, err, "delivery failure must be recorded, not returned")

	telegram.AssertExpectations(t)
	logs := repos.LogsSnapshot()
	require.Len(t, logs, 1)
	assert.Equal(t, notifications.StatusFailed, logs[0].Status)
	assert.Equal(t, notifications.ChannelTelegram, logs[0].Channel)
	assert.Equal(t, "77", logs[0].Recipient)
	assert.Contains(t, logs[0].Error, "telegram is down")
}

func TestSendNotification_EmailEmptyRecipient(t *testing.T) {
	t.Parallel()

	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	email := &mockEmailSender{}
	uc := usecases.NewSendNotification(
		email,
		nil,
		usecases.NewRenderer("http://front.example/verify?token={token}"),
		testLogger(),
	)

	err := uc.Execute(ctx, repos, usecases.SendNotificationInput{
		UserID:   uuid.New(),
		Type:     notifications.TypeOTP,
		Category: notifications.CategoryAuth,
		Email:    "",
		Payload:  map[string]string{"otp_code": "1"},
	})
	require.NoError(t, err)
	email.AssertNotCalled(t, "Send", mock.Anything, mock.Anything, mock.Anything, mock.Anything)

	logs := repos.LogsSnapshot()
	require.Len(t, logs, 1)
	assert.Equal(t, notifications.StatusFailed, logs[0].Status)
	assert.Contains(t, logs[0].Error, "recipient email is empty")
}

func TestSendNotification_RenderErrorIsReturned(t *testing.T) {
	t.Parallel()

	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	email := &mockEmailSender{}
	uc := usecases.NewSendNotification(
		email,
		nil,
		usecases.NewRenderer("http://front.example/verify?token={token}"),
		testLogger(),
	)

	err := uc.Execute(ctx, repos, usecases.SendNotificationInput{
		UserID:   uuid.New(),
		Type:     notifications.TypeOTP,
		Category: notifications.CategoryAuth,
		Email:    "user@example.com",
		Payload:  map[string]string{},
	})
	require.Error(t, err)
	assert.Contains(t, err.Error(), "missing otp_code")
	assert.Empty(t, repos.LogsSnapshot(), "failed rendering must not write a log entry")
}

func TestSendNotification_ContextCancelledStopsRetries(t *testing.T) {
	t.Parallel()

	ctx, cancel := context.WithCancel(context.Background())
	repos := testutil.NewFakeRepos()

	email := &mockEmailSender{}
	email.On("Send", mock.Anything, mock.Anything, mock.Anything, mock.Anything).
		Run(func(_ mock.Arguments) {
			cancel()
		}).
		Return(errors.New("smtp unavailable")).Once()

	uc := usecases.NewSendNotification(
		email,
		nil,
		usecases.NewRenderer("http://front.example/verify?token={token}"),
		testLogger(),
	)

	start := time.Now()
	err := uc.Execute(ctx, repos, usecases.SendNotificationInput{
		UserID:   uuid.New(),
		Type:     notifications.TypeOTP,
		Category: notifications.CategoryAuth,
		Email:    "user@example.com",
		Payload:  map[string]string{"otp_code": "1"},
	})
	require.NoError(t, err)
	assert.Less(t, time.Since(start), time.Second, "cancelled context must stop backoff immediately")

	email.AssertNumberOfCalls(t, "Send", 1)
	logs := repos.LogsSnapshot()
	require.Len(t, logs, 1)
	assert.Equal(t, notifications.StatusFailed, logs[0].Status)
}

var _ ports.EmailSender = (*mockEmailSender)(nil)
var _ ports.TelegramSender = (*mockTelegramSender)(nil)
