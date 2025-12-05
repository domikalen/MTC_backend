from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, EmailStr, ConfigDict, field_validator

from core.models.user import UserRole


class UserCreate(BaseModel):
    """
    Input model for user registration.
    Role is NOT provided by the client.
    """

    email: EmailStr = Field(..., description="Unique user email")
    username: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Unique username",
    )
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    password: str = Field(
        ...,
        min_length=7,
        description=(
            "User password. Must be at least 7 characters long and contain "
            "at least one digit and one special character."
        ),
    )

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        """
        Enforce password policy:

        - at least 7 characters;
        - at least one digit;
        - at least one non-alphanumeric (special) character.
        """
        if len(value) < 7:
            raise ValueError("Password must be at least 7 characters long.")

        if not any(ch.isdigit() for ch in value):
            raise ValueError("Password must contain at least one digit.")

        if not any(not ch.isalnum() for ch in value):
            raise ValueError(
                "Password must contain at least one special character."
            )

        return value


class UserRead(BaseModel):
    """Output model for user info."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    username: str
    first_name: str
    last_name: str
    is_active: bool
    is_admin: bool
    email_verified: bool
    role: UserRole
    # Optional timestamp; Base may provide it, but if not we keep it nullable.
    created_at: Optional[datetime] = None

    # Augmented fields populated only for admin listing (/users).
    last_role_change_at: Optional[datetime] = None
    last_role_changed_by_username: Optional[str] = None
    last_role_changed_by_id: Optional[int] = None


class UserLogin(BaseModel):
    """Input model for login."""

    email: EmailStr
    password: str


class Token(BaseModel):
    """JWT access token response model."""

    access_token: str
    token_type: str = "bearer"


class UserRoleUpdate(BaseModel):
    """
    Payload for administrative role change operations.

    Used by admins/superadmins to demote other users.
    """

    new_role: UserRole = Field(
        ...,
        description="New role to assign to the target user",
    )


class RoleChangeLogRead(BaseModel):
    """
    Read model for role change audit log entries.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    previous_role: UserRole
    new_role: UserRole
    changed_by_id: Optional[int] = None
    created_at: datetime

    # Enriched fields filled from relationships.
    user_email: Optional[EmailStr] = None
    user_username: Optional[str] = None
    changed_by_username: Optional[str] = None
