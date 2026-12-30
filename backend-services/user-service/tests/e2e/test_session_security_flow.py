from tests.e2e.helpers import (
    LOGOUT_URL,
    ME_URL,
    REFRESH_URL,
    bearer,
    register_verify_and_login,
    user_payload,
)


async def test_refresh_rotation_and_logout_revoke_tokens(
    client,
    event_publisher,
    token_blacklist,
):
    await register_verify_and_login(client, event_publisher, user_payload())

    old_access = client.cookies.get("access_token")
    old_refresh = client.cookies.get("refresh_token")
    assert old_access is not None
    assert old_refresh is not None

    # Refresh rotates the pair and blacklists the old refresh token.
    first_refresh = await client.post(REFRESH_URL)
    assert first_refresh.status_code == 200
    new_access = first_refresh.cookies.get("access_token")
    new_refresh = first_refresh.cookies.get("refresh_token")
    assert new_access is not None
    assert new_refresh is not None
    assert old_refresh in token_blacklist.tokens

    # The old refresh token cannot be replayed.
    client.cookies.clear()
    client.cookies.set("refresh_token", old_refresh)
    replay_response = await client.post(REFRESH_URL)
    assert replay_response.status_code == 401

    # The rotated session works until logout.
    client.cookies.clear()
    client.cookies.set("access_token", new_access)
    client.cookies.set("refresh_token", new_refresh)

    me_before_logout = await client.get(ME_URL)
    assert me_before_logout.status_code == 200

    logout_response = await client.post(LOGOUT_URL)
    assert logout_response.status_code == 200
    assert new_access in token_blacklist.tokens
    assert new_refresh in token_blacklist.tokens

    # Both tokens issued by refresh are invalid after logout.
    client.cookies.clear()
    me_after_logout = await client.get(ME_URL, headers=bearer(new_access))
    assert me_after_logout.status_code == 401

    client.cookies.set("refresh_token", new_refresh)
    refresh_after_logout = await client.post(REFRESH_URL)
    assert refresh_after_logout.status_code == 401
