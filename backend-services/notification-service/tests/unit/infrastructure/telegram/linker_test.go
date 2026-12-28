package telegram_test

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"sync"
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/telegram"
)

func testLogger() *slog.Logger {
	return slog.New(slog.NewTextHandler(io.Discard, nil))
}

type linkCall struct {
	code   string
	chatID int64
}

type sentReply struct {
	chatID int64
	text   string
}

type linkerRecorder struct {
	mu      sync.Mutex
	calls   []linkCall
	replies []sentReply
}

func (r *linkerRecorder) addCall(code string, chatID int64) {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.calls = append(r.calls, linkCall{code: code, chatID: chatID})
}

func (r *linkerRecorder) addReply(chatID int64, text string) {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.replies = append(r.replies, sentReply{chatID: chatID, text: text})
}

func (r *linkerRecorder) snapshot() ([]linkCall, []sentReply) {
	r.mu.Lock()
	defer r.mu.Unlock()
	calls := append([]linkCall(nil), r.calls...)
	replies := append([]sentReply(nil), r.replies...)
	return calls, replies
}

func runSingleUpdate(t *testing.T, update telegram.Update, linkErr error) ([]linkCall, []sentReply) {
	t.Helper()

	rec := &linkerRecorder{}
	secondPoll := make(chan struct{})
	var secondPollOnce sync.Once

	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/bottoken/getUpdates":
			var payload map[string]any
			assert.NoError(t, json.NewDecoder(r.Body).Decode(&payload))
			if payload["offset"] == float64(0) {
				_ = json.NewEncoder(w).Encode(map[string]any{
					"ok":     true,
					"result": []telegram.Update{update},
				})
				return
			}
			secondPollOnce.Do(func() { close(secondPoll) })
			<-r.Context().Done()
		case "/bottoken/sendMessage":
			var payload map[string]any
			assert.NoError(t, json.NewDecoder(r.Body).Decode(&payload))
			text, _ := payload["text"].(string)
			chatID, _ := payload["chat_id"].(float64)
			rec.addReply(int64(chatID), text)
			_, _ = w.Write([]byte(`{"ok":true,"result":{}}`))
		default:
			w.WriteHeader(http.StatusNotFound)
		}
	}))
	t.Cleanup(srv.Close)

	client := newTestClient(srv, "token")
	linker := telegram.NewLinker(client, testLogger(), func(_ context.Context, code string, chatID int64) error {
		rec.addCall(code, chatID)
		return linkErr
	})

	ctx, cancel := context.WithCancel(context.Background())
	done := make(chan struct{})
	go func() {
		defer close(done)
		linker.Run(ctx)
	}()

	select {
	case <-secondPoll:
	case <-time.After(3 * time.Second):
		cancel()
		t.Fatal("linker did not finish processing the update")
	}
	cancel()

	select {
	case <-done:
	case <-time.After(3 * time.Second):
		t.Fatal("linker did not stop after context cancellation")
	}

	return rec.snapshot()
}

func TestLinker_ProcessesUpdate(t *testing.T) {
	t.Parallel()

	tests := []struct {
		name         string
		update       telegram.Update
		linkErr      error
		wantLink     bool
		wantCode     string
		wantReplySub string
	}{
		{
			name:   "nil message ignored",
			update: telegram.Update{UpdateID: 1},
		},
		{
			name:   "empty text ignored",
			update: telegram.Update{UpdateID: 1, Message: &telegram.Message{Chat: telegram.Chat{ID: 10}}},
		},
		{
			name:   "non start command ignored",
			update: telegram.Update{UpdateID: 1, Message: &telegram.Message{Chat: telegram.Chat{ID: 10}, Text: "hello"}},
		},
		{
			name:         "start without code asks for link",
			update:       telegram.Update{UpdateID: 1, Message: &telegram.Message{Chat: telegram.Chat{ID: 10}, Text: "/start"}},
			wantReplySub: "перейдите по ссылке",
		},
		{
			name:         "valid code links and confirms",
			update:       telegram.Update{UpdateID: 1, Message: &telegram.Message{Chat: telegram.Chat{ID: 10}, Text: "/start good-code"}},
			wantLink:     true,
			wantCode:     "good-code",
			wantReplySub: "Telegram привязан",
		},
		{
			name:         "invalid code reports expiry",
			update:       telegram.Update{UpdateID: 1, Message: &telegram.Message{Chat: telegram.Chat{ID: 10}, Text: "/start bad-code"}},
			linkErr:      notifications.ErrLinkCodeInvalid,
			wantLink:     true,
			wantCode:     "bad-code",
			wantReplySub: "недействителен или истёк",
		},
		{
			name:     "generic link error does not reply",
			update:   telegram.Update{UpdateID: 1, Message: &telegram.Message{Chat: telegram.Chat{ID: 10}, Text: "/start boom"}},
			linkErr:  errors.New("db unavailable"),
			wantLink: true,
			wantCode: "boom",
		},
	}

	for _, tc := range tests {
		t.Run(tc.name, func(t *testing.T) {
			t.Parallel()

			calls, replies := runSingleUpdate(t, tc.update, tc.linkErr)

			if tc.wantLink {
				require.Len(t, calls, 1)
				assert.Equal(t, tc.wantCode, calls[0].code)
				assert.Equal(t, int64(10), calls[0].chatID)
			} else {
				assert.Empty(t, calls)
			}

			if tc.wantReplySub == "" {
				assert.Empty(t, replies)
			} else {
				require.Len(t, replies, 1)
				assert.Equal(t, int64(10), replies[0].chatID)
				assert.Contains(t, replies[0].text, tc.wantReplySub)
			}
		})
	}
}

