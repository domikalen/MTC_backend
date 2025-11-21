from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.models.inspection import (
    InspectionBook,
    InspectionRule,
    InspectionRuleType,
    InspectionSeverity,
)
from core.schemas.inspection_run import (
    InspectionInput,
    InspectionReport,
    InspectionStatus,
    RuleCheckResult,
    RuleCheckExpectation,
    RuleCheckFact,
    ViolationCode,
)


def _build_field_values_map(data: InspectionInput) -> Dict[int, object]:
    """
    Flatten non-chemistry field values into a simple dict:
    field_version_id -> value.
    """
    return dict(data.field_values or {})


def _build_chemistry_map(
    data: InspectionInput,
) -> Dict[int, Dict[str, Tuple[Optional[float], Optional[str]]]]:
    """
    Build nested map for chemistry values:

    {
        field_version_id: {
            "C": (value, unit),
            "Mn": (value, unit),
            ...
        },
        ...
    }
    """
    result: Dict[int, Dict[str, Tuple[Optional[float], Optional[str]]]] = {}
    for ch in data.chemistry_values or []:
        fv_id = ch.field_version_id
        bucket = result.setdefault(fv_id, {})
        for el in ch.elements:
            key = el.element_symbol.strip()
            bucket[key] = (el.value, el.unit)
    return result


def _check_required(
    value_present: bool,
    field_version_id: int,
    severity: InspectionSeverity,
    message: Optional[str],
    element_symbol: Optional[str] = None,
) -> RuleCheckResult:
    """
    Check that a value is present (non-empty).

    Severity comes from rule.severity (ERROR / WARN).
    """
    code = (
        ViolationCode.OK
        if value_present
        else ViolationCode.REQUIRED_MISSING
    )

    return RuleCheckResult(
        rule_id=0,
        field_version_id=field_version_id,
        element_symbol=element_symbol,
        code=code,
        severity=severity.value,
        message=message or "Required value is missing",
        expected=None,
        fact=None,
    )


def _check_number_range(
    value: Optional[float],
    unit: Optional[str],
    field_version_id: int,
    min_v: Optional[float],
    max_v: Optional[float],
    expected_unit: Optional[str],
    severity: InspectionSeverity,
    message: Optional[str],
    element_symbol: Optional[str] = None,
) -> RuleCheckResult:
    """
    Check numeric value against [min_v, max_v] and optional unit.
    """
    expected = RuleCheckExpectation(
        min_value=min_v,
        max_value=max_v,
        unit=expected_unit,
        allowed_values=None,
    )
    fact = RuleCheckFact(
        value=value,
        unit=unit,
        element_symbol=element_symbol,
    )

    if value is None:
        return RuleCheckResult(
            rule_id=0,
            field_version_id=field_version_id,
            element_symbol=element_symbol,
            code=ViolationCode.REQUIRED_MISSING,
            severity=severity.value,
            message=message or "Value is missing for range check",
            expected=expected,
            fact=fact,
        )

    if min_v is not None and value < float(min_v):
        code = ViolationCode.OUT_OF_RANGE
    elif max_v is not None and value > float(max_v):
        code = ViolationCode.OUT_OF_RANGE
    else:
        code = ViolationCode.OK

    return RuleCheckResult(
        rule_id=0,
        field_version_id=field_version_id,
        element_symbol=element_symbol,
        code=code,
        severity=severity.value,
        message=message,
        expected=expected,
        fact=fact,
    )


def _check_enum_allowed(
    value: Optional[object],
    field_version_id: int,
    allowed: Optional[List[str]],
    severity: InspectionSeverity,
    message: Optional[str],
) -> RuleCheckResult:
    """
    Check that a value is present in allowed list.
    """
    allowed_list = list(allowed or [])
    expected = RuleCheckExpectation(
        allowed_values=allowed_list,
    )
    fact = RuleCheckFact(value=value)

    if value is None:
        return RuleCheckResult(
            rule_id=0,
            field_version_id=field_version_id,
            code=ViolationCode.REQUIRED_MISSING,
            severity=severity.value,
            message=message or "Value is missing for enum check",
            expected=expected,
            fact=fact,
        )

    allowed_set = set(allowed_list)
    code = (
        ViolationCode.OK
        if str(value) in allowed_set
        else ViolationCode.NOT_IN_ALLOWED_VALUES
    )

    return RuleCheckResult(
        rule_id=0,
        field_version_id=field_version_id,
        code=code,
        severity=severity.value,
        message=message,
        expected=expected,
        fact=fact,
    )


