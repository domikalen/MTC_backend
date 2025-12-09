import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from core.schemas.users import UserCreate
from core.models.user import UserRole
from core.security import create_access_token
from crud.users import create_user


async def _create_verified_user(
    session: AsyncSession,
    email: str,
    username: str,
    role: UserRole,
):
    """
    Helper that creates a user with given role and verified email.
    """
    user_in = UserCreate(
        email=email,
        username=username,
        first_name="Cert",
        last_name="User",
        password="Password1!",
    )
    user = await create_user(session, user_in)
    user.role = role
    user.email_verified = True
    await session.commit()
    await session.refresh(user)
    return user


@pytest.mark.asyncio
async def test_certificates_crud_flow(
    client: AsyncClient,
    db_session: AsyncSession,
):
    # Admin user for create/update/delete
    admin = await _create_verified_user(
        db_session,
        email="cert_admin@example.com",
        username="cert_admin",
        role=UserRole.ADMIN,
    )
    token = create_access_token(admin.id)

    # 1) Create certificate
    create_payload = {
        "material_type_expected": "S355",
        "description": "Test requirement",
        "is_active": True,
    }

    create_resp = await client.post(
        "/api/v1/certificates",
        headers={"Authorization": f"Bearer {token}"},
        json=create_payload,
    )
    assert create_resp.status_code == 201
    cert_data = create_resp.json()
    cert_id = cert_data["id"]
    assert cert_data["material_type_expected"] == "S355"

    # 2) List certificates
    list_resp = await client.get(
        "/api/v1/certificates",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert any(item["id"] == cert_id for item in items)

    # 3) Get single certificate
    get_resp = await client.get(
        f"/api/v1/certificates/{cert_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 200
    single = get_resp.json()
    assert single["id"] == cert_id

    # 4) Update certificate
    update_resp = await client.put(
        f"/api/v1/certificates/{cert_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"description": "Updated description"},
    )
    assert update_resp.status_code == 200
    updated = update_resp.json()
    assert updated["description"] == "Updated description"

    # 5) Delete certificate
    delete_resp = await client.delete(
        f"/api/v1/certificates/{cert_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert delete_resp.status_code == 204

    # 6) Ensure it is not found anymore
    get_deleted_resp = await client.get(
        f"/api/v1/certificates/{cert_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_deleted_resp.status_code == 404
