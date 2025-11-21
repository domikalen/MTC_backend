from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import db_helper
from core.schemas.users import UserCreate, UserRead, Token
from crud.users import create_user, get_user_by_email, authenticate_user
from core.security import create_access_token

router = APIRouter(
    prefix="/auth",
    tags=["Auth"],
)

# Dependency alias for DB session
SessionDep = Depends(db_helper.session_getter)


# -----------------------------
# Register new user
# -----------------------------
@router.post("/register", response_model=UserRead)
async def register_user(data: UserCreate, session: AsyncSession = SessionDep):
    """
    Create a new user in the system.
    """
    # Check if user with this email exists
    existing = await get_user_by_email(session, data.email)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists",
        )

    user = await create_user(session, data)
    return user


# -----------------------------
# Login endpoint (OAuth2 password flow)
# -----------------------------
@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: AsyncSession = SessionDep,
):
    """
    Authenticate user using OAuth2 password flow.

    NOTE:
    - `form_data.username` will contain user's email.
    - `form_data.password` will contain user's password.
    """

    # 1. Check credentials
    user = await authenticate_user(
        session,
        email=form_data.username,        # we treat "username" field as email
        password=form_data.password,
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    # 2. Generate JWT access token
    access_token = create_access_token(str(user.id))

    return Token(access_token=access_token)
