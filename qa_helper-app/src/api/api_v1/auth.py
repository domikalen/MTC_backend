from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.db import db_helper
from core.schemas.users import UserCreate, UserRead, Token
from core.schemas.account import EmailVerificationIn, EmailVerificationOut
from crud.users import create_user, authenticate_user
from crud.account import create_email_verification_token, verify_email_by_token
from core.security import create_access_token
from services.email_sender import send_verification_email

# Optional dependency for rate limiting. If the package is not installed,
# RateLimiter will be None and no rate limiting dependencies will be added.
try:
    from fastapi_limiter.depends import RateLimiter
except ImportError:  # pragma: no cover
    RateLimiter = None

router = APIRouter(
    prefix="/auth",
    tags=["Auth"],
)

SessionDep = Depends(db_helper.session_getter)

# Optional per-endpoint rate limiters.
register_limit_deps = (
    [Depends(RateLimiter(times=5, seconds=60))] if RateLimiter else []
)
login_limit_deps = (
    [Depends(RateLimiter(times=10, seconds=60))] if RateLimiter else []
)


@router.post("/register", response_model=UserRead, dependencies=register_limit_deps)
async def register_user(data: UserCreate, session: AsyncSession = SessionDep):
    """
    Register new user as NEW_USER with unverified email.
    Sends verification email with one-time token.
    """
    try:
        user = await create_user(session, data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    # ✅ DEV MODE: if mail sending is disabled, auto-verify email
    if not settings.mail.enabled:
        user.email_verified = True
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

    token = await create_email_verification_token(session, user)
    # Synchronous send is fine for low volume; can be moved to background task later.
    send_verification_email(user.email, token.token)

    return user


@router.get("/verify-email", response_model=EmailVerificationOut)
async def verify_email_get(
    token: str = Query(..., description="Email verification token"),
    session: AsyncSession = SessionDep,
) -> EmailVerificationOut:
    """
    Verify email by token (GET version for direct link click).
    Intended for calls from the frontend /verify-email page.
    """
    user = await verify_email_by_token(session, token)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired token",
        )
    return EmailVerificationOut(success=True, detail="Email verified successfully")


@router.post("/verify-email", response_model=EmailVerificationOut)
async def verify_email_post(
    data: EmailVerificationIn,
    session: AsyncSession = SessionDep,
) -> EmailVerificationOut:
    """
    Verify email by token (POST version for frontend call).
    """
    user = await verify_email_by_token(session, data.token)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired token",
        )
    return EmailVerificationOut(success=True, detail="Email verified successfully")


@router.post("/login", response_model=Token, dependencies=login_limit_deps)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: AsyncSession = SessionDep,
):
    """
    Authenticate user using OAuth2 password flow.

    - form_data.username contains user email.
    - form_data.password contains user password.
    """
    user = await authenticate_user(
        session,
        email=form_data.username,
        password=form_data.password,
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    access_token = create_access_token(str(user.id))
    return Token(access_token=access_token)
