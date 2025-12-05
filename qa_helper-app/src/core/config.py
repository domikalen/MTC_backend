from pathlib import Path
from typing import Optional

from pydantic import BaseModel, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class RunConfig(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8000


class ApiV1Prefix(BaseSettings):
    prefix: str = "/v1"
    users: str = "/users"


class ApiPrefix(BaseSettings):
    prefix: str = "/api"
    v1: ApiV1Prefix = ApiV1Prefix()


class DatabaseConfig(BaseModel):
    url: PostgresDsn
    echo: bool = False
    echo_pool: bool = False
    pool_size: int = 50
    max_overflow: int = 10

    naming_convention: dict[str, str] = {
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    }


class JWTConfig(BaseSettings):
    """
    JWT settings.

    secret_key is Optional so Alembic will not crash
    when .env is not loaded.
    """

    secret_key: Optional[str] = None
    algorithm: str = "HS256"
    access_token_expires_minutes: int = 60


class SuperAdminConfig(BaseSettings):
    email: str = "superadmin@example.com"
    username: str = "superadmin"
    first_name: str = "Super"
    last_name: str = "Admin"
    password: str = "change_me"


class MailConfig(BaseSettings):
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    username: str = "your_gmail_login@gmail.com"
    password: str = "your_app_password"
    use_tls: bool = True
    from_email: str = "no-reply@example.com"
    from_name: str = "QA Helper"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env.template", ".env"),
        case_sensitive=False,
        env_nested_delimiter="__",
        env_prefix="APP_CONFIG__",
    )

    run: RunConfig = RunConfig()
    api: ApiPrefix = ApiPrefix()
    db: DatabaseConfig
    jwt: JWTConfig = JWTConfig()
    superadmin: SuperAdminConfig = SuperAdminConfig()
    mail: MailConfig = MailConfig()


settings = Settings()

import os

# Do not require JWT secret when running alembic migrations
if not os.environ.get("ALEMBIC_RUN"):
    if settings.jwt.secret_key is None:
        raise RuntimeError(
            "JWT secret key is missing. Define APP_CONFIG__JWT__SECRET_KEY in .env"
        )
