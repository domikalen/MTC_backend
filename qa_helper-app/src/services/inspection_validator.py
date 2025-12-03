from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.models.inspection import (
    Certificate,
    CertificateChemRange,
    InspectionRun,
    InspectionStatusEnum,
)
from core.schemas.inspection_run import (
    InspectionInput,
    InspectionReport,
    InspectionStatus,
    FieldCheckResult,
    ViolationCode,
)


def _is_empty(value: object | None) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def _check_required(
    field: str,
    value: object | None,
    errors: List[FieldCheckResult],
) -> None:
    if _is_empty(value):
        errors.append(
            FieldCheckResult(
                field=field,
                code=ViolationCode.REQUIRED_MISSING,
                message="Value is required",
                expected=None,
                actual=None,
            )
        )


def _check_equals(
    field: str,
    actual: Optional[str],
    expected: Optional[str],
    errors: List[FieldCheckResult],
    message: str,
) -> None:
    if expected is None:
        return
    if actual is None or actual.strip() == "":
        errors.append(
            FieldCheckResult(
                field=field,
                code=ViolationCode.REQUIRED_MISSING,
                message="Value is required",
                expected=expected,
                actual=None,
            )
        )
        return
    if actual != expected:
        errors.append(
            FieldCheckResult(
                field=field,
                code=ViolationCode.NOT_EQUAL,
                message=message,
                expected=expected,
                actual=actual,
            )
        )


def _check_range(
    field: str,
    value: Optional[float],
    min_value: Optional[float],
    max_value: Optional[float],
    errors: List[FieldCheckResult],
) -> None:
    if value is None:
        return
    if min_value is None and max_value is None:
        return

    out_of_range = False
    if min_value is not None and value < float(min_value):
        out_of_range = True
    if max_value is not None and value > float(max_value):
        out_of_range = True

    if out_of_range:
        errors.append(
            FieldCheckResult(
                field=field,
                code=ViolationCode.OUT_OF_RANGE,
                message="Value is out of allowed range",
                expected={
                    "min": min_value,
                    "max": max_value,
                },
                actual=value,
            )
        )


def _to_serializable(obj):
    """
    Рекурсивно превращает Decimal и прочие нестандартные типы
    в JSON-совместимые (float / list / dict / примитивы).
    """
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, dict):
        return {k: _to_serializable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_serializable(v) for v in obj]
    return obj


