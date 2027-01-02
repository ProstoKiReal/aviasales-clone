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

type HandleOTPRequested struct {
	Tx     ports.TxManager
	Send   *SendNotification
	Logger *slog.Logger
}

type otpRequestedPayload struct {
	UserID  string `json:"user_id"`
	Email   string `json:"email"`
	OTPCode string `json:"otp_code"`
}

func (h *HandleOTPRequested) Execute(ctx context.Context, msg ports.EventMessage) error {
	var payload otpRequestedPayload
	if err := json.Unmarshal(msg.Body, &payload); err != nil {
		return fmt.Errorf("%w: decode auth.otp_requested: %v", ports.ErrInvalidMessage, err)
	}
	userID, err := uuid.Parse(payload.UserID)
	if err != nil {
		return fmt.Errorf("%w: user_id: %v", ports.ErrInvalidMessage, err)
	}
	if payload.Email == "" || payload.OTPCode == "" {
		return fmt.Errorf("%w: email and otp_code are required", ports.ErrInvalidMessage)
	}

	return h.Tx.InTx(ctx, func(ctx context.Context, repos ports.Repos) error {
		claimed, err := repos.Inbox().Claim(ctx, msg.ID, ports.QueueAuthOTPRequested)
		if err != nil {
			return err
		}
		if !claimed {
			h.Logger.InfoContext(ctx, "duplicate message skipped", "queue", msg.Queue, "message_id", msg.ID)
			return nil
		}

		return h.Send.Execute(ctx, repos, SendNotificationInput{
			UserID:   userID,
			Type:     notifications.TypeOTP,
			Category: notifications.CategoryAuth,
			Email:    payload.Email,
			Payload:  map[string]string{"otp_code": payload.OTPCode},
		})
	})
}
