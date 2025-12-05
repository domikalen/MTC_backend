from typing import Optional, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.models.user import User, UserRole
from core.models.account import RoleChangeLog
from core.schemas.users import UserCreate
from core.security import hash_password, verify_password


async def get_all_users(session: AsyncSession) -> List[User]:
    """Return all users ordered by id."""
    stmt = select(User).order_by(User.id)
    result = await session.scalars(stmt)
    return list(result.all())


async def get_user_by_email(
    session: AsyncSession,
    email: str,
) -> Optional[User]:
    """Return a user by email or None if not found."""
    stmt = select(User).where(User.email == email)
    result = await session.scalars(stmt)
    return result.first()


async def get_user_by_username(
    session: AsyncSession,
    username: str,
) -> Optional[User]:
    """Return a user by username or None if not found."""
    stmt = select(User).where(User.username == username)
    result = await session.scalars(stmt)
    return result.first()


async def get_user_by_id(
    session: AsyncSession,
    user_id: int,
) -> Optional[User]:
    """Return a user by id or None if not found."""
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
    - store the user in the database with default role NEW_USER.
    """

    existing_email = await get_user_by_email(session, user_in.email)
    if existing_email is not None:
        raise ValueError("User with this email already exists.")

    existing_username = await get_user_by_username(session, user_in.username)
    if existing_username is not None:
        raise ValueError("User with this username already exists.")

    password_hashed = hash_password(user_in.password)

    user = User(
        email=user_in.email,
        username=user_in.username,
        first_name=user_in.first_name,
        last_name=user_in.last_name,
        password_hash=password_hashed,
        is_active=True,
        role=UserRole.NEW_USER,
        is_admin=False,
        email_verified=False,
    )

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
        return None

    return user


async def update_user_role(
    session: AsyncSession,
    user: User,
    new_role: UserRole,
    changed_by: Optional[User] = None,
) -> User:
    """
    Update user's role and keep legacy flags in sync.

    This also writes a RoleChangeLog entry to the audit table.
    """

    previous_role = user.role
    if previous_role == new_role:
        # Nothing to do; avoid writing useless audit entries.
        return user

    log = RoleChangeLog(
        user_id=user.id,
        previous_role=previous_role,
        new_role=new_role,
        changed_by_id=changed_by.id if changed_by else None,
    )

    user.role = new_role
    user.is_admin = new_role in (UserRole.ADMIN, UserRole.SUPERADMIN)

    session.add(log)
    await session.commit()
    await session.refresh(user)
    return user
