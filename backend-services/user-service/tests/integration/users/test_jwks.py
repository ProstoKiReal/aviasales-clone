import jwt

JWKS_URL = "/api/v1/users/.well-known/jwks.json"


async def test_jwks_returns_public_key(client, jwt_utils):
    token = jwt_utils.create_access_token({"sub": "test-user"})

    response = await client.get(JWKS_URL)

    assert response.status_code == 200
    body = response.json()
    assert len(body["keys"]) == 1

    key = body["keys"][0]
    assert key["kty"] == "RSA"
    assert key["use"] == "sig"
    assert key["alg"] == "RS256"
    assert "d" not in key

    token_header = jwt.get_unverified_header(token)
    assert token_header["kid"] == key["kid"]
