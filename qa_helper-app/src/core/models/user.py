from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum as SAEnum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

if TYPE_CHECKING:
    from .inspection import Certificate, InspectionRun
    from .account import EmailVerificationToken, RoleChangeRequest


class UserRole(StrEnum):
    """Application-level role for access control."""

    NEW_USER = "NEW_USER"          # just registered, waiting for approval
    OBSERVER = "OBSERVER"          # read-only access to lists and details
    INSPECTOR = "INSPECTOR"        # can run inspections
    SENIOR_INSPECTOR = "SENIOR_INSPECTOR"  # legacy, keep in enum for safety
    ADMIN = "ADMIN"                # full access except other admins' roles
    SUPERADMIN = "SUPERADMIN"      # can manage admins as well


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
        default=UserRole.NEW_USER,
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
        doc="Legacy admin flag, kept for backwards compatibility",
    )

    email_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        server_default="false",
        doc="Has user confirmed email via verification link",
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

    verification_tokens: Mapped[list["EmailVerificationToken"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )

    role_change_requests: Mapped[list["RoleChangeRequest"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        foreign_keys="RoleChangeRequest.user_id",
    )

    role_change_decisions: Mapped[list["RoleChangeRequest"]] = relationship(
        back_populates="decided_by",
        foreign_keys="RoleChangeRequest.decided_by_id",
    )
