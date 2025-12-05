from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.db import db_helper
from core.deps.auth import get_inspector_or_higher
from core.models.inspection import InspectionRun
from core.models.user import User
from core.schemas.inspection_run import (
    InspectionInput,
    InspectionReport,
    InspectionRunRead,
)
from services.inspection_validator import validate_inspection

router = APIRouter(tags=["Inspection"])

SessionDep = Depends(db_helper.session_getter)
CurrentInspectorDep = Depends(get_inspector_or_higher)


@router.post("/inspections/validate", response_model=InspectionReport)
async def validate_inspection_data(
    data: InspectionInput,
    session: AsyncSession = SessionDep,
    current_user: User = CurrentInspectorDep,
) -> InspectionReport:
    """
    Run inspection validation against all active certificates.

    Backend selects the best matching certificate (with the smallest number of
    validation errors) and stores a new InspectionRun.

    Access:
        User must have at least INSPECTOR role and verified email.
    """
    try:
        report = await validate_inspection(
            session=session,
            data=data,
            inspector_id=current_user.id,
        )
        return report
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:  # pragma: no cover
        raise HTTPException(
            status_code=500,
            detail=f"Validation error: {exc}",
        )


@router.get("/inspections", response_model=List[InspectionRunRead])
async def list_inspections(
    session: AsyncSession = SessionDep,
    current_user: User = CurrentInspectorDep,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> List[InspectionRunRead]:
    """
    List inspection runs ordered by creation time (newest first).

    Also returns inspector username and certificate number (from template).

    Access:
        User must have at least INSPECTOR role and verified email.
    """
    stmt = (
        select(InspectionRun)
        .options(
            selectinload(InspectionRun.inspector),
            selectinload(InspectionRun.certificate),
        )
        .order_by(InspectionRun.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await session.scalars(stmt)
    runs = list(result.unique().all())

    items: List[InspectionRunRead] = []
    for run in runs:
        item = InspectionRunRead.model_validate(run, from_attributes=True)
        item.inspector_username = (
            run.inspector.username if run.inspector is not None else None
        )
        # In UI this will be shown as "certificate number"
        item.certificate_number = (
            run.certificate.name if run.certificate is not None else None
        )
        items.append(item)

    return items


@router.get("/inspections/{inspection_id}", response_model=InspectionRunRead)
async def get_inspection(
    inspection_id: int,
    session: AsyncSession = SessionDep,
    current_user: User = CurrentInspectorDep,
) -> InspectionRunRead:
    """
    Get a single inspection run with inspector username and certificate number.

    Access:
        User must have at least INSPECTOR role and verified email.
    """
    stmt = (
        select(InspectionRun)
        .options(
            selectinload(InspectionRun.inspector),
            selectinload(InspectionRun.certificate),
        )
        .where(InspectionRun.id == inspection_id)
    )
    result = await session.scalars(stmt)
    run = result.first()

    if run is None:
        raise HTTPException(
            status_code=404,
            detail="InspectionRun not found",
        )

    item = InspectionRunRead.model_validate(run, from_attributes=True)
    item.inspector_username = (
        run.inspector.username if run.inspector is not None else None
    )
    item.certificate_number = (
        run.certificate.name if run.certificate is not None else None
    )
    return item
