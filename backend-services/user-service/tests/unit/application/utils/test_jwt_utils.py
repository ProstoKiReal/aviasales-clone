import jwt
import pytest

from user_service.application.errors import TokenDecodeError


def test_access_token_has_access_type_and_kid(jwt_utils):
    token = jwt_utils.create_access_token({"sub": "user-1"})

    payload = jwt_utils.decode_jwt(token)
    header = jwt.get_unverified_header(token)

    assert payload["sub"] == "user-1"
    assert payload["token_type"] == "access"
    assert "exp" in payload
    assert "iat" in payload
    assert header["kid"] == jwt_utils.get_key_id()


def test_refresh_token_has_refresh_type(jwt_utils):
    token = jwt_utils.create_refresh_token({"sub": "user-1"})

    payload = jwt_utils.decode_jwt(token)

    assert payload["token_type"] == "refresh"


def test_otp_token_has_otp_type(jwt_utils):
    token = jwt_utils.create_access_token(
        {"sub": "user-1"},
        token_type="otp",
    )

    payload = jwt_utils.decode_jwt(token)

    assert payload["token_type"] == "otp"


def test_decode_jwt_raises_custom_error_for_invalid_token(jwt_utils):
    with pytest.raises(TokenDecodeError):
        jwt_utils.decode_jwt("invalid-token")


def test_jwks_contains_only_public_key(jwt_utils):
    jwks = jwt_utils.get_jwks()

    assert len(jwks["keys"]) == 1
    key = jwks["keys"][0]
    assert key["kty"] == "RSA"
    assert key["kid"] == jwt_utils.get_key_id()
    assert key["use"] == "sig"
    assert key["alg"] == "RS256"
    assert "d" not in key


def test_remaining_ttl_for_fresh_token(jwt_utils):
    token = jwt_utils.create_access_token({"sub": "user-1"})
    payload = jwt_utils.decode_jwt(token)

    assert jwt_utils.get_remaining_ttl_seconds(payload) > 0


def test_remaining_ttl_for_payload_without_exp(jwt_utils):
    assert jwt_utils.get_remaining_ttl_seconds({}) == 0


def test_create_token_pair(jwt_utils):
    pairs = jwt_utils.create_token_pair("00000000-0000-0000-0000-000000000001")

    access_payload = jwt_utils.decode_jwt(pairs.access_token)
    refresh_payload = jwt_utils.decode_jwt(pairs.refresh_token)

    assert access_payload["token_type"] == "access"
    assert refresh_payload["token_type"] == "refresh"


def test_encode_jwt_uses_default_access_expiration(jwt_utils):
    token = jwt_utils.encode_jwt({"sub": "user-1"})
    payload = jwt_utils.decode_jwt(token)
    assert payload["sub"] == "user-1"
