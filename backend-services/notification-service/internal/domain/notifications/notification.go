package notifications

import (
	"time"

	"github.com/google/uuid"
)

type Type string

const (
	TypeEmailVerification Type = "email_verification"
	TypeOTP               Type = "otp"
)

type Status string

const (
	StatusSent    Status = "sent"
	StatusFailed  Status = "failed"
	StatusSkipped Status = "skipped"
)

type Notification struct {
	ID        uuid.UUID
	UserID    uuid.UUID
	Type      Type
	Category  Category
	Channel   Channel
	Recipient string
	Payload   map[string]string
	Status    Status
	Error     string
	CreatedAt time.Time
}
