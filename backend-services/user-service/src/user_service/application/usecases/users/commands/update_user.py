from user_service.application.permissions import require_roles
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.common import _to_user_response
from user_service.application.utils.jwt_utils import JWTUtils
from user_service.domain.users.value_objects import UserRole
from user_service.presentation.http.v1.schemas.user import UserResponse, UserUpdate


class UpdateUserUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        jwt_utils: JWTUtils,
    ):
        self.tx_manager = tx_manager
        self.user_repository = user_repository
        self.jwt_utils = jwt_utils

    @require_roles([UserRole.ADMIN])
    async def __call__(
        self,
        user_id: int,
        user_update: UserUpdate,
        user: UserResponse,
    ) -> UserResponse:
        update_data = user_update.model_dump(exclude_unset=True)
        if "password" in update_data and update_data["password"]:
            update_data["password"] = self.jwt_utils.hash_password(
                update_data["password"],
            )

        async with self.tx_manager:
            updated = await self.user_repository.update(
                user_id,
                UserUpdate(**update_data),
            )
            if not updated:
                raise LookupError("User not found")
            await self.tx_manager.commit()

        return _to_user_response(updated)
