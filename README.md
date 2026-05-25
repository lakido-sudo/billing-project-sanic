# Billing Project (тестовое задание)

Асинхронное REST API на **Sanic** + **SQLAlchemy** + **PostgreSQL**.

## Сущности

- **Пользователь** — авторизация, просмотр счетов и платежей
- **Администратор** — CRUD пользователей, список пользователей со счетами
- **Счёт** — баланс, привязан к пользователю
- **Платёж** — уникальный `transaction_id` и сумма пополнения

## Учётные данные по умолчанию (из миграции)

| Роль          | Email               | Password        |
|---------------|---------------------|-----------------|
| Пользователь  | `user@example.com`  | `userpassword`  |
| Администратор | `admin@example.com` | `adminpassword` |

Тестовый счёт пользователя: `account_id = 1`, `user_id = 1`, баланс `0`.

Секрет для подписи вебхука (по умолчанию): `gfdmhghif38yrf9ew0jkf32`

## Запуск через Docker Compose

```bash
docker compose up --build
```

При старте контейнера `app` автоматически выполняется `alembic upgrade head`, затем запускается Sanic.

API: http://localhost:8000

## Запуск без Docker

### 1. PostgreSQL

Поднимите БД (локально или только контейнер БД):

```bash
docker compose up db -d
```

### 2. Зависимости

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Переменные окружения

Скопируйте `.env.example` в `.env` и при необходимости измените значения.

### 4. Миграции

```bash
alembic upgrade head
```

### 5. Запуск приложения

```bash
sanic app.main:app --host=0.0.0.0 --port=8000
```

## API

### Авторизация

```http
POST /auth/user/login
Content-Type: application/json

{"email": "user@example.com", "password": "userpassword"}
```

```http
POST /auth/admin/login
Content-Type: application/json

{"email": "admin@example.com", "password": "adminpassword"}
```

Ответ: `{"access_token": "...", "token_type": "bearer"}`

Дальнейшие запросы: заголовок `Authorization: Bearer <token>`.

### Пользователь

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/users/me` | Данные о себе (id, email, full_name) |
| GET | `/users/me/accounts` | Список счетов и балансов |
| GET | `/users/me/payments` | Список платежей |

### Администратор

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/admin/me` | Данные о себе |
| GET | `/admin/users` | Пользователи со счетами |
| POST | `/admin/users` | Создать пользователя |
| PUT | `/admin/users/<id>` | Обновить пользователя |
| DELETE | `/admin/users/<id>` | Удалить пользователя |

### Вебхук платежной системы

```http
POST /webhooks/payment
Content-Type: application/json
```

Тело запроса:

```json
{
  "transaction_id": "5eae174f-7cd0-472c-bd36-35660f00132b",
  "user_id": 1,
  "account_id": 1,
  "amount": 100,
  "signature": "7b47e41efe564a062029da3367bde8844bea0fb049f894687cee5d57f2858bc8"
}
```

Подпись: `SHA256("{account_id}{amount}{transaction_id}{user_id}{payment_secret_key}")`.

При обработке:

1. Проверяется подпись
2. Если счёт пользователя не существует — создаётся
3. Транзакция сохраняется в БД (уникальный `transaction_id`)
4. Сумма зачисляется на баланс счёта **только при первой обработке**

Повторный запрос с тем же `transaction_id` → **409 Conflict** (`Transaction already processed`), баланс не меняется.
Первый успешный запрос → **201 Created**.

### Smoke-тест (при запущенном API)

```bash
python scripts/smoke_test.py
# или: python scripts/smoke_test.py http://localhost:8000
```

### Проверка подписи (пример из ТЗ)

```bash
python3 -c "
from decimal import Decimal
from app.services.webhook import compute_signature
print(compute_signature(1, Decimal('100'), '5eae174f-7cd0-472c-bd36-35660f00132b', 1))
"
```

Ожидаемый результат: `7b47e41efe564a062029da3367bde8844bea0fb049f894687cee5d57f2858bc8`

## Структура проекта

```
app/
  config.py          # настройки (env, payment_secret_key, jwt)
  database.py        # async SQLAlchemy
  models.py          # User, Admin, Account, Payment
  schemas.py         # Pydantic-схемы
  security.py        # пароли и JWT
  services/webhook.py
  middleware.py
  main.py            # Sanic
  routers/           # auth, user, admin, webhook
migrations/
alembic.ini
docker-compose.yml
Dockerfile
entrypoint.sh
requirements.txt
```
