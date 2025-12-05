from __future__ import annotations

from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.db import db_helper
from core.deps.auth import get_current_admin_user, get_observer_or_higher
from core.models.inspection import (
    Certificate,
    CertificateChemRange,
    CertificateHeatTreatmentRange,
)
from core.models.user import User
from core.schemas.certificates import (
    CertificateCreate,
    CertificateRead,
    CertificateUpdate,
)

router = APIRouter(tags=["Certificates"])

SessionDep = Depends(db_helper.session_getter)
CurrentObserverDep = Depends(get_observer_or_higher)
CurrentAdminDep = Depends(get_current_admin_user)


@router.get("", response_model=List[CertificateRead])
async def list_certificates(
    session: AsyncSession = SessionDep,
    current_user: User = CurrentObserverDep,
) -> List[CertificateRead]:
    """
    List all certificate templates.

    Access:
        Any user with at least OBSERVER role and verified email.
    """

    stmt = (
        select(Certificate)
        .options(
            selectinload(Certificate.chem_ranges),
            selectinload(Certificate.heat_treatment_ranges),
        )
        .order_by(Certificate.id)
    )
    result = await session.scalars(stmt)
    certificates: List[Certificate] = list(result.unique().all())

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
        item = CertificateRead.model_validate(certificate, from_attributes=True)
        item.created_by_username = creator_usernames.get(certificate.created_by_id)
        items.append(item)

    return items


@router.get("/{certificate_id}", response_model=CertificateRead)
async def get_certificate(
    certificate_id: int,
    session: AsyncSession = SessionDep,
    current_user: User = CurrentObserverDep,
) -> CertificateRead:
    """
    Get a certificate template by id.

    Access:
        Any user with at least OBSERVER role and verified email.
    """

    stmt = (
        select(Certificate)
        .options(
            selectinload(Certificate.chem_ranges),
            selectinload(Certificate.heat_treatment_ranges),
        )
        .where(Certificate.id == certificate_id)
    )
    result = await session.scalars(stmt)
    certificate: Optional[Certificate] = result.first()

    if certificate is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certificate not found")

    creator_username: Optional[str] = None
    if certificate.created_by_id is not None:
        stmt_user = select(User.username).where(User.id == certificate.created_by_id)
        res_user = await session.execute(stmt_user)
        creator_username = res_user.scalar_one_or_none()

    item = CertificateRead.model_validate(certificate, from_attributes=True)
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

    Access:
        Only ADMIN / SUPERADMIN users with verified email.
    """

    certificate = Certificate(
        # In the UI this "name" is used as certificate number label
        name=data.name,
        description=getattr(data, "description", None),
        is_active=getattr(data, "is_active", True),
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
        ce_required=data.ce_required,
    )

    session.add(certificate)
    await session.flush()  # to get certificate.id

    # Chemistry ranges
    if getattr(data, "chem_ranges", None):
        for chem in data.chem_ranges:
            session.add(
                CertificateChemRange(
                    certificate_id=certificate.id,
                    element_symbol=chem.element_symbol,
                    min_percent=chem.min_percent,
                    max_percent=chem.max_percent,
                )
            )

    # Heat treatment ranges
    if getattr(data, "heat_treatment_ranges", None):
        for ht in data.heat_treatment_ranges:
            session.add(
                CertificateHeatTreatmentRange(
                    certificate_id=certificate.id,
                    condition_type=ht.condition_type,
                    temp_min=ht.temp_min,
                    temp_max=ht.temp_max,
                    temp_unit=ht.temp_unit,
                )
            )

    await session.commit()

    # Reload with relationships eagerly loaded
    stmt = (
        select(Certificate)
        .options(
            selectinload(Certificate.chem_ranges),
            selectinload(Certificate.heat_treatment_ranges),
        )
        .where(Certificate.id == certificate.id)
    )
    result = await session.scalars(stmt)
    certificate_db: Certificate = result.first()

    item = CertificateRead.model_validate(certificate_db, from_attributes=True)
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
    Update an existing certificate template.

    Access:
        Only ADMIN / SUPERADMIN users with verified email.
    """

    stmt = (
        select(Certificate)
        .options(
            selectinload(Certificate.chem_ranges),
            selectinload(Certificate.heat_treatment_ranges),
        )
        .where(Certificate.id == certificate_id)
    )
    result = await session.scalars(stmt)
    certificate: Optional[Certificate] = result.first()

    if certificate is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certificate not found")

    creator_username: Optional[str] = None
    if certificate.created_by_id is not None:
        stmt_user = select(User.username).where(User.id == certificate.created_by_id)
        res_user = await session.execute(stmt_user)
        creator_username = res_user.scalar_one_or_none()

    update_data = data.model_dump(
        exclude_unset=True,
        exclude={"chem_ranges", "heat_treatment_ranges"},
    )

    for field_name, value in update_data.items():
        setattr(certificate, field_name, value)

    # Chemistry ranges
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

    # Heat treatment ranges
    if data.heat_treatment_ranges is not None:
        certificate.heat_treatment_ranges.clear()
        for ht in data.heat_treatment_ranges:
            certificate.heat_treatment_ranges.append(
                CertificateHeatTreatmentRange(
                    condition_type=ht.condition_type,
                    temp_min=ht.temp_min,
                    temp_max=ht.temp_max,
                    temp_unit=ht.temp_unit,
                )
            )

    await session.commit()
    await session.refresh(certificate)

    item = CertificateRead.model_validate(certificate, from_attributes=True)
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
    Delete a certificate template.

    Access:
        Only ADMIN / SUPERADMIN users with verified email.
    """

    certificate: Optional[Certificate] = await session.get(Certificate, certificate_id)
    if certificate is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certificate not found")

    await session.delete(certificate)
    await session.commit()
    return None
