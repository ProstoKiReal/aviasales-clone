package httpapi_test

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"testing"
	"time"

	"github.com/google/uuid"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/usecases"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/httpapi"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/tests/testutil"
)

type failingTxManager struct {
	err error
}

func (f failingTxManager) InTx(
	context.Context,
	func(ctx context.Context, repos ports.Repos) error,
) error {
	return f.err
}

func newFailingRouter(err error, botUsername string) http.Handler {
	logger := slog.New(slog.NewTextHandler(io.Discard, nil))
	handlers := httpapi.NewHandlers(httpapi.Deps{
		Tx:                  failingTxManager{err: err},
		Logger:              logger,
		GetSettings:         &usecases.GetSettings{},
		UpdateSettings:      &usecases.UpdateSettings{},
		ListNotifications:   &usecases.ListNotifications{},
		CreateTelegramLink:  usecases.NewCreateTelegramLink(15 * time.Minute),
		TelegramBotUsername: botUsername,
	})
	return httpapi.NewRouter(handlers, logger)
}

func TestHandlers_InternalErrors(t *testing.T) {
	t.Parallel()

	userID := uuid.NewString()
	router := newFailingRouter(errors.New("database is down"), "bot")
	cases := []struct {
		name   string
		method string
		path   string
		body   string
	}{
		{name: "get settings", method: http.MethodGet, path: "/api/v1/notifications/settings"},
		{name: "update settings", method: http.MethodPatch, path: "/api/v1/notifications/settings", body: `{"email_enabled":false}`},
		{name: "list notifications", method: http.MethodGet, path: "/api/v1/notifications"},
		{name: "create telegram link", method: http.MethodPost, path: "/api/v1/notifications/telegram/link"},
	}

	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			t.Parallel()
			rec := doRequest(router, tc.method, tc.path, tc.body, userID)
			require.Equal(t, http.StatusInternalServerError, rec.Code)
			resp := decodeError(t, rec)
			assert.Equal(t, "internal_error", resp.Error.Code)
		})
	}
}

func TestUpdateSettings_UnknownCategory(t *testing.T) {
	t.Parallel()

	router := newTestRouter(testutil.NewFakeRepos(), "")
	userID := uuid.NewString()
	rec := doRequest(router, http.MethodPatch, "/api/v1/notifications/settings",
		`{"categories":{"marketing":false}}`, userID)
	require.Equal(t, http.StatusUnprocessableEntity, rec.Code)
	assert.Equal(t, "unknown_category", decodeError(t, rec).Error.Code)
}

func TestDecodeJSON_ExtraDataRejected(t *testing.T) {
	t.Parallel()

	router := newTestRouter(testutil.NewFakeRepos(), "")
	userID := uuid.NewString()
	rec := doRequest(router, http.MethodPatch, "/api/v1/notifications/settings",
		`{"email_enabled":false} {"email_enabled":true}`, userID)
	require.Equal(t, http.StatusBadRequest, rec.Code)
	assert.Contains(t, decodeError(t, rec).Error.Message, "single JSON object")
}

func TestListNotifications_PaginationDefaults(t *testing.T) {
	t.Parallel()

	router := newTestRouter(testutil.NewFakeRepos(), "")
	userID := uuid.NewString()

	for _, query := range []string{"?limit=abc&offset=-5", "?limit=0&offset=xyz"} {
		t.Run(query, func(t *testing.T) {
			t.Parallel()
			rec := doRequest(router, http.MethodGet, "/api/v1/notifications"+query, "", userID)
			require.Equal(t, http.StatusOK, rec.Code)

			var resp notificationsResponse
			require.NoError(t, json.Unmarshal(rec.Body.Bytes(), &resp))
			assert.Equal(t, wantDefaultListLimit, resp.Limit)
			assert.Equal(t, 0, resp.Offset)
			assert.NotNil(t, resp.Notifications)
		})
	}
}

func TestUpdateSettings_InvalidBody(t *testing.T) {
	t.Parallel()

	router := newTestRouter(testutil.NewFakeRepos(), "")
	userID := uuid.NewString()
	rec := doRequest(router, http.MethodPatch, "/api/v1/notifications/settings", `{`, userID)
	require.Equal(t, http.StatusBadRequest, rec.Code)
	assert.Equal(t, "invalid_request", decodeError(t, rec).Error.Code)
}

func TestPingNoAuthRequired(t *testing.T) {
	t.Parallel()

	router := newTestRouter(testutil.NewFakeRepos(), "")
	rec := doRequest(router, http.MethodGet, "/api/v1/dev/ping", "", "")
	require.Equal(t, http.StatusOK, rec.Code)
	assert.Equal(t, "application/json; charset=utf-8", rec.Header().Get("Content-Type"))
}
