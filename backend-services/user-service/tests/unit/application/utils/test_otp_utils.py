from types import SimpleNamespace

from user_service.application.utils.otp_utils import OTPUtils


def _make_otp_utils() -> OTPUtils:
    config = SimpleNamespace(otp=SimpleNamespace(TTL=300))
    return OTPUtils(config)


def test_generate_and_verify_otp_code():
    otp_utils = _make_otp_utils()
    secret = otp_utils.generate_otp_secret()
    code = otp_utils.generate_otp_code(secret)

    assert secret
    assert len(code) == 6
    assert otp_utils.verify_otp_code(code, secret) is True


def test_verify_rejects_invalid_code():
    otp_utils = _make_otp_utils()
    secret = otp_utils.generate_otp_secret()

    assert otp_utils.verify_otp_code("000000", secret) is False
