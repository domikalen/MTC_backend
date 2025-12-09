from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.models.account import EmailVerificationToken, RoleChangeRequest, RoleRequestStatus
from core.models.user import User, UserRole
from core.security import generate_secure_token


# -----------------------------
# Email verification
# -----------------------------


async def create_email_verification_token(
    session: AsyncSession,
    user: User,
    expires_minutes: int = 60 * 24,
) -> EmailVerificationToken:
    # Use timezone-aware UTC datetimes to be consistent with SQLAlchemy DateTime(timezone=True).
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=expires_minutes)

    token_value = generate_secure_token(32)

    token = EmailVerificationToken(
        user_id=user.id,
        token=token_value,
        expires_at=expires_at,
    )
    session.add(token)
    await session.commit()
    await session.refresh(token)
    return token



async def verify_email_by_token(
    session: AsyncSession,
    token_value: str,
) -> Optional[User]:
    stmt = select(EmailVerificationToken).where(
        EmailVerificationToken.token == token_value
    )
    result = await session.scalars(stmt)
    token = result.first()

    if token is None:
        return None
    if token.used:
        return None

    # Use timezone-aware UTC now to avoid naive/aware comparison issues.
    now_utc = datetime.now(timezone.utc)

    expires_at = token.expires_at
    # Defensive: normalize naive datetime to UTC if DB returns it without tzinfo.
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at < now_utc:
        return None

    user = await session.get(User, token.user_id)
    if user is None:
        return None

    token.used = True
    user.email_verified = True

    await session.commit()
    # Optionally refresh the user to return up-to-date state
    await session.refresh(user)
    return user


# -----------------------------
# Role change requests
# -----------------------------


async def create_role_change_request(
    session: AsyncSession,
    user: User,
    requested_role: UserRole,
    comment: str | None,
) -> RoleChangeRequest:
    request = RoleChangeRequest(
        user_id=user.id,
        requested_role=requested_role,
        status=RoleRequestStatus.PENDING,
        comment=comment,
    )
    session.add(request)
    await session.commit()
    await session.refresh(request)
    return request


async def list_role_change_requests(
    session: AsyncSession,
    status: Optional[RoleRequestStatus] = None,
) -> List[RoleChangeRequest]:
    stmt = select(RoleChangeRequest).order_by(RoleChangeRequest.created_at.desc())
    if status is not None:
        stmt = stmt.where(RoleChangeRequest.status == status)
    result = await session.scalars(stmt)
    return list(result.unique().all())


async def get_role_change_request(
    session: AsyncSession,
    request_id: int,
) -> Optional[RoleChangeRequest]:
    return await session.get(RoleChangeRequest, request_id)


async def save_role_change_request(
    session: AsyncSession,
    request: RoleChangeRequest,
) -> RoleChangeRequest:
    await session.commit()
    await session.refresh(request)
    return request
