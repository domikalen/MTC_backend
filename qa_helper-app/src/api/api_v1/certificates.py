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

def _validate_min_max_and_ranges(data: CertificateCreate | CertificateUpdate) -> None:
    """
    Validate numeric ranges for certificate templates.

    - For all numeric ranges make sure min <= max (when both are provided).
    - For geometry / mechanical / % fields:
        * values must not be negative;
        * percent fields must not be greater than 100.
    - For chemistry and heat treatment ranges:
        * min_percent <= max_percent;
        * chemistry percents must be within [0, 100].
        * temperatures are allowed to be negative (e.g. impact tests).
    """
    # 1) Simple numeric pairs directly on the certificate
    pairs = [
        ("size_min", "size_max"),
        ("length_min", "length_max"),
        ("width_min", "width_max"),
        ("weight_min", "weight_max"),
        ("tensile_min", "tensile_max"),
        ("yield_min", "yield_max"),
        ("elongation_min", "elongation_max"),
        ("charpy_energy_min", "charpy_energy_max"),
        ("charpy_temp_min", "charpy_temp_max"),
        ("hardness_min", "hardness_max"),
        ("hic_min", "hic_max"),
    ]

    for min_field, max_field in pairs:
        min_val = getattr(data, min_field, None)
        max_val = getattr(data, max_field, None)
        if min_val is not None and max_val is not None and min_val > max_val:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Field '{min_field}' cannot be greater than '{max_field}'.",
            )

    # 2) Non-negative fields (temperatures are intentionally excluded)
    non_negative_fields = [
        "size_min",
        "size_max",
        "length_min",
        "length_max",
        "width_min",
        "width_max",
        "weight_min",
        "weight_max",
        "tensile_min",
        "tensile_max",
        "yield_min",
        "yield_max",
        "elongation_min",
        "elongation_max",
        "charpy_energy_min",
        "charpy_energy_max",
        "hardness_min",
        "hardness_max",
        "hic_min",
        "hic_max",
    ]
    for field_name in non_negative_fields:
        value = getattr(data, field_name, None)
        if value is not None and value < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Field '{field_name}' cannot be negative.",
            )

    # 3) Percent fields must be within [0, 100]
    percent_fields = [
        "elongation_min",
        "elongation_max",
        "hic_min",
        "hic_max",
    ]
    for field_name in percent_fields:
        value = getattr(data, field_name, None)
        if value is not None and value > 100:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Field '{field_name}' cannot be greater than 100%.",
            )

    # 4) Chemistry ranges
    chem_ranges = getattr(data, "chem_ranges", None)
    if chem_ranges:
        for r in chem_ranges:
            # min <= max
            if (
                r.min_percent is not None
                and r.max_percent is not None
                and r.min_percent > r.max_percent
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Chemistry range for element '{r.element_symbol}' has "
                        "min_percent greater than max_percent."
                    ),
                )

            # non-negative and <= 100
            for field_name, value in (
                ("min_percent", r.min_percent),
                ("max_percent", r.max_percent),
            ):
                if value is not None and value < 0:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"Chemistry range for element '{r.element_symbol}' "
                            f"has {field_name} below 0%."
                        ),
                    )
                if value is not None and value > 100:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"Chemistry range for element '{r.element_symbol}' "
                            f"has {field_name} above 100%."
                        ),
                    )

    # 5) Heat treatment ranges (only min <= max; temperatures may be negative)
    ht_ranges = getattr(data, "heat_treatment_ranges", None)
    if ht_ranges:
        for r in ht_ranges:
            if (
                r.temp_min is not None
                and r.temp_max is not None
                and r.temp_min > r.temp_max
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Heat treatment range for condition '{r.condition_type}' has "
                        "temp_min greater than temp_max."
                    ),
                )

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
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certificate not found",
        )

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

    Note:
        The old string field "name" is now internal only.
        We automatically set it to material_type_expected so that
        database constraints remain satisfied.
    """

    # Validate all numeric ranges
    _validate_min_max_and_ranges(data)

    # Ensure material_type_expected is unique if provided
    if data.material_type_expected:
        stmt = select(Certificate.id).where(
            Certificate.material_type_expected == data.material_type_expected
        )
        exists_result = await session.execute(stmt)
        if exists_result.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Certificate with this material type already exists.",
            )

    # Auto-generate internal name from material type
    internal_name = data.material_type_expected

    certificate = Certificate(
        # Internal only; not shown in UI.
        name=internal_name,
        description=getattr(data, "description", None),
        is_active=getattr(data, "is_active", True),
        created_by_id=current_user.id,
        material_type_expected=data.material_type_expected,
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
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certificate not found",
        )

    creator_username: Optional[str] = None
    if certificate.created_by_id is not None:
        stmt_user = select(User.username).where(User.id == certificate.created_by_id)
        res_user = await session.execute(stmt_user)
        creator_username = res_user.scalar_one_or_none()

    # Validate ranges and uniqueness on update payload
    _validate_min_max_and_ranges(data)

    # Check uniqueness of material_type_expected on update
    if data.material_type_expected is not None:
        stmt_dup = (
            select(Certificate.id)
            .where(
                Certificate.material_type_expected == data.material_type_expected,
                Certificate.id != certificate_id,
            )
        )
        dup_result = await session.execute(stmt_dup)
        if dup_result.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Another certificate with this material type already exists.",
            )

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
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certificate not found",
        )

    await session.delete(certificate)
    await session.commit()
    return None
