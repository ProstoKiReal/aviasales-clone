package config

import (
	"bufio"
	"errors"
	"fmt"
	"net"
	"net/url"
	"os"
	"strconv"
	"strings"
	"time"
)

type Config struct {
	App           AppConfig
	Postgres      PostgresConfig
	RabbitMQ      RabbitMQConfig
	SMTP          SMTPConfig
	Telegram      TelegramConfig
	Notifications NotificationsConfig
	Telemetry     TelemetryConfig
}

type TelemetryConfig struct {
	OTLPEndpoint string
	ServiceName  string
	Environment  string
	SampleRatio  float64
}

type AppConfig struct {
	Host     string
	Port     string
	LogLevel string
}

func (c AppConfig) Addr() string {
	return net.JoinHostPort(c.Host, c.Port)
}

type PostgresConfig struct {
	Host     string
	Port     string
	User     string
	Password string
	Name     string
	SSLMode  string
}

func (c PostgresConfig) DSN() string {
	u := url.URL{
		Scheme: "postgres",
		User:   url.UserPassword(c.User, c.Password),
		Host:   net.JoinHostPort(c.Host, c.Port),
		Path:   c.Name,
	}
	q := u.Query()
	q.Set("sslmode", c.SSLMode)
	u.RawQuery = q.Encode()
	return u.String()
}

type RabbitMQConfig struct {
	Host     string
	Port     string
	User     string
	Password string
	Prefetch int
}

func (c RabbitMQConfig) URL() string {
	u := url.URL{
		Scheme: "amqp",
		User:   url.UserPassword(c.User, c.Password),
		Host:   net.JoinHostPort(c.Host, c.Port),
		Path:   "/",
	}
	return u.String()
}

type SMTPConfig struct {
	Host     string
	Port     int
	Username string
	Password string
	From     string
	TLSMode  string
}

type TelegramConfig struct {
	BotToken    string
	BotUsername string
}

type NotificationsConfig struct {
	EmailVerificationLinkTemplate string
	TelegramLinkCodeTTL           time.Duration
}

func Load() (Config, error) {
	loadDotEnv(".env")

	cfg := Config{
		App: AppConfig{
			Host:     env("APP_HOST", "0.0.0.0"),
			Port:     env("APP_PORT", "8002"),
			LogLevel: env("LOG_LEVEL", "info"),
		},
		Postgres: PostgresConfig{
			Host:     env("POSTGRES_HOST", "localhost"),
			Port:     env("POSTGRES_PORT", "5432"),
			User:     env("POSTGRES_USER", "postgres"),
			Password: env("POSTGRES_PASSWORD", "postgres"),
			Name:     env("POSTGRES_NAME", "notification"),
			SSLMode:  env("POSTGRES_SSLMODE", "disable"),
		},
		RabbitMQ: RabbitMQConfig{
			Host:     env("RABBITMQ_HOST", "localhost"),
			Port:     env("RABBITMQ_PORT", "5672"),
			User:     env("RABBITMQ_USER", "rabbitmq"),
			Password: env("RABBITMQ_PASSWORD", "rabbitmq"),
		},
		SMTP: SMTPConfig{
			Host:     env("SMTP_HOST", ""),
			Port:     envInt("SMTP_PORT", 587),
			Username: env("SMTP_USERNAME", ""),
			Password: env("SMTP_PASSWORD", ""),
			From:     env("SMTP_FROM", ""),
			TLSMode:  strings.ToLower(env("SMTP_TLS_MODE", "auto")),
		},
		Telegram: TelegramConfig{
			BotToken:    env("TELEGRAM_BOT_TOKEN", ""),
			BotUsername: env("TELEGRAM_BOT_USERNAME", ""),
		},
		Notifications: NotificationsConfig{
			EmailVerificationLinkTemplate: env(
				"EMAIL_VERIFICATION_LINK_TEMPLATE",
				"http://localhost:3000/verify-email?token={token}",
			),
			TelegramLinkCodeTTL: time.Duration(envInt("TELEGRAM_LINK_CODE_TTL_MINUTES", 15)) * time.Minute,
		},
		Telemetry: TelemetryConfig{
			OTLPEndpoint: env("OTEL_EXPORTER_OTLP_ENDPOINT", ""),
			ServiceName:  env("OTEL_SERVICE_NAME", "notification-service"),
			Environment:  env("APP_ENV", env("APP_MODE", "development")),
			SampleRatio:  1.0,
		},
	}

	prefetch, err := envIntErr("RABBITMQ_PREFETCH", 10)
	if err != nil {
		return Config{}, err
	}
	cfg.RabbitMQ.Prefetch = prefetch
	sampleRatio, err := envFloatErr("OTEL_TRACES_SAMPLE_RATIO", 1.0)
	if err != nil {
		return Config{}, err
	}
	cfg.Telemetry.SampleRatio = sampleRatio

	if cfg.SMTP.From == "" {
		cfg.SMTP.From = cfg.SMTP.Username
	}
	if err := cfg.validate(); err != nil {
		return Config{}, err
	}
	return cfg, nil
}

