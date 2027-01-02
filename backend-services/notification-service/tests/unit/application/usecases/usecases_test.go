package usecases_test

import (
	"context"
	"errors"
	"fmt"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/usecases"
	"io"
	"log/slog"
	"strings"
	"testing"
	"time"

	"github.com/google/uuid"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/tests/testutil"
)

func testLogger() *slog.Logger {
	return slog.New(slog.NewTextHandler(io.Discard, nil))
}

func newTestSendNotification(
	emailSender *testutil.FakeEmailSender,
	telegramSender *testutil.FakeTelegramSender,
) *usecases.SendNotification {
	var telegram ports.TelegramSender
	if telegramSender != nil {
		telegram = telegramSender
	}
	uc := usecases.NewSendNotification(
		emailSender,
		telegram,
		usecases.NewRenderer("http://front.example/verify-email?token={token}"),
		testLogger(),
	)
	return uc
}

func TestSendNotification_EmailByDefault(t *testing.T) {
	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	email := &testutil.FakeEmailSender{}
	uc := newTestSendNotification(email, nil)
	userID := uuid.New()

	err := repos.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
		return uc.Execute(ctx, repos, usecases.SendNotificationInput{
			UserID:   userID,
			Type:     notifications.TypeOTP,
			Category: notifications.CategoryAuth,
			Email:    "user@example.com",
			Payload:  map[string]string{"otp_code": "123456"},
		})
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	if len(email.Sent) != 1 {
		t.Fatalf("emails sent = %d, want 1", len(email.Sent))
	}
	if email.Sent[0].To != "user@example.com" || !strings.Contains(email.Sent[0].Text, "123456") {
		t.Fatalf("unexpected email: %+v", email.Sent[0])
	}

	logs := repos.LogsSnapshot()
	if len(logs) != 1 {
		t.Fatalf("log records = %d, want 1", len(logs))
	}
	entry := logs[0]
	if entry.Status != notifications.StatusSent || entry.Channel != notifications.ChannelEmail ||
		entry.Recipient != "user@example.com" || entry.Type != notifications.TypeOTP {
		t.Fatalf("unexpected log entry: %+v", entry)
	}
	if repos.SettingsSnapshot(userID) == nil {
		t.Fatal("default settings must be created lazily")
	}
}

func TestSendNotification_AuthIgnoresDisabledEmail(t *testing.T) {
	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	userID := uuid.New()
	settings := notifications.DefaultSettings(userID)
	settings.EmailEnabled = false
	repos.PutSettings(settings)

	email := &testutil.FakeEmailSender{}
	uc := newTestSendNotification(email, nil)

	err := repos.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
		return uc.Execute(ctx, repos, usecases.SendNotificationInput{
			UserID:   userID,
			Type:     notifications.TypeOTP,
			Category: notifications.CategoryAuth,
			Email:    "user@example.com",
			Payload:  map[string]string{"otp_code": "654321"},
		})
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(email.Sent) != 1 {
		t.Fatalf("auth notification must still be sent by email, sent = %d", len(email.Sent))
	}
}

func TestSendNotification_TelegramPreferredWhenLinked(t *testing.T) {
	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	userID := uuid.New()
	settings := notifications.DefaultSettings(userID)
	settings.LinkTelegram(555)
	repos.PutSettings(settings)

	email := &testutil.FakeEmailSender{}
	telegram := &testutil.FakeTelegramSender{}
	uc := newTestSendNotification(email, telegram)

	err := repos.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
		return uc.Execute(ctx, repos, usecases.SendNotificationInput{
			UserID:   userID,
			Type:     notifications.TypeOTP,
			Category: notifications.CategoryAuth,
			Email:    "user@example.com",
			Payload:  map[string]string{"otp_code": "111222"},
		})
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	if len(email.Sent) != 0 {
		t.Fatalf("email must not be used when telegram is enabled, sent = %d", len(email.Sent))
	}
	if len(telegram.Sent) != 1 || telegram.Sent[0].ChatID != 555 ||
		!strings.Contains(telegram.Sent[0].Text, "111222") {
		t.Fatalf("unexpected telegram messages: %+v", telegram.Sent)
	}

	logs := repos.LogsSnapshot()
	if len(logs) != 1 || logs[0].Channel != notifications.ChannelTelegram || logs[0].Recipient != "555" {
		t.Fatalf("unexpected log entry: %+v", logs)
	}
}

