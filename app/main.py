from pydantic import ValidationError
from sanic import Sanic, response
from sanic.exceptions import MethodNotAllowed, NotFound
from sanic.response import JSONResponse

from app.auth import api_error_response
from app.config import get_settings
from app.exceptions import APIError
from app.middleware import close_db_session, close_db_session_on_error, open_db_session
from app.routers.admin import admin_bp
from app.routers.auth import admin_auth_bp, user_auth_bp
from app.routers.user import user_bp
from app.routers.webhook import webhook_bp

settings = get_settings()

app = Sanic(settings.app_name)
app.config.RESPONSE_TIMEOUT = 120
app.config.DEBUG = settings.debug


@app.middleware("request")
async def setup_db(request):
    await open_db_session(request)


@app.middleware("response")
async def teardown_db(request, response):
    return await close_db_session(request, response)


@app.exception(APIError)
async def api_error_handler(request, exception: APIError):
    await close_db_session_on_error(request)
    return api_error_response(request, exception)


@app.exception(ValidationError)
async def validation_error_handler(request, exception: ValidationError):
    await close_db_session_on_error(request)
    return JSONResponse({"detail": exception.errors()}, status=422)


@app.exception(NotFound)
async def not_found_handler(request, _exception: NotFound):
    await close_db_session_on_error(request)
    return JSONResponse({"detail": "Not found"}, status=404)


@app.exception(MethodNotAllowed)
async def method_not_allowed_handler(request, _exception: MethodNotAllowed):
    await close_db_session_on_error(request)
    return JSONResponse({"detail": "Method not allowed"}, status=405)


@app.exception(Exception)
async def unhandled_error_handler(request, exception: Exception):
    await close_db_session_on_error(request)
    if settings.debug:
        return JSONResponse({"detail": str(exception)}, status=500)
    return JSONResponse({"detail": "Internal server error"}, status=500)


app.blueprint(user_auth_bp)
app.blueprint(admin_auth_bp)
app.blueprint(user_bp)
app.blueprint(admin_bp)
app.blueprint(webhook_bp)


@app.get("/")
async def root(_request):
    return response.json(
        {
            "service": settings.app_name,
            "status": "ok",
            "endpoints": {
                "health": "/health",
                "user_login": "POST /auth/user/login",
                "admin_login": "POST /auth/admin/login",
                "user_profile": "GET /users/me",
                "user_accounts": "GET /users/me/accounts",
                "user_payments": "GET /users/me/payments",
                "admin_users": "GET /admin/users",
                "payment_webhook": "POST /webhooks/payment",
            },
        }
    )


@app.get("/health")
async def health(_request):
    return response.json({"status": "ok"})


if __name__ == "__main__":
    app.run(host=settings.host, port=settings.port, dev=settings.debug)
