from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import db_helper
from core.schemas.users import UserRead, UserCreate
from crud.users import get_all_users, create_user
from core.deps.auth import get_current_user

router = APIRouter(tags=["Users"])

SessionDep = Annotated[AsyncSession, Depends(db_helper.session_getter)]


@router.get("", response_model=list[UserRead])
async def list_users(session: SessionDep):
    """
    Return list of all users.

    Later you can restrict this endpoint to admin only.
    """
    return await get_all_users(session)


@router.post("", response_model=UserRead)
async def create_user_admin(user_in: UserCreate, session: SessionDep):
    """
    Create a new user (for admin usage).

    This uses the same validation and hashing logic as /auth/register.
    """
    try:
        user = await create_user(session, user_in)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    return user


@router.get("/me", response_model=UserRead)
async def get_me(current_user=Depends(get_current_user)):
    """
    Return the currently authenticated user.
    """
    return current_user
