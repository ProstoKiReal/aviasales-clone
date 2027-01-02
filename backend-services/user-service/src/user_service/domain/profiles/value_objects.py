from dataclasses import dataclass

from user_service.domain.profiles.errors import (
    AvatarTooLargeError,
    EmptyAvatarError,
    InvalidAvatarContentError,
    UnsupportedAvatarContentTypeError,
)

MAX_AVATAR_SIZE_BYTES = 5 * 1024 * 1024

ALLOWED_AVATAR_CONTENT_TYPES: dict[str, str] = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}


def _detect_image_type(content: bytes) -> str | None:
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "image/webp"
    return None


@dataclass(frozen=True)
class AvatarImage:
    content: bytes
    content_type: str | None = None
    max_size_bytes: int = MAX_AVATAR_SIZE_BYTES

    def __post_init__(self) -> None:
        if not self.content:
            raise EmptyAvatarError()
        if len(self.content) > self.max_size_bytes:
            raise AvatarTooLargeError(self.max_size_bytes)

        declared = self._normalize_content_type(self.content_type)
        if declared is not None and declared not in ALLOWED_AVATAR_CONTENT_TYPES:
            raise UnsupportedAvatarContentTypeError(declared)

        detected = _detect_image_type(self.content)
        if detected is None:
            raise InvalidAvatarContentError()
        if declared is not None and declared != detected:
            raise InvalidAvatarContentError()

        object.__setattr__(self, "content_type", detected)

    @property
    def extension(self) -> str:
        assert self.content_type is not None
        return ALLOWED_AVATAR_CONTENT_TYPES[self.content_type]

    @staticmethod
    def _normalize_content_type(content_type: str | None) -> str | None:
        if content_type is None:
            return None
        normalized = content_type.split(";", maxsplit=1)[0].strip().lower()
        if normalized in ("", "application/octet-stream"):
            return None
        return normalized