func TestSendNotification_TelegramNotConfiguredFallsBackToEmail(t *testing.T) {
	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	userID := uuid.New()
	settings := notifications.DefaultSettings(userID)
	settings.LinkTelegram(555)
	repos.PutSettings(settings)

	email := &testutil.FakeEmailSender{}
	uc := newTestSendNotification(email, nil)

	err := repos.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
		return uc.Execute(ctx, repos, usecases.SendNotificationInput{
			UserID:   userID,
			Type:     notifications.TypeOTP,
			Category: notifications.CategoryAuth,
			Email:    "user@example.com",
			Payload:  map[string]string{"otp_code": "999"},
		})
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(email.Sent) != 1 {
		t.Fatalf("expected email fallback, sent = %d", len(email.Sent))
	}
	logs := repos.LogsSnapshot()
	if len(logs) != 1 || logs[0].Channel != notifications.ChannelEmail {
		t.Fatalf("unexpected log entry: %+v", logs)
	}
}

func TestSendNotification_SkippedWhenNotAllowed(t *testing.T) {
	tests := []struct {
		name   string
		mutate func(s *notifications.Settings)
	}{
		{
			name:   "category disabled",
			mutate: func(s *notifications.Settings) { s.Categories["promo"] = false },
		},
		{
			name:   "all channels disabled",
			mutate: func(s *notifications.Settings) { s.EmailEnabled = false },
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			ctx := context.Background()
			repos := testutil.NewFakeRepos()
			userID := uuid.New()
			settings := notifications.DefaultSettings(userID)
			tt.mutate(settings)
			repos.PutSettings(settings)

			email := &testutil.FakeEmailSender{}
			uc := newTestSendNotification(email, nil)

			err := repos.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
				return uc.Execute(ctx, repos, usecases.SendNotificationInput{
					UserID:   userID,
					Type:     notifications.TypeOTP,
					Category: "promo",
					Email:    "user@example.com",
					Payload:  map[string]string{"promo": "hello"},
				})
			})
			if err != nil {
				t.Fatalf("unexpected error: %v", err)
			}
			if len(email.Sent) != 0 {
				t.Fatalf("nothing must be sent, sent = %d", len(email.Sent))
			}
			logs := repos.LogsSnapshot()
			if len(logs) != 1 || logs[0].Status != notifications.StatusSkipped {
				t.Fatalf("unexpected log entries: %+v", logs)
			}
		})
	}
}

func TestSendNotification_FailedAfterRetries(t *testing.T) {
	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	email := &testutil.FakeEmailSender{Err: errors.New("smtp is down")}
	uc := newTestSendNotification(email, nil)

	err := repos.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
		return uc.Execute(ctx, repos, usecases.SendNotificationInput{
			UserID:   uuid.New(),
			Type:     notifications.TypeOTP,
			Category: notifications.CategoryAuth,
			Email:    "user@example.com",
			Payload:  map[string]string{"otp_code": "1"},
		})
	})
	if err != nil {
		t.Fatalf("send failure must not fail processing: %v", err)
	}
	if email.Attempts != 3 {
		t.Fatalf("attempts = %d, want %d", email.Attempts, 3)
	}
	logs := repos.LogsSnapshot()
	if len(logs) != 1 || logs[0].Status != notifications.StatusFailed {
		t.Fatalf("unexpected log entries: %+v", logs)
	}
	if !strings.Contains(logs[0].Error, "smtp is down") {
		t.Fatalf("error text = %q", logs[0].Error)
	}
}

