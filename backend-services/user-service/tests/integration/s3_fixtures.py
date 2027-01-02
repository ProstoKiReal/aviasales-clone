from collections.abc import Generator

import pytest
import pytest_asyncio
from aiobotocore.session import get_session
from botocore.config import Config as BotoConfig
from botocore.exceptions import ClientError
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import LogMessageWaitStrategy

from user_service.config.s3 import S3Config
from user_service.infrastructure.storage import S3ObjectStorage


@pytest.fixture(scope="session")
def s3_container() -> Generator[DockerContainer]:
    container = (
        DockerContainer("chrislusf/seaweedfs:4.59")
        .with_exposed_ports(8333)
        .with_command(
            "server -dir=/data -s3 -s3.port=8333 -filer=true -volume.max=10",
        )
        .waiting_for(LogMessageWaitStrategy("Start Seaweed S3 API Server"))
    )
    with container as started_container:
        yield started_container


@pytest.fixture(scope="session")
def s3_endpoint(s3_container: DockerContainer) -> str:
    host = s3_container.get_container_host_ip()
    port = s3_container.get_exposed_port(8333)
    return f"http://{host}:{port}"


@pytest.fixture(scope="session")
async def s3_buckets(s3_endpoint: str) -> None:
    session = get_session()
    boto_config = BotoConfig(signature_version="s3v4", s3={"addressing_style": "path"})
    async with session.create_client(
        "s3",
        endpoint_url=s3_endpoint,
        region_name="us-east-1",
        aws_access_key_id="test",
        aws_secret_access_key="test",
        config=boto_config,
    ) as client:
        for bucket in ("user-profiles", "documents"):
            try:
                await client.create_bucket(Bucket=bucket)
            except ClientError as err:
                code = err.response.get("Error", {}).get("Code")
                if code not in ("BucketAlreadyOwnedByYou", "BucketAlreadyExists"):
                    raise


@pytest_asyncio.fixture
async def s3_config(s3_endpoint: str, s3_buckets: None) -> S3Config:
    return S3Config(
        ENDPOINT=s3_endpoint,
        PUBLIC_ENDPOINT=s3_endpoint,
        ACCESS_KEY="test",
        SECRET_KEY="test",
        REGION="us-east-1",
        PROFILES_BUCKET="user-profiles",
        DOCUMENTS_BUCKET="documents",
        PRESIGNED_URL_TTL_SECONDS=900,
    )


@pytest_asyncio.fixture
async def object_storage(s3_config: S3Config) -> S3ObjectStorage:
    return S3ObjectStorage(s3_config)
