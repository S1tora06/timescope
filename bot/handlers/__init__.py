"""Dispatcher'ni yig'ish: middleware, xatolar va barcha handlerlar."""
import logging
from html import escape

from aiogram import BaseMiddleware, Bot, Dispatcher
from aiogram.exceptions import TelegramAPIError
from aiogram.types import ErrorEvent

from bot import config
from bot.handlers import admin, orders, passes, routes, scan, start
from bot.i18n import t

log = logging.getLogger(__name__)


class UserMiddleware(BaseMiddleware):
    """Foydalanuvchini bazaga yozadi va handlerlarga lang, city, is_new beradi."""

    async def __call__(self, handler, event, data):
        tg = data.get("event_from_user")
        if tg is None or tg.is_bot:
            return None
        repo = data["repo"]
        data["is_new"] = await repo.user(tg.id) is None
        user = await repo.upsert_user(tg.id, tg.username, tg.full_name)
        data["lang"], data["city"] = user["lang"], user["city"]
        return await handler(event, data)


async def on_error(event: ErrorEvent, bot: Bot, repo):
    """Xato logga va adminga, foydalanuvchiga esa tushunarli xabar."""
    log.exception("Handler xatosi", exc_info=event.exception)
    source = event.update.message or event.update.callback_query
    user_id = source.from_user.id if source and source.from_user else None
    user = await repo.user(user_id) if user_id else None
    messages = [(user_id, t((user or {}).get("lang", "uz"), "error"))] if user_id else []
    if config.ADMIN_ID:
        detail = f"⚠️ {type(event.exception).__name__}: {event.exception}"
        messages.append((config.ADMIN_ID, escape(detail[:1000])))
    for chat_id, text in messages:
        try:
            await bot.send_message(chat_id, text)
        except TelegramAPIError:
            pass
    return True


def build_dispatcher(repo) -> Dispatcher:
    dp = Dispatcher(repo=repo)
    dp.message.outer_middleware(UserMiddleware())
    dp.edited_message.outer_middleware(UserMiddleware())  # jonli lokatsiya yangilanishlari
    dp.callback_query.outer_middleware(UserMiddleware())
    dp.errors.register(on_error)
    # start oxirida: unda "tushunarsiz xabar" uchun umumiy handler bor
    for module in (scan, passes, routes, orders, admin, start):
        dp.include_router(module.build_router())
    return dp
