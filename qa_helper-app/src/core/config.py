from typing import Optional

import os
from pydantic import BaseModel, AnyUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


# -------------------------
# Nested configs ( BaseModel, without BaseSettings)
# -------------------------
class FrontendConfig(BaseModel):
    base_url: AnyUrl = "http://localhost:5173"

class RunConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000


class ApiV1Prefix(BaseModel):
    prefix: str = "/v1"
    users: str = "/users"


class ApiPrefix(BaseModel):
    prefix: str = "/api"
    v1: ApiV1Prefix = ApiV1Prefix()


class DatabaseConfig(BaseModel):
    url: AnyUrl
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


class JWTConfig(BaseModel):
    """
    JWT settings.

    """

    secret_key: Optional[str] = None
    algorithm: str = "HS256"
    access_token_expires_minutes: int = 60


class SuperAdminConfig(BaseModel):
    email: str = "superadmin@example.com"
    username: str = "superadmin"
    first_name: str = "Super"
    last_name: str = "Admin"
    password: str = "change_me"


class MailConfig(BaseModel):
    enabled: bool = True
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    username: str = ""
    password: str = ""
    use_tls: bool = True
    from_email: str = "no-reply@example.com"
    from_name: str = "QA Helper"


class CorsConfig(BaseModel):
    """
    CORS settings for allowed frontend origins.
    """

    allowed_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


class RedisConfig(BaseModel):
    """
    Redis connection used for rate limiting and other shared state.
    """

    url: str = "redis://localhost:6379/0"


class RateLimitConfig(BaseModel):
    """
    Global rate limiting settings.
    """

    enabled: bool = False


# -------------------------
# Settings
# -------------------------


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env.template", ".env"),
        case_sensitive=False,
        env_nested_delimiter="__",
        env_prefix="APP_CONFIG__",
        extra="ignore",
    )

    run: RunConfig = RunConfig()
    api: ApiPrefix = ApiPrefix()
    db: DatabaseConfig
    jwt: JWTConfig = JWTConfig()
    superadmin: SuperAdminConfig = SuperAdminConfig()
    mail: MailConfig = MailConfig()
    cors: CorsConfig = CorsConfig()
    redis: RedisConfig = RedisConfig()
    rate_limit: RateLimitConfig = RateLimitConfig()
    frontend: FrontendConfig = FrontendConfig()

settings = Settings()

# Do not require JWT secret when running alembic migrations
if not os.environ.get("ALEMBIC_RUN"):
    if settings.jwt.secret_key is None:
        raise RuntimeError(
            "JWT secret key is missing. Define APP_CONFIG__JWT__SECRET_KEY in .env"
        )
