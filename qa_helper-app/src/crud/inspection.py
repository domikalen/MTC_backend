from __future__ import annotations

from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.models.form_builder import FieldVersion
from core.models.inspection import InspectionBook, InspectionRule
from core.schemas.inspection import InspectionBookCreate, InspectionRuleCreate


async def create_book(
    session: AsyncSession,
    data: InspectionBookCreate,
    created_by_id: Optional[int] = None,
) -> InspectionBook:
    """
    Create a new inspection book.

    created_by_id is expected to be the ID of the admin / senior inspector
    who creates this book. It is stored in inspection_books.created_by_id.
    """
    book = InspectionBook(
        form_version_id=data.form_version_id,
        name=data.name,
        description=data.description,
        is_active=data.is_active,
        created_by_id=created_by_id,
    )
    session.add(book)
    await session.commit()
    await session.refresh(book)
    return book


async def get_book(
    session: AsyncSession,
    book_id: int,
) -> Optional[InspectionBook]:
    """
    Return single inspection book by id or None.
    """
    return await session.get(InspectionBook, book_id)


async def list_books(
    session: AsyncSession,
    form_version_id: Optional[int] = None,
) -> Sequence[InspectionBook]:
    """
    List inspection books.

    If form_version_id is provided, filter only books for that form version.
    """
    stmt = select(InspectionBook)
    if form_version_id is not None:
        stmt = stmt.where(InspectionBook.form_version_id == form_version_id)

    result = await session.scalars(stmt.order_by(InspectionBook.id))
    return result.all()


async def add_rule_to_book(
    session: AsyncSession,
    book_id: int,
    data: InspectionRuleCreate,
) -> InspectionRule:
    """
    Add a rule to an inspection book.

    Validates:
    - the book exists,
    - the field_version exists,
    - the field_version belongs to the same form_version as the book.
    """
    book = await session.get(InspectionBook, book_id)
    if not book:
        raise ValueError("InspectionBook not found")

    fv = await session.get(FieldVersion, data.field_version_id)
    if not fv:
        raise ValueError("FieldVersion not found")

    if fv.form_version_id != book.form_version_id:
        raise ValueError(
            "FieldVersion belongs to a different FormVersion than the InspectionBook"
        )

    rule = InspectionRule(
        inspection_book_id=book_id,
        field_version_id=data.field_version_id,
        rule_type=data.rule_type,
        severity=data.severity,
        min_value=data.min_value,
        max_value=data.max_value,
        unit=data.unit,
        allowed_values=data.allowed_values,
        element_symbol=data.element_symbol,
        message=data.message,
    )
    session.add(rule)
    await session.commit()
    await session.refresh(rule)
    return rule


async def list_rules_for_book(
    session: AsyncSession,
    book_id: int,
) -> Sequence[InspectionRule]:
    """
    List all rules for a given inspection book.
    """
    stmt = (
        select(InspectionRule)
        .where(InspectionRule.inspection_book_id == book_id)
        .order_by(InspectionRule.id)
    )
    result = await session.scalars(stmt)
    return result.all()
