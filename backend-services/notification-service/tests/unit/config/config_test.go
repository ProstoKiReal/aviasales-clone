package config_test

import (
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/config"
	"testing"
)

func TestLoad(t *testing.T) {
	t.Setenv("SMTP_HOST", "smtp.example.com")
	t.Setenv("SMTP_PORT", "587")
	t.Setenv("SMTP_USERNAME", "robot@example.com")
	t.Setenv("SMTP_PASSWORD", "secret")
	t.Setenv("APP_PORT", "8002")

	cfg, err := config.Load()
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if cfg.SMTP.From != "robot@example.com" {
		t.Fatalf("from = %q, want username fallback", cfg.SMTP.From)
	}
	if cfg.App.Addr() != "0.0.0.0:8002" {
		t.Fatalf("addr = %q", cfg.App.Addr())
	}
	if cfg.Postgres.DSN() != "postgres://postgres:postgres@localhost:5432/notification?sslmode=disable" {
		t.Fatalf("dsn = %q", cfg.Postgres.DSN())
	}
	if cfg.RabbitMQ.Prefetch != 10 {
		t.Fatalf("prefetch = %d, want 10", cfg.RabbitMQ.Prefetch)
	}
}

func TestLoad_Validation(t *testing.T) {
	t.Run("smtp host required", func(t *testing.T) {
		t.Setenv("SMTP_HOST", "")
		if _, err := config.Load(); err == nil {
			t.Fatal("expected error when SMTP_HOST is empty")
		}
	})

	t.Run("bot username required with token", func(t *testing.T) {
		t.Setenv("SMTP_HOST", "smtp.example.com")
		t.Setenv("SMTP_USERNAME", "robot@example.com")
		t.Setenv("TELEGRAM_BOT_TOKEN", "token")
		t.Setenv("TELEGRAM_BOT_USERNAME", "")
		if _, err := config.Load(); err == nil {
			t.Fatal("expected error when TELEGRAM_BOT_USERNAME is empty with token set")
		}
	})

	t.Run("invalid tls mode", func(t *testing.T) {
		t.Setenv("SMTP_HOST", "smtp.example.com")
		t.Setenv("SMTP_USERNAME", "robot@example.com")
		t.Setenv("SMTP_TLS_MODE", "bogus")
		if _, err := config.Load(); err == nil {
			t.Fatal("expected error for unknown SMTP_TLS_MODE")
		}
	})
}
