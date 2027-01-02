package usecases

import (
	"context"
	"encoding/json"
	"fmt"
	"log/slog"

	"github.com/google/uuid"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

type HandleUserRegistered struct {
	Tx     ports.TxManager
	Send   *SendNotification
	Logger *slog.Logger
}

type userRegisteredPayload struct {
	UserID            string `json:"user_id"`
	Email             string `json:"email"`
	Username          string `json:"username"`
	VerificationToken string `json:"verification_token"`
}

func (h *HandleUserRegistered) Execute(ctx context.Context, msg ports.EventMessage) error {
	var payload userRegisteredPayload
	if err := json.Unmarshal(msg.Body, &payload); err != nil {
		return fmt.Errorf("%w: decode user.registered: %v", ports.ErrInvalidMessage, err)
	}
	userID, err := uuid.Parse(payload.UserID)
	if err != nil {
		return fmt.Errorf("%w: user_id: %v", ports.ErrInvalidMessage, err)
	}
	if payload.Email == "" || payload.VerificationToken == "" {
		return fmt.Errorf("%w: email and verification_token are required", ports.ErrInvalidMessage)
	}

	return h.Tx.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
		claimed, err := repos.Inbox().Claim(ctx, msg.ID, ports.QueueUserRegistered)
		if err != nil {
			return err
		}
		if !claimed {
			h.Logger.InfoContext(ctx, "duplicate message skipped", "queue", msg.Queue, "message_id", msg.ID)
			return nil
		}

		if err := repos.Settings().UpsertDefault(ctx, userID); err != nil {
			return err
		}

		return h.Send.Execute(ctx, repos, SendNotificationInput{
			UserID:   userID,
			Type:     notifications.TypeEmailVerification,
			Category: notifications.CategoryAuth,
			Email:    payload.Email,
			Payload: map[string]string{
				"username":           payload.Username,
				"verification_token": payload.VerificationToken,
			},
			ForceEmail: true,
		})
	})
}
