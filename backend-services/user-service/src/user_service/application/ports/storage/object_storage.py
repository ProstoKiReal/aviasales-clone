from typing import Protocol


class ObjectStorage(Protocol):
    async def upload(
        self,
        *,
        bucket: str,
        key: str,
        data: bytes,
        content_type: str,
    ) -> None: ...

    async def delete(
        self,
        *,
        bucket: str,
        key: str,
    ) -> None: ...

    async def get_presigned_url(
        self,
        *,
        bucket: str,
        key: str,
        expires_in: int,
    ) -> str: ...
