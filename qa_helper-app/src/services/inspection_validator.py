from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional, Tuple, Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.models.inspection import (
    Certificate,
    CertificateChemRange,
    CertificateHeatTreatmentRange,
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

# ---------------------------------------------------------------------------
# Field labels for nicer error messages
# ---------------------------------------------------------------------------

FIELD_LABELS: Dict[str, str] = {
    "material_old_new": "Material old/new",
    "purchase_order": "Purchase order / contract / request",
    "company_item": "Company item",
    "supplier_name": "Supplier name",
    "manufacturer_name": "Manufacturer name",
    "material_origin": "Material origin (country)",
    "certificate_type": "Certificate type",
    "certificate_number": "Certificate number",
    "certificate_for_raw": "Certificate for raw/final",
    "standard": "Standard",
    "company_specification": "Company specification",
    "material_type": "Material type",
    "element_description": "Element description",
    "heat_number": "Heat number",
    "serial_number": "Serial number",
    "size_value": "Size",
    "size_unit": "Size unit",
    "length_value": "Length",
    "length_unit": "Length unit",
    "width_value": "Width",
    "width_unit": "Width unit",
    "weight_value": "Weight",
    "weight_unit": "Weight unit",
    "tensile_strength_value": "Tensile strength",
    "tensile_strength_unit": "Tensile strength unit",
    "yield_strength_value": "Yield strength",
    "yield_strength_unit": "Yield strength unit",
    "elongation_value": "Elongation",
    "charpy_impact_value": "Charpy impact energy",
    "charpy_impact_temp_value": "Charpy impact temperature",
    "charpy_impact_temp_unit": "Charpy impact temperature unit",
    "hardness_value": "Hardness",
    "hardness_scale": "Hardness scale",
    "hic_value": "HIC test",
    "nace": "NACE",
    "comment": "Comment",
    "ce_value": "Carbon equivalent (CE)",
}


def _pretty_field_name(field_key: str) -> str:
    """Return a human-readable label for a field key."""
    if field_key.startswith("chem_"):
        symbol = field_key[5:]
        return f"Chemistry {symbol}"
    if field_key.startswith("heat_treatment_"):
        condition = field_key[len("heat_treatment_") :]
        return f"Heat treatment {condition}"
    return FIELD_LABELS.get(field_key, field_key.replace("_", " ").capitalize())


# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------


def _is_empty(value: Any | None) -> bool:
    """Return True if the given value should be treated as empty."""
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def _float_or_none(value: Optional[Any]) -> Optional[float]:
    """Convert value to float if possible, otherwise return None."""
    if value is None:
        return None
    if isinstance(value, Decimal):
        return float(value)
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _format_range(min_value: Optional[Any], max_value: Optional[Any]) -> str:
    """Format a numeric range as a user-friendly string."""
    min_f = _float_or_none(min_value)
    max_f = _float_or_none(max_value)

    if min_f is not None and max_f is not None:
        return f"{min_f} – {max_f}"
    if min_f is not None:
        return f">= {min_f}"
    if max_f is not None:
        return f"<= {max_f}"
    return ""


def _add_error(
    field_key: str,
    code: ViolationCode,
    message: str,
    errors: List[FieldCheckResult],
    expected: Any = None,
    actual: Any = None,
) -> None:
    """Append a new field error to the list."""
    errors.append(
        FieldCheckResult(
            field=_pretty_field_name(field_key),
            code=code,
            message=message,
            expected=expected,
            actual=actual,
        )
    )


def _check_required(
    field_key: str,
    value: Any | None,
    errors: List[FieldCheckResult],
) -> None:
    """Check that a required value is provided."""
    if _is_empty(value):
        _add_error(
            field_key=field_key,
            code=ViolationCode.REQUIRED_MISSING,
            message="Value is required",
            errors=errors,
        )


def _check_equals(
    field_key: str,
    actual: Optional[str],
    expected: Optional[str],
    errors: List[FieldCheckResult],
    message: str,
) -> None:
    """Check equality between actual and expected values."""
    if expected is None:
        return

    if _is_empty(actual):
        _add_error(
            field_key=field_key,
            code=ViolationCode.REQUIRED_MISSING,
            message="Value is required",
            errors=errors,
            expected=expected,
            actual=None,
        )
        return

    if actual != expected:
        _add_error(
            field_key=field_key,
            code=ViolationCode.NOT_EQUAL,
            message=message,
            errors=errors,
            expected=expected,
            actual=actual,
        )


def _check_range(
    field_key: str,
    value: Optional[float],
    min_value: Optional[Any],
    max_value: Optional[Any],
    errors: List[FieldCheckResult],
) -> None:
    """Validate that a numeric value is within the configured range."""
    if value is None:
        return
    if min_value is None and max_value is None:
        return

    min_f = _float_or_none(min_value)
    max_f = _float_or_none(max_value)

    out_of_range = False
    if min_f is not None and value < min_f:
        out_of_range = True
    if max_f is not None and value > max_f:
        out_of_range = True

    if out_of_range:
        expected_str = _format_range(min_value, max_value) or None
        _add_error(
            field_key=field_key,
            code=ViolationCode.OUT_OF_RANGE,
            message="Value is out of allowed range",
            errors=errors,
            expected=expected_str,
            actual=value,
        )


# ---------------------------------------------------------------------------
# CE calculations and checks
# ---------------------------------------------------------------------------


CE_REQUIRED_ELEMENTS = ("C", "Mn", "Cr", "Mo", "V", "Ni", "Cu")


def _get_chem_value(chem_values: Dict[str, float], symbol: str) -> float:
    """Helper to read chemistry dict in a case-insensitive way."""
    return float(chem_values.get(symbol.upper(), 0.0))


def _compute_ce(chem_values: Dict[str, float]) -> float:
    """Compute carbon equivalent (CE) based on the provided chemistry values."""
    c = _get_chem_value(chem_values, "C")
    mn = _get_chem_value(chem_values, "Mn")
    cr = _get_chem_value(chem_values, "Cr")
    mo = _get_chem_value(chem_values, "Mo")
    v = _get_chem_value(chem_values, "V")
    ni = _get_chem_value(chem_values, "Ni")
    cu = _get_chem_value(chem_values, "Cu")

    return float(c) + float(mn) / 6.0 + (float(cr) + float(mo) + float(v)) / 5.0 + (
        float(cu) + float(ni)
    ) / 15.0


def _validate_ce_rules(
    certificate: Certificate,
    data: InspectionInput,
    chem_values: Dict[str, float],
    errors: List[FieldCheckResult],
) -> Optional[Dict[str, Any]]:
    """
    Apply carbon equivalent (CE) rules if CE is required for the certificate.

    Returns a dict with CE-related details (for report extras) or None if CE
    rules are not applicable.
    """
    if not getattr(certificate, "ce_required", False):
        return None

    # Missing required CE elements (case-insensitive)
    missing_elements: List[str] = [
        el for el in CE_REQUIRED_ELEMENTS if chem_values.get(el.upper()) is None
    ]

    used_values: Dict[str, float] = {
        el: float(chem_values.get(el.upper(), 0.0)) for el in CE_REQUIRED_ELEMENTS
    }

    if missing_elements:
        for el in missing_elements:
            _add_error(
                field_key=f"chem_{el}",
                code=ViolationCode.REQUIRED_MISSING,
                message=f"Chemistry value for {el} is required to calculate carbon equivalent",
                errors=errors,
                expected="Provide chemistry value",
                actual=None,
            )
        return {
            "required": True,
            "calculated": False,
            "missing_elements": missing_elements,
        }

    ce_value = _compute_ce(used_values)

    # Determine CE limits based on size
    size_value = data.size_value
    if size_value is not None and size_value < 4:
        max_ce = 0.38
        size_group = "<4"
    else:
        max_ce = 0.43
        size_group = ">=4 or unknown"

    if ce_value > max_ce:
        _add_error(
            field_key="ce_value",
            code=ViolationCode.OUT_OF_RANGE,
            message="Carbon equivalent is above allowed maximum",
            errors=errors,
            expected=f"<= {max_ce}",
            actual=round(ce_value, 4),
        )

    # Micro-alloy limits (Nb and V)
    nb_limit = 0.02
    v_limit = 0.05

    nb_value_raw = chem_values.get("NB") or chem_values.get("Nb")
    v_value_raw = chem_values.get("V")

    if nb_value_raw is not None:
        nb_value = float(nb_value_raw)
        if nb_value > nb_limit:
            _add_error(
                field_key="chem_Nb",
                code=ViolationCode.OUT_OF_RANGE,
                message="Niobium content is above allowed maximum for this CE",
                errors=errors,
                expected=f"<= {nb_limit}",
                actual=nb_value,
            )

    if v_value_raw is not None:
        v_value = float(v_value_raw)
        if v_value > v_limit:
            _add_error(
                field_key="chem_V",
                code=ViolationCode.OUT_OF_RANGE,
                message="Vanadium content is above allowed maximum for this CE",
                errors=errors,
                expected=f"<= {v_limit}",
                actual=v_value,
            )

    return {
        "required": True,
        "calculated": True,
        "value": round(ce_value, 4),
        "size_group": size_group,
        "size_value": size_value,
        "size_unit": data.size_unit,
        "max_ce": max_ce,
        "nb_limit": nb_limit,
        "v_limit": v_limit,
        "elements": used_values,
    }


# ---------------------------------------------------------------------------
# Main per-certificate validation
# ---------------------------------------------------------------------------


def _build_errors_for_certificate(
    certificate: Certificate,
    data: InspectionInput,
) -> Tuple[List[FieldCheckResult], Dict[str, Any]]:
    """
    Validate inspection input against a single certificate and return:
    - list of field errors
    - dict with extra details (CE, heat treatment, etc.)
    """
    errors: List[FieldCheckResult] = []
    extras: Dict[str, Any] = {}

    # Required basic fields
    # NOTE: by business requirement we NO LONGER validate:
    #   - certificate_number
    #   - element_description
    #   - heat_number
    #   - serial_number
    required_fields = [
        "purchase_order",
        "company_item",
        "supplier_name",
        "manufacturer_name",
        "material_origin",
        "certificate_type",
        "standard",
        "material_type",
    ]
    for field_name in required_fields:
        _check_required(field_name, getattr(data, field_name), errors)

    # Origin rule: for China or India only 3.2 is allowed
    origin = (data.material_origin or "").strip().lower()
    cert_type_raw = (data.certificate_type or "").strip()
    if origin in {"china", "india"} and cert_type_raw != "3.2":
        _add_error(
            field_key="certificate_type",
            code=ViolationCode.NOT_EQUAL,
            message=(
                "Certificate type must be 3.2 for materials originating "
                "from China or India"
            ),
            errors=errors,
            expected="3.2",
            actual=data.certificate_type,
        )

    # Equality checks vs certificate expectations
    # Only material_type is matched to the certificate template now.
    _check_equals(
        field_key="material_type",
        actual=data.material_type,
        expected=certificate.material_type_expected,
        errors=errors,
        message="Material type does not match certificate",
    )

    # Geometry and mechanical ranges
    _check_range(
        field_key="size_value",
        value=data.size_value,
        min_value=certificate.size_min,
        max_value=certificate.size_max,
        errors=errors,
    )
    _check_range(
        field_key="length_value",
        value=data.length_value,
        min_value=certificate.length_min,
        max_value=certificate.length_max,
        errors=errors,
    )
    _check_range(
        field_key="width_value",
        value=data.width_value,
        min_value=certificate.width_min,
        max_value=certificate.width_max,
        errors=errors,
    )
    _check_range(
        field_key="weight_value",
        value=data.weight_value,
        min_value=certificate.weight_min,
        max_value=certificate.weight_max,
        errors=errors,
    )
    _check_range(
        field_key="tensile_strength_value",
        value=data.tensile_strength_value,
        min_value=certificate.tensile_min,
        max_value=certificate.tensile_max,
        errors=errors,
    )
    _check_range(
        field_key="yield_strength_value",
        value=data.yield_strength_value,
        min_value=certificate.yield_min,
        max_value=certificate.yield_max,
        errors=errors,
    )
    _check_range(
        field_key="elongation_value",
        value=data.elongation_value,
        min_value=certificate.elongation_min,
        max_value=certificate.elongation_max,
        errors=errors,
    )
    _check_range(
        field_key="charpy_impact_value",
        value=data.charpy_impact_value,
        min_value=certificate.charpy_energy_min,
        max_value=certificate.charpy_energy_max,
        errors=errors,
    )
    _check_range(
        field_key="charpy_impact_temp_value",
        value=data.charpy_impact_temp_value,
        min_value=certificate.charpy_temp_min,
        max_value=certificate.charpy_temp_max,
        errors=errors,
    )
    _check_range(
        field_key="hardness_value",
        value=data.hardness_value,
        min_value=certificate.hardness_min,
        max_value=certificate.hardness_max,
        errors=errors,
    )
    _check_range(
        field_key="hic_value",
        value=data.hic_value,
        min_value=certificate.hic_min,
        max_value=certificate.hic_max,
        errors=errors,
    )

    # NACE requirement
    if certificate.nace_required is True:
        nace_value = (data.nace or "").strip().upper() if data.nace else ""
        if nace_value != "YES":
            _add_error(
                field_key="nace",
                code=ViolationCode.NOT_EQUAL,
                message="NACE must be YES for this certificate",
                errors=errors,
                expected="YES",
                actual=data.nace,
            )

    # Chemistry ranges
    chem_values: Dict[str, float] = {}
    for item in data.chem_analysis:
        symbol = (item.element_symbol or "").strip().upper()
        if not symbol:
            continue
        chem_values[symbol] = float(item.value)

    for chem_range in certificate.chem_ranges:
        assert isinstance(chem_range, CertificateChemRange)
        symbol = (chem_range.element_symbol or "").strip().upper()
        if not symbol:
            continue

        min_p = chem_range.min_percent
        max_p = chem_range.max_percent
        if min_p is None and max_p is None:
            continue

        actual_value = chem_values.get(symbol)
        if actual_value is None:
            expected_str = _format_range(min_p, max_p) or "Value must be provided"
            _add_error(
                field_key=f"chem_{symbol}",
                code=ViolationCode.REQUIRED_MISSING,
                message=f"Chemistry value for {symbol} is missing",
                errors=errors,
                expected=expected_str,
                actual=None,
            )
        else:
            _check_range(
                field_key=f"chem_{symbol}",
                value=actual_value,
                min_value=min_p,
                max_value=max_p,
                errors=errors,
            )

    # Heat treatment ranges
    if certificate.heat_treatment_ranges:
        ht_input: Dict[str, Any] = {}
        for cond in data.heat_treatment_conditions:
            name = (cond.condition_type or "").strip()
            if not name:
                continue
            ht_input[name] = cond

        ht_details: List[Dict[str, Any]] = []
        for ht_range in certificate.heat_treatment_ranges:
            assert isinstance(ht_range, CertificateHeatTreatmentRange)
            cond_name = ht_range.condition_type
            field_key = f"heat_treatment_{cond_name}"

            input_cond = ht_input.get(cond_name)
            if input_cond is None:
                _add_error(
                    field_key=field_key,
                    code=ViolationCode.REQUIRED_MISSING,
                    message=f"Heat treatment condition {cond_name} is required",
                    errors=errors,
                )
                continue

            # Optional unit check
            if (
                ht_range.temp_unit
                and input_cond.temp_unit
                and ht_range.temp_unit != input_cond.temp_unit
            ):
                _add_error(
                    field_key=field_key,
                    code=ViolationCode.NOT_EQUAL,
                    message=f"Temperature unit for {cond_name} does not match certificate",
                    errors=errors,
                    expected=ht_range.temp_unit,
                    actual=input_cond.temp_unit,
                )

            _check_range(
                field_key=field_key,
                value=input_cond.temperature_value,
                min_value=ht_range.temp_min,
                max_value=ht_range.temp_max,
                errors=errors,
            )

            ht_details.append(
                {
                    "condition_type": cond_name,
                    "value": input_cond.temperature_value,
                    "unit": input_cond.temp_unit,
                    "min": _float_or_none(ht_range.temp_min),
                    "max": _float_or_none(ht_range.temp_max),
                }
            )

        if ht_details:
            extras["heat_treatment"] = ht_details

    # CE-related checks and details
    ce_details = _validate_ce_rules(
        certificate=certificate,
        data=data,
        chem_values=chem_values,
        errors=errors,
    )
    if ce_details is not None:
        extras["ce"] = ce_details

    return errors, extras


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


async def validate_inspection(
    session: AsyncSession,
    data: InspectionInput,
    inspector_id: Optional[int],
) -> InspectionReport:
    """
    Validate inspection input against all active certificates, pick the best
    matching certificate, store InspectionRun and return a high-level report.
    """
    stmt = (
        select(Certificate)
        .options(
            selectinload(Certificate.chem_ranges),
            selectinload(Certificate.heat_treatment_ranges),
        )
        .where(Certificate.is_active.is_(True))
        .order_by(Certificate.id)
    )

    result = await session.scalars(stmt)
    certificates: List[Certificate] = list(result.unique().all())

    if not certificates:
        raise ValueError("No active certificates found")

    best_certificate: Optional[Certificate] = None
    best_errors: List[FieldCheckResult] = []
    best_extras: Dict[str, Any] = {}

    # Evaluate all active certificates and keep the one with the fewest errors
    for cert in certificates:
        cert_errors, cert_extras = _build_errors_for_certificate(cert, data)
        if best_certificate is None or len(cert_errors) < len(best_errors):
            best_certificate = cert
            best_errors = cert_errors
            best_extras = cert_extras

    assert best_certificate is not None

    passed = len(best_errors) == 0
    status_enum = InspectionStatusEnum.PASSED if passed else InspectionStatusEnum.FAILED
    status_schema = InspectionStatus.PASSED if passed else InspectionStatus.FAILED

    # Build JSON-safe payload for result_data
    errors_payload = [err.model_dump() for err in best_errors]

    result_payload: Dict[str, Any] = {
        "input": data.model_dump(),
        "report": {
            "status": status_schema.value,
            "errors": errors_payload,
        },
    }
    if best_extras:
        result_payload["extras"] = best_extras

    run = InspectionRun(
        certificate_id=best_certificate.id,
        inspector_id=inspector_id,
        status=status_enum.value,
        result_data=result_payload,
        heat_number=data.heat_number,
        material_type=data.material_type,
    )

    session.add(run)
    await session.commit()
    await session.refresh(run)

    return InspectionReport(
        status=status_schema,
        errors=best_errors,
        inspection_run_id=run.id,
        matched_certificate_id=best_certificate.id,
        matched_certificate_number=best_certificate.name,
    )
