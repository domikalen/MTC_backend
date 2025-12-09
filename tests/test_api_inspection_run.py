import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from core.schemas.users import UserCreate
from core.models.user import UserRole, User
from core.models.inspection import Certificate
from core.security import create_access_token
from core.schemas.inspection_run import InspectionInput
from crud.users import create_user


async def _create_inspector(
    session: AsyncSession,
    email: str,
    username: str,
) -> User:
    """
    Helper that creates a verified inspector user.
    """
    user_in = UserCreate(
        email=email,
        username=username,
        first_name="Insp",
        last_name="User",
        password="Password1!",
    )
    user = await create_user(session, user_in)
    user.role = UserRole.INSPECTOR
    user.email_verified = True
    await session.commit()
    await session.refresh(user)
    return user


def _build_inspection_payload(material_type: str) -> dict:
    """
    Returns a dict that matches InspectionInput for JSON request.
    """
    data = InspectionInput(
        material_old_new="New Purchase",
        purchase_order="PO-999",
        company_item="ITEM-999",
        supplier_name="Supplier",
        manufacturer_name="Manufacturer",
        material_origin="Germany",
        certificate_type="3.1",
        certificate_number="CERT-999",
        certificate_for_raw="raw",
        standard="EN 10204",
        company_specification="SPEC-999",
        material_type=material_type,
        element_description="Pipe",
        heat_number="H-999",
        serial_number="SN-999",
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
    return data.model_dump()


@pytest.mark.asyncio
async def test_inspection_validate_and_history(
    client: AsyncClient,
    db_session: AsyncSession,
):
    # Create inspector user
    inspector = await _create_inspector(
        db_session,
        email="insp_api@example.com",
        username="insp_api",
    )
    token = create_access_token(inspector.id)

    # Create a certificate that will match material_type
    cert = Certificate(
        name="Cert-API",
        material_type_expected="S355",
        is_active=True,
    )
    db_session.add(cert)
    await db_session.commit()
    await db_session.refresh(cert)

    # 1) Validate inspection input via API
    payload = _build_inspection_payload(material_type="S355")

    validate_resp = await client.post(
        "/api/v1/inspection_run/inspections/validate",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
    )
    assert validate_resp.status_code == 200
    report = validate_resp.json()
    assert report["matched_certificate_id"] == cert.id
    assert report["inspection_run_id"] is not None

    run_id = report["inspection_run_id"]

    # 2) List inspections
    list_resp = await client.get(
        "/api/v1/inspection_run/inspections",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_resp.status_code == 200
    runs = list_resp.json()
    assert any(r["id"] == run_id for r in runs)

    # 3) Get inspection by id
    get_resp = await client.get(
        f"/api/v1/inspection_run/inspections/{run_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 200
    run = get_resp.json()
    assert run["id"] == run_id
    assert run["certificate_id"] == cert.id
