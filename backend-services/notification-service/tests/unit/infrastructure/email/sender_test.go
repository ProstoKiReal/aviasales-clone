package email_test

import (
	"bufio"
	"context"
	"fmt"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/email"
	"net"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/config"
)

func TestNewSender_Validation(t *testing.T) {
	t.Parallel()

	_, err := email.NewSender(config.SMTPConfig{})
	require.Error(t, err)
	assert.Contains(t, err.Error(), "smtp host is required")

	for _, mode := range []string{"auto", "ssl", "starttls", "none"} {
		t.Run(mode, func(t *testing.T) {
			t.Parallel()
			cfg := config.SMTPConfig{
				Host:     "smtp.example.com",
				Port:     587,
				Username: "robot@example.com",
				Password: "secret",
				From:     "robot@example.com",
				TLSMode:  mode,
			}
			sender, err := email.NewSender(cfg)
			require.NoError(t, err)
			assert.NotNil(t, sender)
		})
	}
}

func TestSender_SendValidationErrors(t *testing.T) {
	t.Parallel()

	t.Run("missing from", func(t *testing.T) {
		t.Parallel()
		sender, err := email.NewSender(config.SMTPConfig{Host: "127.0.0.1", Port: 1, TLSMode: "none"})
		require.NoError(t, err)
		err = sender.Send(context.Background(), "user@example.com", "Subject", "Body")
		require.Error(t, err)
		assert.Contains(t, err.Error(), "set from")
	})

	t.Run("invalid recipient", func(t *testing.T) {
		t.Parallel()
		sender, err := email.NewSender(config.SMTPConfig{
			Host:    "127.0.0.1",
			Port:    1,
			From:    "robot@example.com",
			TLSMode: "none",
		})
		require.NoError(t, err)
		err = sender.Send(context.Background(), "not-an-email", "Subject", "Body")
		require.Error(t, err)
		assert.Contains(t, err.Error(), "set to")
	})
}

func TestSender_SendOverSMTP(t *testing.T) {
	t.Parallel()

	srv := startFakeSMTP(t)
	cfg := config.SMTPConfig{
		Host:    srv.host,
		Port:    srv.port,
		From:    "robot@example.com",
		TLSMode: "none",
	}
	sender, err := email.NewSender(cfg)
	require.NoError(t, err)

	require.NoError(t, sender.Send(context.Background(), "user@example.com", "Hello", "Plain body"))

	select {
	case msg := <-srv.messages:
		assert.Contains(t, msg.from, "robot@example.com")
		assert.Contains(t, msg.to, "user@example.com")
		assert.Contains(t, msg.data, "Subject: Hello")
		assert.Contains(t, msg.data, "Plain body")
	case <-time.After(3 * time.Second):
		t.Fatal("smtp server did not receive a message")
	}
}

func TestSender_SendConnectionError(t *testing.T) {
	t.Parallel()

	ln, err := net.Listen("tcp", "127.0.0.1:0")
	require.NoError(t, err)
	addr := ln.Addr().(*net.TCPAddr)
	require.NoError(t, ln.Close())

	sender, err := email.NewSender(config.SMTPConfig{
		Host:    "127.0.0.1",
		Port:    addr.Port,
		From:    "robot@example.com",
		TLSMode: "none",
	})
	require.NoError(t, err)

	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	err = sender.Send(ctx, "user@example.com", "Hello", "Body")
	require.Error(t, err)
	assert.Contains(t, err.Error(), "send email")
}

type smtpMessage struct {
	from string
	to   string
	data string
}

type fakeSMTPServer struct {
	host     string
	port     int
	messages chan smtpMessage
}

func startFakeSMTP(t *testing.T) *fakeSMTPServer {
	t.Helper()

	ln, err := net.Listen("tcp", "127.0.0.1:0")
	require.NoError(t, err)
	t.Cleanup(func() { _ = ln.Close() })

	addr := ln.Addr().(*net.TCPAddr)
	srv := &fakeSMTPServer{
		host:     "127.0.0.1",
		port:     addr.Port,
		messages: make(chan smtpMessage, 4),
	}

	var wg sync.WaitGroup
	wg.Add(1)
	go func() {
		defer wg.Done()
		for {
			conn, err := ln.Accept()
			if err != nil {
				return
			}
			go handleSMTPConn(conn, srv.messages)
		}
	}()
	t.Cleanup(func() {
		_ = ln.Close()
	})
	return srv
}

func handleSMTPConn(conn net.Conn, messages chan<- smtpMessage) {
	defer conn.Close()
	r := bufio.NewReader(conn)
	w := bufio.NewWriter(conn)
	write := func(line string) {
		_, _ = fmt.Fprint(w, line+"\r\n")
		_ = w.Flush()
	}

	write("220 localhost ESMTP ready")

	var (
		msg     smtpMessage
		inData  bool
		dataBuf strings.Builder
	)
	for {
		line, err := r.ReadString('\n')
		if err != nil {
			return
		}
		if inData {
			if line == ".\r\n" || line == ".\n" {
				inData = false
				msg.data = dataBuf.String()
				select {
				case messages <- msg:
				default:
				}
				msg = smtpMessage{}
				dataBuf.Reset()
				write("250 2.0.0 queued")
				continue
			}
			dataBuf.WriteString(strings.TrimSuffix(strings.TrimSuffix(line, "\n"), "\r"))
			dataBuf.WriteString("\n")
			continue
		}

		cmd := strings.TrimSpace(line)
		upper := strings.ToUpper(cmd)
		switch {
		case strings.HasPrefix(upper, "EHLO"), strings.HasPrefix(upper, "HELO"):
			write("250-localhost")
			write("250 OK")
		case strings.HasPrefix(upper, "MAIL FROM:"):
			msg.from = cmd[len("MAIL FROM:"):]
			write("250 OK")
		case strings.HasPrefix(upper, "RCPT TO:"):
			msg.to = cmd[len("RCPT TO:"):]
			write("250 OK")
		case upper == "DATA":
			inData = true
			write("354 End data with <CR><LF>.<CR><LF>")
		case upper == "QUIT":
			write("221 Bye")
			return
		case upper == "RSET":
			msg = smtpMessage{}
			write("250 OK")
		default:
			write("250 OK")
		}
	}
}
