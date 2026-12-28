from dishka import Provider, Scope, provide
from faststream_outbox import OutboxBroker
from sqlalchemy.ext.asyncio import AsyncSession

from user_service.application.ports.events import EventPublisher
from user_service.infrastructure.database.models.outbox import outbox_table
from user_service.infrastructure.outbox import OutboxEventPublisher


class EventPublisherProvider(Provider):
    scope = Scope.REQUEST

    @provide(scope=Scope.APP)
    def get_outbox_broker(self) -> OutboxBroker:
        return OutboxBroker(outbox_table=outbox_table)

    @provide
    def get_event_publisher(
        self,
        session: AsyncSession,
        outbox_broker: OutboxBroker,
    ) -> EventPublisher:
        return OutboxEventPublisher(outbox_broker, session)
