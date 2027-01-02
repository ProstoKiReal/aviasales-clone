import uuid
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from user_service.presentation.http.v1.schemas import (
    LocationSuggestionResponse,
    ProfileResponse,
    ProfileUpdate,
)


def test_profile_update_trims_fields():
    schema = ProfileUpdate(
        username="  traveller  ",
        bio="  about me  ",
        location="  Moscow  ",
    )

    assert schema.username == "traveller"
    assert schema.bio == "about me"
    assert schema.location == "Moscow"


def test_profile_update_normalizes_empty_location_to_empty_string():
    schema = ProfileUpdate(location="   ")

    assert schema.location == ""


def test_profile_update_allows_partial_and_null_values():
    schema = ProfileUpdate(location=None)

    assert schema.username is None
    assert schema.bio is None
    assert schema.location is None
    assert schema.model_dump(exclude_unset=True) == {"location": None}


def test_profile_update_rejects_empty_username():
    with pytest.raises(ValidationError):
        ProfileUpdate(username="   ")


def test_profile_update_rejects_too_long_fields():
    with pytest.raises(ValidationError):
        ProfileUpdate(bio="x" * 501)
    with pytest.raises(ValidationError):
        ProfileUpdate(location="x" * 101)


def test_profile_response_serializes_fields():
    now = datetime.now(UTC)
    response = ProfileResponse(
        user_id=uuid.uuid4(),
        username="traveller",
        bio="bio",
        location="Moscow",
        avatar_url="https://s3.local/avatar.png",
        created_at=now,
        updated_at=now,
    )

    assert response.username == "traveller"
    assert response.avatar_url == "https://s3.local/avatar.png"


def test_location_suggestion_response_serializes_fields():
    response = LocationSuggestionResponse(
        label="Москва, Россия",
        name="Москва",
        region="Москва",
        country="Россия",
        latitude=55.7558,
        longitude=37.6173,
    )

    assert response.label == "Москва, Россия"
    assert response.latitude == 55.7558
