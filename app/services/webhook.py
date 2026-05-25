import hashlib
from decimal import Decimal

from app.config import get_settings


def _format_amount(amount: Decimal) -> str:
    if amount == amount.to_integral_value():
        return str(int(amount))
    return format(amount.normalize(), "f")


def build_signature_string(
    account_id: int,
    amount: Decimal,
    transaction_id: str,
    user_id: int,
) -> str:
    """Конкатенация: account_id + amount + transaction_id + user_id + secret_key."""
    settings = get_settings()
    return (
        f"{account_id}"
        f"{_format_amount(amount)}"
        f"{transaction_id}"
        f"{user_id}"
        f"{settings.payment_secret_key}"
    )


def compute_signature(
    account_id: int,
    amount: Decimal,
    transaction_id: str,
    user_id: int,
) -> str:
    return hashlib.sha256(
        build_signature_string(account_id, amount, transaction_id, user_id).encode()
    ).hexdigest()


def verify_signature(
    account_id: int,
    amount: Decimal,
    transaction_id: str,
    user_id: int,
    signature: str,
) -> bool:
    expected = compute_signature(account_id, amount, transaction_id, user_id)
    return expected == signature.lower()
