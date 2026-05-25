from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import APIError
from app.models import Account, Payment, User
from app.schemas import PaymentResponse, WebhookPayload


def _amounts_equal(left: Decimal, right: Decimal) -> bool:
    return Decimal(left) == Decimal(right)


def _ensure_duplicate_matches(existing: Payment, payload: WebhookPayload) -> None:
    if (
        existing.user_id != payload.user_id
        or existing.account_id != payload.account_id
        or not _amounts_equal(existing.amount, payload.amount)
    ):
        raise APIError("Transaction id already used with different parameters", 409)


async def _get_existing_payment(db: AsyncSession, transaction_id: str) -> Payment | None:
    result = await db.execute(
        select(Payment)
        .where(Payment.transaction_id == transaction_id)
        .with_for_update()
    )
    return result.scalar_one_or_none()


async def _get_or_create_account(
    db: AsyncSession,
    payload: WebhookPayload,
) -> Account:
    result = await db.execute(
        select(Account)
        .where(Account.id == payload.account_id)
        .with_for_update()
    )
    account = result.scalar_one_or_none()

    if account is not None:
        if account.user_id != payload.user_id:
            raise APIError("Account belongs to another user", 400)
        return account

    account = Account(
        id=payload.account_id,
        user_id=payload.user_id,
        balance=Decimal("0.00"),
    )
    db.add(account)
    await db.flush()
    return account


async def process_payment_webhook(db: AsyncSession, payload: WebhookPayload) -> PaymentResponse:
    existing = await _get_existing_payment(db, payload.transaction_id)
    if existing is not None:
        _ensure_duplicate_matches(existing, payload)
        raise APIError("Transaction already processed", 409)

    user_result = await db.execute(select(User).where(User.id == payload.user_id))
    if user_result.scalar_one_or_none() is None:
        raise APIError("User not found", 404)

    account = await _get_or_create_account(db, payload)

    payment = Payment(
        transaction_id=payload.transaction_id,
        user_id=payload.user_id,
        account_id=account.id,
        amount=payload.amount,
    )
    db.add(payment)

    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        existing = await db.scalar(
            select(Payment).where(Payment.transaction_id == payload.transaction_id)
        )
        if existing is None:
            raise APIError("Transaction processing conflict, retry later", 409) from None
        _ensure_duplicate_matches(existing, payload)
        raise APIError("Transaction already processed", 409) from None

    account.balance = Decimal(account.balance) + payload.amount
    await db.flush()

    return PaymentResponse.model_validate(payment)
