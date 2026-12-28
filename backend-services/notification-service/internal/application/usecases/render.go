package usecases

import (
	"fmt"
	"net/url"
	"strings"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

type Renderer struct {
	verificationLinkTemplate string
}

func NewRenderer(verificationLinkTemplate string) *Renderer {
	return &Renderer{verificationLinkTemplate: verificationLinkTemplate}
}

type Rendered struct {
	Subject string
	Text    string
}

func (r *Renderer) Render(nType notifications.Type, payload map[string]string) (Rendered, error) {
	switch nType {
	case notifications.TypeEmailVerification:
		token := payload["verification_token"]
		if token == "" {
			return Rendered{}, fmt.Errorf("render %s: missing verification_token", nType)
		}
		link := strings.ReplaceAll(r.verificationLinkTemplate, "{token}", url.QueryEscape(token))
		username := payload["username"]
		if username == "" {
			username = "пользователь"
		}
		return Rendered{
			Subject: "Подтвердите адрес электронной почты",
			Text: fmt.Sprintf(
				"Здравствуйте, %s!\n\n"+
					"Подтвердите адрес электронной почты, перейдя по ссылке:\n%s\n\n"+
					"Если вы не регистрировались, просто проигнорируйте это письмо.",
				username, link,
			),
		}, nil
	case notifications.TypeOTP:
		code := payload["otp_code"]
		if code == "" {
			return Rendered{}, fmt.Errorf("render %s: missing otp_code", nType)
		}
		return Rendered{
			Subject: "Код подтверждения",
			Text: fmt.Sprintf(
				"Ваш код подтверждения: %s\n\n"+
					"Никому не сообщайте этот код. Если вы не запрашивали код, проигнорируйте это сообщение.",
				code,
			),
		}, nil
	default:
		return Rendered{}, fmt.Errorf("render: unknown notification type %q", nType)
	}
}
