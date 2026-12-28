from user_service.application.events import EventType


def test_event_type_values():
    assert EventType.USER_REGISTERED.value == "user.registered"
    assert EventType.OTP_REQUESTED.value == "auth.otp_requested"
