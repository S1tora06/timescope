"""City Pass: holat, taklif va to'lovsiz demo faollashtirish (TZ 7.3)."""
from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from bot.i18n import t, variants
from bot.keyboards import PassCb, pass_kb
from bot.services import access


async def offer_pass(bot: Bot, chat_id: int, lang: str, repo, locked: bool = False):
    plan = await repo.plan()
    price = f"${plan['price_cents'] / 100:.2f}"
    text = (t(lang, "pass_offer") if locked else "") + t(lang, "pass_info", price=price, days=plan["days"])
    await bot.send_message(chat_id, text, reply_markup=pass_kb(lang))


async def cmd_pass(message: Message, lang: str, repo, bot: Bot):
    city_pass = await repo.active_pass(message.from_user.id)
    if city_pass:
        await message.answer(t(lang, "pass_active", days=access.days_left(city_pass["expires_at"]),
                               date=access.local_date(city_pass["expires_at"])))
    else:
        await offer_pass(bot, message.chat.id, lang, repo)


async def activate(cb: CallbackQuery, lang: str, repo, bot: Bot):
    city_pass, created = await repo.activate_pass(cb.from_user.id)
    await cb.answer()
    await bot.send_message(cb.from_user.id, t(
        lang, "pass_activated" if created else "pass_active",
        days=access.days_left(city_pass["expires_at"]), date=access.local_date(city_pass["expires_at"])))


def build_router() -> Router:
    r = Router(name="passes")
    r.message.register(cmd_pass, Command("pass"))
    r.message.register(cmd_pass, F.text.in_(variants("btn_pass")))
    r.callback_query.register(activate, PassCb.filter(F.action == "activate"))
    return r
