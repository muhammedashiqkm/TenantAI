import os
import logging.config
from typing import List, Union
from pydantic import AnyHttpUrl, PostgresDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LOG_DIR = os.path.join(os.getcwd(), "logs")
UPLOAD_DIR = os.path.join(os.getcwd(), "uploads")
os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)


# Settings
class Settings(BaseSettings):
    """
    Global application configuration.
    Reads from environment variables and .env file.
    """
    
    PROJECT_NAME: str = "TENANTAI"
    API_V1_STR: str = "/api"
    ENVIRONMENT: str = "production"
    
    BACKEND_CORS_ORIGINS: List[Union[str, AnyHttpUrl]] = ["*"]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> Union[List[str], str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)
    
    
    SQLALCHEMY_DATABASE_URI: PostgresDsn

    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_HOURS: int = 1 

    GOOGLE_API_KEY: str
    OPENAI_API_KEY: str | None = None
    DEEPSEEK_API_KEY: str | None = None
    
    GOOGLE_EMBEDING_MODEL: str = "gemini-embedding-001"

    CELERY_BROKER_URL: str = "redis://redis:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/0"

    UPLOAD_FOLDER: str = UPLOAD_DIR
    LOG_FOLDER: str = LOG_DIR

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()

# Logging
LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        },
        "access": {
            "format": "%(asctime)s - %(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "default",
        },
        "file_app": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": os.path.join(settings.LOG_FOLDER, "app.log"),
            "maxBytes": 1024 * 1024 * 10,
            "backupCount": 5,
            "formatter": "default",
        },
        "file_error": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": os.path.join(settings.LOG_FOLDER, "error.log"),
            "maxBytes": 1024 * 1024 * 10,
            "backupCount": 5,
            "level": "ERROR",
            "formatter": "default",
        },
        "file_access": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": os.path.join(settings.LOG_FOLDER, "access.log"),
            "maxBytes": 1024 * 1024 * 10,
            "backupCount": 5,
            "formatter": "access",
        },
    },
    "loggers": {
        "uvicorn": {"handlers": ["console", "file_app"], "level": "INFO", "propagate": False},
        "uvicorn.error": {"handlers": ["console", "file_error"], "level": "INFO", "propagate": False},
        "uvicorn.access": {"handlers": ["console", "file_access"], "level": "INFO", "propagate": False},
        "app": {"handlers": ["console", "file_app", "file_error"], "level": "INFO", "propagate": False},
    },
}

logging.config.dictConfig(LOGGING_CONFIG)