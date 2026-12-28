BLACKLIST_CHECK_URL = "/api/v1/users/internal/blacklist-check"


async def test_blacklist_check_returns_false_for_active_token(
    client,
):
    token = "active-token"

    response = await client.post(
        BLACKLIST_CHECK_URL,
        json={"token": token},
    )

    assert response.status_code == 200
    assert response.json() == {"blacklisted": False}


async def test_blacklist_check_returns_true_for_blacklisted_token(
    client,
    blacklist_token,
):
    token = "revoked-token"
    await blacklist_token(token)

    response = await client.post(
        BLACKLIST_CHECK_URL,
        json={"token": token},
    )

    assert response.status_code == 200
    assert response.json() == {"blacklisted": True}
