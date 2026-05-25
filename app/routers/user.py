from sanic import Blueprint
from sanic.response import json
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import require_user
from app.models import Account, Payment, User
from app.schemas import AccountResponse, PaymentResponse, UserSelfResponse
from app.utils import dumps

user_bp = Blueprint("user", url_prefix="/users")


@user_bp.get("/me")
@require_user
async def get_me(request):
    user: User = request.ctx.current_user
    return json(dumps(UserSelfResponse.model_validate(user)))


@user_bp.get("/me/accounts")
@require_user
async def get_my_accounts(request):
    user: User = request.ctx.current_user
    db: AsyncSession = request.ctx.db

    result = await db.execute(
        select(Account).where(Account.user_id == user.id).order_by(Account.id)
    )
    accounts = result.scalars().all()
    return json([dumps(AccountResponse.model_validate(a)) for a in accounts])


@user_bp.get("/me/payments")
@require_user
async def get_my_payments(request):
    user: User = request.ctx.current_user
    db: AsyncSession = request.ctx.db

    result = await db.execute(
        select(Payment).where(Payment.user_id == user.id).order_by(Payment.created_at.desc())
    )
    payments = result.scalars().all()
    return json([dumps(PaymentResponse.model_validate(p)) for p in payments])
