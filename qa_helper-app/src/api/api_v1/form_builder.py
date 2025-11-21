from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.db import db_helper
from core.models.chemistry import ChemistryElement
from core.models.form_builder import FormVersion, FieldVersion
from core.schemas.chemistry import ChemistryElementCreate, ChemistryElementRead
from core.schemas.form_builder import (
    FormCreate,
    FormRead,
    FormVersionCreate,
    FormVersionRead,
    FieldCreate,
    FieldRead,
    FieldVersionCreate,
    FieldVersionRead,
    OptionListCreate,
    OptionListRead,
    OptionItemCreate,
    FormVersionDefinitionRead,
)
from core.models.user import User
from core.deps.auth import get_current_admin_user, get_current_user
from crud import form_builder as fb

router = APIRouter(tags=["FormBuilder"])

SessionDep = Annotated[AsyncSession, Depends(db_helper.session_getter)]
CurrentAdminDep = Annotated[User, Depends(get_current_admin_user)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]


@router.post("/option-lists", response_model=OptionListRead)
async def create_option_list(
    data: OptionListCreate,
    session: SessionDep,
    current_user: CurrentAdminDep,
):
    """
    Create option list (admin only).
    """
    ol = await fb.create_option_list(session, data)
    await session.refresh(ol, attribute_names=["items"])
    return ol


@router.post("/option-lists/{list_id}/items", response_model=OptionListRead)
async def add_option_items(
    list_id: int,
    items: list[OptionItemCreate],
    session: SessionDep,
    current_user: CurrentAdminDep,
):
    """
    Add items to option list (admin only).
    """
    ol = await fb.add_option_items(session, list_id, items)
    await session.refresh(ol, attribute_names=["items"])
    return ol


@router.post("/forms", response_model=FormRead)
async def create_form(
    data: FormCreate,
    session: SessionDep,
    current_user: CurrentAdminDep,
):
    """
    Create a new form (questionnaire template).

    Allowed only for admin users.
    The form stores who created it and when.
    """
    form = await fb.create_form(session, data, created_by_id=current_user.id)
    return form


@router.post("/forms/{form_id}/versions", response_model=FormVersionRead)
async def create_form_version(
    form_id: int,
    data: FormVersionCreate,
    session: SessionDep,
    current_user: CurrentAdminDep,
):
    """
    Create a new version of a form (admin only).
    """
    return await fb.create_form_version(session, form_id, data)


@router.get("/forms/{form_id}/versions", response_model=list[FormVersionRead])
async def list_form_versions(
    form_id: int,
    session: SessionDep,
    current_user: CurrentUserDep,
):
    """
    List versions of a form (any authenticated user).
    """
    return await fb.get_form_versions(session, form_id)


@router.get("/form-versions/{version_id}", response_model=FormVersionRead)
async def get_form_version(
    version_id: int,
    session: SessionDep,
    current_user: CurrentUserDep,
):
    """
    Get single form version (any authenticated user).
    """
    fv = await fb.get_form_version(session, version_id)
    if not fv:
        raise HTTPException(404, "FormVersion not found")
    return fv


@router.post("/fields", response_model=FieldRead)
async def create_field(
    data: FieldCreate,
    session: SessionDep,
    current_user: CurrentAdminDep,
):
    """
    Create logical field (admin only).
    """
    return await fb.create_field(session, data)


@router.post(
    "/form-versions/{version_id}/fields",
    response_model=FieldVersionRead,
)
async def add_field_to_version(
    version_id: int,
    data: FieldVersionCreate,
    session: SessionDep,
    current_user: CurrentAdminDep,
):
    """
    Add field to a form version (admin only).
    """
    # Check that version exists
    fv = await session.get(FormVersion, version_id)
    if not fv:
        raise HTTPException(404, "FormVersion not found")

    created = await fb.add_field_to_form_version(session, version_id, data)

    # Eager load related entities to avoid async lazy load issues
    await session.refresh(
        created,
        attribute_names=["field", "option_list", "unit_option_list"],
    )
    if created.option_list is not None:
        await session.refresh(created.option_list, attribute_names=["items"])
    if created.unit_option_list is not None:
        await session.refresh(
            created.unit_option_list,
            attribute_names=["items"],
        )

    return created


@router.get(
    "/form-versions/{version_id}/fields",
    response_model=list[FieldVersionRead],
)
async def list_fields_of_form_version(
    version_id: int,
    session: SessionDep,
    current_user: CurrentUserDep,
):
    """
    List all field versions for a given form version (any user).
    """
    fv = await session.get(FormVersion, version_id)
    if not fv:
        raise HTTPException(status_code=404, detail="FormVersion not found")

    stmt = (
        select(FieldVersion)
        .where(FieldVersion.form_version_id == version_id)
        .order_by(FieldVersion.order)
    )
    result = await session.scalars(stmt)
    items = list(result.all())

    for it in items:
        await session.refresh(
            it,
            attribute_names=["field", "option_list", "unit_option_list"],
        )
        if it.option_list is not None:
            await session.refresh(it.option_list, attribute_names=["items"])
        if it.unit_option_list is not None:
            await session.refresh(
                it.unit_option_list,
                attribute_names=["items"],
            )

    return items


@router.get(
    "/form-versions/{version_id}/definition",
    response_model=FormVersionDefinitionRead,
)
async def get_form_version_definition(
    version_id: int,
    session: SessionDep,
    current_user: CurrentUserDep,
):
    """
    Get full definition (form version + field versions) for UI (any user).
    """
    fv = await session.get(FormVersion, version_id)
    if not fv:
        raise HTTPException(status_code=404, detail="FormVersion not found")

    stmt = (
        select(FieldVersion)
        .where(FieldVersion.form_version_id == version_id)
        .order_by(FieldVersion.order)
    )
    result = await session.scalars(stmt)
    items = list(result.all())

    for it in items:
        await session.refresh(
            it,
            attribute_names=["field", "option_list", "unit_option_list"],
        )
        if it.option_list is not None:
            await session.refresh(it.option_list, attribute_names=["items"])
        if it.unit_option_list is not None:
            await session.refresh(
                it.unit_option_list,
                attribute_names=["items"],
            )

    return FormVersionDefinitionRead(form_version=fv, fields=items)


@router.post(
    "/form-versions/{version_id}/fields/{field_id}/chemistry",
    response_model=list[ChemistryElementRead],
)
async def add_chemistry_elements(
    version_id: int,
    field_id: int,
    elements: list[ChemistryElementCreate],
    session: SessionDep,
    current_user: CurrentAdminDep,
):
    """
    Add chemistry elements configuration for a CHEMISTRY-type field (admin only).
    """
    field_version = await session.get(FieldVersion, field_id)
    if not field_version:
        raise HTTPException(404, "FieldVersion not found")

    new_elements = [
        ChemistryElement(field_version_id=field_id, **e.model_dump())
        for e in elements
    ]
    session.add_all(new_elements)
    await session.commit()
    await session.refresh(field_version, attribute_names=["chemistry_elements"])
    return field_version.chemistry_elements
