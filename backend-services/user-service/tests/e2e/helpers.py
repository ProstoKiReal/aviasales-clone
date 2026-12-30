from httpx import AsyncClient

from tests.integration.providers import RecordingEventPublisher
from user_service.application.events import EventType

REGISTER_URL = "/api/v1/users/register"
VERIFY_EMAIL_URL = "/api/v1/users/verify-email"
LOGIN_URL = "/api/v1/users/login"
CHECK_CODE_URL = "/api/v1/users/check-code"
RESEND_OTP_URL = "/api/v1/users/resend-otp"
RESEND_VERIFICATION_URL = "/api/v1/users/resend-verification"
ME_URL = "/api/v1/users/me"
REFRESH_URL = "/api/v1/users/refresh"
LOGOUT_URL = "/api/v1/users/logout"
USERS_URL = "/api/v1/users/"

DEFAULT_PASSWORD = "Travel2026!"
NEW_PASSWORD = "NewTravel2026!"


def user_payload(
    *,
    username: str = "traveller",
    email: str = "traveller@example.com",
    password: str = DEFAULT_PASSWORD,
) -> dict[str, str]:
    return {
        "username": username,
        "email": email,
        "password": password,
    }


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def event_payloads(
    publisher: RecordingEventPublisher,
    event_type: EventType,
) -> list[dict[str, str]]:
    return [payload for event, payload in publisher.events if event == event_type]


def last_event_payload(
    publisher: RecordingEventPublisher,
    event_type: EventType,
) -> dict[str, str]:
    payloads = event_payloads(publisher, event_type)
    assert payloads, f"No {event_type} events were published"
    return payloads[-1]


def last_otp_code(publisher: RecordingEventPublisher) -> str:
    payload = last_event_payload(publisher, EventType.OTP_REQUESTED)
    return payload["otp_code"]


async def register_user(
    client: AsyncClient,
    payload: dict[str, str],
) -> dict[str, object]:
    response = await client.post(REGISTER_URL, json=payload)
    assert response.status_code == 201
    return response.json()


async def verify_email(client: AsyncClient, token: str) -> None:
    response = await client.post(VERIFY_EMAIL_URL, json={"token": token})
    assert response.status_code == 200
    assert response.json() is True


async def register_and_verify(
    client: AsyncClient,
    publisher: RecordingEventPublisher,
    payload: dict[str, str],
) -> dict[str, object]:
    user = await register_user(client, payload)
    verification = last_event_payload(publisher, EventType.USER_REGISTERED)
    await verify_email(client, verification["verification_token"])
    return user


async def login_and_confirm_otp(
    client: AsyncClient,
    publisher: RecordingEventPublisher,
    email: str,
    password: str,
) -> None:
    login_response = await client.post(
        LOGIN_URL,
        json={"email": email, "password": password},
    )
    assert login_response.status_code == 200
    assert login_response.cookies.get("access_token") is not None

    check_code_response = await client.post(
        CHECK_CODE_URL,
        json={"otp_code": last_otp_code(publisher)},
    )
    assert check_code_response.status_code == 200
    assert check_code_response.json() == {"message": "Login success"}


async def register_verify_and_login(
    client: AsyncClient,
    publisher: RecordingEventPublisher,
    payload: dict[str, str],
) -> dict[str, object]:
    user = await register_and_verify(client, publisher, payload)
    await login_and_confirm_otp(
        client,
        publisher,
        payload["email"],
        payload["password"],
    )
    return user
