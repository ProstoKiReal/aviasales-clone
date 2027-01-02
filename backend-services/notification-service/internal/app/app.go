package app

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net/http"
	"time"

	"go.opentelemetry.io/contrib/instrumentation/net/http/otelhttp"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/usecases"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/config"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/email"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/httpapi"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/postgres"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/rabbitmq"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/telegram"
)

type App struct {
	logger   *slog.Logger
	db       *postgres.DB
	consumer *rabbitmq.Consumer
	linker   *telegram.Linker
	server   *http.Server
}

func New(ctx context.Context, cfg config.Config, logger *slog.Logger) (*App, error) {
	if err := postgres.Migrate(cfg.Postgres.DSN()); err != nil {
		return nil, err
	}
	db, err := postgres.Open(ctx, cfg.Postgres)
	if err != nil {
		return nil, err
	}

	emailSender, err := email.NewSender(cfg.SMTP)
	if err != nil {
		db.Close()
		return nil, fmt.Errorf("init email sender: %w", err)
	}

	var (
		telegramSender ports.TelegramSender
		telegramClient *telegram.Client
	)
	if cfg.Telegram.BotToken != "" {
		telegramClient = telegram.NewClient(cfg.Telegram.BotToken)
		telegramSender = telegramClient
	}

	renderer := usecases.NewRenderer(cfg.Notifications.EmailVerificationLinkTemplate)
	sendNotification := usecases.NewSendNotification(emailSender, telegramSender, renderer, logger)

	handleUserRegistered := &usecases.HandleUserRegistered{
		Tx:     db,
		Send:   sendNotification,
		Logger: logger,
	}
	handleOTPRequested := &usecases.HandleOTPRequested{
		Tx:     db,
		Send:   sendNotification,
		Logger: logger,
	}

	consumer := rabbitmq.NewConsumer(cfg.RabbitMQ, logger, map[string]rabbitmq.Handler{
		ports.QueueUserRegistered:   handleUserRegistered.Execute,
		ports.QueueAuthOTPRequested: handleOTPRequested.Execute,
	})

	linkTelegram := &usecases.LinkTelegram{}
	var linker *telegram.Linker
	if telegramClient != nil {
		linker = telegram.NewLinker(telegramClient, logger, func(ctx context.Context, code string, chatID int64) error {
			return db.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
				return linkTelegram.Execute(ctx, repos, code, chatID)
			})
		})
	}

	handlers := httpapi.NewHandlers(httpapi.Deps{
		Tx:                  db,
		Logger:              logger,
		GetSettings:         &usecases.GetSettings{},
		UpdateSettings:      &usecases.UpdateSettings{},
		ListNotifications:   &usecases.ListNotifications{},
		CreateTelegramLink:  usecases.NewCreateTelegramLink(cfg.Notifications.TelegramLinkCodeTTL),
		TelegramBotUsername: cfg.Telegram.BotUsername,
	})

	httpHandler := otelhttp.NewHandler(
		httpapi.NewRouter(handlers, logger),
		"notification-service",
	)

	server := &http.Server{
		Addr:              cfg.App.Addr(),
		Handler:           httpHandler,
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      15 * time.Second,
		IdleTimeout:       60 * time.Second,
	}

	return &App{
		logger:   logger,
		db:       db,
		consumer: consumer,
		linker:   linker,
		server:   server,
	}, nil
}

func (a *App) Run(ctx context.Context) error {
	errCh := make(chan error, 2)

	go func() {
		if err := a.consumer.Run(ctx); err != nil {
			errCh <- fmt.Errorf("rabbitmq consumer: %w", err)
		}
	}()

	if a.linker != nil {
		go a.linker.Run(ctx)
	}

	go func() {
		a.logger.InfoContext(ctx, "http server started", "addr", a.server.Addr)
		if err := a.server.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			errCh <- fmt.Errorf("http server: %w", err)
		}
	}()

	var runErr error
	select {
	case <-ctx.Done():
		a.logger.InfoContext(ctx, "shutdown signal received")
	case runErr = <-errCh:
		a.logger.ErrorContext(ctx, "fatal component error", "error", runErr)
	}

	shutdownCtx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := a.server.Shutdown(shutdownCtx); err != nil {
		a.logger.WarnContext(ctx, "http server shutdown failed", "error", err)
	}
	return runErr
}

func (a *App) Close() {
	a.db.Close()
}
