import uuid

from dishka import Provider, Scope, provide
from fastapi import Request

from user_service.application.errors import TokenDecodeError
from user_service.application.ports.cache import TokenBlacklistRepository
from user_service.application.ports.security import TokenService
from user_service.application.usecases.users.dtos import OtpPendingUser
from user_service.application.usecases.users.errors import (
    AuthenticatedUserNotFoundError,
    InvalidAuthenticationSchemeError,
    InvalidAuthorizationHeaderError,
    InvalidTokenError,
    InvalidTokenPayloadError,
    MissingTokenError,
)
from user_service.application.usecases.users.queries.get_user_by_id import (
    GetUserByIdUseCase,
)
from user_service.domain.users.entities import User


class AuthProvider(Provider):
    scope = Scope.REQUEST

    async def _authenticate_request(
        self,
        request: Request,
        get_user_by_id_use_case: GetUserByIdUseCase,
        token_service: TokenService,
        token_blacklist_repository: TokenBlacklistRepository,
        allowed_token_types: set[str],
    ) -> User:
        authorization = request.headers.get("Authorization")

        if authorization:
            try:
                scheme, token = authorization.split()
                if scheme.lower() != "bearer":
                    raise InvalidAuthenticationSchemeError()
            except ValueError as err:
                raise InvalidAuthorizationHeaderError() from err
        else:
            token = request.cookies.get("access_token")

        if not token:
            raise MissingTokenError()

        try:
            decoded_token = token_service.decode_jwt(token)
        except TokenDecodeError as err:
            raise InvalidTokenError() from err

        if await token_blacklist_repository.contains(token):
            raise InvalidTokenError()

        if decoded_token.get("token_type") not in allowed_token_types:
            raise InvalidTokenError()

        try:
            user_id = uuid.UUID(str(decoded_token.get("sub")))
        except ValueError as err:
            raise InvalidTokenPayloadError() from err

        user = await get_user_by_id_use_case(user_id)
        if not user:
            raise AuthenticatedUserNotFoundError()

        return user

    @provide
    async def get_current_user(
        self,
        get_user_by_id_use_case: GetUserByIdUseCase,
        token_service: TokenService,
        token_blacklist_repository: TokenBlacklistRepository,
        request: Request,
    ) -> User:
        return await self._authenticate_request(
            request=request,
            get_user_by_id_use_case=get_user_by_id_use_case,
            token_service=token_service,
            token_blacklist_repository=token_blacklist_repository,
            allowed_token_types={"access"},
        )

    @provide
    async def get_otp_pending_user(
        self,
        get_user_by_id_use_case: GetUserByIdUseCase,
        token_service: TokenService,
        token_blacklist_repository: TokenBlacklistRepository,
        request: Request,
    ) -> OtpPendingUser:
        user = await self._authenticate_request(
            request=request,
            get_user_by_id_use_case=get_user_by_id_use_case,
            token_service=token_service,
            token_blacklist_repository=token_blacklist_repository,
            allowed_token_types={"otp", "access"},
        )
        return OtpPendingUser(user=user)
