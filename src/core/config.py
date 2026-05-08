"""Application configuration via pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import EmailStr
from functools import lru_cache


class Settings(BaseSettings):
    """Central configuration loaded from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── OAuth ─────────────────────────────
    GOOGLE_CLIENT_ID: str

    # ── Database ──────────────────────────
    POSTGRES_HOST: str
    POSTGRES_PORT: int
    POSTGRES_DB: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    @property
    def DATABASE_URL(self) -> str :
        return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
    
    # ── Redis ───────────────────────────────
    REDIS_HOST: str
    REDIS_PORT: int
    
    # ── JWT ───────────────────────────────
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    REFRESH_TOKEN_EXPIRE_DAYS: int
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int
    PASSWORD_RESET_OTP_EXPIRE_MINUTES: int
    # EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS: int
    EMAIL_OTP_EXPIRY_SECONDS: int
    
    # ── Emails ───────────────────────────────
    MAIL_USERNAME: str   
    MAIL_PASSWORD: str   
    MAIL_FROM: EmailStr  
    MAIL_PORT: int       
    MAIL_SERVER: str     
    MAIL_FROM_NAME: str  
    MAIL_STARTTLS: bool  
    MAIL_SSL_TLS: bool   
    USE_CREDENTIALS:bool 
    VALIDATE_CERTS:bool 
    
    # ── OTP ───────────────────────────────
    EMAIL_OTP_COOLDOWN:int = 60
    VERIFY_OTP_MAX_ATTEMPTS:int = 5
    VERIFY_OTP_TTL:int = 60
    
    # ── AI Service ───────────────────────────────
    AI_SERVICE_URL: str = "http://ai-service:8080/ai/v1/"

@lru_cache
def get_settings():
    return Settings()


settings = get_settings()    


