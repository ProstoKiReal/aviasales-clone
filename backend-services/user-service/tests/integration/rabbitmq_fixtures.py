from collections.abc import Generator

import pytest
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import LogMessageWaitStrategy


@pytest.fixture(scope="session")
def rabbitmq_container() -> Generator[DockerContainer, None, None]:
    container = (
        DockerContainer("rabbitmq:4.3-management-alpine")
        .with_exposed_ports(5672)
        .with_env("RABBITMQ_DEFAULT_USER", "rabbitmq")
        .with_env("RABBITMQ_DEFAULT_PASS", "rabbitmq")
        .with_env("RABBITMQ_DEFAULT_VHOST", "/")
        .waiting_for(LogMessageWaitStrategy("Server startup complete"))
    )
    with container as started_container:
        yield started_container


@pytest.fixture(scope="session")
def rabbitmq_url(rabbitmq_container: DockerContainer) -> str:
    host = rabbitmq_container.get_container_host_ip()
    port = rabbitmq_container.get_exposed_port(5672)
    return f"amqp://rabbitmq:rabbitmq@{host}:{port}/"
