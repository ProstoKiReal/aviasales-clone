from user_service.application.usecases.profiles.dtos import (
    LocationSuggestionDTO,
    ProfileDTO,
    UpdateProfileCommand,
)
from user_service.presentation.http.v1.schemas import (
    LocationSuggestionResponse,
    ProfileResponse,
    ProfileUpdate,
)


def to_update_profile_command(payload: ProfileUpdate) -> UpdateProfileCommand:
    update_data = payload.model_dump(exclude_unset=True)
    for field_name in ("bio", "location"):
        if field_name in update_data and update_data[field_name] is None:
            update_data[field_name] = ""
    return UpdateProfileCommand(
        username=update_data.get("username"),
        bio=update_data.get("bio"),
        location=update_data.get("location"),
    )


def to_profile_response(profile: ProfileDTO) -> ProfileResponse:
    return ProfileResponse(
        user_id=profile.user_id,
        username=profile.username,
        bio=profile.bio,
        location=profile.location,
        avatar_url=profile.avatar_url,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


def to_location_suggestion_response(
    suggestion: LocationSuggestionDTO,
) -> LocationSuggestionResponse:
    return LocationSuggestionResponse(
        label=suggestion.label,
        name=suggestion.name,
        region=suggestion.region,
        country=suggestion.country,
        latitude=suggestion.latitude,
        longitude=suggestion.longitude,
    )


def to_location_suggestion_responses(
    suggestions: list[LocationSuggestionDTO],
) -> list[LocationSuggestionResponse]:
    return [to_location_suggestion_response(suggestion) for suggestion in suggestions]
