import os
from binascii import hexlify
from logging import CRITICAL, DEBUG, ERROR, INFO, WARNING, Formatter

from databases import DatabaseURL
from pydantic_settings import BaseSettings
from pydantic.networks import EmailStr
from typing import Optional


class Settings(BaseSettings):
    APP_NAME: str
    BACKEND_CORS_ORIGINS: list[str] = [
        "http://localhost",
        "https://localhost",
        "http://localhost:8000",
        "https://localhost:8000",
        "http://localhost:5173",
        "https://localhost:5173"
    ]

    JWT_TOKEN_PREFIX: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    VERIFY_ACCOUNT_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 3  # 3 days
    RESET_PASSWORD_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 1  # 1 day
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    SECRET_KEY: bytes | None = None
    ALGORITHM: str
    SQL_DRIVER: str
    SQL_HOST: str
    SQL_PORT: int
    SQL_USER: str
    SQL_PASSWORD: str
    SQL_DATABASE: str
    SQL_URL: DatabaseURL | None = None
    SQL_MIN_SIZE: int
    SQL_MAX_SIZE: int
    MAIL_SERVER: Optional[str] = None
    MAIL_PORT: Optional[int] = None
    MAIL_USER: Optional[str] = None
    MAIL_PASSWORD: Optional[str] = None
    MAIL_SENDER: Optional[EmailStr] = None
    EMAIL_TEMPLATES_DIR: str = "app/email-templates/build"
    AWS_ACCESS_KEY: Optional[str] = None
    AWS_SECRET_KEY: Optional[str] = None
    AWS_SESSION_TOKEN: Optional[str] = None
    AWS_REGION: Optional[str] = None
    AWS_BUCKET_NAME: Optional[str] = None


    def __init__(self, **values: any):
        super().__init__(**values)
        if not self.SECRET_KEY:
            # self.SECRET_KEY = hexlify(os.urandom(32))
            self.SECRET_KEY = hexlify(b'supersecret')
        self.SQL_URL = DatabaseURL(
            f"{self.SQL_DRIVER}://{self.SQL_USER}:{self.SQL_PASSWORD}@{self.SQL_HOST}:"
            f"{self.SQL_PORT}/{self.SQL_DATABASE}"
        )


settings: Settings = Settings(
    _env_file=os.path.join(os.path.dirname(__file__), "../../env", ".env"),
    _env_file_encoding="utf-8",
)


class CustomFormatter(Formatter):
    """Logging Formatter to add colors and count warning / errors"""

    blue: str = "\033[94m"
    grey: str = "\x1b[38;1m"
    green: str = "\x1b[32;1m"
    yellow: str = "\x1b[33;1m"
    red: str = "\x1b[31;1m"
    bold_red: str = "\x1b[31;1m"
    reset: str = "\x1b[0m"
    format: str = (
        "%(levelname)s: "
        "%(asctime)s [%(threadName)s] - %(message)s (%(filename)s:%(lineno)d)"
    )

    FORMATS = {
        DEBUG: blue + format + reset,
        INFO: green + format + reset,
        WARNING: yellow + format + reset,
        ERROR: red + format + reset,
        CRITICAL: bold_red + format + reset,
    }

    def format(self, record) -> str:
        log_fmt: str = self.FORMATS.get(record.levelno)
        formatter: Formatter = Formatter(log_fmt)
        return formatter.format(record)
