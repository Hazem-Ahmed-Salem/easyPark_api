import bcrypt
from fastapi.security import OAuth2PasswordBearer

oauth2_password_bearer = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def hash(password: str) -> str:
    """Hash a plaintext with bcrypt + random salt."""
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(pwd_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    pwd_bytes = password.encode("utf-8")
    hashed_bytes = hashed_password.encode("utf-8")
    return bcrypt.checkpw(pwd_bytes, hashed_bytes)
