from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import db_helper
from core.schemas.inspection_run import (
    InspectionInput,
    InspectionReport,
    InspectionRunRead,
)
from core.models.inspection import InspectionRun
from core.deps.auth import get_current_user
from core.models.user import User
from services.inspection_validator import validate_inspection

router = APIRouter(tags=["Inspection"])

SessionDep = Depends(db_helper.session_getter)
CurrentUserDep = Depends(get_current_user)


@router.post("/inspections/validate", response_model=InspectionReport)
async def validate_inspection_data(
    data: InspectionInput,
    session: AsyncSession = SessionDep,
    current_user: User = CurrentUserDep,
) -> InspectionReport:
    """
    Запускает проверку: бэкенд сам подбирает сертификат,
    сохраняет InspectionRun и возвращает короткий отчёт.
    """
    try:
        report = await validate_inspection(
            session=session,
            data=data,
            inspector_id=current_user.id,
        )
        return report
    except ValueError as exc:
        # например: нет активных сертификатов
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception:
        # Если вдруг внутри что-то сломалось, не показываем сырой SQL
        raise HTTPException(
            status_code=500,
            detail="Internal validation error",
        )


@router.get("/inspections", response_model=List[InspectionRunRead])
async def list_inspections(
    session: AsyncSession = SessionDep,
    current_user: User = CurrentUserDep,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> List[InspectionRunRead]:
    stmt = (
        select(InspectionRun)
        .order_by(InspectionRun.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await session.scalars(stmt)
    return list(result.all())


@router.get("/inspections/{inspection_id}", response_model=InspectionRunRead)
async def get_inspection(
    inspection_id: int,
    session: AsyncSession = SessionDep,
    current_user: User = CurrentUserDep,
) -> InspectionRunRead:
    run = await session.get(InspectionRun, inspection_id)
    if run is None:
        raise HTTPException(
            status_code=404,
            detail="InspectionRun not found",
        )
    return run
