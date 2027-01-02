from dishka import Provider, Scope, provide

from user_service.application.ports.cache import TokenBlacklistRepository
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import (
    ProfileRepository,
    UserRepository,
)
from user_service.application.ports.events import EventPublisher
from user_service.application.ports.geocoding import Geocoder
from user_service.application.ports.security import (
    OtpService,
    PasswordHasher,
    TokenService,
)
from user_service.application.ports.storage import ObjectStorage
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
from user_service.application.usecases.users.commands.login import LoginUseCase
from user_service.application.usecases.users.commands.logout import LogoutUseCase
from user_service.application.usecases.users.commands.register import RegisterUseCase
from user_service.application.usecases.users.commands.resend_otp import (
    ResendOtpUseCase,
)
from user_service.application.usecases.users.commands.resend_verification_email import (
    ResendVerificationEmailUseCase,
)
from user_service.application.usecases.users.commands.update_user import (
    UpdateUserUseCase,
)
from user_service.application.usecases.users.commands.verify_email import (
    VerifyEmailUseCase,
)
from user_service.application.usecases.users.queries.check_code import (
    CheckCodeUseCase,
)
from user_service.application.usecases.users.queries.check_token_blacklist import (
    CheckTokenBlacklistUseCase,
)
from user_service.application.usecases.users.queries.get_all_users import (
    GetAllUsersUseCase,
)
from user_service.application.usecases.users.queries.get_me import GetMeUseCase
from user_service.application.usecases.users.queries.get_user import GetUserUseCase
from user_service.application.usecases.users.queries.get_user_by_id import (
    GetUserByIdUseCase,
)
from user_service.application.usecases.users.queries.refresh_token import (
    RefreshTokenUseCase,
)
from user_service.application.usecases.users.queries.verify_token import (
    VerifyTokenUseCase,
)
from user_service.config import Config


class UseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_register_use_case(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        publisher: EventPublisher,
        password_hasher: PasswordHasher,
    ) -> RegisterUseCase:
        return RegisterUseCase(
            tx_manager,
            user_repository,
            publisher,
            password_hasher,
        )

    @provide
    def get_verify_email_use_case(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        config: Config,
    ) -> VerifyEmailUseCase:
        return VerifyEmailUseCase(
            tx_manager,
            user_repository,
            config.email.TOKEN_TTL_MINUTES,
        )

    @provide
    def get_check_code_use_case(
        self,
        user_repository: UserRepository,
        token_service: TokenService,
        otp_service: OtpService,
    ) -> CheckCodeUseCase:
        return CheckCodeUseCase(user_repository, token_service, otp_service)

    @provide
    def get_resend_otp_use_case(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        publisher: EventPublisher,
        otp_service: OtpService,
    ) -> ResendOtpUseCase:
        return ResendOtpUseCase(
            tx_manager,
            user_repository,
            publisher,
            otp_service,
        )

    @provide
    def get_resend_verification_email_use_case(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        publisher: EventPublisher,
    ) -> ResendVerificationEmailUseCase:
        return ResendVerificationEmailUseCase(
            tx_manager,
            user_repository,
            publisher,
        )

    @provide
    def get_login_use_case(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        publisher: EventPublisher,
        token_service: TokenService,
        otp_service: OtpService,
        password_hasher: PasswordHasher,
    ) -> LoginUseCase:
        return LoginUseCase(
            tx_manager,
            user_repository,
            publisher,
            token_service,
            otp_service,
            password_hasher,
        )

    @provide
    def get_update_user_use_case(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        password_hasher: PasswordHasher,
    ) -> UpdateUserUseCase:
        return UpdateUserUseCase(tx_manager, user_repository, password_hasher)

    @provide
    def get_me_use_case(self) -> GetMeUseCase:
        return GetMeUseCase()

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
        token_service: TokenService,
        token_blacklist_repository: TokenBlacklistRepository,
    ) -> RefreshTokenUseCase:
        return RefreshTokenUseCase(
            user_repository,
            token_service,
            token_blacklist_repository,
        )

    @provide
    def get_logout_use_case(
        self,
        token_service: TokenService,
        token_blacklist_repository: TokenBlacklistRepository,
    ) -> LogoutUseCase:
        return LogoutUseCase(token_service, token_blacklist_repository)

    @provide
    def get_check_token_blacklist_use_case(
        self,
        token_blacklist_repository: TokenBlacklistRepository,
    ) -> CheckTokenBlacklistUseCase:
        return CheckTokenBlacklistUseCase(token_blacklist_repository)

    @provide
    def get_verify_token_use_case(
        self,
        user_repository: UserRepository,
        token_service: TokenService,
    ) -> VerifyTokenUseCase:
        return VerifyTokenUseCase(user_repository, token_service)

    @provide
    def get_get_profile_use_case(
        self,
        profile_repository: ProfileRepository,
        storage: ObjectStorage,
        config: Config,
    ) -> GetProfileUseCase:
        return GetProfileUseCase(
            profile_repository,
            storage,
            config.s3.PROFILES_BUCKET,
            config.s3.PRESIGNED_URL_TTL_SECONDS,
        )

    @provide
    def get_update_profile_use_case(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        profile_repository: ProfileRepository,
        storage: ObjectStorage,
        geocoder: Geocoder,
        config: Config,
    ) -> UpdateProfileUseCase:
        return UpdateProfileUseCase(
            tx_manager,
            user_repository,
            profile_repository,
            storage,
            config.s3.PROFILES_BUCKET,
            config.s3.PRESIGNED_URL_TTL_SECONDS,
            geocoder,
        )

    @provide
    def get_search_locations_use_case(
        self,
        geocoder: Geocoder,
    ) -> SearchLocationsUseCase:
        return SearchLocationsUseCase(geocoder)

    @provide
    def get_upload_avatar_use_case(
        self,
        tx_manager: TXManager,
        profile_repository: ProfileRepository,
        storage: ObjectStorage,
        config: Config,
    ) -> UploadAvatarUseCase:
        return UploadAvatarUseCase(
            tx_manager,
            profile_repository,
            storage,
            config.s3.PROFILES_BUCKET,
            config.s3.PRESIGNED_URL_TTL_SECONDS,
        )

    @provide
    def get_delete_avatar_use_case(
        self,
        tx_manager: TXManager,
        profile_repository: ProfileRepository,
        storage: ObjectStorage,
        config: Config,
    ) -> DeleteAvatarUseCase:
        return DeleteAvatarUseCase(
            tx_manager,
            profile_repository,
            storage,
            config.s3.PROFILES_BUCKET,
            config.s3.PRESIGNED_URL_TTL_SECONDS,
        )
