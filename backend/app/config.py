from app.core.config import (
    SECRET_KEY,
    DATABASE_URL,
    ACCESS_TOKEN_EXPIRE_MINUTES
)


class Settings:
    SECRET_KEY = SECRET_KEY
    DATABASE_URL = DATABASE_URL
    ACCESS_TOKEN_EXPIRE_MINUTES = ACCESS_TOKEN_EXPIRE_MINUTES


settings = Settings()