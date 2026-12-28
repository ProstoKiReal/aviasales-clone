package config_test

import (
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/config"
	"os"
	"path/filepath"
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
)

func TestLoad_DefaultsAndConversions(t *testing.T) {
	t.Setenv("SMTP_HOST", "smtp.example.com")
	t.Setenv("SMTP_USERNAME", "")
	t.Setenv("SMTP_FROM", "robot@example.com")
	t.Setenv("SMTP_TLS_MODE", "STARTTLS")
	t.Setenv("APP_PORT", "")
	t.Setenv("RABBITMQ_PREFETCH", "")

	cfg, err := config.Load()
	require.NoError(t, err)

	assert.Equal(t, "0.0.0.0:8002", cfg.App.Addr())
	assert.Equal(t, "info", cfg.App.LogLevel)
	assert.Equal(t, "robot@example.com", cfg.SMTP.From)
	assert.Equal(t, "starttls", cfg.SMTP.TLSMode)
	assert.Equal(t, 10, cfg.RabbitMQ.Prefetch)
	assert.Equal(t, 15*time.Minute, cfg.Notifications.TelegramLinkCodeTTL)
	assert.Equal(t, "http://localhost:3000/verify-email?token={token}", cfg.Notifications.EmailVerificationLinkTemplate)
}

func TestLoad_TLSModes(t *testing.T) {
	t.Setenv("SMTP_HOST", "smtp.example.com")
	t.Setenv("SMTP_USERNAME", "robot@example.com")

	for _, mode := range []string{"auto", "ssl", "starttls", "none"} {
		t.Run(mode, func(t *testing.T) {
			t.Setenv("SMTP_TLS_MODE", mode)
			cfg, err := config.Load()
			require.NoError(t, err)
			assert.Equal(t, mode, cfg.SMTP.TLSMode)
		})
	}
}

func TestLoad_ValidationErrors(t *testing.T) {
	base := map[string]string{
		"APP_PORT":                       "8002",
		"SMTP_HOST":                      "smtp.example.com",
		"SMTP_PORT":                      "587",
		"SMTP_USERNAME":                  "robot@example.com",
		"SMTP_TLS_MODE":                  "auto",
		"RABBITMQ_PREFETCH":              "10",
		"TELEGRAM_BOT_TOKEN":             "",
		"TELEGRAM_BOT_USERNAME":          "",
		"TELEGRAM_LINK_CODE_TTL_MINUTES": "15",
	}
	setBase := func(t *testing.T) {
		t.Helper()
		for k, v := range base {
			t.Setenv(k, v)
		}
	}

	cases := []struct {
		name string
		env  map[string]string
		want string
	}{
		{
			name: "app port is not a number",
			env:  map[string]string{"APP_PORT": "http"},
			want: "APP_PORT must be a number",
		},
		{
			name: "smtp host required",
			env:  map[string]string{"SMTP_HOST": ""},
			want: "SMTP_HOST is required",
		},
		{
			name: "smtp port out of range",
			env:  map[string]string{"SMTP_PORT": "70000"},
			want: "SMTP_PORT is out of range",
		},
		{
			name: "smtp from required",
			env:  map[string]string{"SMTP_USERNAME": "", "SMTP_FROM": ""},
			want: "SMTP_FROM or SMTP_USERNAME is required",
		},
		{
			name: "unknown tls mode",
			env:  map[string]string{"SMTP_TLS_MODE": "bogus"},
			want: "SMTP_TLS_MODE must be one of",
		},
		{
			name: "telegram username required with token",
			env:  map[string]string{"TELEGRAM_BOT_TOKEN": "secret", "TELEGRAM_BOT_USERNAME": ""},
			want: "TELEGRAM_BOT_USERNAME is required",
		},
		{
			name: "prefetch is not a number",
			env:  map[string]string{"RABBITMQ_PREFETCH": "many"},
			want: "RABBITMQ_PREFETCH must be a number",
		},
		{
			name: "prefetch must be positive",
			env:  map[string]string{"RABBITMQ_PREFETCH": "0"},
			want: "RABBITMQ_PREFETCH must be positive",
		},
		{
			name: "ttl must be positive",
			env:  map[string]string{"TELEGRAM_LINK_CODE_TTL_MINUTES": "0"},
			want: "TELEGRAM_LINK_CODE_TTL_MINUTES must be positive",
		},
	}

	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			setBase(t)
			for k, v := range tc.env {
				t.Setenv(k, v)
			}
			_, err := config.Load()
			require.Error(t, err)
			assert.Contains(t, err.Error(), tc.want)
		})
	}
}

func TestConfigURLBuilders(t *testing.T) {
	t.Parallel()

	pg := config.PostgresConfig{
		Host:     "db.example",
		Port:     "5432",
		User:     "user",
		Password: "p@ss/word",
		Name:     "notification",
		SSLMode:  "require",
	}
	assert.Contains(t, pg.DSN(), "postgres://user:p%40ss%2Fword@db.example:5432/notification")
	assert.Contains(t, pg.DSN(), "sslmode=require")

	rmq := config.RabbitMQConfig{Host: "mq.example", Port: "5672", User: "user", Password: "p@ss"}
	assert.Equal(t, "amqp://user:p%40ss@mq.example:5672/", rmq.URL())
}

func TestLoadReadsDotEnv(t *testing.T) {
	const (
		keyPlain    = "NOTIFICATION_TEST_DOTENV_PLAIN"
		keyQuoted   = "NOTIFICATION_TEST_DOTENV_QUOTED"
		keyExisting = "NOTIFICATION_TEST_DOTENV_EXISTING"
	)
	unset := func(keys ...string) {
		for _, k := range keys {
			require.NoError(t, os.Unsetenv(k))
			t.Cleanup(func() { _ = os.Unsetenv(k) })
		}
	}
	unset(keyPlain, keyQuoted)
	t.Setenv(keyExisting, "from-env")
	t.Setenv("SMTP_HOST", "smtp.example.com")
	t.Setenv("SMTP_USERNAME", "robot@example.com")

	dir := t.TempDir()
	path := filepath.Join(dir, ".env")
	content := "# comment\n" +
		"\n" +
		"broken-line\n" +
		keyPlain + "=hello\n" +
		keyQuoted + "=\"quoted value\"\n" +
		keyExisting + "=from-file\n" +
		"=missing-key\n"
	require.NoError(t, os.WriteFile(path, []byte(content), 0o600))

	t.Chdir(dir)
	_, err := config.Load()
	require.NoError(t, err)

	assert.Equal(t, "hello", os.Getenv(keyPlain))
	assert.Equal(t, "quoted value", os.Getenv(keyQuoted))
	assert.Equal(t, "from-env", os.Getenv(keyExisting), "existing env must not be overwritten")

	t.Chdir(t.TempDir())
	_, err = config.Load()
	require.NoError(t, err)
}
