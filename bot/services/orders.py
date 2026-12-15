"""Buyurtma xabarlari: hunarmandga, sayyohga va zaxira sifatida adminga."""
import logging
from html import escape

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from bot import config
from bot.i18n import money, t
from bot.keyboards import order_kb

log = logging.getLogger(__name__)


def order_text(order: dict, lang: str, *, title: str = "order_title", customer: dict | None = None) -> str:
    lines = [t(lang, title, id=order["id"]), t(lang, f"st_{order['status']}"), ""]
    lines += [f"• {escape(i['name'])} × {i['qty']} = {money(i['price_uzs'] * i['qty'])}" for i in order["items"]]
    lines += ["", t(lang, "order_total", sum=money(order["total_uzs"])),
              t(lang, "order_artisan", name=escape(order["artisan_name"]))]
    if order["delivery"] == "delivery":
        lines.append(t(lang, "order_delivery", address=escape(order["address"] or "-")))
    else:
        lines.append(t(lang, "order_pickup"))
    if order["comment"]:
        lines.append(t(lang, "order_comment", text=escape(order["comment"])))
    if customer:
        name = escape(customer["full_name"] or str(customer["id"]))
        lines.append(t(lang, "order_customer", name=f'<a href="tg://user?id={customer["id"]}">{name}</a>'))
    return "\n".join(lines)


def can_manage(order: dict, user_id: int) -> bool:
    return user_id == order["artisan_user_id"] or bool(config.ADMIN_ID and user_id == config.ADMIN_ID)


async def notify_artisan(bot: Bot | None, repo, order_id: int) -> bool:
    """Yangi buyurtma xabari. Hunarmandga yetmasa (akkaunti yo'q, botni bloklagan) adminga boradi."""
    if bot is None:
        log.warning("Bot o'chiq: buyurtma №%s xabari yuborilmadi", order_id)
        return False
    customer = await repo.user((await repo.order(order_id))["user_id"])
    artisan_id = (await repo.order(order_id))["artisan_user_id"]
    for chat_id in dict.fromkeys(i for i in (artisan_id, config.ADMIN_ID) if i):
        lang = ((await repo.user(chat_id)) or {}).get("lang", "uz")
        order = await repo.order(order_id, lang)
        try:
            await bot.send_message(chat_id, order_text(order, lang, title="order_new", customer=customer),
                                   reply_markup=order_kb(lang, order))
            return True
        except TelegramAPIError as e:
            log.warning("Buyurtma №%s: %s ga xabar bormadi: %s", order_id, chat_id, e)
    return False


async def notify_tourist(bot: Bot, repo, order_id: int):
    order = await repo.order(order_id)
    lang = (await repo.user(order["user_id"]))["lang"]
    try:
        await bot.send_message(order["user_id"], t(
            lang, "order_changed", id=order_id, status=t(lang, f"st_{order['status']}"),
            name=escape(order["artisan_name"])))
    except TelegramAPIError as e:
        log.warning("Buyurtma №%s: sayyohga xabar bormadi: %s", order_id, e)
