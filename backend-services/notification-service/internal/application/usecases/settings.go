package usecases

import (
	"context"
	"errors"
	"time"

	"github.com/google/uuid"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/ports"
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

type GetSettings struct{}

func (uc *GetSettings) Execute(
	ctx context.Context,
	repos ports.Repos,
	userID uuid.UUID,
) (*notifications.Settings, error) {
	settings, err := repos.Settings().GetByUserID(ctx, userID)
	if err == nil {
		return settings, nil
	}
	if !errors.Is(err, notifications.ErrSettingsNotFound) {
		return nil, err
	}
	if err := repos.Settings().UpsertDefault(ctx, userID); err != nil {
		return nil, err
	}
	return repos.Settings().GetByUserID(ctx, userID)
}

type UpdateSettingsInput struct {
	EmailEnabled    *bool
	TelegramEnabled *bool
	Categories      map[notifications.Category]bool
}

type UpdateSettings struct{}

func (uc *UpdateSettings) Execute(
	ctx context.Context,
	repos ports.Repos,
	userID uuid.UUID,
	in UpdateSettingsInput,
) (*notifications.Settings, error) {
	getter := &GetSettings{}
	settings, err := getter.Execute(ctx, repos, userID)
	if err != nil {
		return nil, err
	}

	if in.Categories != nil {
		for category, enabled := range in.Categories {
			if err := settings.SetCategory(category, enabled); err != nil {
				return nil, err
			}
		}
	}
	if in.EmailEnabled != nil {
		settings.SetEmailEnabled(*in.EmailEnabled)
	}
	if in.TelegramEnabled != nil {
		if err := settings.SetTelegramEnabled(*in.TelegramEnabled); err != nil {
			return nil, err
		}
	}

	settings.UpdatedAt = time.Now().UTC()
	if err := repos.Settings().Save(ctx, settings); err != nil {
		return nil, err
	}
	return settings, nil
}
