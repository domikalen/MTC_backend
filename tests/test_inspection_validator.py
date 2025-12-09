import pytest

from services.inspection_validator import (
    _compute_ce,
    _validate_ce_rules,
    _build_errors_for_certificate,
)
from core.models.inspection import Certificate
from core.schemas.inspection_run import (
    InspectionInput,
    ChemistryElementInput,
    FieldCheckResult,
    ViolationCode,
)


def test_compute_ce_basic():
    # Minimal example with C and Mn only.
    # Important: keys must be upper-case because the validator
    # stores element symbols as .upper() in the chem_values dict.
    chem = {
        "C": 0.12,
        "MN": 1.2,
        "CR": 0.0,
        "MO": 0.0,
        "V": 0.0,
        "NI": 0.0,
        "CU": 0.0,
    }

    ce = _compute_ce(chem)
    # CE = C + Mn/6 = 0.12 + 1.2/6 = 0.32
    assert pytest.approx(0.32, rel=1e-4) == ce


def _make_certificate_ce_required() -> Certificate:
    # Only fields that are required at Python level (not null) need to be set.
    # NACE is required here as well so we also cover NACE business rule.
    cert = Certificate(
        name="TestCert",
        material_type_expected="S355",
        ce_required=True,
        nace_required=True,
    )
    return cert


def _make_valid_inspection_input() -> InspectionInput:
    # Build a fully valid inspection input object that should match the test certificate.
    return InspectionInput(
        material_old_new="New Purchase",
        purchase_order="PO-1",
        company_item="ITEM-1",
        supplier_name="Supplier",
        manufacturer_name="Manufacturer",
        material_origin="Germany",
        certificate_type="3.1",
        certificate_number="CERT-1",
        certificate_for_raw="raw",
        standard="EN 10204",
        company_specification="SPEC",
        material_type="S355",
        element_description="Pipe",
        heat_number="H1",
        serial_number="SN1",
        size_value=10.0,
        size_unit="mm",
        length_value=None,
        length_unit=None,
        width_value=None,
        width_unit=None,
        weight_value=None,
        weight_unit=None,
        tensile_strength_value=None,
        tensile_strength_unit=None,
        yield_strength_value=None,
        yield_strength_unit=None,
        elongation_value=None,
        charpy_impact_value=None,
        charpy_impact_temp_value=None,
        charpy_impact_temp_unit=None,
        hardness_value=None,
        hardness_scale=None,
        hic_value=None,
        chem_analysis=[
            ChemistryElementInput(element_symbol="C", value=0.12),
            ChemistryElementInput(element_symbol="Mn", value=1.2),
            ChemistryElementInput(element_symbol="Cr", value=0.0),
            ChemistryElementInput(element_symbol="Mo", value=0.0),
            ChemistryElementInput(element_symbol="V", value=0.0),
            ChemistryElementInput(element_symbol="Ni", value=0.0),
            ChemistryElementInput(element_symbol="Cu", value=0.0),
        ],
        heat_treatment_conditions=[],
        nace="YES",
        comment=None,
    )


def test_validate_ce_rules_missing_elements():
    cert = _make_certificate_ce_required()
    data = _make_valid_inspection_input()

    # Leave only C and Mn in chemistry input.
    data.chem_analysis = [
        ChemistryElementInput(element_symbol="C", value=0.12),
        ChemistryElementInput(element_symbol="Mn", value=1.2),
    ]

    # Build chem_values dict similar to the real validator (upper-case keys).
    chem_values = {
        item.element_symbol.upper(): item.value
        for item in data.chem_analysis
    }

    errors: list[FieldCheckResult] = []
    ce_details = _validate_ce_rules(
        certificate=cert,
        data=data,
        chem_values=chem_values,
        errors=errors,
    )

    assert ce_details is not None
    assert ce_details["required"] is True
    assert ce_details["calculated"] is False

    missing = set(ce_details["missing_elements"])
    assert len(missing) > 0

    # For each missing element there should be a REQUIRED_MISSING error.
    for symbol in missing:
        assert any(
            err.code == ViolationCode.REQUIRED_MISSING and symbol in err.field
            for err in errors
        )


def test_build_errors_for_certificate_required_fields():
    cert = _make_certificate_ce_required()
    data = _make_valid_inspection_input()

    # Make some required fields empty to trigger REQUIRED_MISSING errors.
    data.purchase_order = ""
    data.company_item = "   "
    data.supplier_name = ""

    errors, extras = _build_errors_for_certificate(cert, data)

    missing_fields = {
        e.field for e in errors if e.code == ViolationCode.REQUIRED_MISSING
    }
    expected_missing = {
        "Purchase order / contract / request",
        "Company item",
        "Supplier name",
    }

    # All these human-friendly field names should appear in errors.
    assert expected_missing.issubset(missing_fields)
    # Extras are not important for this test, just check type.
    assert isinstance(extras, dict)


def test_build_errors_for_certificate_origin_and_material_type():
    cert = _make_certificate_ce_required()
    data = _make_valid_inspection_input()

    # Force a mismatch in material type and origin rule.
    data.material_type = "P235"
    data.material_origin = "China"
    data.certificate_type = "3.1"  # should be 3.2 for China/India.

    errors, _ = _build_errors_for_certificate(cert, data)

    # There should be an error for material type mismatch.
    assert any(
        e.code == ViolationCode.NOT_EQUAL and "Material type" in e.field
        for e in errors
    )

    # And an error for certificate_type rule for China/India.
    assert any(
        e.code == ViolationCode.NOT_EQUAL and "Certificate type" in e.field
        for e in errors
    )


def test_build_errors_for_certificate_all_ok():
    # Happy path: all data is within allowed ranges, CE is computed,
    # NACE is satisfied and no validation errors are returned.
    cert = _make_certificate_ce_required()
    data = _make_valid_inspection_input()

    errors, extras = _build_errors_for_certificate(cert, data)

    # No validation errors expected.
    assert errors == []

    # Extras should contain CE info because ce_required=True.
    assert isinstance(extras, dict)
    assert "ce" in extras

    ce_info = extras["ce"]
    assert ce_info.get("required") is True
    assert ce_info.get("calculated") is True

    # If both value and max_ce are present, CE value must be <= max_ce.
    if "value" in ce_info and "max_ce" in ce_info:
        assert ce_info["value"] <= ce_info["max_ce"]
