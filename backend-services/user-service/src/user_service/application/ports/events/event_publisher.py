from abc import ABC, abstractmethod

from user_service.application.events import EventType


class EventPublisher(ABC):
    @abstractmethod
    async def publish(
        self,
        event: EventType,
        payload: dict[str, str],
    ) -> None: ...