def _validate_against_certificate(
    certificate: Certificate,
    data: InspectionInput,
) -> List[FieldCheckResult]:
    """
    Прогоняет один сертификат против одного инспекционного ввода.
    Возвращает список ошибок (если пустой — сертификат полностью подходит).
    """
    errors: List[FieldCheckResult] = []

    # Required basic fields
    for field_name in [
        "purchase_order",
        "company_item",
        "supplier_name",
        "manufacturer_name",
        "material_origin",
        "certificate_type",
        "certificate_number",
        "standard",
        "material_type",
        "element_description",
        "heat_number",
    ]:
        _check_required(field_name, getattr(data, field_name), errors)

    # Equality checks vs certificate expectations
    _check_equals(
        field="material_type",
        actual=data.material_type,
        expected=certificate.material_type_expected,
        errors=errors,
        message="Material type does not match certificate",
    )

    _check_equals(
        field="element_description",
        actual=data.element_description,
        expected=certificate.element_description_expected,
        errors=errors,
        message="Element description does not match certificate",
    )

    _check_equals(
        field="heat_number",
        actual=data.heat_number,
        expected=certificate.heat_number_expected,
        errors=errors,
        message="Heat number does not match certificate",
    )

    _check_equals(
        field="serial_number",
        actual=data.serial_number,
        expected=certificate.serial_number_expected,
        errors=errors,
        message="Serial number does not match certificate",
    )

    # Numeric ranges
    _check_range(
        field="size_value",
        value=data.size_value,
        min_value=certificate.size_min,
        max_value=certificate.size_max,
        errors=errors,
    )
    _check_range(
        field="length_value",
        value=data.length_value,
        min_value=certificate.length_min,
        max_value=certificate.length_max,
        errors=errors,
    )
    _check_range(
        field="width_value",
        value=data.width_value,
        min_value=certificate.width_min,
        max_value=certificate.width_max,
        errors=errors,
    )
    _check_range(
        field="weight_value",
        value=data.weight_value,
        min_value=certificate.weight_min,
        max_value=certificate.weight_max,
        errors=errors,
    )
    _check_range(
        field="tensile_strength_value",
        value=data.tensile_strength_value,
        min_value=certificate.tensile_min,
        max_value=certificate.tensile_max,
        errors=errors,
    )
    _check_range(
        field="yield_strength_value",
        value=data.yield_strength_value,
        min_value=certificate.yield_min,
        max_value=certificate.yield_max,
        errors=errors,
    )
    _check_range(
        field="elongation_value",
        value=data.elongation_value,
        min_value=certificate.elongation_min,
        max_value=certificate.elongation_max,
        errors=errors,
    )
    _check_range(
        field="charpy_impact_value",
        value=data.charpy_impact_value,
        min_value=certificate.charpy_energy_min,
        max_value=certificate.charpy_energy_max,
        errors=errors,
    )
    _check_range(
        field="charpy_impact_temp_value",
        value=data.charpy_impact_temp_value,
        min_value=certificate.charpy_temp_min,
        max_value=certificate.charpy_temp_max,
        errors=errors,
    )
    _check_range(
        field="hardness_value",
        value=data.hardness_value,
        min_value=certificate.hardness_min,
        max_value=certificate.hardness_max,
        errors=errors,
    )
    _check_range(
        field="hic_value",
        value=data.hic_value,
        min_value=certificate.hic_min,
        max_value=certificate.hic_max,
        errors=errors,
    )

    # NACE check
    if certificate.nace_required is not None and data.nace is not None:
        expected_str = "YES" if certificate.nace_required else "NO"
        actual_norm = data.nace.strip().upper()
        if actual_norm not in ("YES", "NO"):
            errors.append(
                FieldCheckResult(
                    field="nace",
                    code=ViolationCode.NOT_EQUAL,
                    message="NACE value must be YES or NO",
                    expected=expected_str,
                    actual=data.nace,
                )
            )
        elif actual_norm != expected_str:
            errors.append(
                FieldCheckResult(
                    field="nace",
                    code=ViolationCode.NOT_EQUAL,
                    message="NACE requirement does not match certificate",
                    expected=expected_str,
                    actual=data.nace,
                )
            )

    # Chemistry ranges
    chem_values: Dict[str, float] = {
        item.element_symbol.strip().upper(): item.value
        for item in data.chem_analysis
    }

    if certificate.chem_ranges:
        for chem_rule in certificate.chem_ranges:
            symbol = chem_rule.element_symbol.strip().upper()
            actual_value = chem_values.get(symbol)

            if actual_value is None:
                errors.append(
                    FieldCheckResult(
                        field=f"chem_{symbol}",
                        code=ViolationCode.REQUIRED_MISSING,
                        message=f"Chemistry value for {symbol} is missing",
                        expected={
                            "min": chem_rule.min_percent,
                            "max": chem_rule.max_percent,
                        },
                        actual=None,
                    )
                )
                continue

            _check_range(
                field=f"chem_{symbol}",
                value=actual_value,
                min_value=chem_rule.min_percent,
                max_value=chem_rule.max_percent,
                errors=errors,
            )

    return errors


async def validate_inspection(
    session: AsyncSession,
    data: InspectionInput,
    inspector_id: Optional[int] = None,
) -> InspectionReport:
    stmt = (
        select(Certificate)
        .where(Certificate.is_active.is_(True))
        .options(selectinload(Certificate.chem_ranges))
    )
    result = await session.scalars(stmt)
    certificates: List[Certificate] = list(result.all())

    if not certificates:
        raise ValueError("No active certificates defined")

    per_certificate: List[Tuple[Certificate, List[FieldCheckResult]]] = []
    for cert in certificates:
        errors = _validate_against_certificate(cert, data)
        per_certificate.append((cert, errors))

    best_certificate, best_errors = min(
        per_certificate,
        key=lambda item: len(item[1]),
    )

    status = (
        InspectionStatus.PASSED
        if not best_errors
        else InspectionStatus.FAILED
    )

    raw_result_data = {
        "input": data.model_dump(),
        "report": {
            "status": status.value,
            "errors": [err.model_dump() for err in best_errors],
            "certificate_id": best_certificate.id,
            "certificate_name": best_certificate.name,
            "inspector_id": inspector_id,
        },
    }

    result_data = _to_serializable(raw_result_data)

    run = InspectionRun(
        certificate_id=best_certificate.id,
        inspector_id=inspector_id,
        status=InspectionStatusEnum(status.value).value,
        result_data=result_data,
        heat_number=data.heat_number,
        material_type=data.material_type,
    )

    session.add(run)
    await session.commit()
    await session.refresh(run)

    return InspectionReport(
        status=status,
        errors=best_errors,
        inspection_run_id=run.id,
    )
