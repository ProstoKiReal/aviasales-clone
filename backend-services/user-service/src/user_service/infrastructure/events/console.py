from typing import Any

from user_service.application.events import EventType
from user_service.application.ports.events import EventPublisher


class ConsoleEventPublisher(EventPublisher):
    async def publish(
        self,
        event: EventType,
        payload: dict[str, Any],
    ) -> None:
        print(f"[event] {event.value} payload={payload!r}")
