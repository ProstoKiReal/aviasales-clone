from user_service.application.events import EventType
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.ports.security import PasswordHasher
from user_service.application.usecases.users.dtos import RegisterUserCommand
from user_service.domain.users.entities import User
from user_service.domain.users.errors import EmailAlreadyExistsError
from user_service.domain.users.value_objects import Password


class RegisterUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        publisher: EventPublisher,
        password_hasher: PasswordHasher,
    ) -> None:
        self.tx_manager = tx_manager
        self.user_repository = user_repository
        self.publisher = publisher
        self.password_hasher = password_hasher

    async def __call__(self, command: RegisterUserCommand) -> User:
        existing_user = await self.user_repository.get_user_by_email(
            command.email,
        )
        if existing_user is not None:
            raise EmailAlreadyExistsError()

        password = Password(command.password)

        async with self.tx_manager:
            hashed_password = self.password_hasher.hash(password.value)
            user = self._to_user(command, hashed_password)
            user = await self.user_repository.create(user)
            await self._publish_user_registered(user)
            await self.tx_manager.commit()

        return user

    async def _publish_user_registered(self, user: User) -> None:
        await self.publisher.publish(
            event=EventType.USER_REGISTERED,
            payload=self._user_registered_payload(user),
        )

    @staticmethod
    def _user_registered_payload(user: User) -> dict[str, str]:
        return {
            "user_id": str(user.id),
            "email": user.email,
            "username": user.username,
            "verification_token": str(user.token),
        }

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
