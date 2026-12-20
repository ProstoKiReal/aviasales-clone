from dishka import Provider, Scope, provide

from user_service.application.ports.events import EventPublisher
from user_service.infrastructure.events.console import ConsoleEventPublisher


class EventPublisherProvider(Provider):
    scope = Scope.APP

    @provide
    def get_event_publisher(self) -> EventPublisher:
        return ConsoleEventPublisher()
