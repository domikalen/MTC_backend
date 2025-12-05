from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, EmailStr, ConfigDict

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
        min_length=6,
        description="Password (hashed before storing)",
    )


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
    # Optional timestamp; will be populated if the ORM model has this field.
    created_at: Optional[datetime] = None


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
