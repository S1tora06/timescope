"""Yashirin marshrutlar: ro'yxat hammaga, nuqtalar faqat City Pass bilan."""
from html import escape

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from bot.handlers.passes import offer_pass
from bot.i18n import t, variants
from bot.keyboards import RouteCb, route_kb, routes_kb


def _line(lang: str, r: dict, unlocked: bool) -> str:
    return t(lang, "route_line", lock="" if unlocked else "🔒 ", name=escape(r["name"]),
             points=r["points_count"], km=f"{r['distance_m'] / 1000:.1f}", min=r["duration_min"])


async def cmd_routes(message: Message, lang: str, repo):
    unlocked = bool(await repo.active_pass(message.from_user.id))
    routes = await repo.routes(lang)
    text = "\n\n".join([t(lang, "routes_title")] + [_line(lang, r, unlocked) for r in routes])
    await message.answer(text, reply_markup=routes_kb(routes, unlocked))


async def open_route(cb: CallbackQuery, callback_data: RouteCb, lang: str, repo, bot: Bot):
    await cb.answer()
    route = await repo.route(callback_data.id, lang)
    if route is None:
        return
    if route["pass_required"] and not await repo.active_pass(cb.from_user.id):
        await offer_pass(bot, cb.from_user.id, lang, repo, locked=True)
        return
    points = await repo.route_points(route["id"], lang)
    stops = [f"<b>{p['seq']}. {escape(p['name'])}</b>\n{escape(p['note'])}" for p in points]
    await bot.send_message(cb.from_user.id, "\n\n".join([_line(lang, route, True), *stops, t(lang, "route_hint")]),
                           reply_markup=route_kb(lang, route["id"], points))


def build_router() -> Router:
    r = Router(name="routes")
    r.message.register(cmd_routes, Command("routes"))
    r.message.register(cmd_routes, F.text.in_(variants("btn_routes")))
    r.callback_query.register(open_route, RouteCb.filter())
    return r
