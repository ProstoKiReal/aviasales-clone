import uuid

from dishka import Provider, Scope, provide
from fastapi import Request

from user_service.application.errors import TokenDecodeError
from user_service.application.ports.cache import TokenBlacklistRepository
from user_service.application.usecases.users.queries.get_user_by_id import (
    GetUserByIdUseCase,
)
from user_service.application.usecases.users.errors import (
    AuthenticatedUserNotFoundError,
    InvalidAuthenticationSchemeError,
    InvalidAuthorizationHeaderError,
    InvalidTokenError,
    InvalidTokenPayloadError,
    MissingTokenError,
)
from user_service.application.utils.jwt_utils import JWTUtils
from user_service.domain.users.entities import User


class AuthProvider(Provider):
    scope = Scope.REQUEST

    @provide
    async def get_current_user(
        self,
        get_user_by_id_use_case: GetUserByIdUseCase,
        jwt_utils: JWTUtils,
        token_blacklist_repository: TokenBlacklistRepository,
        request: Request,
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
            decoded_token = jwt_utils.decode_jwt(token)
        except TokenDecodeError as err:
            raise InvalidTokenError() from err

        if await token_blacklist_repository.contains(token):
            raise InvalidTokenError()

        try:
            user_id = uuid.UUID(str(decoded_token.get("sub")))
        except ValueError as err:
            raise InvalidTokenPayloadError() from err

        user = await get_user_by_id_use_case(user_id)
        if not user:
            raise AuthenticatedUserNotFoundError()

        return user
