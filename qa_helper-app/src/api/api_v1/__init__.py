from fastapi import APIRouter
from core import settings
from .users import router as users_router
from .form_builder import router as form_builder_router
from .inspection import router as inspection_router
from .inspection_run import router as inspection_run_router
from .auth import router as auth_router

router = APIRouter(
    prefix=settings.api.v1.prefix
)

router.include_router(
    users_router,
    prefix=settings.api.v1.users
)

router.include_router(
    auth_router,
)

router.include_router(
    form_builder_router,
    prefix="/forms"
)

router.include_router(
    inspection_router,
    prefix="/inspections"
)

router.include_router(
    inspection_run_router,
    prefix="/inspection_run"
)

