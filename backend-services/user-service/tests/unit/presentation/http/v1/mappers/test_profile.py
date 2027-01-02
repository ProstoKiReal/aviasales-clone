import uuid
from datetime import UTC, datetime

from user_service.application.usecases.profiles.dtos import (
    LocationSuggestionDTO,
    ProfileDTO,
)
from user_service.presentation.http.v1.mappers import (
    to_location_suggestion_responses,
    to_profile_response,
    to_update_profile_command,
)
from user_service.presentation.http.v1.schemas import ProfileUpdate


def test_to_update_profile_command_uses_only_set_fields():
    command = to_update_profile_command(ProfileUpdate(bio="new bio"))

    assert command.username is None
    assert command.bio == "new bio"
    assert command.location is None


def test_to_profile_response():
    now = datetime.now(UTC)
    dto = ProfileDTO(
        user_id=uuid.uuid4(),
        username="traveller",
        bio="bio",
        location="Moscow",
        avatar_url="https://s3.local/avatar.png",
        created_at=now,
        updated_at=now,
    )

    response = to_profile_response(dto)

    assert response.user_id == dto.user_id
    assert response.username == dto.username
    assert response.bio == dto.bio
    assert response.location == dto.location
    assert response.avatar_url == dto.avatar_url
    assert response.created_at == now


def test_to_update_profile_command_converts_null_profile_fields_to_empty():
    command = to_update_profile_command(ProfileUpdate(location=None, bio=None))

    assert command.bio == ""
    assert command.location == ""


def test_to_location_suggestion_responses():
    suggestion = LocationSuggestionDTO(
        label="Москва, Россия",
        name="Москва",
        region="Москва",
        country="Россия",
        latitude=55.7558,
        longitude=37.6173,
    )

    responses = to_location_suggestion_responses([suggestion])

    assert len(responses) == 1
    assert responses[0].label == suggestion.label
    assert responses[0].latitude == suggestion.latitude
