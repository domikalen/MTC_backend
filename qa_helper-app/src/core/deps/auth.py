from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import db_helper
from core.models.user import User, UserRole
from core.security import decode_access_token
from crud.users import get_user_by_id

oauth2_scheme = OAuth2PasswordBearer(
    # This should match the login endpoint path.
    tokenUrl="/api/v1/auth/login",
)


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    session: Annotated[AsyncSession, Depends(db_helper.session_getter)],
) -> User:
    """
    Decode JWT access token, load the user from DB and ensure the user is active.
    """

    user_id_str = decode_access_token(token)
    if user_id_str is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )

    try:
        user_id = int(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
        )

    user = await get_user_by_id(session, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    return user


async def get_verified_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """
    Ensure that the current user has verified their email address.
    """

    if not current_user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email is not verified",
        )
    return current_user


async def get_observer_or_higher(
    current_user: Annotated[User, Depends(get_verified_user)],
) -> User:
    """
    Ensure that the user has at least OBSERVER role (not NEW_USER).
    """

    if current_user.role == UserRole.NEW_USER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access requires approved role",
        )
    return current_user


async def get_inspector_or_higher(
    current_user: Annotated[User, Depends(get_verified_user)],
) -> User:
    """
    Ensure that the user has at least INSPECTOR role.
    """

    if current_user.role not in (
        UserRole.INSPECTOR,
        UserRole.SENIOR_INSPECTOR,
        UserRole.ADMIN,
        UserRole.SUPERADMIN,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inspector privileges required",
        )
    return current_user


async def get_current_admin_user(
    current_user: Annotated[User, Depends(get_verified_user)],
) -> User:
    """
    Ensure that the current user is ADMIN or SUPERADMIN.
    """

    if current_user.role not in (UserRole.ADMIN, UserRole.SUPERADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user


async def get_current_superadmin(
    current_user: Annotated[User, Depends(get_verified_user)],
) -> User:
    """
    Ensure that the current user is SUPERADMIN.
    """

    if current_user.role != UserRole.SUPERADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Superadmin privileges required",
        )
    return current_user
