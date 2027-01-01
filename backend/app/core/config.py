"""Application settings, read from environment variables or a .env file."""
import datetime as dt
import os
from functools import lru_cache
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET = "dev-only-secret-change-me-dev-only-secret"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), env_ignore_empty=True, extra="ignore")

    environment: str = "development"
    database_url: str = "sqlite:///./placement.db"
    secret_key: str = DEV_SECRET
    session_days: int = 30
    group_size: int = 50
    signup_code: str = ""
    open_signup: bool = False  # let anyone create an account in production
    check_email_domain: bool = True  # refuse sign-ups from domains that cannot receive mail
    cookie_secure: bool | None = None
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    app_timezone: str = "Asia/Kolkata"
    default_start_date: dt.date | None = None  # None means the day the account is made
    static_dir: str = "static"

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def secure_cookies(self) -> bool:
        return self.is_production if self.cookie_secure is None else self.cookie_secure

    @property
    def sqlalchemy_url(self) -> str:
        url = self.database_url
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url

    def check(self) -> None:
        """Refuse to run in production with unsafe defaults."""
        if os.environ.get("VERCEL") and self.database_url.startswith("sqlite"):
            raise RuntimeError("Vercel has no persistent disk: set DATABASE_URL to a PostgreSQL database")
        if not self.is_production:
            return
        if self.secret_key == DEV_SECRET or len(self.secret_key) < 32:
            raise RuntimeError("SECRET_KEY must be a random value of at least 32 characters in production")
        if not self.signup_code and not self.open_signup:
            raise RuntimeError("Set SIGNUP_CODE, or OPEN_SIGNUP=true to let anyone register")


@lru_cache
def get_settings() -> Settings:
    return Settings()


def today() -> dt.date:
    """Today in the students' timezone, not the server's."""
    return dt.datetime.now(ZoneInfo(get_settings().app_timezone)).date()


def now() -> dt.datetime:
    """Naive local time in the app timezone; all timestamps are stored this way."""
    return dt.datetime.now(ZoneInfo(get_settings().app_timezone)).replace(tzinfo=None)
