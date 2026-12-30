import pyotp

from user_service.application.ports.security import OtpService

TOTP_INTERVAL_SECONDS = 30


class PyotpOtpService(OtpService):
    def __init__(self, ttl_seconds: int) -> None:
        self.ttl_seconds = ttl_seconds

    def generate_secret(self) -> str:
        return pyotp.random_base32()

    def _totp(self, otp_secret: str) -> pyotp.TOTP:
        return pyotp.TOTP(s=otp_secret, interval=TOTP_INTERVAL_SECONDS)

    def generate_code(self, otp_secret: str) -> str:
        return self._totp(otp_secret).now()

    def verify_code(self, code: str, otp_secret: str) -> bool:
        valid_window = max(
            self.ttl_seconds // TOTP_INTERVAL_SECONDS - 1,
            0,
        )
        return self._totp(otp_secret).verify(code, valid_window=valid_window)
