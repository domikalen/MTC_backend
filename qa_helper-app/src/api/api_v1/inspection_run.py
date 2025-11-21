from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import db_helper
from core.schemas.inspection_run import InspectionInput, InspectionReport
from services.inspection_validator import validate_book_input

router = APIRouter(tags=["InspectionRun"])

SessionDep = Depends(db_helper.session_getter)


@router.post("/inspections/validate", response_model=InspectionReport)
async def validate_inspection_data(
    book_id: int = Query(..., description="ID книги проверок (InspectionBook)"),
    data: InspectionInput = ...,
    session: AsyncSession = SessionDep,
):
    try:
        report = await validate_book_input(session, book_id, data)
        return report
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validation error: {e}")
