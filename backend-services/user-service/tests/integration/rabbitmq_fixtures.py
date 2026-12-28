from collections.abc import Generator
from urllib.parse import quote

import pytest
from testcontainers.community.rabbitmq import RabbitMqContainer


@pytest.fixture(scope="session")
def rabbitmq_container() -> Generator[RabbitMqContainer, None, None]:
    with RabbitMqContainer(
        "rabbitmq:4.3-management-alpine",
        username="rabbitmq",
        password="rabbitmq",
    ) as container:
        yield container


@pytest.fixture(scope="session")
def rabbitmq_url(rabbitmq_container: RabbitMqContainer) -> str:
    params = rabbitmq_container.get_connection_params()
    host = params.host
    port = params.port
    username = quote(params.credentials.username, safe="")
    password = quote(params.credentials.password, safe="")
    virtual_host = params.virtual_host
    if virtual_host == "/":
        vhost = ""
    else:
        vhost = quote(virtual_host.lstrip("/"), safe="")
    return f"amqp://{username}:{password}@{host}:{port}/{vhost}"