func (c Config) validate() error {
	if c.App.Port == "" {
		return errors.New("APP_PORT is required")
	}
	if _, err := strconv.Atoi(c.App.Port); err != nil {
		return fmt.Errorf("APP_PORT must be a number: %w", err)
	}
	if c.SMTP.Host == "" {
		return errors.New("SMTP_HOST is required")
	}
	if c.SMTP.Port <= 0 || c.SMTP.Port > 65535 {
		return errors.New("SMTP_PORT is out of range")
	}
	if c.SMTP.From == "" {
		return errors.New("SMTP_FROM or SMTP_USERNAME is required")
	}
	switch c.SMTP.TLSMode {
	case "auto", "ssl", "starttls", "none":
	default:
		return fmt.Errorf("SMTP_TLS_MODE must be one of auto|ssl|starttls|none, got %q", c.SMTP.TLSMode)
	}
	if c.Telegram.BotToken != "" && c.Telegram.BotUsername == "" {
		return errors.New("TELEGRAM_BOT_USERNAME is required when TELEGRAM_BOT_TOKEN is set")
	}
	if c.RabbitMQ.Prefetch <= 0 {
		return errors.New("RABBITMQ_PREFETCH must be positive")
	}
	if c.Notifications.TelegramLinkCodeTTL <= 0 {
		return errors.New("TELEGRAM_LINK_CODE_TTL_MINUTES must be positive")
	}
	if c.Telemetry.SampleRatio < 0 || c.Telemetry.SampleRatio > 1 {
		return errors.New("OTEL_TRACES_SAMPLE_RATIO must be between 0 and 1")
	}
	if c.Telemetry.ServiceName == "" {
		return errors.New("OTEL_SERVICE_NAME must not be empty")
	}
	return nil
}

func env(key, fallback string) string {
	if v, ok := os.LookupEnv(key); ok && v != "" {
		return v
	}
	return fallback
}

func envInt(key string, fallback int) int {
	v, err := envIntErr(key, fallback)
	if err != nil {
		return fallback
	}
	return v
}

func envIntErr(key string, fallback int) (int, error) {
	raw, ok := os.LookupEnv(key)
	if !ok || raw == "" {
		return fallback, nil
	}
	v, err := strconv.Atoi(raw)
	if err != nil {
		return 0, fmt.Errorf("%s must be a number: %w", key, err)
	}
	return v, nil
}

func envFloatErr(key string, fallback float64) (float64, error) {
	raw, ok := os.LookupEnv(key)
	if !ok || raw == "" {
		return fallback, nil
	}
	v, err := strconv.ParseFloat(raw, 64)
	if err != nil {
		return 0, fmt.Errorf("%s must be a number: %w", key, err)
	}
	return v, nil
}

func loadDotEnv(path string) {
	f, err := os.Open(path)
	if err != nil {
		return
	}
	defer f.Close()

	scanner := bufio.NewScanner(f)
	for scanner.Scan() {
		line := strings.TrimSpace(scanner.Text())
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		key, value, ok := strings.Cut(line, "=")
		if !ok {
			continue
		}
		key = strings.TrimSpace(key)
		value = strings.Trim(strings.TrimSpace(value), `"'`)
		if key == "" {
			continue
		}
		if _, exists := os.LookupEnv(key); !exists {
			_ = os.Setenv(key, value)
		}
	}
}
