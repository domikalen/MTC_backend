import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from core.models.inspection import Certificate, InspectionRun
from core.schemas.inspection_run import (
    InspectionInput,
)
from services.inspection_validator import validate_inspection


def _make_basic_inspection_input() -> InspectionInput:
    """
    Build a minimal valid InspectionInput object.
    Only strictly required fields must be filled.
    """
    return InspectionInput(
        material_old_new="New Purchase",
        purchase_order="PO-123",
        company_item="ITEM-123",
        supplier_name="Supplier",
        manufacturer_name="Manufacturer",
        material_origin="Germany",
        certificate_type="3.1",
        certificate_number="CERT-1",
        certificate_for_raw="raw",
        standard="EN 10204",
        company_specification="SPEC-1",
        material_type="S355",
        element_description="Pipe",
        heat_number="H-1",
        serial_number="SN-1",
        size_value=None,
        size_unit=None,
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
        chem_analysis=[],
        heat_treatment_conditions=[],
        nace=None,
        comment=None,
    )


@pytest.mark.asyncio
async def test_validate_inspection_creates_run_and_selects_certificate(
    db_session: AsyncSession,
):
    # Create a simple active certificate template.
    cert = Certificate(
        name="Cert1",
        material_type_expected="S355",
        is_active=True,
    )
    db_session.add(cert)
    await db_session.commit()
    await db_session.refresh(cert)

    data = _make_basic_inspection_input()

    # Call the high-level validator.
    report = await validate_inspection(
        session=db_session,
        data=data,
        inspector_id=None,
    )

    # It must match our certificate.
    assert report.matched_certificate_id == cert.id
    assert report.inspection_run_id is not None

    # And it must store InspectionRun in DB.
    run = await db_session.get(InspectionRun, report.inspection_run_id)
    assert run is not None
    assert run.certificate_id == cert.id
    assert "report" in run.result_data
    assert "status" in run.result_data["report"]
