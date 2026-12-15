"""Admin buyruqlari."""
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message

from bot import config
from bot.i18n import money, t


async def cmd_stats(message: Message, lang: str, repo):
    s = await repo.stats()
    await message.answer(t(lang, "stats", sales=money(s.pop("sales_uzs")), **s))


def build_router() -> Router:
    r = Router(name="admin")
    r.message.register(cmd_stats, Command("stats"), F.from_user.id == config.ADMIN_ID)
    return r
