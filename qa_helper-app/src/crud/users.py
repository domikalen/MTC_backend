from typing import Optional, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.models.user import User, UserRole
from core.schemas.users import UserCreate
from core.security import hash_password, verify_password


async def get_all_users(session: AsyncSession) -> List[User]:
    """
    Return all users ordered by id.
    """
    stmt = select(User).order_by(User.id)
    result = await session.scalars(stmt)
    return list(result.all())


async def get_user_by_email(
    session: AsyncSession,
    email: str,
) -> Optional[User]:
    """
    Return a user by email or None if not found.
    """
    stmt = select(User).where(User.email == email)
    result = await session.scalars(stmt)
    return result.first()


async def get_user_by_username(
    session: AsyncSession,
    username: str,
) -> Optional[User]:
    """
    Return a user by username or None if not found.
    """
    stmt = select(User).where(User.username == username)
    result = await session.scalars(stmt)
    return result.first()


async def get_user_by_id(
    session: AsyncSession,
    user_id: int,
) -> Optional[User]:
    """
    Return a user by id or None if not found.
    """
    return await session.get(User, user_id)


async def create_user(
    session: AsyncSession,
    user_in: UserCreate,
) -> User:
    """
    Create a new user.

    Steps:
    - check that email is not already used,
    - check that username is not already used,
    - hash the password,
    - store the user in the database with default role INSPECTOR.
    """

    # 1) Check for existing email
    existing_email = await get_user_by_email(session, user_in.email)
    if existing_email is not None:
        raise ValueError("User with this email already exists.")

    # 2) Check for existing username
    existing_username = await get_user_by_username(
        session,
        user_in.username,
    )
    if existing_username is not None:
        raise ValueError("User with this username already exists.")

    # 3) Hash the password
    password_hashed = hash_password(user_in.password)

    # 4) Create ORM object
    user = User(
        email=user_in.email,
        username=user_in.username,
        first_name=user_in.first_name,
        last_name=user_in.last_name,
        password_hash=password_hashed,
        is_active=True,
        # New users are inspectors by default, not admins.
        role=UserRole.INSPECTOR,
        is_admin=False,
    )

    # 5) Save to DB
    session.add(user)
    await session.commit()
    await session.refresh(user)

    return user


async def authenticate_user(
    session: AsyncSession,
    email: str,
    password: str,
) -> Optional[User]:
    """
    Check user's credentials.

    Returns:
    - User object if email exists and password is correct,
    - None otherwise.
    """

    user = await get_user_by_email(session, email)
    if user is None:
        return None

    if not verify_password(password, user.password_hash):
        return None

    if not user.is_active:
        # You can decide later how to handle inactive users.
        return None

    return user
