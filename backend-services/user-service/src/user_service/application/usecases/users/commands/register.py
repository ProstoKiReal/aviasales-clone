from user_service.application.events import EventType
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.usecases.users.common import (
    _to_user_response,
    _validate_password,
)
from user_service.application.utils.jwt_utils import JWTUtils
from user_service.domain.users.value_objects import UserRole
from user_service.presentation.http.v1.schemas.user import UserCreate, UserResponse


class RegisterUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        event_publisher: EventPublisher,
        jwt_utils: JWTUtils,
    ):
        self.tx_manager = tx_manager
        self.user_repository = user_repository
        self.event_publisher = event_publisher
        self.jwt_utils = jwt_utils

    async def __call__(self, user_data: UserCreate) -> UserResponse:
        _validate_password(user_data.password, UserRole.USER)

        existing_user = await self.user_repository.get_user_by_email(
            user_data.email,
        )
        if existing_user is not None:
            raise ValueError("Email already exists")

        async with self.tx_manager:
            hashed_password = self.jwt_utils.hash_password(user_data.password)
            user_create_data = UserCreate(
                email=user_data.email,
                username=user_data.username,
                password=hashed_password,
            )
            user = await self.user_repository.create(user_create_data)
            await self.tx_manager.commit()

        await self.event_publisher.publish(
            EventType.USER_REGISTERED,
            {
                "user_id": user.id,
                "email": user.email,
                "username": user.username,
                "verification_token": str(user.token),
            },
        )

        return _to_user_response(user)
