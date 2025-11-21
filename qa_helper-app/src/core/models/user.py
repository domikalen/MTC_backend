from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import String, Boolean, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    # Only for type checking, avoids circular imports at runtime
    from .form_builder import Form
    from .inspection import InspectionBook, InspectionRun


class UserRole(StrEnum):
    """
    Application-level role for access control.

    IMPORTANT:
    Values are UPPERCASE to match existing PostgreSQL enum `user_role`:
    ('OBSERVER', 'INSPECTOR', 'SENIOR_INSPECTOR', 'ADMIN')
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

    # Email is the main login credential
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
        doc="Unique email used for login",
    )

    # Username is a unique public nickname
    username: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
        doc="Unique username (nickname)",
    )

    # First name
    first_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        doc="User's first name",
    )

    # Last name
    last_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        doc="User's last name",
    )

    # -------------------------
    # Authentication
    # -------------------------

    # Bcrypt password hash (NOT a plain password)
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Bcrypt-hashed password",
    )

    # -------------------------
    # Role and status flags
    # -------------------------

    # Role-based access control
    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole, name="user_role"),
        nullable=False,
        default=UserRole.INSPECTOR,
        doc="Application role",
    )

    # Whether the user is allowed to log in
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="User active status",
    )

    # Admin flag (optional shortcut, can be derived from role == ADMIN)
    is_admin: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="Administrator flag (legacy / shortcut)",
    )

    # -------------------------
    # Relationships
    # -------------------------

    # Forms (questionnaire templates) created by this admin
    created_forms: Mapped[list["Form"]] = relationship(
        back_populates="creator"
    )

    # Inspection books created by this admin or senior inspector
    created_inspection_books: Mapped[list["InspectionBook"]] = relationship(
        back_populates="creator"
    )

    # Inspection runs (actual checks) performed by this user
    inspection_runs: Mapped[list["InspectionRun"]] = relationship(
        back_populates="inspector"
    )
