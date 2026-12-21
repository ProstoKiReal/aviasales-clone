import pyotp

from user_service.setup.config import Config


TOTP_INTERVAL_SECONDS = 30


class OTPUtils:
    def __init__(self, config: Config):
        self.config = config

    @staticmethod
    def generate_otp_secret() -> str:
        return pyotp.random_base32()

    @staticmethod
    def _totp(self, otp_secret: str) -> pyotp.TOTP:
        return pyotp.TOTP(s=otp_secret, interval=TOTP_INTERVAL_SECONDS)

    def generate_otp_code(self, otp_secret: str) -> str:
        return self._totp(otp_secret).now()

    def verify_otp_code(self, code: str, otp_secret: str) -> bool:
        valid_window = max(
            self.config.otp.TTL // TOTP_INTERVAL_SECONDS - 1,
            0,
        )
        return self._totp(otp_secret).verify(code, valid_window=valid_window)
