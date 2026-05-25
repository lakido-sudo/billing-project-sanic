from sanic import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_maker


async def open_db_session(request: Request) -> None:
    request.ctx._session_ctx = async_session_maker()
    request.ctx.db: AsyncSession = await request.ctx._session_ctx.__aenter__()
    request.ctx._db_closed = False


async def close_db_session(request: Request, response):
    if getattr(request.ctx, "_db_closed", True):
        return response

    session: AsyncSession = request.ctx.db
    ctx = request.ctx._session_ctx
    request.ctx._db_closed = True

    status = getattr(response, "status", 200)
    try:
        if status < 400:
            await session.commit()
        else:
            await session.rollback()
    except Exception:
        await session.rollback()
        raise
    finally:
        await ctx.__aexit__(None, None, None)

    return response


async def close_db_session_on_error(request: Request) -> None:
    if getattr(request.ctx, "_db_closed", True):
        return

    session: AsyncSession = request.ctx.db
    ctx = request.ctx._session_ctx
    request.ctx._db_closed = True

    await session.rollback()
    await ctx.__aexit__(None, None, None)
