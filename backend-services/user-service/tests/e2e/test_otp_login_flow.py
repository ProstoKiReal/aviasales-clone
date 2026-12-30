from tests.e2e.helpers import (
    CHECK_CODE_URL,
    LOGIN_URL,
    ME_URL,
    RESEND_OTP_URL,
    event_payloads,
    last_otp_code,
    register_and_verify,
    user_payload,
)
from user_service.application.events import EventType


async def test_otp_login_rejects_wrong_code_and_supports_resend(
    client,
    event_publisher,
    jwt_utils,
):
    payload = user_payload()
    await register_and_verify(client, event_publisher, payload)

    login_response = await client.post(
        LOGIN_URL,
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login_response.status_code == 200
    otp_token = login_response.json()["access_token"]
    assert jwt_utils.decode_jwt(otp_token)["token_type"] == "otp"

    # The OTP-pending token cannot access protected endpoints yet.
    me_pending = await client.get(ME_URL)
    assert me_pending.status_code == 401

    # Resending OTP works for the pending OTP user and publishes a new code.
    resend_response = await client.post(RESEND_OTP_URL)
    assert resend_response.status_code == 200
    assert resend_response.json() is True
    assert len(event_payloads(event_publisher, EventType.OTP_REQUESTED)) == 2

    valid_code = last_otp_code(event_publisher)
    invalid_code = "000000" if valid_code != "000000" else "111111"

    wrong_code_response = await client.post(
        CHECK_CODE_URL,
        json={"otp_code": invalid_code},
    )
    assert wrong_code_response.status_code == 403
    assert wrong_code_response.headers.get_list("set-cookie") == []
    assert wrong_code_response.cookies.get("refresh_token") is None

    # A failed OTP attempt does not open the session.
    me_still_pending = await client.get(ME_URL)
    assert me_still_pending.status_code == 401

    # The fresh code completes the login.
    check_response = await client.post(
        CHECK_CODE_URL,
        json={"otp_code": valid_code},
    )
    assert check_response.status_code == 200
    assert check_response.cookies.get("access_token") is not None
    assert check_response.cookies.get("refresh_token") is not None

    me_response = await client.get(ME_URL)
    assert me_response.status_code == 200
    assert me_response.json()["email"] == payload["email"]
