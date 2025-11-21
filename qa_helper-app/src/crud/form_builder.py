from __future__ import annotations

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from core.models.form_builder import (
    Form,
    FormVersion,
    Field,
    FieldVersion,
    OptionList,
    OptionItem,
    FieldType,
)
from core.schemas.form_builder import (
    FormCreate,
    FormVersionCreate,
    FieldCreate,
    FieldVersionCreate,
    OptionListCreate,
    OptionItemCreate,
)


async def create_option_list(
    session: AsyncSession,
    data: OptionListCreate,
) -> OptionList:
    """Create a new option list."""
    obj = OptionList(code=data.code, title=data.title)
    session.add(obj)
    await session.commit()
    await session.refresh(obj)
    return obj


async def add_option_items(
    session: AsyncSession,
    list_id: int,
    items: list[OptionItemCreate],
) -> OptionList:
    """Add items to an existing option list."""
    opt_list = await session.get(OptionList, list_id)
    if not opt_list:
        raise ValueError("OptionList not found")

    for it in items:
        session.add(
            OptionItem(
                list_id=list_id,
                value=it.value,
                label=it.label,
                is_active=it.is_active,
                sort_order=it.sort_order,
            )
        )

    await session.commit()
    await session.refresh(opt_list, attribute_names=["items"])
    return opt_list


async def get_option_list_by_code(
    session: AsyncSession,
    code: str,
) -> OptionList | None:
    """Return option list by its code."""
    stmt = select(OptionList).where(OptionList.code == code)
    return await session.scalar(stmt)


async def create_form(
    session: AsyncSession,
    data: FormCreate,
    created_by_id: int | None = None,
) -> Form:
    """
    Create logical form (questionnaire).

    created_by_id is set from current admin user.
    """
    form = Form(
        name=data.name,
        created_by_id=created_by_id,
    )
    session.add(form)
    await session.commit()
    await session.refresh(form)
    return form


async def create_form_version(
    session: AsyncSession,
    form_id: int,
    data: FormVersionCreate,
) -> FormVersion:
    """Create next version for the given form."""
    stmt = select(
        func.coalesce(func.max(FormVersion.version_num), 0)
    ).where(FormVersion.form_id == form_id)
    last_num = await session.scalar(stmt)

    version = FormVersion(
        form_id=form_id,
        version_num=(last_num or 0) + 1,
        note=data.note,
        is_active=True,
    )
    session.add(version)
    await session.commit()
    await session.refresh(version)
    return version


async def get_form_versions(
    session: AsyncSession,
    form_id: int,
) -> list[FormVersion]:
    """Return all versions for a form ordered by version_num desc."""
    stmt = (
        select(FormVersion)
        .where(FormVersion.form_id == form_id)
        .order_by(FormVersion.version_num.desc())
    )
    result = await session.scalars(stmt)
    return list(result.all())


async def get_form_version(
    session: AsyncSession,
    version_id: int,
) -> FormVersion | None:
    """Return single form version by id."""
    return await session.get(FormVersion, version_id)


async def create_field(
    session: AsyncSession,
    data: FieldCreate,
) -> Field:
    """Create logical field definition."""
    field = Field(
        code=data.code,
        title=data.title,
        description=data.description,
    )
    session.add(field)
    await session.commit()
    await session.refresh(field)
    return field


async def add_field_to_form_version(
    session: AsyncSession,
    form_version_id: int,
    data: FieldVersionCreate,
) -> FieldVersion:
    """
    Attach field to a form version with given settings (label, type, etc.).
    """
    # Find logical field by code
    stmt = select(Field).where(Field.code == data.field_code)
    field = await session.scalar(stmt)
    if not field:
        raise ValueError("Field with this code not found")

    # Option list for enum values
    option_list_id: int | None = None
    if data.type == FieldType.ENUM and data.option_list_code:
        opt_stmt = select(OptionList).where(
            OptionList.code == data.option_list_code
        )
        opt = await session.scalar(opt_stmt)
        if not opt:
            raise ValueError("Option list with this code not found")
        option_list_id = opt.id

    # Option list for units
    unit_option_list_id: int | None = None
    if data.unit_option_list_code:
        u_stmt = select(OptionList).where(
            OptionList.code == data.unit_option_list_code
        )
        u_opt = await session.scalar(u_stmt)
        if not u_opt:
            raise ValueError("Unit option list with this code not found")
        unit_option_list_id = u_opt.id

    fv = FieldVersion(
        form_version_id=form_version_id,
        field_id=field.id,
        label=data.label,
        type=data.type,
        required=data.required,
        order=data.order,
        option_list_id=option_list_id,
        unit_hint=data.unit_hint,
        unit_option_list_id=unit_option_list_id,
    )
    session.add(fv)
    await session.commit()
    await session.refresh(fv)
    return fv
