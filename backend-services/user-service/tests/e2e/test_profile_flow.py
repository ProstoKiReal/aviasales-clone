import httpx

from tests.e2e.helpers import (
    ME_URL,
    event_payloads,
    register_verify_and_login,
    user_payload,
)
from user_service.application.events import EventType
from user_service.application.ports.geocoding import GeocodingResult

PROFILE_URL = "/api/v1/users/me/profile"
SUGGESTIONS_URL = "/api/v1/users/locations/suggestions"
AVATAR_URL = "/api/v1/users/me/avatar"

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
UPDATED_PNG = b"\x89PNG\r\n\x1a\n" + b"\x01" * 64
SAINT_PETERSBURG = GeocodingResult(
    label="Санкт-Петербург, Россия",
    name="Санкт-Петербург",
    region="Санкт-Петербург",
    country="Россия",
    latitude=59.9343,
    longitude=30.3351,
)


async def test_user_profile_full_lifecycle(client, event_publisher, geocoder):
    geocoder.search.return_value = [SAINT_PETERSBURG]
    payload = user_payload(username="profile-traveller", email="profile@example.com")
    user = await register_verify_and_login(client, event_publisher, payload)
    user_id = user["id"]

    default_profile = await client.get(PROFILE_URL)
    assert default_profile.status_code == 200
    assert default_profile.json() == {
        "user_id": user_id,
        "username": "profile-traveller",
        "bio": "",
        "location": None,
        "avatar_url": None,
        "created_at": default_profile.json()["created_at"],
        "updated_at": default_profile.json()["updated_at"],
    }

    suggestions = await client.get(
        SUGGESTIONS_URL,
        params={"query": "Санкт"},
    )
    assert suggestions.status_code == 200
    assert suggestions.json()[0]["label"] == "Санкт-Петербург, Россия"

    updated = await client.put(
        PROFILE_URL,
        json={
            "username": "profile-updated",
            "bio": "Путешествую по миру",
            "location": suggestions.json()[0]["label"],
        },
    )
    assert updated.status_code == 200
    updated_body = updated.json()
    assert updated_body["user_id"] == user_id
    assert updated_body["username"] == "profile-updated"
    assert updated_body["bio"] == "Путешествую по миру"
    assert updated_body["location"] == "Санкт-Петербург, Россия"

    me = await client.get(ME_URL)
    assert me.status_code == 200
    assert me.json()["username"] == "profile-updated"

    uploaded = await client.post(
        AVATAR_URL,
        files={"file": ("avatar.png", PNG, "image/png")},
    )
    assert uploaded.status_code == 200
    first_url = uploaded.json()["avatar_url"]
    assert first_url is not None

    async with httpx.AsyncClient() as http_client:
        image_response = await http_client.get(first_url)
    assert image_response.status_code == 200
    assert image_response.content == PNG

    replaced = await client.post(
        AVATAR_URL,
        files={"file": ("avatar.png", UPDATED_PNG, "image/png")},
    )
    assert replaced.status_code == 200
    second_url = replaced.json()["avatar_url"]
    assert second_url is not None
    assert second_url != first_url

    async with httpx.AsyncClient() as http_client:
        old_image_response = await http_client.get(first_url)
        new_image_response = await http_client.get(second_url)
    assert old_image_response.status_code == 404
    assert new_image_response.content == UPDATED_PNG

    deleted = await client.delete(AVATAR_URL)
    assert deleted.status_code == 200
    assert deleted.json()["avatar_url"] is None

    async with httpx.AsyncClient() as http_client:
        deleted_image_response = await http_client.get(second_url)
    assert deleted_image_response.status_code == 404

    profile_after_delete = await client.get(PROFILE_URL)
    assert profile_after_delete.json()["bio"] == "Путешествую по миру"
    assert profile_after_delete.json()["avatar_url"] is None

    assert len(event_payloads(event_publisher, EventType.USER_REGISTERED)) == 1