func TestLinker_ParsesStartCommand(t *testing.T) {
	t.Parallel()

	tests := []struct {
		name     string
		text     string
		wantCode string
		wantLink bool
	}{
		{name: "plain start", text: "/start code123", wantCode: "code123", wantLink: true},
		{name: "start with bot name", text: "/start@AviasalesBot code123", wantCode: "code123", wantLink: true},
		{name: "extra spaces", text: "  /start   code123  ", wantCode: "code123", wantLink: true},
		{name: "extra args ignored", text: "/start code123 extra", wantCode: "code123", wantLink: true},
		{name: "no code", text: "/start"},
		{name: "empty", text: ""},
		{name: "other command", text: "/help code"},
		{name: "prefix without space", text: "/starting code"},
	}

	for _, tc := range tests {
		t.Run(tc.name, func(t *testing.T) {
			t.Parallel()

			update := telegram.Update{
				UpdateID: 1,
				Message:  &telegram.Message{Chat: telegram.Chat{ID: 10}, Text: tc.text},
			}
			calls, _ := runSingleUpdate(t, update, nil)

			if tc.wantLink {
				require.Len(t, calls, 1)
				assert.Equal(t, tc.wantCode, calls[0].code)
			} else {
				assert.Empty(t, calls)
			}
		})
	}
}

func TestLinker_RunProcessesUpdatesAndAdvancesOffset(t *testing.T) {
	t.Parallel()

	var (
		mu      sync.Mutex
		offsets []float64
	)
	linked := make(chan string, 1)
	secondPoll := make(chan struct{})
	var secondOnce sync.Once

	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/bottoken/getUpdates":
			var payload map[string]any
			assert.NoError(t, json.NewDecoder(r.Body).Decode(&payload))
			offset := payload["offset"].(float64)

			mu.Lock()
			offsets = append(offsets, offset)
			callNumber := len(offsets)
			mu.Unlock()

			if callNumber == 1 {
				_, _ = w.Write([]byte(`{"ok":true,"result":[
					{"update_id":5,"message":{"message_id":1,"chat":{"id":77},"text":"/start run-code"}}
				]}`))
				return
			}
			secondOnce.Do(func() { close(secondPoll) })
			<-r.Context().Done()
		case "/bottoken/sendMessage":
			var payload map[string]any
			_ = json.NewDecoder(r.Body).Decode(&payload)
			_, _ = w.Write([]byte(`{"ok":true,"result":{}}`))
		default:
			w.WriteHeader(http.StatusNotFound)
		}
	}))
	t.Cleanup(srv.Close)

	client := newTestClient(srv, "token")
	linker := telegram.NewLinker(client, testLogger(), func(_ context.Context, code string, chatID int64) error {
		linked <- code
		assert.Equal(t, int64(77), chatID)
		return nil
	})

	ctx, cancel := context.WithCancel(context.Background())
	done := make(chan struct{})
	go func() {
		defer close(done)
		linker.Run(ctx)
	}()

	select {
	case code := <-linked:
		assert.Equal(t, "run-code", code)
	case <-time.After(3 * time.Second):
		t.Fatal("link handler was not called")
	}

	select {
	case <-secondPoll:
	case <-time.After(3 * time.Second):
		t.Fatal("second getUpdates call was not made")
	}
	cancel()

	select {
	case <-done:
	case <-time.After(3 * time.Second):
		t.Fatal("linker did not stop after context cancellation")
	}

	mu.Lock()
	defer mu.Unlock()
	require.GreaterOrEqual(t, len(offsets), 2)
	assert.Equal(t, float64(0), offsets[0])
	assert.Equal(t, float64(6), offsets[1])
}

func TestLinker_RunStopsImmediatelyWhenCancelled(t *testing.T) {
	t.Parallel()

	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		_, _ = w.Write([]byte(`{"ok":false,"error_code":500,"description":"server error"}`))
	}))
	t.Cleanup(srv.Close)

	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	linker := telegram.NewLinker(newTestClient(srv, "token"), testLogger(), func(context.Context, string, int64) error {
		t.Fatal("link handler must not be called")
		return nil
	})

	done := make(chan struct{})
	go func() {
		defer close(done)
		linker.Run(ctx)
	}()

	select {
	case <-done:
	case <-time.After(time.Second):
		t.Fatal("linker must stop when context is already cancelled")
	}
}