async def validate_book_input(
    session: AsyncSession,
    book_id: int,
    data: InspectionInput,
) -> InspectionReport:
    """
    Validate input data against all rules in the given InspectionBook.

    Returns structured InspectionReport with:
    - status (PASSED / FAILED),
    - errors and warnings lists,
    - total_rules / checked_rules.
    """
    book = await session.get(InspectionBook, book_id)
    if not book:
        raise ValueError("InspectionBook not found")

    stmt = (
        select(InspectionRule)
        .where(InspectionRule.inspection_book_id == book_id)
        .order_by(InspectionRule.id)
    )
    result = await session.scalars(stmt)
    rules: List[InspectionRule] = list(result.all())

    total_rules = len(rules)
    checked_rules = 0

    field_values = _build_field_values_map(data)
    chemistry_map = _build_chemistry_map(data)

    errors: List[RuleCheckResult] = []
    warnings: List[RuleCheckResult] = []

    for rule in rules:
        checked_rules += 1

        simple_value = field_values.get(rule.field_version_id, None)

        chem_value: Optional[float] = None
        chem_unit: Optional[str] = None
        if rule.element_symbol:
            bucket = chemistry_map.get(rule.field_version_id, {})
            value_unit = bucket.get(rule.element_symbol.strip())
            if value_unit:
                chem_value, chem_unit = value_unit

        if rule.rule_type == InspectionRuleType.REQUIRED:
            if rule.element_symbol:
                exists = (
                    rule.field_version_id in chemistry_map
                    and rule.element_symbol.strip()
                    in chemistry_map[rule.field_version_id]
                    and chemistry_map[rule.field_version_id][
                        rule.element_symbol.strip()
                    ][0]
                    is not None
                )
                res = _check_required(
                    value_present=exists,
                    field_version_id=rule.field_version_id,
                    severity=rule.severity,
                    message=rule.message,
                    element_symbol=rule.element_symbol,
                )
            else:
                res = _check_required(
                    value_present=simple_value is not None,
                    field_version_id=rule.field_version_id,
                    severity=rule.severity,
                    message=rule.message,
                )

        elif rule.rule_type == InspectionRuleType.NUMBER_RANGE:
            if rule.element_symbol:
                # Chemistry numeric rule (per element)
                res = _check_number_range(
                    value=chem_value,
                    unit=chem_unit,
                    field_version_id=rule.field_version_id,
                    min_v=float(rule.min_value)
                    if rule.min_value is not None
                    else None,
                    max_v=float(rule.max_value)
                    if rule.max_value is not None
                    else None,
                    expected_unit=rule.unit,
                    severity=rule.severity,
                    message=rule.message,
                    element_symbol=rule.element_symbol,
                )
            else:
                # Regular numeric field
                numeric_value: Optional[float]
                try:
                    numeric_value = (
                        float(simple_value)
                        if simple_value is not None
                        else None
                    )
                except (TypeError, ValueError):
                    numeric_value = None

                res = _check_number_range(
                    value=numeric_value,
                    unit=None,
                    field_version_id=rule.field_version_id,
                    min_v=float(rule.min_value)
                    if rule.min_value is not None
                    else None,
                    max_v=float(rule.max_value)
                    if rule.max_value is not None
                    else None,
                    expected_unit=rule.unit,
                    severity=rule.severity,
                    message=rule.message,
                    element_symbol=None,
                )

        elif rule.rule_type == InspectionRuleType.ENUM_ALLOWED:
            res = _check_enum_allowed(
                value=simple_value,
                field_version_id=rule.field_version_id,
                allowed=list(rule.allowed_values or []),
                severity=rule.severity,
                message=rule.message,
            )

        else:
            # Placeholder for not yet implemented rule types (for example CHEMISTRY_RANGE)
            res = RuleCheckResult(
                rule_id=0,
                field_version_id=rule.field_version_id,
                code=ViolationCode.OK,
                severity=rule.severity.value,
                message=(
                    f"Rule type '{rule.rule_type}' is not implemented yet; skipped"
                ),
                expected=None,
                fact=None,
            )

        # Attach real rule id from DB
        res.rule_id = rule.id

        if res.code == ViolationCode.OK:
            # No violation, skip
            pass
        else:
            if rule.severity == InspectionSeverity.ERROR:
                errors.append(res)
            else:
                warnings.append(res)

    status = (
        InspectionStatus.PASSED
        if not errors
        else InspectionStatus.FAILED
    )

    return InspectionReport(
        status=status,
        errors=errors,
        warnings=warnings,
        total_rules=total_rules,
        checked_rules=checked_rules,
    )
