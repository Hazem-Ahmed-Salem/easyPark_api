"""Application configuration via pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import EmailStr
import os


class Settings(BaseSettings):
    """Central configuration loaded from environment / .env file."""

    GOOGLE_CLIENT_ID: str = "794108788890-2pfnlk919c5fhnq3erlqebe2sqvi7gnc.apps.googleusercontent.com"
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Database ────────────────────────────────────────────────
    DATABASE_URL: str = os.getenv("DATABASE_URL")

    # ── JWT ─────────────────────────────────────────────────────
    JWT_SECRET_KEY: str = "change-me-in-production-use-a-256-bit-key"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 5
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = 10
    PASSWORD_RESET_OTP_EXPIRE_MINUTES: int = 10
    EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS: int = 24
    EMAIL_OTP_EXPIRY_MINUTES: int = 30
    

class EmailSettings(BaseSettings):
    MAIL_USERNAME: str   = "easyPark.parking.app@gmail.com"
    MAIL_PASSWORD: str   = "hjkn fcto zwuq odfq"
    MAIL_FROM: EmailStr  = "easyPark.parking.app@gmail.com"
    MAIL_PORT: int       = 587
    MAIL_SERVER: str     = "smtp.gmail.com"
    MAIL_FROM_NAME: str  = "EasyPark"
    MAIL_STARTTLS: bool  = True
    MAIL_SSL_TLS: bool   = False
    USE_CREDENTIALS:bool =True
    VALIDATE_CERTS:bool  =True

    class Config:
        env_file = ".env"



settings = Settings()
mail_settings = EmailSettings()