func TestHandleUserRegistered(t *testing.T) {
	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	email := &testutil.FakeEmailSender{}
	h := &usecases.HandleUserRegistered{
		Tx:     repos,
		Send:   newTestSendNotification(email, nil),
		Logger: testLogger(),
	}

	userID := uuid.New()
	body := []byte(fmt.Sprintf(
		`{"user_id":%q,"email":"neo@example.com","username":"neo","verification_token":"tok-123"}`,
		userID,
	))
	msg := ports.EventMessage{ID: "msg-1", Queue: ports.QueueUserRegistered, Body: body}

	if err := h.Execute(ctx, msg); err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	settings := repos.SettingsSnapshot(userID)
	if settings == nil {
		t.Fatal("default settings must be created on user.registered")
	}
	if !settings.EmailEnabled || settings.TelegramEnabled || !settings.IsCategoryEnabled(notifications.CategoryAuth) {
		t.Fatalf("unexpected default settings: %+v", settings)
	}
	if len(email.Sent) != 1 || !strings.Contains(email.Sent[0].Text, "token=tok-123") {
		t.Fatalf("verification email not sent: %+v", email.Sent)
	}
	logs := repos.LogsSnapshot()
	if len(logs) != 1 || logs[0].Type != notifications.TypeEmailVerification ||
		logs[0].Status != notifications.StatusSent || logs[0].Channel != notifications.ChannelEmail {
		t.Fatalf("unexpected log: %+v", logs)
	}

	if err := h.Execute(ctx, msg); err != nil {
		t.Fatalf("duplicate must be skipped without error: %v", err)
	}
	if len(email.Sent) != 1 || len(repos.LogsSnapshot()) != 1 {
		t.Fatalf("duplicate must not resend: emails=%d logs=%d", len(email.Sent), len(repos.LogsSnapshot()))
	}
}

func TestHandleUserRegistered_AlwaysSendsEmailEvenWhenTelegramLinked(t *testing.T) {
	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	userID := uuid.New()
	settings := notifications.DefaultSettings(userID)
	settings.LinkTelegram(321)
	repos.PutSettings(settings)

	email := &testutil.FakeEmailSender{}
	telegram := &testutil.FakeTelegramSender{}
	h := &usecases.HandleUserRegistered{
		Tx:     repos,
		Send:   newTestSendNotification(email, telegram),
		Logger: testLogger(),
	}

	body := []byte(fmt.Sprintf(
		`{"user_id":%q,"email":"neo@example.com","username":"neo","verification_token":"tok-456"}`,
		userID,
	))
	if err := h.Execute(ctx, ports.EventMessage{ID: "verify-msg", Queue: ports.QueueUserRegistered, Body: body}); err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(email.Sent) != 1 || email.Sent[0].To != "neo@example.com" ||
		!strings.Contains(email.Sent[0].Text, "token=tok-456") {
		t.Fatalf("verification email must be sent even with linked telegram: %+v", email.Sent)
	}
	if len(telegram.Sent) != 0 {
		t.Fatalf("verification must not be sent to telegram: %+v", telegram.Sent)
	}
	logs := repos.LogsSnapshot()
	if len(logs) != 1 || logs[0].Channel != notifications.ChannelEmail ||
		logs[0].Status != notifications.StatusSent {
		t.Fatalf("unexpected log entry: %+v", logs)
	}
}

func TestHandleUserRegistered_InvalidPayload(t *testing.T) {
	ctx := context.Background()
	h := &usecases.HandleUserRegistered{
		Tx:     testutil.NewFakeRepos(),
		Send:   newTestSendNotification(&testutil.FakeEmailSender{}, nil),
		Logger: testLogger(),
	}

	cases := []string{
		`{`,
		`{"user_id":"not-a-uuid","email":"a@b.c","verification_token":"t"}`,
		`{"user_id":"` + uuid.NewString() + `","email":"a@b.c"}`,
		`{"user_id":"` + uuid.NewString() + `","email":"a@b.c","verification_token":""}`,
	}
	for _, body := range cases {
		err := h.Execute(ctx, ports.EventMessage{ID: uuid.NewString(), Queue: ports.QueueUserRegistered, Body: []byte(body)})
		if !errors.Is(err, ports.ErrInvalidMessage) {
			t.Fatalf("body %q: err = %v, want ErrInvalidMessage", body, err)
		}
	}
}

