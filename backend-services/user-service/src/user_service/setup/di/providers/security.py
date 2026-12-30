from dishka import Provider, Scope, provide

from user_service.application.ports.security import (
    OtpService,
    PasswordHasher,
    TokenService,
)
from user_service.config import Config
from user_service.infrastructure.security import (
    BcryptPasswordHasher,
    JwtTokenService,
    PyotpOtpService,
)


class SecurityProvider(Provider):
    scope = Scope.APP

    @provide
    def get_token_service(self, config: Config) -> TokenService:
        return JwtTokenService(config)

    @provide
    def get_otp_service(self, config: Config) -> OtpService:
        return PyotpOtpService(ttl_seconds=config.otp.TTL)

    @provide
    def get_password_hasher(self) -> PasswordHasher:
        return BcryptPasswordHasher()
