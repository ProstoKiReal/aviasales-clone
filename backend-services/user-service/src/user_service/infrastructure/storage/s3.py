from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from aiobotocore.client import AioBaseClient
from aiobotocore.session import AioSession, get_session
from botocore.config import Config as BotoConfig
from botocore.exceptions import BotoCoreError, ClientError

from user_service.application.errors import ObjectStorageError
from user_service.application.ports.storage import ObjectStorage
from user_service.config.s3 import S3Config


class S3ObjectStorage(ObjectStorage):
    def __init__(self, config: S3Config) -> None:
        self.config = config
        self._session: AioSession = get_session()

    @asynccontextmanager
    async def _client(self, endpoint_url: str) -> AsyncGenerator[AioBaseClient]:
        boto_config = BotoConfig(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
        )
        async with self._session.create_client(
            "s3",
            endpoint_url=endpoint_url,
            region_name=self.config.REGION,
            aws_access_key_id=self.config.ACCESS_KEY,
            aws_secret_access_key=self.config.SECRET_KEY,
            config=boto_config,
        ) as client:
            yield client

    @property
    def _internal_endpoint(self) -> str:
        return self.config.ENDPOINT.rstrip("/")

    @property
    def _public_endpoint(self) -> str:
        endpoint = self.config.PUBLIC_ENDPOINT or self.config.ENDPOINT
        return endpoint.rstrip("/")

    async def upload(
        self,
        *,
        bucket: str,
        key: str,
        data: bytes,
        content_type: str,
    ) -> None:
        try:
            async with self._client(self._internal_endpoint) as client:
                await client.put_object(
                    Bucket=bucket,
                    Key=key,
                    Body=data,
                    ContentType=content_type,
                )
        except (BotoCoreError, ClientError) as err:
            raise ObjectStorageError() from err

    async def delete(
        self,
        *,
        bucket: str,
        key: str,
    ) -> None:
        try:
            async with self._client(self._internal_endpoint) as client:
                await client.delete_object(
                    Bucket=bucket,
                    Key=key,
                )
        except (BotoCoreError, ClientError) as err:
            raise ObjectStorageError() from err

    async def get_presigned_url(
        self,
        *,
        bucket: str,
        key: str,
        expires_in: int,
    ) -> str:
        try:
            async with self._client(self._public_endpoint) as client:
                return await client.generate_presigned_url(
                    "get_object",
                    Params={
                        "Bucket": bucket,
                        "Key": key,
                    },
                    ExpiresIn=expires_in,
                )
        except (BotoCoreError, ClientError) as err:
            raise ObjectStorageError() from err
