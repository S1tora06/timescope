"""Barcha klaviaturalar va tugma ma'lumotlari."""
from urllib.parse import urlencode

from aiogram.filters.callback_data import CallbackData
from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton,
                           ReplyKeyboardMarkup, WebAppInfo)

from bot import config
from bot.db.repo import ORDER_NEXT
from bot.i18n import t


class MonCb(CallbackData, prefix="m"):
    action: str  # pick, open, audio, video, more, map, save
    id: int


class LangCb(CallbackData, prefix="l"):
    lang: str


class RouteCb(CallbackData, prefix="r"):
    id: int


class OrderCb(CallbackData, prefix="o"):
    id: int
    old: str
    new: str


class PassCb(CallbackData, prefix="p"):
    action: str


def _btn(text: str, cb: CallbackData) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=cb.pack())


def webapp_btn(text: str, **params) -> InlineKeyboardButton | None:
    """Mini App tugmasi. Parametrlar '?' orqali: '#' ni Telegram o'zi initData uchun ishlatadi."""
    if not config.WEBAPP_URL.startswith("https://"):
        return None
    url = config.WEBAPP_URL + (("&" if "?" in config.WEBAPP_URL else "?") + urlencode(params) if params else "")
    return InlineKeyboardButton(text=text, web_app=WebAppInfo(url=url))


def main_menu(lang: str) -> ReplyKeyboardMarkup:
    rows = [["btn_scan"], ["btn_map", "btn_routes"], ["btn_pass", "btn_cabinet"], ["btn_lang"]]
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t(lang, k)) for k in row] for row in rows], resize_keyboard=True)


def location_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=t(lang, "btn_send_location"), request_location=True)],
        [KeyboardButton(text=t(lang, "btn_back"))]], resize_keyboard=True)


def lang_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn(t(lang, "lang_name"), LangCb(lang=lang))] for lang in config.LANGS])


def options_kb(monuments: list[dict]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn(m["name"], MonCb(action="pick", id=m["id"]))] for m in monuments])


def monument_kb(lang: str, m: dict, unlocked: bool) -> InlineKeyboardMarkup:
    lock = "" if unlocked else "🔒 "
    on_map = (webapp_btn(t(lang, "btn_on_map"), screen="map", monument=m["id"])
              or _btn(t(lang, "btn_on_map"), MonCb(action="map", id=m["id"])))
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn((lock or "🎧 ") + t(lang, "btn_audio"), MonCb(action="audio", id=m["id"])),
         _btn((lock or "🎬 ") + t(lang, "btn_video"), MonCb(action="video", id=m["id"]))],
        [_btn((lock or "📖 ") + t(lang, "btn_more"), MonCb(action="more", id=m["id"]))],
        [on_map, _btn(t(lang, "btn_save"), MonCb(action="save", id=m["id"]))]])


def pass_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[_btn(t(lang, "btn_activate"), PassCb(action="activate"))]])


def routes_kb(routes: list[dict], unlocked: bool) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn(("🥾 " if unlocked else "🔒 ") + r["name"], RouteCb(id=r["id"]))] for r in routes])


def route_kb(lang: str, route_id: int, points: list[dict]) -> InlineKeyboardMarkup:
    rows = [[_btn(f"{p['seq']}. {p['name']}", MonCb(action="open", id=p["monument_id"]))]
            for p in points if p["monument_id"]]
    if btn := webapp_btn(t(lang, "btn_on_map"), screen="routes", route=route_id):
        rows.append([btn])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def order_kb(lang: str, order: dict) -> InlineKeyboardMarkup | None:
    """Hunarmand uchun: keyingi holat va bekor qilish. Yakunlangan buyurtmada tugma yo'q."""
    old = order["status"]
    if old not in ORDER_NEXT:
        return None
    new = ORDER_NEXT[old]
    return InlineKeyboardMarkup(inline_keyboard=[[
        _btn(t(lang, f"act_{new}"), OrderCb(id=order["id"], old=old, new=new)),
        _btn(t(lang, "act_reject" if old == "new" else "act_cancel"),
             OrderCb(id=order["id"], old=old, new="cancelled"))]])
