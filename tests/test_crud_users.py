import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.models.user import UserRole
from core.models.account import RoleChangeLog
from core.schemas.users import UserCreate
from crud.users import (
    create_user,
    authenticate_user,
    update_user_role,
    get_user_by_email,
)


@pytest.mark.asyncio
async def test_create_user_success(db_session: AsyncSession):
    user_in = UserCreate(
        email="u1@example.com",
        username="user1",
        first_name="User",
        last_name="One",
        password="Password1!",
    )

    user = await create_user(db_session, user_in)

    assert user.id is not None
    assert user.email == user_in.email
    assert user.username == user_in.username
    assert user.role == UserRole.NEW_USER
    assert user.is_active is True
    assert user.email_verified is False


@pytest.mark.asyncio
async def test_create_user_duplicate_email(db_session: AsyncSession):
    user1 = UserCreate(
        email="dup@example.com",
        username="user_dup1",
        first_name="User",
        last_name="Dup1",
        password="Password1!",
    )
    await create_user(db_session, user1)

    user2 = UserCreate(
        email="dup@example.com",
        username="user_dup2",
        first_name="User",
        last_name="Dup2",
        password="Password1!",
    )

    with pytest.raises(ValueError) as exc_info:
        await create_user(db_session, user2)

    assert "User with this email already exists" in str(exc_info.value)


@pytest.mark.asyncio
async def test_create_user_duplicate_username(db_session: AsyncSession):
    user1 = UserCreate(
        email="user_a@example.com",
        username="same_name",
        first_name="User",
        last_name="A",
        password="Password1!",
    )
    await create_user(db_session, user1)

    user2 = UserCreate(
        email="user_b@example.com",
        username="same_name",
        first_name="User",
        last_name="B",
        password="Password1!",
    )

    with pytest.raises(ValueError) as exc_info:
        await create_user(db_session, user2)

    assert "User with this username already exists" in str(exc_info.value)


@pytest.mark.asyncio
async def test_authenticate_user_ok_and_fail(db_session: AsyncSession):
    incoming = UserCreate(
        email="auth@example.com",
        username="authuser",
        first_name="Auth",
        last_name="User",
        password="Password1!",
    )
    created = await create_user(db_session, incoming)

    # Correct credentials should authenticate
    auth_ok = await authenticate_user(
        db_session,
        email=incoming.email,
        password="Password1!",
    )
    assert auth_ok is not None
    assert auth_ok.id == created.id

    # Wrong password
    auth_wrong_password = await authenticate_user(
        db_session,
        email=incoming.email,
        password="WrongPass1!",
    )
    assert auth_wrong_password is None

    # Unknown email
    auth_unknown = await authenticate_user(
        db_session,
        email="unknown@example.com",
        password="Password1!",
    )
    assert auth_unknown is None


@pytest.mark.asyncio
async def test_update_user_role_creates_log_and_sets_admin_flag(
    db_session: AsyncSession,
):
    user_in = UserCreate(
        email="role@example.com",
        username="role_user",
        first_name="Role",
        last_name="User",
        password="Password1!",
    )
    user = await create_user(db_session, user_in)

    # At start user is NEW_USER and not admin
    assert user.role == UserRole.NEW_USER
    assert user.is_admin is False

    updated = await update_user_role(
        session=db_session,
        user=user,
        new_role=UserRole.ADMIN,
        changed_by=None,
    )

    assert updated.role == UserRole.ADMIN
    assert updated.is_admin is True

    # Reload user from DB
    reloaded = await get_user_by_email(db_session, user_in.email)
    assert reloaded is not None
    assert reloaded.role == UserRole.ADMIN
    assert reloaded.is_admin is True

    # One audit log entry should exist
    result = await db_session.scalars(select(RoleChangeLog))
    logs = list(result.all())
    assert len(logs) == 1
    log = logs[0]
    assert log.user_id == updated.id
    assert log.previous_role == UserRole.NEW_USER
    assert log.new_role == UserRole.ADMIN
