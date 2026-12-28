from types import SimpleNamespace

from fastapi import Response

from user_service.presentation.http.v1.helpers.cookie import (
    delete_cookies,
    get_access_token,
    get_refresh_token,
    set_token_cookies,
)


def _request(cookies=None, headers=None):
    return SimpleNamespace(
        cookies=cookies or {},
        headers=headers or {},
    )


def test_get_access_token_from_cookie():
    request = _request(cookies={"access_token": "cookie-token"})

    assert get_access_token(request) == "cookie-token"


def test_get_access_token_from_bearer_header():
    request = _request(headers={"Authorization": "Bearer header-token"})

    assert get_access_token(request) == "header-token"


def test_get_access_token_returns_none_for_invalid_header():
    request = _request(headers={"Authorization": "Basic token"})

    assert get_access_token(request) is None


def test_get_refresh_token_from_cookie():
    request = _request(
        cookies={"refresh_token": "refresh-token"},
    )

    assert get_refresh_token(request) == "refresh-token"


def test_set_and_delete_token_cookies():
    config = SimpleNamespace(
        app=SimpleNamespace(is_prod=False),
        auth_jwt=SimpleNamespace(
            ACCESS_TOKEN_EXPIRE_MINUTES=15,
            REFRESH_TOKEN_EXPIRE_DAYS=7,
        ),
    )
    response = Response()

    set_token_cookies(response, "access", "refresh", config)
    set_cookie_headers = response.headers.getlist("set-cookie")
    assert any(header.startswith("access_token=") for header in set_cookie_headers)
    assert any(header.startswith("refresh_token=") for header in set_cookie_headers)

    delete_response = Response()
    delete_cookies(delete_response)
    delete_headers = delete_response.headers.getlist("set-cookie")
    assert any(header.startswith("access_token=") for header in delete_headers)
    assert any(header.startswith("refresh_token=") for header in delete_headers)
