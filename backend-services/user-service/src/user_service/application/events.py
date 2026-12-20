from enum import StrEnum


class EventType(StrEnum):
    USER_REGISTERED = "user.registered"
    OTP_REQUESTED = "auth.otp_requested"
