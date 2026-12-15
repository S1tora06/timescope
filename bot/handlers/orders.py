"""Buyurtmalar ro'yxati va hunarmand tugmalari (TZ 7.4)."""
from aiogram import Bot, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from bot.i18n import t
from bot.keyboards import OrderCb, order_kb
from bot.services.orders import can_manage, notify_tourist, order_text


async def cmd_orders(message: Message, lang: str, repo):
    user_id = message.from_user.id
    managed = await repo.managed_orders(user_id, lang)
    if managed:
        await message.answer(t(lang, "orders_manage"))
        for order in managed:
            customer = await repo.user(order["user_id"])
            await message.answer(order_text(order, lang, customer=customer), reply_markup=order_kb(lang, order))
    mine = await repo.user_orders(user_id, lang, limit=5)
    if mine:
        await message.answer("\n\n".join([t(lang, "orders_title")] + [order_text(o, lang) for o in mine]))
    elif not managed:
        await message.answer(t(lang, "orders_empty"))


async def change_status(cb: CallbackQuery, callback_data: OrderCb, lang: str, repo, bot: Bot):
    order = await repo.order(callback_data.id, lang)
    if order is None or not can_manage(order, cb.from_user.id):
        await cb.answer(t(lang, "order_forbidden"), show_alert=True)
        return
    changed = await repo.change_order_status(order["id"], callback_data.old, callback_data.new)
    order = await repo.order(order["id"], lang)
    await cb.answer(t(lang, f"st_{order['status']}") if changed else t(lang, "order_outdated"))
    # Xabarni joriy holatga keltiramiz, eski tugmalar qolib ketmaydi
    customer = await repo.user(order["user_id"])
    if cb.message:
        try:
            await bot.edit_message_text(
                order_text(order, lang, customer=customer), chat_id=cb.message.chat.id,
                message_id=cb.message.message_id, reply_markup=order_kb(lang, order))
        except TelegramBadRequest:
            pass  # matn o'zgarmagan yoki xabar juda eski
    if changed:
        await notify_tourist(bot, repo, order["id"])


def build_router() -> Router:
    r = Router(name="orders")
    r.message.register(cmd_orders, Command("orders"))
    r.callback_query.register(change_status, OrderCb.filter())
    return r
