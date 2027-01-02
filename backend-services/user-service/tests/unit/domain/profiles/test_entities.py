import uuid

import pytest

from user_service.domain.profiles.entities import (
    MAX_BIO_LENGTH,
    MAX_LOCATION_LENGTH,
    Profile,
)
from user_service.domain.profiles.errors import BioTooLongError, LocationTooLongError


def test_profile_defaults():
    user_id = uuid.uuid4()
    profile = Profile(user_id=user_id)

    assert profile.user_id == user_id
    assert profile.bio == ""
    assert profile.location is None
    assert profile.avatar_key is None


def test_profile_rejects_too_long_bio():
    with pytest.raises(BioTooLongError):
        Profile(user_id=uuid.uuid4(), bio="x" * (MAX_BIO_LENGTH + 1))


def test_profile_rejects_too_long_location():
    with pytest.raises(LocationTooLongError):
        Profile(user_id=uuid.uuid4(), location="x" * (MAX_LOCATION_LENGTH + 1))


def test_profile_changes_fields_and_touch_timestamp(monkeypatch):
    profile = Profile(user_id=uuid.uuid4())
    old_updated_at = profile.updated_at

    profile.change_bio("Traveller")
    profile.change_location("Moscow")

    assert profile.bio == "Traveller"
    assert profile.location == "Moscow"
    assert profile.updated_at >= old_updated_at


def test_profile_change_methods_skip_unchanged_values(monkeypatch):
    profile = Profile(user_id=uuid.uuid4(), bio="bio", location="city", avatar_key="key")
    old_updated_at = profile.updated_at

    profile.change_bio("bio")
    profile.change_location("city")
    profile.set_avatar("key")

    assert profile.updated_at == old_updated_at


def test_profile_avatar_set_and_remove():
    profile = Profile(user_id=uuid.uuid4())

    profile.set_avatar("avatars/1/a.png")
    assert profile.avatar_key == "avatars/1/a.png"

    profile.remove_avatar()
    assert profile.avatar_key is None

    old_updated_at = profile.updated_at
    profile.remove_avatar()
    assert profile.updated_at == old_updated_at


def test_profile_change_bio_validates_length():
    profile = Profile(user_id=uuid.uuid4())

    with pytest.raises(BioTooLongError):
        profile.change_bio("x" * (MAX_BIO_LENGTH + 1))


def test_profile_change_location_validates_length():
    profile = Profile(user_id=uuid.uuid4())

    with pytest.raises(LocationTooLongError):
        profile.change_location("x" * (MAX_LOCATION_LENGTH + 1))
