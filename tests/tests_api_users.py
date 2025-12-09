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
    Helper that creates a user, sets role and marks email as verified.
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
async def test_get_me_returns_current_user(
    client: AsyncClient,
    db_session: AsyncSession,
):
    user = await _create_verified_user(
        db_session,
        email="me@example.com",
        username="me_user",
        role=UserRole.OBSERVER,
    )
    token = create_access_token(user.id)

    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == user.email
    assert data["username"] == user.username


@pytest.mark.asyncio
async def test_list_users_requires_admin(
    client: AsyncClient,
    db_session: AsyncSession,
):
    admin = await _create_verified_user(
        db_session,
        email="admin@example.com",
        username="admin_user",
        role=UserRole.ADMIN,
    )
    observer = await _create_verified_user(
        db_session,
        email="observer@example.com",
        username="observer_user",
        role=UserRole.OBSERVER,
    )

    admin_token = create_access_token(admin.id)
    observer_token = create_access_token(observer.id)

    # Admin can list all users.
    resp_admin = await client.get(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp_admin.status_code == 200
    users_list = resp_admin.json()
    assert len(users_list) >= 2

    # Non-admin should receive 403 Forbidden.
    resp_non_admin = await client.get(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {observer_token}"},
    )
    assert resp_non_admin.status_code == 403


@pytest.mark.asyncio
async def test_change_user_role_demotes_user_via_api(
    client: AsyncClient,
    db_session: AsyncSession,
):
    # SUPERADMIN performing demotion of another user.
    superadmin = await _create_verified_user(
        db_session,
        email="super@example.com",
        username="super_user",
        role=UserRole.SUPERADMIN,
    )
    target = await _create_verified_user(
        db_session,
        email="inspector@example.com",
        username="insp_user",
        role=UserRole.INSPECTOR,
    )

    token = create_access_token(superadmin.id)

    resp = await client.post(
        f"/api/v1/users/{target.id}/role",
        headers={"Authorization": f"Bearer {token}"},
        json={"new_role": "OBSERVER"},
    )

    assert resp.status_code == 200
    data = resp.json()
    assert data["role"] == "OBSERVER"

    # Verify in DB
    await db_session.refresh(target)
    assert target.role == UserRole.OBSERVER

    # Same superadmin must NOT be able to change own role.
    resp_self = await client.post(
        f"/api/v1/users/{superadmin.id}/role",
        headers={"Authorization": f"Bearer {token}"},
        json={"new_role": "OBSERVER"},
    )
    assert resp_self.status_code == 400
