from typing import Annotated

from dishka.integrations.fastapi import FromDishka
from fastapi import File, Query, UploadFile, status
from fastapi_error_map import ErrorAwareRouter

from user_service.application.usecases.profiles.delete_avatar import (
    DeleteAvatarUseCase,
)
from user_service.application.usecases.profiles.get_profile import GetProfileUseCase
from user_service.application.usecases.profiles.search_locations import (
    SearchLocationsUseCase,
)
from user_service.application.usecases.profiles.update_profile import (
    UpdateProfileUseCase,
)
from user_service.application.usecases.profiles.upload_avatar import (
    UploadAvatarUseCase,
)
from user_service.domain.profiles.value_objects import MAX_AVATAR_SIZE_BYTES
from user_service.domain.users.entities import User
from user_service.presentation.http.routing import ErrorAwareDishkaRoute
from user_service.presentation.http.v1.errors import (
    AVATAR_ERROR_MAP,
    LOCATION_SUGGESTIONS_ERROR_MAP,
    PROFILE_ERROR_MAP,
    UPDATE_PROFILE_ERROR_MAP,
)
from user_service.presentation.http.v1.mappers import (
    to_location_suggestion_responses,
    to_profile_response,
    to_update_profile_command,
)
from user_service.presentation.http.v1.schemas import (
    LocationSuggestionResponse,
    ProfileResponse,
    ProfileUpdate,
)

router = ErrorAwareRouter(
    prefix="/users",
    tags=["Profile"],
    route_class=ErrorAwareDishkaRoute,
)


@router.get(
    "/me/profile",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    error_map=PROFILE_ERROR_MAP,
)
async def get_profile(
    usecase: FromDishka[GetProfileUseCase],
    current_user: FromDishka[User],
) -> ProfileResponse:
    profile = await usecase(current_user)
    return to_profile_response(profile)


@router.put(
    "/me/profile",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    error_map=UPDATE_PROFILE_ERROR_MAP,
)
async def update_profile(
    payload: ProfileUpdate,
    usecase: FromDishka[UpdateProfileUseCase],
    current_user: FromDishka[User],
) -> ProfileResponse:
    profile = await usecase(
        current_user,
        to_update_profile_command(payload),
    )
    return to_profile_response(profile)


@router.post(
    "/me/avatar",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    error_map=AVATAR_ERROR_MAP,
)
async def upload_avatar(
    usecase: FromDishka[UploadAvatarUseCase],
    current_user: FromDishka[User],
    file: Annotated[UploadFile, File()],
) -> ProfileResponse:
    content = await file.read(MAX_AVATAR_SIZE_BYTES + 1)
    profile = await usecase(
        current_user,
        content,
        file.content_type,
    )
    return to_profile_response(profile)


@router.delete(
    "/me/avatar",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    error_map=AVATAR_ERROR_MAP,
)
async def delete_avatar(
    usecase: FromDishka[DeleteAvatarUseCase],
    current_user: FromDishka[User],
) -> ProfileResponse:
    profile = await usecase(current_user)
    return to_profile_response(profile)


@router.get(
    "/locations/suggestions",
    response_model=list[LocationSuggestionResponse],
    status_code=status.HTTP_200_OK,
    error_map=LOCATION_SUGGESTIONS_ERROR_MAP,
)
async def search_locations(
    usecase: FromDishka[SearchLocationsUseCase],
    _: FromDishka[User],
    query: Annotated[str, Query(min_length=2, max_length=100)],
    limit: Annotated[int, Query(ge=1, le=10)] = 5,
) -> list[LocationSuggestionResponse]:
    suggestions = await usecase(query, limit)
    return to_location_suggestion_responses(suggestions)
