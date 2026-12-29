"""Authentication routes under /api/auth."""

from fastapi import APIRouter

from app.api.routers.auth import login_user, register_user
from app.schemas.auth import TokenResponse

router = APIRouter(prefix="/api/auth", tags=["Auth (/api/auth)"])

router.add_api_route(
    "/register",
    register_user,
    methods=["POST"],
    response_model=TokenResponse,
    status_code=201,
)
router.add_api_route(
    "/login",
    login_user,
    methods=["POST"],
    response_model=TokenResponse,
)
