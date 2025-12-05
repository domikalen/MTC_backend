from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import db_helper
from core.models.user import UserRole
from core.schemas.users import UserRead, UserCreate, UserRoleUpdate
from crud.users import (
    get_all_users,
    create_user,
    get_user_by_id,
    update_user_role,
)
from core.deps.auth import get_current_user, get_current_admin_user

router = APIRouter(tags=["Users"])

SessionDep = Annotated[AsyncSession, Depends(db_helper.session_getter)]

# Simple role ranking used to determine "higher" vs "lower" roles.
ROLE_RANK = {
    UserRole.NEW_USER: 10,
    UserRole.OBSERVER: 20,
    UserRole.INSPECTOR: 30,
    UserRole.SENIOR_INSPECTOR: 40,
    UserRole.ADMIN: 50,
    UserRole.SUPERADMIN: 60,
}


@router.get("", response_model=List[UserRead])
async def list_users(
    session: SessionDep,
    current_admin=Depends(get_current_admin_user),
):
    """
    Return list of all users.
    Only admins / superadmins are allowed.
    """
    return await get_all_users(session)


@router.post("", response_model=UserRead)
async def create_user_admin(
    user_in: UserCreate,
    session: SessionDep,
    current_admin=Depends(get_current_admin_user),
):
    """
    Create a new user (admin usage).

    This uses the same validation and hashing logic as /auth/register.
    """
    try:
        user = await create_user(session, user_in)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    return user


@router.get("/me", response_model=UserRead)
async def get_me(current_user=Depends(get_current_user)):
    """
    Return the currently authenticated user.
    """
    return current_user


@router.post(
    "/{user_id}/role",
    response_model=UserRead,
)
async def change_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    session: SessionDep,
    current_admin=Depends(get_current_admin_user),
):
    """
    Change a user's role (demotion only).

    Rules:
    - Only ADMIN / SUPERADMIN may access this endpoint (enforced by dependency).
    - ADMIN may change roles only for users that are NOT ADMIN and NOT SUPERADMIN.
    - SUPERADMIN may change roles for any other user.
    - Only demotions are allowed: new_role rank must be strictly lower than current role.
    - Setting SUPERADMIN via this endpoint is forbidden.
    - Users cannot change their own role.
    """

    target_user = await get_user_by_id(session, user_id)
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    if target_user.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Users cannot change their own role",
        )

    new_role = payload.new_role

    if new_role == UserRole.SUPERADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Setting SUPERADMIN via this endpoint is not allowed",
        )

    is_superadmin = current_admin.role == UserRole.SUPERADMIN
    is_admin = current_admin.role == UserRole.ADMIN

    # Admins cannot change roles of ADMIN or SUPERADMIN users.
    if is_admin and target_user.role in (UserRole.ADMIN, UserRole.SUPERADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins cannot change roles of admin or superadmin users",
        )

    # Only demotions are allowed.
    current_rank = ROLE_RANK.get(target_user.role)
    new_rank = ROLE_RANK.get(new_role)

    if current_rank is None or new_rank is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported role value",
        )

    if new_rank >= current_rank:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only role demotion is allowed",
        )

    updated_user = await update_user_role(session, target_user, new_role)
    return updated_user
