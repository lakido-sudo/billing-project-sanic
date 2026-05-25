from functools import wraps

from sanic import Request
from sanic.response import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import APIError
from app.models import Admin, User
from app.security import decode_access_token


def _extract_bearer_token(request: Request) -> str:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise APIError("Missing or invalid Authorization header", 401)
    return auth_header[7:]


def require_user(handler):
    @wraps(handler)
    async def wrapper(request: Request, *args, **kwargs):
        token = _extract_bearer_token(request)
        decoded = decode_access_token(token)
        if decoded is None or decoded[1] != "user":
            raise APIError("Invalid or expired token", 401)

        db: AsyncSession = request.ctx.db
        result = await db.execute(select(User).where(User.id == decoded[0]))
        user = result.scalar_one_or_none()
        if user is None:
            raise APIError("User not found", 401)

        request.ctx.current_user = user
        return await handler(request, *args, **kwargs)

    return wrapper


def require_admin(handler):
    @wraps(handler)
    async def wrapper(request: Request, *args, **kwargs):
        token = _extract_bearer_token(request)
        decoded = decode_access_token(token)
        if decoded is None or decoded[1] != "admin":
            raise APIError("Invalid or expired token", 401)

        db: AsyncSession = request.ctx.db
        result = await db.execute(select(Admin).where(Admin.id == decoded[0]))
        admin = result.scalar_one_or_none()
        if admin is None:
            raise APIError("Admin not found", 401)

        request.ctx.current_admin = admin
        return await handler(request, *args, **kwargs)

    return wrapper


def api_error_response(request: Request, exc: APIError) -> JSONResponse:
    return JSONResponse({"detail": exc.message}, status=exc.status_code)
