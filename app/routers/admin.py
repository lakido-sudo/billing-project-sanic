from sanic import Blueprint
from sanic.response import json
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import require_admin
from app.exceptions import APIError
from app.models import Admin, User
from app.schemas import (
    AccountResponse,
    UserCreateRequest,
    UserResponse,
    UserSelfResponse,
    UserUpdateRequest,
    UserWithAccountsResponse,
)
from app.security import get_password_hash
from app.utils import dumps, parse_body

admin_bp = Blueprint("admin", url_prefix="/admin")


@admin_bp.get("/me")
@require_admin
async def get_me(request):
    admin: Admin = request.ctx.current_admin
    return json(dumps(UserSelfResponse.model_validate(admin)))


@admin_bp.get("/users")
@require_admin
async def list_users(request):
    db: AsyncSession = request.ctx.db
    result = await db.execute(
        select(User).options(selectinload(User.accounts)).order_by(User.id)
    )
    users = result.scalars().unique().all()
    response = [
        dumps(
            UserWithAccountsResponse(
                id=user.id,
                email=user.email,
                full_name=user.full_name,
                accounts=[AccountResponse.model_validate(a) for a in user.accounts],
            )
        )
        for user in users
    ]
    return json(response)


@admin_bp.post("/users")
@require_admin
async def create_user(request):
    db: AsyncSession = request.ctx.db
    payload = parse_body(request, UserCreateRequest)

    existing = await db.execute(select(User).where(User.email == payload.email))
    if existing.scalar_one_or_none():
        raise APIError("User with this email already exists", 400)

    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=get_password_hash(payload.password),
    )
    db.add(user)
    await db.flush()
    return json(dumps(UserResponse.model_validate(user)), status=201)


@admin_bp.put("/users/<user_id:int>")
@require_admin
async def update_user(request, user_id: int):
    db: AsyncSession = request.ctx.db
    payload = parse_body(request, UserUpdateRequest)

    if payload.email is None and payload.full_name is None and payload.password is None:
        raise APIError("At least one field must be provided", 400)

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise APIError("User not found", 404)

    if payload.email is not None:
        email_taken = await db.execute(
            select(User).where(User.email == payload.email, User.id != user_id)
        )
        if email_taken.scalar_one_or_none():
            raise APIError("User with this email already exists", 400)
        user.email = payload.email

    if payload.full_name is not None:
        user.full_name = payload.full_name

    if payload.password is not None:
        user.hashed_password = get_password_hash(payload.password)

    await db.flush()
    return json(dumps(UserResponse.model_validate(user)))


@admin_bp.delete("/users/<user_id:int>")
@require_admin
async def delete_user(request, user_id: int):
    db: AsyncSession = request.ctx.db

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise APIError("User not found", 404)

    await db.delete(user)
    await db.flush()
    return json({"detail": "User deleted"})
