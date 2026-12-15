"""Barcha klaviaturalar va tugma ma'lumotlari."""
from urllib.parse import urlencode

from aiogram.filters.callback_data import CallbackData
from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton,
                           ReplyKeyboardMarkup, WebAppInfo)

from bot import config
from bot.db.repo import ORDER_NEXT
from bot.i18n import t
from bot.services import local_link
from bot.services.cities import CITIES


class MonCb(CallbackData, prefix="m"):
    action: str  # pick, open, audio, video, more, map, save
    id: int


class LangCb(CallbackData, prefix="l"):
    lang: str


class CityCb(CallbackData, prefix="c"):
    city: str


class RouteCb(CallbackData, prefix="r"):
    id: int


class OrderCb(CallbackData, prefix="o"):
    id: int
    old: str
    new: str


class PassCb(CallbackData, prefix="p"):
    action: str  # shahar slug'i; eski xabarlardagi "activate" joriy shaharni bildiradi


def _btn(text: str, cb: CallbackData) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=cb.pack())


def webapp_btn(text: str, user_id: int, **params) -> InlineKeyboardButton | None:
    """Mini App tugmasi. Parametrlar '?' orqali: '#' ni Telegram o'zi initData uchun ishlatadi."""
    if not config.WEBAPP_URL.startswith("https://"):
        if not config.LOCAL_URL:
            return None
        # HTTPS yo'q: Telegram ichida emas, shu kompyuter brauzerida ochiladi
        return InlineKeyboardButton(
            text=text, url=f"{config.LOCAL_URL}?{urlencode({**params, 'key': local_link.make(user_id)})}")
    url = config.WEBAPP_URL + (("&" if "?" in config.WEBAPP_URL else "?") + urlencode(params) if params else "")
    return InlineKeyboardButton(text=text, web_app=WebAppInfo(url=url))


def main_menu(lang: str) -> ReplyKeyboardMarkup:
    rows = [["btn_scan"], ["btn_map", "btn_walk"], ["btn_routes", "btn_pass"],
            ["btn_cabinet"], ["btn_city", "btn_lang"]]
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t(lang, k)) for k in row] for row in rows], resize_keyboard=True)


def location_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=t(lang, "btn_send_location"), request_location=True)],
        [KeyboardButton(text=t(lang, "btn_back"))]], resize_keyboard=True)


def lang_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn(t(lang, "lang_name"), LangCb(lang=lang))] for lang in config.LANGS])


def city_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn(f"{c['icon']} {c['name'][lang]}", CityCb(city=slug))] for slug, c in CITIES.items()])


def options_kb(monuments: list[dict]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn(m["name"], MonCb(action="pick", id=m["id"]))] for m in monuments])


def monument_kb(lang: str, m: dict, user_id: int, unlocked: bool, free_left: dict[str, int]) -> InlineKeyboardMarkup:
    def icon(feature: str, usual: str) -> str:
        return usual if unlocked or free_left[feature] else "🔒 "

    on_map = (webapp_btn(t(lang, "btn_on_map"), user_id, screen="map", monument=m["id"])
              or _btn(t(lang, "btn_on_map"), MonCb(action="map", id=m["id"])))
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn(icon("audio", "🎧 ") + t(lang, "btn_audio"), MonCb(action="audio", id=m["id"])),
         _btn(icon("video", "🎬 ") + t(lang, "btn_video"), MonCb(action="video", id=m["id"]))],
        [_btn(icon("more", "📖 ") + t(lang, "btn_more"), MonCb(action="more", id=m["id"]))],
        [on_map, _btn(t(lang, "btn_save"), MonCb(action="save", id=m["id"]))]])


def pass_kb(lang: str, city: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[_btn(t(lang, "btn_activate"), PassCb(action=city))]])


def routes_kb(routes: list[dict], unlocked: bool) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn(("🥾 " if unlocked else "🔒 ") + r["name"], RouteCb(id=r["id"]))] for r in routes])


def route_kb(lang: str, user_id: int, route_id: int, points: list[dict], on_map: bool) -> InlineKeyboardMarkup:
    rows = [[_btn(f"{p['seq']}. {p['name']}", MonCb(action="open", id=p["monument_id"]))]
            for p in points if p["monument_id"]]
    if on_map and (btn := webapp_btn(t(lang, "btn_on_map"), user_id, screen="routes", route=route_id)):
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
