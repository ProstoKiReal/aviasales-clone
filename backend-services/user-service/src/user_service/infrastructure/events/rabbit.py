from faststream.rabbit import RabbitBroker

from user_service.application.events import EventType
from user_service.application.ports.events import EventPublisher
from user_service.setup.config import RabbitMQConfig


class RabbitPublisher(EventPublisher):
    def __init__(self, config: RabbitMQConfig) -> None:
        self._url = config.URL

    async def publish(
        self,
        event: EventType,
        payload: dict[str, str],
    ) -> None:
        async with RabbitBroker(self._url) as broker:
            await broker.publish(payload, event.value, mandatory=False)
