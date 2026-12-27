PING_URL = "/api/v1/dev/ping"


async def test_ping_returns_pong(client):
    response = await client.get(PING_URL)

    assert response.status_code == 200
    assert response.json() == {"message": "pong"}
