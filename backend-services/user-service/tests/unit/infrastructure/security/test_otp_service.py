from user_service.infrastructure.security import PyotpOtpService


def _make_otp_utils() -> PyotpOtpService:
    return PyotpOtpService(ttl_seconds=300)


def test_generate_and_verify_code():
    otp_utils = _make_otp_utils()
    secret = otp_utils.generate_secret()
    code = otp_utils.generate_code(secret)

    assert secret
    assert len(code) == 6
    assert otp_utils.verify_code(code, secret) is True


def test_verify_rejects_invalid_code():
    otp_utils = _make_otp_utils()
    secret = otp_utils.generate_secret()

    assert otp_utils.verify_code("000000", secret) is False
