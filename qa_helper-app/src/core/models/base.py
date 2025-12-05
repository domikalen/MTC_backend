from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, declared_attr

from core import settings
from utils import camel_case_to_snake_case


class Base(DeclarativeBase):
    """Base declarative class for all ORM models."""

    __abstract__ = True

    # Centralized naming convention keeps all constraints predictable
    # and works nicely with Alembic migrations.
    metadata = MetaData(
        naming_convention=settings.db.naming_convention,
    )

    @declared_attr.directive
    def __tablename__(cls) -> str:
        """
        Generate table name automatically from class name.

        Example:
            User -> "users"
            EmailVerificationToken -> "email_verification_tokens"
        """
        return f"{camel_case_to_snake_case(cls.__name__)}s"

    # Default integer primary key. Models may override this if needed,
    # but for most entities we rely on this common "id" column.
    id: Mapped[int] = mapped_column(primary_key=True)
