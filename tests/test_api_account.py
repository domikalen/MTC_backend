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
        first_name="Test",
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
async def test_role_request_and_approve_flow(
    client: AsyncClient,
    db_session: AsyncSession,
):
    # User who will request a higher role
    requester = await _create_verified_user(
        db_session,
        email="req@example.com",
        username="request_user",
        role=UserRole.OBSERVER,
    )

    # Superadmin who will approve the request
    superadmin = await _create_verified_user(
        db_session,
        email="super2@example.com",
        username="super2",
        role=UserRole.SUPERADMIN,
    )

    requester_token = create_access_token(requester.id)
    superadmin_token = create_access_token(superadmin.id)

    # 1) User creates a role change request OBSERVER -> INSPECTOR
    create_resp = await client.post(
        "/api/v1/account/role-requests",
        headers={"Authorization": f"Bearer {requester_token}"},
        json={"requested_role": "INSPECTOR", "comment": "Please promote"},
    )
    assert create_resp.status_code == 201
    req_data = create_resp.json()
    request_id = req_data["id"]
    assert req_data["requested_role"] == "INSPECTOR"
    assert req_data["status"] == "PENDING"

    # 2) Admin (superadmin) lists role requests
    list_resp = await client.get(
        "/api/v1/account/role-requests",
        headers={"Authorization": f"Bearer {superadmin_token}"},
    )
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert any(item["id"] == request_id for item in items)

    # 3) Superadmin approves the request
    decide_resp = await client.post(
        f"/api/v1/account/role-requests/{request_id}/decide",
        headers={"Authorization": f"Bearer {superadmin_token}"},
        json={"approve": True, "comment": "Approved"},
    )

    assert decide_resp.status_code == 200
    decided = decide_resp.json()
    assert decided["status"] == "APPROVED"

    # Verify user role in DB
    await db_session.refresh(requester)
    assert requester.role == UserRole.INSPECTOR
