from user_service.application.events import EventType
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.usecases.users.dtos import RegisterUserCommand
from user_service.application.utils.jwt_utils import JWTUtils
from user_service.domain.users.entities import User
from user_service.domain.users.errors import EmailAlreadyExistsError
from user_service.domain.users.value_objects import Password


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

    async def __call__(self, command: RegisterUserCommand) -> User:
        existing_user = await self.user_repository.get_user_by_email(
            command.email,
        )
        if existing_user is not None:
            raise EmailAlreadyExistsError()

        password = Password(command.password)

        async with self.tx_manager:
            hashed_password = self.jwt_utils.hash_password(password.value)
            user = self._to_user(command, hashed_password)
            user = await self.user_repository.create(user)
            await self.tx_manager.commit()

        await self.event_publisher.publish(
            EventType.USER_REGISTERED,
            {
                "user_id": str(user.id),
                "email": user.email,
                "username": user.username,
                "verification_token": str(user.token),
            },
        )

        return user

    @staticmethod
    def _to_user(
        command: RegisterUserCommand,
        hashed_password: str,
    ) -> User:
        return User(
            username=command.username,
            email=command.email,
            password_hash=hashed_password,
        )
