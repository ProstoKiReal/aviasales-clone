import pytest

from user_service.domain.users.errors import (
    AdminWeakPasswordError,
    UserWeakPasswordError,
)
from user_service.domain.users.value_objects import Password, UserRole


@pytest.mark.parametrize(
    "value",
    ["Password1!", "StrongPass9!"],
)
def test_user_password_accepts_strong_password(value):
    password = Password(value)
    assert password.value == value


@pytest.mark.parametrize(
    "value",
    ["Short1!", "password1!", "Password!!", "Password12"],
)
def test_user_password_rejects_weak_password(value):
    with pytest.raises(UserWeakPasswordError):
        Password(value)


def test_admin_password_accepts_long_strong_password():
    password = Password("StrongAdmin1!", UserRole.ADMIN)
    assert password.value == "StrongAdmin1!"


def test_admin_password_rejects_short_password():
    with pytest.raises(AdminWeakPasswordError):
        Password("Password1!", UserRole.ADMIN)