func TestHandleOTPRequested(t *testing.T) {
	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	email := &testutil.FakeEmailSender{}
	h := &usecases.HandleOTPRequested{
		Tx:     repos,
		Send:   newTestSendNotification(email, nil),
		Logger: testLogger(),
	}

	userID := uuid.New()
	body := []byte(fmt.Sprintf(
		`{"user_id":%q,"email":"neo@example.com","otp_code":"777888"}`,
		userID,
	))
	msg := ports.EventMessage{ID: "otp-1", Queue: ports.QueueAuthOTPRequested, Body: body}

	if err := h.Execute(ctx, msg); err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(email.Sent) != 1 || !strings.Contains(email.Sent[0].Text, "777888") {
		t.Fatalf("otp email not sent: %+v", email.Sent)
	}
	logs := repos.LogsSnapshot()
	if len(logs) != 1 || logs[0].Type != notifications.TypeOTP || logs[0].Status != notifications.StatusSent {
		t.Fatalf("unexpected log: %+v", logs)
	}

	if err := h.Execute(ctx, msg); err != nil {
		t.Fatalf("duplicate must be skipped without error: %v", err)
	}
	if len(email.Sent) != 1 {
		t.Fatalf("duplicate must not resend, sent = %d", len(email.Sent))
	}
}

func TestHandleOTPRequested_ViaTelegram(t *testing.T) {
	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	userID := uuid.New()
	settings := notifications.DefaultSettings(userID)
	settings.LinkTelegram(321)
	repos.PutSettings(settings)

	email := &testutil.FakeEmailSender{}
	telegram := &testutil.FakeTelegramSender{}
	h := &usecases.HandleOTPRequested{
		Tx:     repos,
		Send:   newTestSendNotification(email, telegram),
		Logger: testLogger(),
	}

	body := []byte(fmt.Sprintf(
		`{"user_id":%q,"email":"neo@example.com","otp_code":"555"}`,
		userID,
	))
	if err := h.Execute(ctx, ports.EventMessage{ID: "otp-2", Queue: ports.QueueAuthOTPRequested, Body: body}); err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(email.Sent) != 0 {
		t.Fatalf("email must not be used: %+v", email.Sent)
	}
	if len(telegram.Sent) != 1 || telegram.Sent[0].ChatID != 321 || !strings.Contains(telegram.Sent[0].Text, "555") {
		t.Fatalf("unexpected telegram messages: %+v", telegram.Sent)
	}
}

