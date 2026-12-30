from tests.e2e.helpers import (
    CHECK_CODE_URL,
    LOGIN_URL,
    LOGOUT_URL,
    ME_URL,
    NEW_PASSWORD,
    REFRESH_URL,
    bearer,
    event_payloads,
    last_event_payload,
    last_otp_code,
    register_user,
    user_payload,
    verify_email,
)
from user_service.application.events import EventType


async def test_new_user_full_account_lifecycle(
    client,
    event_publisher,
    jwt_utils,
    token_blacklist,
):
    # 1. Registration creates an unverified user and publishes a verification event.
    payload = user_payload()
    user = await register_user(client, payload)
    user_id = user["id"]

    assert user["username"] == payload["username"]
    assert user["email"] == payload["email"]
    assert user["role"] == "user"
    assert user["email_verified"] is False
    assert "password_hash" not in user
    assert "token" not in user

    registration_events = event_payloads(
        event_publisher,
        EventType.USER_REGISTERED,
    )
    assert len(registration_events) == 1
    verification = registration_events[0]
    assert verification["user_id"] == user_id
    assert verification["email"] == payload["email"]
    assert verification["username"] == payload["username"]

    # 2. The link from the email confirms the account.
    await verify_email(client, verification["verification_token"])

    # 3. Password login sends an OTP and returns a short-lived OTP token.
    login_response = await client.post(
        LOGIN_URL,
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login_response.status_code == 200
    otp_token = login_response.json()["access_token"]
    assert login_response.cookies.get("access_token") == otp_token
    assert login_response.cookies.get("refresh_token") is None
    assert jwt_utils.decode_jwt(otp_token)["token_type"] == "otp"

    otp_payload = last_event_payload(event_publisher, EventType.OTP_REQUESTED)
    assert otp_payload["user_id"] == user_id
    assert otp_payload["email"] == payload["email"]

    # 4. OTP confirmation opens the session with access and refresh cookies.
    check_response = await client.post(
        CHECK_CODE_URL,
        json={"otp_code": otp_payload["otp_code"]},
    )
    assert check_response.status_code == 200
    assert check_response.json() == {"message": "Login success"}

    access_token = check_response.cookies.get("access_token")
    refresh_token = check_response.cookies.get("refresh_token")
    assert access_token is not None
    assert refresh_token is not None
    assert jwt_utils.decode_jwt(access_token)["sub"] == user_id
    assert jwt_utils.decode_jwt(refresh_token)["sub"] == user_id

    # 5. The authenticated profile is available and editable.
    me_response = await client.get(ME_URL)
    assert me_response.status_code == 200
    assert me_response.json()["email"] == payload["email"]
    assert me_response.json()["email_verified"] is True

    update_username = await client.put(
        ME_URL,
        json={"username": "traveller updated"},
    )
    assert update_username.status_code == 200
    assert update_username.json()["username"] == "traveller updated"

    update_password = await client.put(
        ME_URL,
        json={"password": NEW_PASSWORD},
    )
    assert update_password.status_code == 200

    # 6. Logout revokes the active tokens and clears the cookies.
    logout_response = await client.post(LOGOUT_URL)
    assert logout_response.status_code == 200
    assert logout_response.json() == {"message": "Logout success"}
    assert access_token in token_blacklist.tokens
    assert refresh_token in token_blacklist.tokens

    client.cookies.clear()
    me_after_logout = await client.get(ME_URL, headers=bearer(access_token))
    assert me_after_logout.status_code == 401

    client.cookies.set("refresh_token", refresh_token)
    refresh_after_logout = await client.post(REFRESH_URL)
    assert refresh_after_logout.status_code == 401
    client.cookies.clear()

    # 7. The old password is no longer accepted, the new one works end-to-end.
    old_password_login = await client.post(
        LOGIN_URL,
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert old_password_login.status_code == 401

    new_password_login = await client.post(
        LOGIN_URL,
        json={"email": payload["email"], "password": NEW_PASSWORD},
    )
    assert new_password_login.status_code == 200
    check_after_password_change = await client.post(
        CHECK_CODE_URL,
        json={"otp_code": last_otp_code(event_publisher)},
    )
    assert check_after_password_change.status_code == 200

    me_after_relogin = await client.get(ME_URL)
    assert me_after_relogin.status_code == 200
    assert me_after_relogin.json()["username"] == "traveller updated"
    assert me_after_relogin.json()["email_verified"] is True
