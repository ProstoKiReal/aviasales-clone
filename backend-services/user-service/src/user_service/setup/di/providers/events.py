from dishka import Provider, Scope, provide

from user_service.application.ports.events import EventPublisher
from user_service.infrastructure.events.rabbit import RabbitPublisher
from user_service.setup.config import Config


class EventPublisherProvider(Provider):
    scope = Scope.APP

    @provide
    def get_event_publisher(self, config: Config) -> EventPublisher:
        return RabbitPublisher(config.rabbitmq)
