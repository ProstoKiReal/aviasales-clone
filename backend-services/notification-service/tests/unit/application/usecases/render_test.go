package usecases_test

import (
	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/application/usecases"
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"github.com/ProstoKiReal/aviasales-clone/backend-services/notification-service/internal/domain/notifications"
)

func TestRenderer_RenderEmailVerification(t *testing.T) {
	t.Parallel()

	r := usecases.NewRenderer("https://front.example/verify-email?token={token}")

	t.Run("substitutes token and username", func(t *testing.T) {
		t.Parallel()

		got, err := r.Render(notifications.TypeEmailVerification, map[string]string{
			"verification_token": "tok en/+?",
			"username":           "neo",
		})
		require.NoError(t, err)
		assert.Equal(t, "Подтвердите адрес электронной почты", got.Subject)
		assert.Contains(t, got.Text, "Здравствуйте, neo!")
		assert.Contains(t, got.Text, "https://front.example/verify-email?token=tok+en%2F%2B%3F")
	})

	t.Run("falls back to generic username", func(t *testing.T) {
		t.Parallel()

		got, err := r.Render(notifications.TypeEmailVerification, map[string]string{
			"verification_token": "abc",
		})
		require.NoError(t, err)
		assert.Contains(t, got.Text, "Здравствуйте, пользователь!")
		assert.Contains(t, got.Text, "token=abc")
	})

	t.Run("missing token is an error", func(t *testing.T) {
		t.Parallel()

		_, err := r.Render(notifications.TypeEmailVerification, map[string]string{})
		require.Error(t, err)
		assert.Contains(t, err.Error(), "missing verification_token")
	})
}

func TestRenderer_RenderOTP(t *testing.T) {
	t.Parallel()

	r := usecases.NewRenderer("https://front.example/verify?token={token}")

	got, err := r.Render(notifications.TypeOTP, map[string]string{"otp_code": "123456"})
	require.NoError(t, err)
	assert.Equal(t, "Код подтверждения", got.Subject)
	assert.Contains(t, got.Text, "123456")

	_, err = r.Render(notifications.TypeOTP, map[string]string{})
	require.Error(t, err)
	assert.Contains(t, err.Error(), "missing otp_code")
}

func TestRenderer_RenderUnknownType(t *testing.T) {
	t.Parallel()

	r := usecases.NewRenderer("https://front.example/verify?token={token}")
	_, err := r.Render(notifications.Type("push"), map[string]string{"otp_code": "1"})
	require.Error(t, err)
	assert.Contains(t, err.Error(), `unknown notification type "push"`)
}
