from dishka import Provider, Scope, provide

from user_service.application.utils.jwt_utils import JWTUtils
from user_service.setup.config import Config


class JWTProvider(Provider):
    scope = Scope.APP

    @provide
    def get_jwt_utils(self, config: Config) -> JWTUtils:
        return JWTUtils(config)
