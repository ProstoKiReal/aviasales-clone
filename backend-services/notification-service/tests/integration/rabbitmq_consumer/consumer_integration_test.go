package rabbitmq_test

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"io"
	"log/slog"
	"net/url"
	"testing"
	"time"

	amqp "github.com/rabbitmq/amqp091-go"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	tc "github.com/testcontainers/testcontainers-go"
	rabbitcontainer "github.com/testcontainers/testcontainers-go/modules/rabbitmq"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/config"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/rabbitmq"
)

func startRabbitMQ(t *testing.T) (config.RabbitMQConfig, string) {
	t.Helper()

	if testing.Short() {
		t.Skip("integration test requires Docker (skipped in -short mode)")
	}
	tc.SkipIfProviderIsNotHealthy(t)

	ctx := context.Background()
	ctr, err := rabbitcontainer.Run(ctx, "rabbitmq:4.3-management-alpine")
	require.NoError(t, err)
	t.Cleanup(func() {
		if err := ctr.Terminate(context.Background()); err != nil {
			t.Logf("terminate rabbitmq container: %v", err)
		}
	})

	amqpURL, err := ctr.AmqpURL(ctx)
	require.NoError(t, err)
	parsed, err := url.Parse(amqpURL)
	require.NoError(t, err)
	password, _ := parsed.User.Password()

	cfg := config.RabbitMQConfig{
		Host:     parsed.Hostname(),
		Port:     parsed.Port(),
		User:     parsed.User.Username(),
		Password: password,
		Prefetch: 10,
	}
	return cfg, amqpURL
}

func TestRabbitMQConsumerIntegration(t *testing.T) {
	cfg, amqpURL := startRabbitMQ(t)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	conn, err := amqp.Dial(amqpURL)
	require.NoError(t, err)
	t.Cleanup(func() { _ = conn.Close() })

	queue := "notification.integration.test"
	ch, err := conn.Channel()
	require.NoError(t, err)
	t.Cleanup(func() { _ = ch.Close() })
	_, err = ch.QueueDeclare(queue, true, false, false, false, nil)
	require.NoError(t, err)

	handled := make(chan ports.EventMessage, 8)
	handler := func(_ context.Context, msg ports.EventMessage) error {
		if string(msg.Body) == "bad-payload" {
			return fmt.Errorf("%w: bad payload", ports.ErrInvalidMessage)
		}
		handled <- msg
		return nil
	}

	logger := slog.New(slog.NewTextHandler(io.Discard, nil))
	consumer := rabbitmq.NewConsumer(cfg, logger, map[string]rabbitmq.Handler{queue: handler})
	runDone := make(chan error, 1)
	go func() {
		runDone <- consumer.Run(ctx)
	}()

	require.NoError(t, ch.PublishWithContext(ctx, "", queue, false, false, amqp.Publishing{
		MessageId:   "msg-good",
		ContentType: "application/json",
		Body:        []byte(`{"ok":true}`),
	}))
	select {
	case msg := <-handled:
		assert.Equal(t, "msg-good", msg.ID)
		assert.Equal(t, queue, msg.Queue)
		assert.Equal(t, `{"ok":true}`, string(msg.Body))
	case <-time.After(10 * time.Second):
		t.Fatal("valid message was not handled")
	}

	bodyNoID := []byte(`{"no_id":true}`)
	require.NoError(t, ch.PublishWithContext(ctx, "", queue, false, false, amqp.Publishing{
		ContentType: "application/json",
		Body:        bodyNoID,
	}))
	select {
	case msg := <-handled:
		sum := sha256.Sum256(append([]byte(queue), bodyNoID...))
		assert.Equal(t, hex.EncodeToString(sum[:]), msg.ID)
	case <-time.After(10 * time.Second):
		t.Fatal("message without id was not handled")
	}

	dlqCh, err := conn.Channel()
	require.NoError(t, err)
	t.Cleanup(func() { _ = dlqCh.Close() })
	dlqDeliveries, err := dlqCh.Consume(queue+".dlq", "", true, false, false, false, nil)
	require.NoError(t, err)

	require.NoError(t, ch.PublishWithContext(ctx, "", queue, false, false, amqp.Publishing{
		MessageId:   "msg-bad",
		ContentType: "application/json",
		Body:        []byte("bad-payload"),
	}))
	select {
	case d := <-dlqDeliveries:
		assert.Equal(t, "msg-bad", d.MessageId)
		assert.Equal(t, "bad-payload", string(d.Body))
		assert.Equal(t, queue, d.Headers["x-original-queue"])
		assert.Equal(t, "msg-bad", d.Headers["x-original-message"])
		assert.Contains(t, d.Headers["x-error"], "invalid message payload")
	case <-time.After(10 * time.Second):
		t.Fatal("invalid message was not moved to DLQ")
	}

	assert.Eventually(t, func() bool {
		q, err := ch.QueueDeclarePassive(queue, true, false, false, false, nil)
		if err != nil {
			return false
		}
		return q.Messages == 0
	}, 5*time.Second, 50*time.Millisecond)

	cancel()
	select {
	case err := <-runDone:
		require.NoError(t, err)
	case <-time.After(10 * time.Second):
		t.Fatal("consumer did not stop after context cancellation")
	}
}

func TestRabbitMQConsumerCreatesMissingQueue(t *testing.T) {
	cfg, amqpURL := startRabbitMQ(t)
	ctx, cancel := context.WithCancel(context.Background())

	queue := "notification.auto.declared"
	logger := slog.New(slog.NewTextHandler(io.Discard, nil))
	consumer := rabbitmq.NewConsumer(cfg, logger, map[string]rabbitmq.Handler{
		queue: func(_ context.Context, _ ports.EventMessage) error { return nil },
	})
	runDone := make(chan error, 1)
	go func() {
		runDone <- consumer.Run(ctx)
	}()

	conn, err := amqp.Dial(amqpURL)
	require.NoError(t, err)
	t.Cleanup(func() { _ = conn.Close() })
	require.Eventually(t, func() bool {
		ch, err := conn.Channel()
		if err != nil {
			return false
		}
		defer ch.Close()
		_, err = ch.QueueDeclarePassive(queue, true, false, false, false, nil)
		return err == nil
	}, 10*time.Second, 100*time.Millisecond, "consumer must declare missing queue")

	cancel()
	select {
	case err := <-runDone:
		require.NoError(t, err)
	case <-time.After(10 * time.Second):
		t.Fatal("consumer did not stop")
	}
}
