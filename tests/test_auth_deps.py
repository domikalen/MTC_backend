import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from core.schemas.users import UserCreate
from core.models.user import UserRole
from core.security import create_access_token
from crud.users import create_user
from core.deps.auth import (
    get_current_user,
    get_verified_user,
    get_observer_or_higher,
    get_inspector_or_higher,
    get_current_admin_user,
    get_current_superadmin,
)


@pytest.mark.asyncio
async def test_get_current_user_valid_and_invalid_token(
    db_session: AsyncSession,
):
    user_in = UserCreate(
        email="deps@example.com",
        username="deps_user",
        first_name="Deps",
        last_name="User",
        password="Password1!",
    )
    user = await create_user(db_session, user_in)

    valid_token = create_access_token(user.id)

    # Valid token returns the correct user
    current = await get_current_user(token=valid_token, session=db_session)
    assert current.id == user.id

    # Invalid token should raise HTTP 401
    with pytest.raises(HTTPException) as exc:
        await get_current_user(token="invalid_token", session=db_session)
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_verified_user_and_role_dependencies(
    db_session: AsyncSession,
):
    # Start with NEW_USER and not verified
    user_in = UserCreate(
        email="deps2@example.com",
        username="deps2_user",
        first_name="Deps2",
        last_name="User",
        password="Password1!",
    )
    user = await create_user(db_session, user_in)

    # get_verified_user should fail if email is not verified
    with pytest.raises(HTTPException) as exc1:
        await get_verified_user(current_user=user)
    assert exc1.value.status_code == 403

    # Mark email verified and set role to OBSERVER
    user.email_verified = True
    user.role = UserRole.OBSERVER
    await db_session.commit()
    await db_session.refresh(user)

    # Now get_verified_user should pass
    verified = await get_verified_user(current_user=user)
    assert verified.id == user.id

    # OBSERVER is allowed for get_observer_or_higher
    observer = await get_observer_or_higher(current_user=verified)
    assert observer.id == user.id

    # But OBSERVER is not enough for inspector_or_higher
    with pytest.raises(HTTPException) as exc2:
        await get_inspector_or_higher(current_user=verified)
    assert exc2.value.status_code == 403

    # Upgrade to INSPECTOR
    user.role = UserRole.INSPECTOR
    await db_session.commit()
    await db_session.refresh(user)

    inspector = await get_inspector_or_higher(current_user=user)
    assert inspector.id == user.id

    # Admin and superadmin checks
    user.role = UserRole.ADMIN
    await db_session.commit()
    await db_session.refresh(user)
    admin = await get_current_admin_user(current_user=user)
    assert admin.id == user.id

    # Admin is not superadmin
    with pytest.raises(HTTPException) as exc3:
        await get_current_superadmin(current_user=user)
    assert exc3.value.status_code == 403

    # Promote to SUPERADMIN
    user.role = UserRole.SUPERADMIN
    await db_session.commit()
    await db_session.refresh(user)

    superadmin = await get_current_superadmin(current_user=user)
    assert superadmin.id == user.id
