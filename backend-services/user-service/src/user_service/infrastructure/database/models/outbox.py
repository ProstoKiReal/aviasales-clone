from faststream_outbox import make_outbox_table

from user_service.infrastructure.database.models.metadata import metadata

outbox_table = make_outbox_table(metadata, table_name="outbox")
