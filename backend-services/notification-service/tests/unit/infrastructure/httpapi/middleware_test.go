package httpapi_test

import (
	"bytes"
	"encoding/json"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/httpapi"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/tests/testutil"
)

func TestAuth_TrimsHeader(t *testing.T) {
	t.Parallel()

	repos := testutil.NewFakeRepos()
	router := newTestRouter(repos, "")
	trimmedUserID := "550e8400-e29b-41d4-a716-446655440000"

	rec := doRequest(router, http.MethodGet, "/api/v1/notifications/settings", "", "  "+trimmedUserID+"  ")
	require.Equal(t, http.StatusOK, rec.Code)

	var resp settingsResponse
	require.NoError(t, json.Unmarshal(rec.Body.Bytes(), &resp))
	assert.Equal(t, trimmedUserID, resp.UserID.String())
}

func TestRecovery(t *testing.T) {
	t.Parallel()

	logger := slog.New(slog.NewTextHandler(io.Discard, nil))
	handler := httpapi.Recovery(logger, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		panic("boom")
	}))

	req := httptest.NewRequest(http.MethodGet, "/panic", nil)
	rec := httptest.NewRecorder()
	handler.ServeHTTP(rec, req)

	require.Equal(t, http.StatusInternalServerError, rec.Code)
	assert.Contains(t, rec.Body.String(), `"code":"internal_error"`)
}

func TestRequestLog(t *testing.T) {
	t.Parallel()

	t.Run("writes explicit status", func(t *testing.T) {
		t.Parallel()
		var buf bytes.Buffer
		logger := slog.New(slog.NewJSONHandler(&buf, nil))
		handler := httpapi.RequestLog(logger, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusCreated)
		}))

		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodPost, "/test", nil))

		require.Equal(t, http.StatusCreated, rec.Code)
		assert.Contains(t, buf.String(), `"status":201`)
		assert.Contains(t, buf.String(), `"path":"/test"`)
	})

	t.Run("defaults to 200 when handler writes nothing", func(t *testing.T) {
		t.Parallel()
		var buf bytes.Buffer
		logger := slog.New(slog.NewJSONHandler(&buf, nil))
		handler := httpapi.RequestLog(logger, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {}))

		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/empty", nil))

		assert.True(t, strings.Contains(buf.String(), `"status":200`))
	})

	t.Run("body write defaults to 200", func(t *testing.T) {
		t.Parallel()
		var buf bytes.Buffer
		logger := slog.New(slog.NewJSONHandler(&buf, nil))
		handler := httpapi.RequestLog(logger, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			_, _ = w.Write([]byte("ok"))
		}))

		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/body", nil))

		require.Equal(t, http.StatusOK, rec.Code)
		assert.Equal(t, "ok", rec.Body.String())
		assert.Contains(t, buf.String(), `"status":200`)
	})
}
