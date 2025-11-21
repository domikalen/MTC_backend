from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import db_helper
from core.models.form_builder import FormVersion
from core.models.inspection import InspectionBook
from core.models.user import User
from core.deps.auth import (
    get_current_admin_user,
    get_current_admin_or_senior_inspector,
)
from core.schemas.inspection import (
    InspectionBookCreate,
    InspectionBookRead,
    InspectionRuleCreate,
    InspectionRuleRead,
)
from crud import inspection as crud_inspection

router = APIRouter(tags=["InspectionBooks"])

SessionDep = Annotated[AsyncSession, Depends(db_helper.session_getter)]
AdminDep = Annotated[User, Depends(get_current_admin_user)]
AdminOrSeniorDep = Annotated[User, Depends(get_current_admin_or_senior_inspector)]


@router.post(
    "/inspection-books",
    response_model=InspectionBookRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_inspection_book(
    data: InspectionBookCreate,
    session: SessionDep,
    current_user: AdminDep,
) -> InspectionBookRead:
    """
    Create an inspection book for a given form version.

    Only admins can create books.
    The created book stores who created it and when.
    """
    form_version = await session.get(FormVersion, data.form_version_id)
    if form_version is None:
        raise HTTPException(status_code=404, detail="FormVersion not found")

    book = InspectionBook(
        form_version_id=data.form_version_id,
        name=data.name,
        description=data.description,
        is_active=data.is_active,
        created_by_id=current_user.id,
    )
    session.add(book)
    await session.commit()
    await session.refresh(book)
    return book


@router.get("/inspection-books", response_model=list[InspectionBookRead])
async def list_inspection_books(
    session: SessionDep,
    form_version_id: int | None = None,
) -> list[InspectionBookRead]:
    """
    List all inspection books.

    Optionally filter by form_version_id.
    This endpoint is available for any user (no special role required).
    """
    books = await crud_inspection.list_books(
        session,
        form_version_id=form_version_id,
    )
    return list(books)


@router.get(
    "/inspection-books/{book_id}",
    response_model=InspectionBookRead,
)
async def get_inspection_book(
    book_id: int,
    session: SessionDep,
) -> InspectionBookRead:
    """
    Get a single inspection book by ID.
    """
    book = await crud_inspection.get_book(session, book_id)
    if book is None:
        raise HTTPException(
            status_code=404,
            detail="InspectionBook not found",
        )
    return book


@router.post(
    "/inspection-books/{book_id}/rules",
    response_model=InspectionRuleRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_inspection_rule(
    book_id: int,
    data: InspectionRuleCreate,
    session: SessionDep,
    current_user: AdminOrSeniorDep,
) -> InspectionRuleRead:
    """
    Add a rule to an inspection book.

    Allowed for:
    - admins
    - senior inspectors
    """
    try:
        rule = await crud_inspection.add_rule_to_book(session, book_id, data)
    except ValueError as exc:
        # For example: book not found, field_version not found,
        # or field_version belongs to another form_version.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    return rule


@router.get(
    "/inspection-books/{book_id}/rules",
    response_model=list[InspectionRuleRead],
)
async def list_inspection_rules(
    book_id: int,
    session: SessionDep,
) -> list[InspectionRuleRead]:
    """
    List all rules for a given inspection book.
    """
    rules = await crud_inspection.list_rules_for_book(session, book_id)
    return list(rules)
