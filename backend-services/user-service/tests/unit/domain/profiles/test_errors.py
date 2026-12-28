import pytest

from user_service.domain.profiles.errors import BaseProfileDomainError


def test_base_profile_domain_error():
    with pytest.raises(BaseProfileDomainError, match="profile error"):
        raise BaseProfileDomainError("profile error")
