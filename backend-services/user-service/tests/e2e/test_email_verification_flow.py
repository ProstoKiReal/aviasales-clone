from tests.e2e.helpers import (
    ME_URL,
    RESEND_VERIFICATION_URL,
    VERIFY_EMAIL_URL,
    event_payloads,
    last_event_payload,
    login_and_confirm_otp,
    register_and_verify,
    user_payload,
    verify_email,
)
from user_service.application.events import EventType


async def test_email_change_requires_new_verification(client, event_publisher):
    payload = user_payload()
    original_user = await register_and_verify(client, event_publisher, payload)
    await login_and_confirm_otp(
        client,
        event_publisher,
        payload["email"],
        payload["password"],
    )

    initial_verification = event_payloads(
        event_publisher,
        EventType.USER_REGISTERED,
    )[0]
    old_token = initial_verification["verification_token"]

    me_before = await client.get(ME_URL)
    assert me_before.status_code == 200
    assert me_before.json()["email_verified"] is True

    # Changing email resets verification but does not send a letter automatically.
    change_email = await client.put(
        ME_URL,
        json={"email": "new@example.com"},
    )
    assert change_email.status_code == 200
    assert change_email.json()["email"] == "new@example.com"
    assert change_email.json()["email_verified"] is False
    assert len(event_payloads(event_publisher, EventType.USER_REGISTERED)) == 1

    # The old verification link stops working after the change.
    old_verify = await client.post(
        VERIFY_EMAIL_URL,
        json={"token": old_token},
    )
    assert old_verify.status_code == 404

    # Resending the verification email rotates the token and targets the new address.
    resend_response = await client.post(RESEND_VERIFICATION_URL)
    assert resend_response.status_code == 200
    assert resend_response.json() is True

    verification_events = event_payloads(
        event_publisher,
        EventType.USER_REGISTERED,
    )
    assert len(verification_events) == 2
    new_verification = verification_events[-1]
    assert new_verification["user_id"] == original_user["id"]
    assert new_verification["email"] == "new@example.com"
    assert new_verification["verification_token"] != old_token

    await verify_email(client, new_verification["verification_token"])

    me_after = await client.get(ME_URL)
    assert me_after.status_code == 200
    assert me_after.json()["email"] == "new@example.com"
    assert me_after.json()["email_verified"] is True

    already_verified = await client.post(RESEND_VERIFICATION_URL)
    assert already_verified.status_code == 409

    # The new address is also reflected in the verification event helper.
    assert (
        last_event_payload(event_publisher, EventType.USER_REGISTERED)["email"] == "new@example.com"
    )