func TestUpdateSettings(t *testing.T) {
	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	userID := uuid.New()
	uc := &usecases.UpdateSettings{}

	update := func(in usecases.UpdateSettingsInput) (*notifications.Settings, error) {
		var updated *notifications.Settings
		err := repos.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			var err error
			updated, err = uc.Execute(ctx, repos, userID, in)
			return err
		})
		return updated, err
	}
	f := false
	tr := true

	t.Run("auth cannot be disabled", func(t *testing.T) {
		_, err := update(usecases.UpdateSettingsInput{Categories: map[notifications.Category]bool{
			notifications.CategoryAuth: false,
		}})
		if !errors.Is(err, notifications.ErrAuthNotificationsLocked) {
			t.Fatalf("err = %v, want ErrAuthNotificationsLocked", err)
		}
		if got := repos.SettingsSnapshot(userID); got != nil && !got.IsCategoryEnabled(notifications.CategoryAuth) {
			t.Fatal("auth category must remain enabled")
		}
	})

	t.Run("unknown category is rejected", func(t *testing.T) {
		_, err := update(usecases.UpdateSettingsInput{Categories: map[notifications.Category]bool{"nope": true}})
		if !errors.Is(err, notifications.ErrUnknownCategory) {
			t.Fatalf("err = %v, want ErrUnknownCategory", err)
		}
	})

	t.Run("email can be disabled", func(t *testing.T) {
		got, err := update(usecases.UpdateSettingsInput{EmailEnabled: &f})
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got.EmailEnabled {
			t.Fatal("email must be disabled")
		}
	})

	t.Run("telegram cannot be enabled before linking", func(t *testing.T) {
		_, err := update(usecases.UpdateSettingsInput{TelegramEnabled: &tr})
		if !errors.Is(err, notifications.ErrTelegramNotLinked) {
			t.Fatalf("err = %v, want ErrTelegramNotLinked", err)
		}
	})

	t.Run("telegram can be enabled after linking", func(t *testing.T) {
		settings := repos.SettingsSnapshot(userID)
		settings.LinkTelegram(12345)
		got, err := update(usecases.UpdateSettingsInput{TelegramEnabled: &tr})
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if !got.TelegramEnabled || !got.TelegramLinked() {
			t.Fatalf("telegram must be enabled: %+v", got)
		}
	})
}

func TestTelegramLinkingFlow(t *testing.T) {
	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	userID := uuid.New()
	create := usecases.NewCreateTelegramLink(15 * time.Minute)
	linker := &usecases.LinkTelegram{}

	var link *usecases.TelegramLink
	err := repos.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
		var err error
		link, err = create.Execute(ctx, repos, userID)
		return err
	})
	if err != nil {
		t.Fatalf("create link: %v", err)
	}
	if link.Code == "" || !link.ExpiresAt.After(time.Now()) {
		t.Fatalf("unexpected link: %+v", link)
	}
	if !repos.HasLinkCode(link.Code) {
		t.Fatal("link code must be stored")
	}

	err = repos.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
		return linker.Execute(ctx, repos, link.Code, 999)
	})
	if err != nil {
		t.Fatalf("link telegram: %v", err)
	}
	settings := repos.SettingsSnapshot(userID)
	if settings == nil || !settings.TelegramEnabled || settings.TelegramChatID == nil || *settings.TelegramChatID != 999 {
		t.Fatalf("unexpected settings after linking: %+v", settings)
	}

	err = repos.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
		return linker.Execute(ctx, repos, link.Code, 1000)
	})
	if !errors.Is(err, notifications.ErrLinkCodeInvalid) {
		t.Fatalf("reused code err = %v, want ErrLinkCodeInvalid", err)
	}

	err = repos.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
		return linker.Execute(ctx, repos, "unknown-code", 1000)
	})
	if !errors.Is(err, notifications.ErrLinkCodeInvalid) {
		t.Fatalf("unknown code err = %v, want ErrLinkCodeInvalid", err)
	}
}

func TestListNotifications(t *testing.T) {
	ctx := context.Background()
	repos := testutil.NewFakeRepos()
	email := &testutil.FakeEmailSender{}
	send := newTestSendNotification(email, nil)
	userID := uuid.New()

	for i := 0; i < 3; i++ {
		err := repos.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
			return send.Execute(ctx, repos, usecases.SendNotificationInput{
				UserID:   userID,
				Type:     notifications.TypeOTP,
				Category: notifications.CategoryAuth,
				Email:    "user@example.com",
				Payload:  map[string]string{"otp_code": fmt.Sprintf("%d", i)},
			})
		})
		if err != nil {
			t.Fatalf("send %d: %v", i, err)
		}
	}

	list := &usecases.ListNotifications{}
	var items []notifications.Notification
	err := repos.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
		var err error
		items, err = list.Execute(ctx, repos, userID, 2, 1)
		return err
	})
	if err != nil {
		t.Fatalf("list: %v", err)
	}
	if len(items) != 2 {
		t.Fatalf("items = %d, want 2", len(items))
	}
}
