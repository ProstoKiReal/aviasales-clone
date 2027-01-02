package main

import (
	"context"
	"fmt"
	"log/slog"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/app"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/config"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/infrastructure/telemetry"
)

func main() {
	os.Exit(run())
}

func run() int {
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	cfg, err := config.Load()
	if err != nil {
		fmt.Fprintln(os.Stderr, "notification-service: config error:", err)
		return 1
	}

	shutdownTelemetry, err := telemetry.Setup(ctx, cfg.Telemetry)
	if err != nil {
		fmt.Fprintln(os.Stderr, "notification-service: telemetry error:", err)
		return 1
	}
	defer func() {
		shutdownCtx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		if err := shutdownTelemetry(shutdownCtx); err != nil {
			slog.Warn("telemetry shutdown failed", "error", err)
		}
	}()

	logger := telemetry.NewLogger(cfg.App.LogLevel, cfg.Telemetry.ServiceName)

	application, err := app.New(ctx, cfg, logger)
	if err != nil {
		logger.Error("initialization failed", "error", err)
		return 1
	}
	defer application.Close()

	if err := application.Run(ctx); err != nil {
		logger.Error("service stopped with error", "error", err)
		return 1
	}
	logger.Info("notification service stopped")
	return 0
}
