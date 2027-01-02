import httpx
import pytest

from user_service.application.errors import ObjectStorageError
from user_service.application.ports.storage import ObjectStorage
from user_service.infrastructure.storage import S3ObjectStorage


async def test_s3_storage_roundtrip_with_presigned_url(
    object_storage: ObjectStorage,
    s3_config,
):
    key = "tests/roundtrip.txt"
    await object_storage.upload(
        bucket=s3_config.PROFILES_BUCKET,
        key=key,
        data=b"profile-data",
        content_type="text/plain",
    )

    url = await object_storage.get_presigned_url(
        bucket=s3_config.PROFILES_BUCKET,
        key=key,
        expires_in=120,
    )
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
    assert response.status_code == 200
    assert response.content == b"profile-data"

    await object_storage.delete(bucket=s3_config.PROFILES_BUCKET, key=key)
    async with httpx.AsyncClient() as client:
        deleted_response = await client.get(url)
    assert deleted_response.status_code == 404


async def test_s3_storage_separates_buckets(
    object_storage: ObjectStorage,
    s3_config,
):
    key = "tests/shared-key.txt"
    await object_storage.upload(
        bucket=s3_config.PROFILES_BUCKET,
        key=key,
        data=b"profile",
        content_type="text/plain",
    )
    await object_storage.upload(
        bucket=s3_config.DOCUMENTS_BUCKET,
        key=key,
        data=b"passport",
        content_type="text/plain",
    )

    profile_url = await object_storage.get_presigned_url(
        bucket=s3_config.PROFILES_BUCKET,
        key=key,
        expires_in=120,
    )
    document_url = await object_storage.get_presigned_url(
        bucket=s3_config.DOCUMENTS_BUCKET,
        key=key,
        expires_in=120,
    )
    async with httpx.AsyncClient() as client:
        profile_response = await client.get(profile_url)
        document_response = await client.get(document_url)

    assert profile_response.content == b"profile"
    assert document_response.content == b"passport"


async def test_s3_storage_wraps_unavailable_endpoint():
    from user_service.config.s3 import S3Config

    storage = S3ObjectStorage(
        S3Config(
            ENDPOINT="http://127.0.0.1:1",
            PUBLIC_ENDPOINT="http://127.0.0.1:1",
            ACCESS_KEY="test",
            SECRET_KEY="test",
            REGION="us-east-1",
            PROFILES_BUCKET="user-profiles",
            DOCUMENTS_BUCKET="documents",
            PRESIGNED_URL_TTL_SECONDS=900,
        ),
    )
    with pytest.raises(ObjectStorageError):
        await storage.upload(
            bucket="user-profiles",
            key="x",
            data=b"x",
            content_type="text/plain",
        )
