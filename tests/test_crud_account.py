import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from core.schemas.users import UserCreate
from crud.users import create_user
from crud.account import (
    create_email_verification_token,
    verify_email_by_token,
)


@pytest.mark.asyncio
async def test_email_verification_happy_path(db_session: AsyncSession):
    # First create a user
    user_in = UserCreate(
        email="verify@example.com",
        username="verify_user",
        first_name="Verify",
        last_name="User",
        password="Password1!",
    )
    user = await create_user(db_session, user_in)

    token = await create_email_verification_token(
        session=db_session,
        user=user,
        expires_minutes=60,
    )

    assert token.id is not None
    assert token.user_id == user.id
    assert token.used is False

    # Before verification user.email_verified should be False
    await db_session.refresh(user)
    assert user.email_verified is False

    verified_user = await verify_email_by_token(db_session, token.token)
    assert verified_user is not None
    assert verified_user.id == user.id
    assert verified_user.email_verified is True

    # After verification token.used should be True
    await db_session.refresh(token)
    assert token.used is True


@pytest.mark.asyncio
async def test_email_verification_invalid_or_expired_token(
    db_session: AsyncSession,
):
    # Create a user and a token that is already expired
    user_in = UserCreate(
        email="expired@example.com",
        username="expired_user",
        first_name="Expired",
        last_name="User",
        password="Password1!",
    )
    user = await create_user(db_session, user_in)

    token = await create_email_verification_token(
        session=db_session,
        user=user,
        expires_minutes=-1,  # token expires in the past
    )

    # Expired token should not verify the user
    result_expired = await verify_email_by_token(db_session, token.token)
    assert result_expired is None

    # Unknown token should also return None
    result_unknown = await verify_email_by_token(
        db_session,
        "non-existing-token",
    )
    assert result_unknown is None
