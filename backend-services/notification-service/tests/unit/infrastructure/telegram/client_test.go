package telegram_test

import (
	"context"
	"encoding/json"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/telegram"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
)

func newTestClient(server *httptest.Server, token string) *telegram.Client {
	return telegram.NewClient(token, telegram.WithBaseURL(server.URL))
}

func TestClient_SendMessage(t *testing.T) {
	t.Parallel()

	var (
		gotPath string
		gotBody map[string]any
	)
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		gotPath = r.URL.Path
		assert.Equal(t, http.MethodPost, r.Method)
		assert.Equal(t, "application/json", r.Header.Get("Content-Type"))
		require.NoError(t, json.NewDecoder(r.Body).Decode(&gotBody))
		_, _ = w.Write([]byte(`{"ok":true,"result":{"message_id":1}}`))
	}))
	t.Cleanup(srv.Close)

	c := newTestClient(srv, "bot-token")
	require.NoError(t, c.SendMessage(context.Background(), 12345, "hello"))

	assert.Equal(t, "/botbot-token/sendMessage", gotPath)
	assert.Equal(t, float64(12345), gotBody["chat_id"])
	assert.Equal(t, "hello", gotBody["text"])
}

func TestClient_GetUpdates(t *testing.T) {
	t.Parallel()

	var gotBody map[string]any
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		assert.Equal(t, "/bottoken/getUpdates", r.URL.Path)
		require.NoError(t, json.NewDecoder(r.Body).Decode(&gotBody))
		_, _ = w.Write([]byte(`{"ok":true,"result":[
			{"update_id":10,"message":{"message_id":1,"chat":{"id":555},"text":"/start abc"}},
			{"update_id":11}
		]}`))
	}))
	t.Cleanup(srv.Close)

	c := newTestClient(srv, "token")
	updates, err := c.GetUpdates(context.Background(), 9, 5)
	require.NoError(t, err)
	require.Len(t, updates, 2)
	assert.Equal(t, int64(10), updates[0].UpdateID)
	require.NotNil(t, updates[0].Message)
	assert.Equal(t, int64(555), updates[0].Message.Chat.ID)
	assert.Equal(t, "/start abc", updates[0].Message.Text)
	assert.Nil(t, updates[1].Message)

	assert.Equal(t, float64(9), gotBody["offset"])
	assert.Equal(t, float64(5), gotBody["timeout"])
	assert.Equal(t, []any{"message"}, gotBody["allowed_updates"])
}

func TestClient_APIError(t *testing.T) {
	t.Parallel()

	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusBadRequest)
		_, _ = w.Write([]byte(`{"ok":false,"error_code":400,"description":"Bad Request: chat not found"}`))
	}))
	t.Cleanup(srv.Close)

	c := newTestClient(srv, "secret-bot-token")
	err := c.SendMessage(context.Background(), 1, "hi")
	require.Error(t, err)
	assert.Contains(t, err.Error(), "api error 400")
	assert.Contains(t, err.Error(), "chat not found")
	assert.NotContains(t, err.Error(), "secret-bot-token")
}

func TestClient_InvalidResponse(t *testing.T) {
	t.Parallel()

	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		_, _ = w.Write([]byte(`not-json`))
	}))
	t.Cleanup(srv.Close)

	c := newTestClient(srv, "token")
	err := c.SendMessage(context.Background(), 1, "hi")
	require.Error(t, err)
	assert.Contains(t, err.Error(), "decode response")

	srv2 := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		_, _ = w.Write([]byte(`{"ok":true,"result":"not-an-array"}`))
	}))
	t.Cleanup(srv2.Close)

	_, err = newTestClient(srv2, "token").GetUpdates(context.Background(), 0, 1)
	require.Error(t, err)
	assert.Contains(t, err.Error(), "decode result")
}

func TestClient_NetworkErrorSanitizesToken(t *testing.T) {
	t.Parallel()

	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		hj, ok := w.(http.Hijacker)
		if !ok {
			return
		}
		conn, _, err := hj.Hijack()
		if err == nil {
			_ = conn.Close()
		}
	}))
	t.Cleanup(srv.Close)

	c := newTestClient(srv, "very-secret-token")
	err := c.SendMessage(context.Background(), 1, "hi")
	require.Error(t, err)
	assert.Contains(t, err.Error(), "request failed")
	assert.NotContains(t, err.Error(), "very-secret-token")
}

func TestClient_ContextCancelled(t *testing.T) {
	t.Parallel()

	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		<-r.Context().Done()
	}))
	t.Cleanup(srv.Close)

	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	err := newTestClient(srv, "token").SendMessage(ctx, 1, "hi")
	require.Error(t, err)
	assert.Contains(t, err.Error(), "request failed")
}

func TestClient_CustomTimeoutProtection(t *testing.T) {
	t.Parallel()

	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		time.Sleep(5 * time.Millisecond)
		_, _ = w.Write([]byte(`{"ok":true,"result":{}}`))
	}))
	t.Cleanup(srv.Close)

	require.NoError(t, newTestClient(srv, "token").SendMessage(context.Background(), 1, "hi"))
}
