from fastapi import APIRouter

from core import settings
from .users import router as users_router
from .auth import router as auth_router
from .certificates import router as certificates_router
from .inspection_run import router as inspection_run_router
from .account import router as account_router

router = APIRouter(
    prefix=settings.api.v1.prefix,
)

# Auth (/api/v1/auth/...)
router.include_router(auth_router)

# Users (/api/v1/users/...)
router.include_router(
    users_router,
    prefix=settings.api.v1.users,
)

# Certificates (/api/v1/certificates/...)
router.include_router(
    certificates_router,
    prefix="/certificates",
)

# Inspections (/api/v1/inspection_run/inspections/...)
router.include_router(
    inspection_run_router,
    prefix="/inspection_run",
)
router.include_router(account_router)
