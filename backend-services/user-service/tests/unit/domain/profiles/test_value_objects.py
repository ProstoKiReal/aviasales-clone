import pytest

from user_service.domain.profiles.errors import (
    AvatarTooLargeError,
    EmptyAvatarError,
    InvalidAvatarContentError,
    UnsupportedAvatarContentTypeError,
)
from user_service.domain.profiles.value_objects import AvatarImage

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 32
WEBP = b"RIFF\x24\x00\x00\x00WEBP" + b"\x00" * 32


@pytest.mark.parametrize(
    ("content", "content_type", "detected_type", "extension"),
    [
        (PNG, "image/png", "image/png", "png"),
        (JPEG, "image/jpeg", "image/jpeg", "jpg"),
        (WEBP, "image/webp", "image/webp", "webp"),
        (PNG, None, "image/png", "png"),
        (PNG, "application/octet-stream", "image/png", "png"),
        (PNG, "IMAGE/PNG; charset=binary", "image/png", "png"),
    ],
)
def test_avatar_image_accepts_supported_formats(
    content: bytes,
    content_type: str | None,
    detected_type: str,
    extension: str,
):
    avatar = AvatarImage(content=content, content_type=content_type)

    assert avatar.content_type == detected_type
    assert avatar.extension == extension


def test_avatar_image_rejects_empty_content():
    with pytest.raises(EmptyAvatarError):
        AvatarImage(content=b"", content_type="image/png")


def test_avatar_image_rejects_too_large_content():
    with pytest.raises(AvatarTooLargeError):
        AvatarImage(content=PNG, content_type="image/png", max_size_bytes=4)


def test_avatar_image_rejects_unsupported_declared_type():
    with pytest.raises(UnsupportedAvatarContentTypeError):
        AvatarImage(content=PNG, content_type="image/gif")


def test_avatar_image_rejects_garbage_content():
    with pytest.raises(InvalidAvatarContentError):
        AvatarImage(content=b"not an image", content_type="image/png")


def test_avatar_image_rejects_mismatched_content_type():
    with pytest.raises(InvalidAvatarContentError):
        AvatarImage(content=PNG, content_type="image/jpeg")
