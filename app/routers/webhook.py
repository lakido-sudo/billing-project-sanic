from sanic import Blueprint
from sanic.response import json
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import APIError
from app.schemas import WebhookPayload
from app.services.payment_webhook import process_payment_webhook
from app.services.webhook import verify_signature
from app.utils import dumps, parse_body

webhook_bp = Blueprint("webhook", url_prefix="/webhooks")


@webhook_bp.post("/payment")
async def payment_webhook(request):
    db: AsyncSession = request.ctx.db
    payload = parse_body(request, WebhookPayload)

    if not verify_signature(
        payload.account_id,
        payload.amount,
        payload.transaction_id,
        payload.user_id,
        payload.signature,
    ):
        raise APIError("Invalid signature", 401)

    payment = await process_payment_webhook(db, payload)
    return json(dumps(payment), status=201)
