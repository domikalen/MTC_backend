from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import String, Boolean, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .inspection import Certificate, InspectionRun


class UserRole(StrEnum):
    """
    Application-level role for access control.

    Values are UPPERCASE to match PostgreSQL enum `user_role`.
    """

    OBSERVER = "OBSERVER"
    INSPECTOR = "INSPECTOR"
    SENIOR_INSPECTOR = "SENIOR_INSPECTOR"
    ADMIN = "ADMIN"


class User(Base):
    """
    ORM model for the `users` table.

    All rows have an auto-increment primary key provided by Base (id).
    """

    __tablename__ = "users"

    # -------------------------
    # Identification fields
    # -------------------------

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
        doc="Unique email used for login",
    )

    username: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
        doc="Unique username (nickname)",
    )

    first_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        doc="User's first name",
    )

    last_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        doc="User's last name",
    )

    # -------------------------
    # Authentication
    # -------------------------

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Bcrypt-hashed password",
    )

    # -------------------------
    # Role and status flags
    # -------------------------

    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole, name="user_role"),
        nullable=False,
        default=UserRole.INSPECTOR,
        doc="Application role",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="User active status",
    )

    is_admin: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="Administrator flag (legacy / shortcut)",
    )

    # -------------------------
    # Relationships
    # -------------------------

    created_certificates: Mapped[list["Certificate"]] = relationship(
        back_populates="creator",
    )

    inspection_runs: Mapped[list["InspectionRun"]] = relationship(
        back_populates="inspector",
    )
