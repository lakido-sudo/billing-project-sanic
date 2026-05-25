#!/usr/bin/env python3
"""Smoke-тест API. Запуск: python scripts/smoke_test.py [BASE_URL]"""

import json
import sys
import urllib.error
import urllib.request
from decimal import Decimal

from app.services.webhook import compute_signature

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"


def request(method: str, path: str, body: dict | None = None, token: str | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(f"{BASE_URL}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return {"status": resp.status, "body": json.loads(resp.read().decode())}
    except urllib.error.HTTPError as exc:
        payload = exc.read().decode()
        try:
            body_data = json.loads(payload)
        except json.JSONDecodeError:
            body_data = payload
        return {"status": exc.code, "body": body_data}


def main() -> None:
    health = request("GET", "/health")
    assert health["status"] == 200, health
    print("OK /health")

    user_login = request(
        "POST",
        "/auth/user/login",
        {"email": "user@example.com", "password": "userpassword"},
    )
    assert user_login["status"] == 200, user_login
    user_token = user_login["body"]["access_token"]
    print("OK user login")

    me = request("GET", "/users/me", token=user_token)
    assert me["status"] == 200 and me["body"]["email"] == "user@example.com", me
    print("OK /users/me")

    accounts = request("GET", "/users/me/accounts", token=user_token)
    assert accounts["status"] == 200 and len(accounts["body"]) >= 1, accounts
    print("OK /users/me/accounts")

    tx_id = "smoke-test-tx-001"
    webhook_body = {
        "transaction_id": tx_id,
        "user_id": 1,
        "account_id": 1,
        "amount": 50,
        "signature": compute_signature(1, Decimal("50"), tx_id, 1),
    }
    webhook = request("POST", "/webhooks/payment", webhook_body)
    assert webhook["status"] == 201, webhook
    print("OK /webhooks/payment (first)")

    webhook_dup = request("POST", "/webhooks/payment", webhook_body)
    assert webhook_dup["status"] == 409, webhook_dup
    assert "already processed" in webhook_dup["body"]["detail"].lower(), webhook_dup
    print("OK /webhooks/payment duplicate rejected")

    accounts_after = request("GET", "/users/me/accounts", token=user_token)
    balance = Decimal(str(accounts_after["body"][0]["balance"]))
    assert balance == Decimal("50"), accounts_after
    print("OK balance not doubled")

    payments = request("GET", "/users/me/payments", token=user_token)
    assert payments["status"] == 200 and any(p["transaction_id"] == tx_id for p in payments["body"]), payments
    print("OK /users/me/payments")

    admin_login = request(
        "POST",
        "/auth/admin/login",
        {"email": "admin@example.com", "password": "adminpassword"},
    )
    assert admin_login["status"] == 200, admin_login
    admin_token = admin_login["body"]["access_token"]
    print("OK admin login")

    users = request("GET", "/admin/users", token=admin_token)
    assert users["status"] == 200 and len(users["body"]) >= 1, users
    print("OK /admin/users")

    print("\nAll smoke tests passed.")


if __name__ == "__main__":
    main()
