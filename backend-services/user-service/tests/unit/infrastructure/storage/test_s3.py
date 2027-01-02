from contextlib import asynccontextmanager
from unittest.mock import AsyncMock

import pytest
from botocore.exceptions import ClientError

from user_service.application.errors import ObjectStorageError
from user_service.config.s3 import S3Config
from user_service.infrastructure.storage import S3ObjectStorage


def _make_config(**overrides) -> S3Config:
    values = {
        "ENDPOINT": "http://s3:8333/",
        "PUBLIC_ENDPOINT": "http://localhost:8333/",
        "ACCESS_KEY": "access",
        "SECRET_KEY": "secret",
        "REGION": "us-east-1",
        "PROFILES_BUCKET": "user-profiles",
        "DOCUMENTS_BUCKET": "documents",
        "PRESIGNED_URL_TTL_SECONDS": 900,
    }
    values.update(overrides)
    return S3Config(**values)


def _client_error(code: str = "InternalError") -> ClientError:
    return ClientError(
        {"Error": {"Code": code, "Message": "boom"}},
        "PutObject",
    )


def test_s3_storage_uses_config_endpoints():
    storage = S3ObjectStorage(_make_config())

    assert storage._internal_endpoint == "http://s3:8333"
    assert storage._public_endpoint == "http://localhost:8333"


def test_s3_storage_falls_back_to_internal_public_endpoint():
    storage = S3ObjectStorage(_make_config(PUBLIC_ENDPOINT=None))

    assert storage._public_endpoint == "http://s3:8333"


async def test_s3_storage_uploads_and_deletes_object(monkeypatch):
    client = AsyncMock()
    endpoints: list[str] = []

    @asynccontextmanager
    async def fake_client(endpoint: str):
        endpoints.append(endpoint)
        yield client

    storage = S3ObjectStorage(_make_config())
    monkeypatch.setattr(storage, "_client", fake_client)

    await storage.upload(
        bucket="user-profiles",
        key="avatars/1.png",
        data=b"data",
        content_type="image/png",
    )
    await storage.delete(bucket="user-profiles", key="avatars/1.png")

    client.put_object.assert_awaited_once_with(
        Bucket="user-profiles",
        Key="avatars/1.png",
        Body=b"data",
        ContentType="image/png",
    )
    client.delete_object.assert_awaited_once_with(
        Bucket="user-profiles",
        Key="avatars/1.png",
    )
    assert endpoints == ["http://s3:8333", "http://s3:8333"]


async def test_s3_storage_generates_presigned_url_with_public_endpoint(monkeypatch):
    client = AsyncMock()
    client.generate_presigned_url.return_value = "http://localhost:8333/signed"
    endpoints: list[str] = []

    @asynccontextmanager
    async def fake_client(endpoint: str):
        endpoints.append(endpoint)
        yield client

    storage = S3ObjectStorage(_make_config())
    monkeypatch.setattr(storage, "_client", fake_client)

    url = await storage.get_presigned_url(
        bucket="user-profiles",
        key="avatars/1.png",
        expires_in=300,
    )

    assert url == "http://localhost:8333/signed"
    client.generate_presigned_url.assert_awaited_once_with(
        "get_object",
        Params={"Bucket": "user-profiles", "Key": "avatars/1.png"},
        ExpiresIn=300,
    )
    assert endpoints == ["http://localhost:8333"]


async def test_s3_storage_wraps_upload_errors(monkeypatch):
    client = AsyncMock()
    client.put_object.side_effect = _client_error()

    @asynccontextmanager
    async def fake_client(_endpoint: str):
        yield client

    storage = S3ObjectStorage(_make_config())
    monkeypatch.setattr(storage, "_client", fake_client)

    with pytest.raises(ObjectStorageError):
        await storage.upload(
            bucket="user-profiles",
            key="key",
            data=b"data",
            content_type="image/png",
        )


async def test_s3_storage_wraps_delete_and_presign_errors(monkeypatch):
    client = AsyncMock()
    client.delete_object.side_effect = _client_error()
    client.generate_presigned_url.side_effect = _client_error()

    @asynccontextmanager
    async def fake_client(_endpoint: str):
        yield client

    storage = S3ObjectStorage(_make_config())
    monkeypatch.setattr(storage, "_client", fake_client)

    with pytest.raises(ObjectStorageError):
        await storage.delete(bucket="user-profiles", key="key")
    with pytest.raises(ObjectStorageError):
        await storage.get_presigned_url(
            bucket="user-profiles",
            key="key",
            expires_in=300,
        )
