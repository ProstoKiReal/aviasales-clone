import pyotp

from user_service.setup.config import config


TOTP_INTERVAL_SECONDS = 30


def generate_otp_secret() -> str:
    return pyotp.random_base32()


def _totp(otp_secret: str) -> pyotp.TOTP:
    return pyotp.TOTP(s=otp_secret, interval=TOTP_INTERVAL_SECONDS)


def generate_otp_code(otp_secret: str) -> str:
    return _totp(otp_secret).now()


def verify_otp_code(code: str, otp_secret: str) -> bool:
    valid_window = max(config.otp.TTL // TOTP_INTERVAL_SECONDS - 1, 0)
    return _totp(otp_secret).verify(code, valid_window=valid_window)
