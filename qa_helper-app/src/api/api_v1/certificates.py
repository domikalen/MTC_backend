from __future__ import annotations

from typing import List, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.db import db_helper
from core.models.inspection import Certificate, CertificateChemRange
from core.schemas.certificates import (
    CertificateCreate,
    CertificateUpdate,
    CertificateRead,
)
from core.deps.auth import get_current_admin_user, get_current_user
from core.models.user import User

router = APIRouter(tags=["Certificates"])

SessionDep = Depends(db_helper.session_getter)
CurrentUserDep = Depends(get_current_user)
CurrentAdminDep = Depends(get_current_admin_user)


@router.get("", response_model=List[CertificateRead])
async def list_certificates(
    session: AsyncSession = SessionDep,
    current_user: User = CurrentUserDep,
) -> List[CertificateRead]:
    """
    List all certificate templates.
    Available for any authenticated user.
    """

    # Pre-load chem_ranges to avoid async lazy loading (MissingGreenlet)
    stmt = (
        select(Certificate)
        .options(selectinload(Certificate.chem_ranges))
        .order_by(Certificate.id)
    )
    result = await session.scalars(stmt)
    certificates: List[Certificate] = list(result.all())

    # Resolve usernames for creators
    creator_ids = {
        c.created_by_id for c in certificates if c.created_by_id is not None
    }
    creator_usernames: Dict[int, str] = {}

    if creator_ids:
        users_stmt = select(User.id, User.username).where(User.id.in_(creator_ids))
        users_result = await session.execute(users_stmt)
        for user_id, username in users_result.all():
            creator_usernames[user_id] = username

    items: List[CertificateRead] = []
    for certificate in certificates:
        item = CertificateRead.model_validate(
            certificate,
            from_attributes=True,
        )
        item.created_by_username = creator_usernames.get(certificate.created_by_id)
        items.append(item)

    return items


@router.get("/{certificate_id}", response_model=CertificateRead)
async def get_certificate(
    certificate_id: int,
    session: AsyncSession = SessionDep,
    current_user: User = CurrentUserDep,
) -> CertificateRead:
    """
    Get certificate template by id.
    """

    # Load certificate with chem_ranges in one go
    result = await session.scalars(
        select(Certificate)
        .options(selectinload(Certificate.chem_ranges))
        .where(Certificate.id == certificate_id)
    )
    certificate: Optional[Certificate] = result.first()

    if certificate is None:
        raise HTTPException(status_code=404, detail="Certificate not found")

    creator_username: Optional[str] = None
    if certificate.created_by_id is not None:
        stmt = select(User.username).where(User.id == certificate.created_by_id)
        res = await session.execute(stmt)
        creator_username = res.scalar_one_or_none()

    item = CertificateRead.model_validate(
        certificate,
        from_attributes=True,
    )
    item.created_by_username = creator_username
    return item


@router.post(
    "",
    response_model=CertificateRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_certificate(
    data: CertificateCreate,
    session: AsyncSession = SessionDep,
    current_user: User = CurrentAdminDep,
) -> CertificateRead:
    """
    Create a new certificate template.
    Only admins are allowed to call this endpoint.
    """
    certificate = Certificate(
        name=data.name,
        description=data.description,
        is_active=data.is_active,
        created_by_id=current_user.id,
        material_type_expected=data.material_type_expected,
        element_description_expected=data.element_description_expected,
        heat_number_expected=data.heat_number_expected,
        serial_number_expected=data.serial_number_expected,
        size_min=data.size_min,
        size_max=data.size_max,
        size_unit=data.size_unit,
        length_min=data.length_min,
        length_max=data.length_max,
        length_unit=data.length_unit,
        width_min=data.width_min,
        width_max=data.width_max,
        width_unit=data.width_unit,
        weight_min=data.weight_min,
        weight_max=data.weight_max,
        weight_unit=data.weight_unit,
        tensile_min=data.tensile_min,
        tensile_max=data.tensile_max,
        tensile_unit=data.tensile_unit,
        yield_min=data.yield_min,
        yield_max=data.yield_max,
        yield_unit=data.yield_unit,
        elongation_min=data.elongation_min,
        elongation_max=data.elongation_max,
        charpy_energy_min=data.charpy_energy_min,
        charpy_energy_max=data.charpy_energy_max,
        charpy_temp_min=data.charpy_temp_min,
        charpy_temp_max=data.charpy_temp_max,
        charpy_temp_unit=data.charpy_temp_unit,
        hardness_min=data.hardness_min,
        hardness_max=data.hardness_max,
        hardness_scale=data.hardness_scale,
        hic_min=data.hic_min,
        hic_max=data.hic_max,
        nace_required=data.nace_required,
    )
    session.add(certificate)
    await session.flush()

    # Create chemistry ranges and attach to relationship so they are in-memory
    if data.chem_ranges:
        for chem in data.chem_ranges:
            certificate.chem_ranges.append(
                CertificateChemRange(
                    element_symbol=chem.element_symbol,
                    min_percent=chem.min_percent,
                    max_percent=chem.max_percent,
                )
            )

    await session.commit()

    # Ensure relationship is loaded (no async lazy queries in Pydantic)
    await session.refresh(certificate)
    await session.execute(
        select(CertificateChemRange).where(
            CertificateChemRange.certificate_id == certificate.id
        )
    )

    item = CertificateRead.model_validate(
        certificate,
        from_attributes=True,
    )
    item.created_by_username = current_user.username
    return item


@router.put(
    "/{certificate_id}",
    response_model=CertificateRead,
)
async def update_certificate(
    certificate_id: int,
    data: CertificateUpdate,
    session: AsyncSession = SessionDep,
    current_user: User = CurrentAdminDep,
) -> CertificateRead:
    """
    Update existing certificate template.
    Only admins are allowed to call this endpoint.
    """

    # Load certificate with chem_ranges pre-fetched
    result = await session.scalars(
        select(Certificate)
        .options(selectinload(Certificate.chem_ranges))
        .where(Certificate.id == certificate_id)
    )
    certificate: Optional[Certificate] = result.first()

    if certificate is None:
        raise HTTPException(status_code=404, detail="Certificate not found")

    creator_username: Optional[str] = None
    if certificate.created_by_id is not None:
        stmt = select(User.username).where(User.id == certificate.created_by_id)
        res = await session.execute(stmt)
        creator_username = res.scalar_one_or_none()

    update_data = data.model_dump(exclude_unset=True, exclude={"chem_ranges"})
    for field_name, value in update_data.items():
        setattr(certificate, field_name, value)

    if data.chem_ranges is not None:
        certificate.chem_ranges.clear()
        for cr in data.chem_ranges:
            certificate.chem_ranges.append(
                CertificateChemRange(
                    element_symbol=cr.element_symbol,
                    min_percent=cr.min_percent,
                    max_percent=cr.max_percent,
                )
            )

    await session.commit()
    await session.refresh(certificate)

    item = CertificateRead.model_validate(
        certificate,
        from_attributes=True,
    )
    item.created_by_username = creator_username
    return item


@router.delete(
    "/{certificate_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_certificate(
    certificate_id: int,
    session: AsyncSession = SessionDep,
    current_user: User = CurrentAdminDep,
) -> None:
    """
    Delete certificate template.
    Only admins are allowed to call this endpoint.
    """
    certificate: Optional[Certificate] = await session.get(Certificate, certificate_id)
    if certificate is None:
        raise HTTPException(status_code=404, detail="Certificate not found")

    await session.delete(certificate)
    await session.commit()
    return None
