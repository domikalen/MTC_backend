from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.db import db_helper
from core.models.account import RoleChangeRequest, RoleRequestStatus
from core.models.user import User, UserRole
from core.schemas.account import (
    RoleChangeDecisionIn,
    RoleChangeRequestCreate,
    RoleChangeRequestRead,
)
from core.deps.auth import (
    get_current_admin_user,
    get_verified_user,
)
from crud.account import (
    create_role_change_request,
    get_role_change_request,
    list_role_change_requests,
    save_role_change_request,
)
from crud.users import update_user_role

router = APIRouter(
    prefix="/account",
    tags=["Account"],
)

SessionDep = Depends(db_helper.session_getter)
# Only verified users can request role changes.
CurrentUserDep = Depends(get_verified_user)
CurrentAdminDep = Depends(get_current_admin_user)


@router.post(
    "/role-requests",
    response_model=RoleChangeRequestRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_role_request(
    data: RoleChangeRequestCreate,
    session: AsyncSession = SessionDep,
    current_user: User = CurrentUserDep,
) -> RoleChangeRequestRead:
    """
    Create a role change request for the current user.

    Rules:
    - Requesting SUPERADMIN is not allowed.
    - Requesting the same role as the current one is not allowed.
    """

    if data.requested_role == UserRole.SUPERADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Requesting SUPERADMIN role is not allowed",
        )

    if data.requested_role == current_user.role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Requested role is the same as current role",
        )

    request = await create_role_change_request(
        session=session,
        user=current_user,
        requested_role=data.requested_role,
        comment=data.comment,
    )

    item = RoleChangeRequestRead.model_validate(request, from_attributes=True)
    item.user_email = current_user.email
    item.user_username = current_user.username
    return item


@router.get("/role-requests", response_model=List[RoleChangeRequestRead])
async def list_role_requests(
    session: AsyncSession = SessionDep,
    current_user: User = CurrentAdminDep,
    status_filter: Optional[RoleRequestStatus] = Query(
        None,
        alias="status",
        description="Optional status filter",
    ),
) -> List[RoleChangeRequestRead]:
    """
    List role change requests for admins / superadmins.

    Optionally filter by request status.
    """

    requests = await list_role_change_requests(session, status_filter)

    request_ids = [r.id for r in requests]
    if not request_ids:
        return []

    stmt = (
        select(RoleChangeRequest)
        .options(
            selectinload(RoleChangeRequest.user),
            selectinload(RoleChangeRequest.decided_by),
        )
        .where(RoleChangeRequest.id.in_(request_ids))
    )
    result = await session.scalars(stmt)
    full_requests = list(result.unique().all())

    items: List[RoleChangeRequestRead] = []
    for r in full_requests:
        item = RoleChangeRequestRead.model_validate(r, from_attributes=True)
        if r.user is not None:
            item.user_email = r.user.email
            item.user_username = r.user.username
        if r.decided_by is not None:
            item.decided_by_username = r.decided_by.username
        items.append(item)

    return items


@router.post(
    "/role-requests/{request_id}/decide",
    response_model=RoleChangeRequestRead,
)
async def decide_role_request(
    request_id: int,
    data: RoleChangeDecisionIn,
    session: AsyncSession = SessionDep,
    current_admin: User = CurrentAdminDep,
) -> RoleChangeRequestRead:
    """
    Approve or reject a role change request.

    Security rule:
    - Only SUPERADMIN can approve/reject requests that involve ADMIN/SUPERADMIN
      (either as the current role of the user or as the requested role).
    """

    request = await get_role_change_request(session, request_id)
    if request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RoleChangeRequest not found",
        )

    if request.status != RoleRequestStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Request is already decided",
        )

    # Explicitly load the target user to avoid async lazy-loading (MissingGreenlet)
    target_user = await session.get(User, request.user_id)
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Request has no target user",
        )

    involves_admin_role = (
        target_user.role in (UserRole.ADMIN, UserRole.SUPERADMIN)
        or request.requested_role in (UserRole.ADMIN, UserRole.SUPERADMIN)
    )

    if involves_admin_role and current_admin.role != UserRole.SUPERADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only superadmin can change admin or superadmin roles",
        )

    request.decided_by_id = current_admin.id
    request.decided_at = datetime.now(timezone.utc)
    request.comment = data.comment

    if data.approve:
        request.status = RoleRequestStatus.APPROVED
        # Apply the role change and log it in the audit table.
        await update_user_role(
            session=session,
            user=target_user,
            new_role=request.requested_role,
            changed_by=current_admin,
        )
    else:
        request.status = RoleRequestStatus.REJECTED

    request = await save_role_change_request(session, request)

    item = RoleChangeRequestRead.model_validate(request, from_attributes=True)
    item.user_email = target_user.email
    item.user_username = target_user.username
    item.decided_by_username = current_admin.username
    return item
