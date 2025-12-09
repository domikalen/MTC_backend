from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, EmailStr, ConfigDict

from core.models.user import UserRole
from core.models.account import RoleRequestStatus


class EmailVerificationIn(BaseModel):
    token: str = Field(..., description="Email verification token from email link")


class EmailVerificationOut(BaseModel):
    success: bool
    detail: str


class RoleChangeRequestCreate(BaseModel):
    requested_role: UserRole = Field(..., description="Requested role")
    comment: Optional[str] = Field(
        None,
        max_length=500,
        description="Optional comment for approver",
    )


class RoleChangeDecisionIn(BaseModel):
    approve: bool = Field(..., description="Approve or reject the request")
    comment: Optional[str] = Field(
        None,
        max_length=500,
        description="Optional decision comment",
    )


class RoleChangeRequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    requested_role: UserRole
    status: RoleRequestStatus
    created_at: datetime
    decided_at: Optional[datetime] = None
    decided_by_id: Optional[int] = None
    comment: Optional[str] = None

    user_email: Optional[EmailStr] = None
    user_username: Optional[str] = None
    decided_by_username: Optional[str] = None
