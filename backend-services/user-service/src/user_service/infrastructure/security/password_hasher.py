import bcrypt

from user_service.application.ports.security import PasswordHasher


class BcryptPasswordHasher(PasswordHasher):
    def hash(self, password: str) -> str:
        salt = bcrypt.gensalt()
        hashed_bytes = bcrypt.hashpw(password.encode(), salt)
        return hashed_bytes.decode("utf-8")

    def verify(self, password: str, password_hash: str) -> bool:
        return bcrypt.checkpw(
            password=password.encode(),
            hashed_password=password_hash.encode("utf-8"),
        )
