import uuid

from dishka import Provider, Scope, provide
from fastapi import Request
from jwt import InvalidTokenError as JWTInvalidTokenError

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
        except JWTInvalidTokenError as err:
            raise InvalidTokenError() from err

        try:
            user_id = uuid.UUID(str(decoded_token.get("sub")))
        except ValueError as err:
            raise InvalidTokenPayloadError() from err

        user = await get_user_by_id_use_case(user_id)
        if not user:
            raise AuthenticatedUserNotFoundError()

        return user
