from sanic import Blueprint
from sanic.response import json
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import APIError
from app.models import Admin, User
from app.schemas import LoginRequest, TokenResponse
from app.security import create_access_token, verify_password
from app.utils import dumps, parse_body

user_auth_bp = Blueprint("user_auth", url_prefix="/auth/user")
admin_auth_bp = Blueprint("admin_auth", url_prefix="/auth/admin")


@user_auth_bp.post("/login")
async def user_login(request):
    db: AsyncSession = request.ctx.db
    payload = parse_body(request, LoginRequest)

    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise APIError("Invalid email or password", 401)

    token = create_access_token(user.id, "user")
    return json(dumps(TokenResponse(access_token=token)))


@admin_auth_bp.post("/login")
async def admin_login(request):
    db: AsyncSession = request.ctx.db
    payload = parse_body(request, LoginRequest)

    result = await db.execute(select(Admin).where(Admin.email == payload.email))
    admin = result.scalar_one_or_none()
    if admin is None or not verify_password(payload.password, admin.hashed_password):
        raise APIError("Invalid email or password", 401)

    token = create_access_token(admin.id, "admin")
    return json(dumps(TokenResponse(access_token=token)))
