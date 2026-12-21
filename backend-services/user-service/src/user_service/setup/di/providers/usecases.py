from dishka import Provider, Scope, provide

from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.utils.jwt_utils import JWTUtils
from user_service.application.usecases import (
    CheckCodeUseCase,
    GetAllUsersUseCase,
    GetUserByIdUseCase,
    GetUserUseCase,
    LoginUseCase,
    RefreshTokenUseCase,
    RegisterUseCase,
    ResendOtpUseCase,
    UpdateUserUseCase,
    VerifyEmailUseCase,
    VerifyTokenUseCase,
)


class UseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_register_use_case(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        event_publisher: EventPublisher,
        jwt_utils: JWTUtils,
    ) -> RegisterUseCase:
        return RegisterUseCase(
            tx_manager,
            user_repository,
            event_publisher,
            jwt_utils,
        )

    @provide
    def get_verify_email_use_case(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
    ) -> VerifyEmailUseCase:
        return VerifyEmailUseCase(tx_manager, user_repository)

    @provide
    def get_check_code_use_case(
        self,
        user_repository: UserRepository,
        jwt_utils: JWTUtils,
    ) -> CheckCodeUseCase:
        return CheckCodeUseCase(user_repository, jwt_utils)

    @provide
    def get_resend_otp_use_case(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        event_publisher: EventPublisher,
    ) -> ResendOtpUseCase:
        return ResendOtpUseCase(tx_manager, user_repository, event_publisher)

    @provide
    def get_login_use_case(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        event_publisher: EventPublisher,
        jwt_utils: JWTUtils,
    ) -> LoginUseCase:
        return LoginUseCase(
            tx_manager,
            user_repository,
            event_publisher,
            jwt_utils,
        )

    @provide
    def get_update_user_use_case(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        jwt_utils: JWTUtils,
    ) -> UpdateUserUseCase:
        return UpdateUserUseCase(tx_manager, user_repository, jwt_utils)

    @provide
    def get_get_user_use_case(
        self,
        user_repository: UserRepository,
    ) -> GetUserUseCase:
        return GetUserUseCase(user_repository)

    @provide
    def get_get_user_by_id_use_case(
        self,
        user_repository: UserRepository,
    ) -> GetUserByIdUseCase:
        return GetUserByIdUseCase(user_repository)

    @provide
    def get_get_all_users_use_case(
        self,
        user_repository: UserRepository,
    ) -> GetAllUsersUseCase:
        return GetAllUsersUseCase(user_repository)

    @provide
    def get_refresh_token_use_case(
        self,
        user_repository: UserRepository,
        jwt_utils: JWTUtils,
    ) -> RefreshTokenUseCase:
        return RefreshTokenUseCase(user_repository, jwt_utils)

    @provide
    def get_verify_token_use_case(
        self,
        user_repository: UserRepository,
        jwt_utils: JWTUtils,
    ) -> VerifyTokenUseCase:
        return VerifyTokenUseCase(user_repository, jwt_utils)
