from dishka import Provider, Scope, provide

from user_service.application.utils.jwt_utils import JWTUtils
from user_service.application.utils.otp_utils import OTPUtils
from user_service.setup.config import Config


class UtilsProvider(Provider):
    scope = Scope.APP

    @provide
    def get_jwt_utils(self, config: Config) -> JWTUtils:
        return JWTUtils(config)

    @provide
    def get_otp_utils(self, config: Config) -> OTPUtils:
        return OTPUtils(config)
