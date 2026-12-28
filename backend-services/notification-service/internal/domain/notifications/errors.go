package notifications

import "errors"

var (
	ErrSettingsNotFound        = errors.New("notification settings not found")
	ErrAuthNotificationsLocked = errors.New("auth notifications cannot be disabled")
	ErrTelegramNotLinked       = errors.New("telegram is not linked")
	ErrUnknownCategory         = errors.New("unknown notification category")
	ErrLinkCodeInvalid         = errors.New("telegram link code is invalid or expired")
)
