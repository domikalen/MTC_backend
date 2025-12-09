from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.db import db_helper
from core.models.user import UserRole
from core.models.account import RoleChangeLog
from core.schemas.users import (
    UserRead,
    UserCreate,
    UserRoleUpdate,
    RoleChangeLogRead,
)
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
    Return list of all users with basic role-change metadata.

    Only admins / superadmins are allowed.
    """

    users = await get_all_users(session)
    if not users:
        return []

    user_ids = [u.id for u in users]

    # Load the latest role-change entry for each user.
    stmt = (
        select(RoleChangeLog)
        .options(selectinload(RoleChangeLog.changed_by))
        .where(RoleChangeLog.user_id.in_(user_ids))
        .order_by(RoleChangeLog.user_id, RoleChangeLog.created_at.desc())
    )
    result = await session.scalars(stmt)
    logs = list(result.all())

    latest_by_user: dict[int, RoleChangeLog] = {}
    for log in logs:
        if log.user_id not in latest_by_user:
            latest_by_user[log.user_id] = log

    # Attach computed attributes to ORM objects so Pydantic can pick them up.
    for u in users:
        log = latest_by_user.get(u.id)
        if log is not None:
            u.last_role_change_at = log.created_at
            if log.changed_by is not None:
                u.last_role_changed_by_username = log.changed_by.username
                u.last_role_changed_by_id = log.changed_by_id

    return users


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

    updated_user = await update_user_role(
        session=session,
        user=target_user,
        new_role=new_role,
        changed_by=current_admin,
    )
    return updated_user


@router.get("/role-changes", response_model=List[RoleChangeLogRead])
async def list_role_change_logs(
    session: SessionDep,
    current_admin=Depends(get_current_admin_user),
    user_id: Optional[int] = Query(
        None,
        description="Optional filter by target user id",
    ),
):
    """
    Return audit log of role changes.

    Only admins / superadmins are allowed.
    """

    stmt = (
        select(RoleChangeLog)
        .options(
            selectinload(RoleChangeLog.user),
            selectinload(RoleChangeLog.changed_by),
        )
    )

    if user_id is not None:
        stmt = stmt.where(RoleChangeLog.user_id == user_id)

    stmt = stmt.order_by(RoleChangeLog.created_at.desc())

    result = await session.scalars(stmt)
    logs = list(result.unique().all())

    items: List[RoleChangeLogRead] = []
    for log in logs:
        item = RoleChangeLogRead.model_validate(log, from_attributes=True)
        if log.user is not None:
            item.user_email = log.user.email
            item.user_username = log.user.username
        if log.changed_by is not None:
            item.changed_by_username = log.changed_by.username
        items.append(item)

    return items
