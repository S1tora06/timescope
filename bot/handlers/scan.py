"""Obidani skanerlash oqimi va obida kartochkasi tugmalari (TZ 7.2)."""
import io
import logging
import time
from html import escape

from aiogram import Bot, F, Router
from aiogram.enums import ChatAction
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from bot import config
from bot.handlers.passes import offer_pass
from bot.i18n import t, variants
from bot.keyboards import MonCb, location_kb, main_menu, monument_kb, options_kb
from bot.services import access, tts
from bot.services import scan as scan_service
from bot.services.geo import nearby

log = logging.getLogger(__name__)
LOCATION_TTL = 15 * 60  # eski lokatsiya boshqa obidaga xalaqit bermasin
_photo_ids: dict[str, str] = {}  # obida rasmi Telegram'ga bir marta yuklanadi


async def cmd_scan(message: Message, state: FSMContext, lang: str):
    await state.clear()
    await message.answer(t(lang, "scan_intro"), reply_markup=location_kb(lang))


async def got_location(message: Message, state: FSMContext, lang: str, repo):
    loc = message.location
    await state.set_data({"lat": loc.latitude, "lon": loc.longitude, "at": time.time()})
    near = nearby(await repo.monuments(lang), loc.latitude, loc.longitude, config.SCAN_RADIUS_M)
    if near:
        lines = "\n".join(f"• {escape(m['name'])} ({m['distance_m']} m)" for m in near[:3])
        text = t(lang, "location_near", list=lines)
    else:
        text = t(lang, "location_none")
    await message.answer(text, reply_markup=main_menu(lang))


def _saved_location(data: dict) -> tuple[float, float] | None:
    return (data["lat"], data["lon"]) if time.time() - data.get("at", 0) < LOCATION_TTL else None


async def got_photo(message: Message, state: FSMContext, lang: str, repo, bot: Bot):
    wait = await message.answer(t(lang, "recognizing"))
    buffer = io.BytesIO()
    try:
        await bot.download(message.photo[-1] if message.photo else message.document, buffer)
    except TelegramAPIError as e:
        log.warning("Rasm yuklanmadi: %s", e)
        await wait.edit_text(t(lang, "file_error"))
        return

    location = _saved_location(await state.get_data())
    decision = await scan_service.scan(await repo.monuments(lang), buffer.getvalue(), location)
    if decision.monument:
        await state.clear()
        await repo.add_scan(message.from_user.id, decision.monument["id"], decision.method,
                            decision.confidence, *(location or (None, None)))
        await wait.delete()
        await send_card(bot, message.chat.id, message.from_user.id, decision.monument["id"], lang, repo)
    else:
        await state.update_data(confidence=decision.confidence)
        await wait.edit_text(t(lang, "choose_monument"), reply_markup=options_kb(decision.options))


async def send_card(bot: Bot, chat_id: int, user_id: int, monument_id: int, lang: str, repo):
    m = await repo.monument(monument_id, lang)
    caption = f"🏛 <b>{escape(m['name'])}</b>\n🗓 {escape(m['period'])}\n\n{escape(m['short_text'])}"
    kb = monument_kb(lang, m, access.can_open(m, await repo.active_pass(user_id)))
    photo = _photo_ids.get(m["slug"]) or FSInputFile(config.MEDIA_DIR / "images" / f"{m['slug']}.jpg")
    sent = await bot.send_photo(chat_id, photo, caption=caption, reply_markup=kb)
    if sent.photo:
        _photo_ids[m["slug"]] = sent.photo[-1].file_id


async def pick(cb: CallbackQuery, callback_data: MonCb, state: FSMContext, lang: str, repo, bot: Bot):
    """Sayyoh nomzodlardan birini o'zi tanladi."""
    await cb.answer()
    data = await state.get_data()
    if await repo.monument(callback_data.id, lang) is None:
        return
    await repo.add_scan(cb.from_user.id, callback_data.id, "manual", data.get("confidence"),
                        *(_saved_location(data) or (None, None)))
    await state.clear()
    await send_card(bot, cb.from_user.id, cb.from_user.id, callback_data.id, lang, repo)


async def monument_action(cb: CallbackQuery, callback_data: MonCb, lang: str, repo, bot: Bot):
    m, chat = await repo.monument(callback_data.id, lang), cb.from_user.id
    if m is None:
        await cb.answer()
        return
    action = callback_data.action
    if action == "save":
        await repo.add_favorite(chat, "monument", m["id"])
        await cb.answer(t(lang, "saved"))
        return
    if action == "open":
        await cb.answer()
        await send_card(bot, chat, chat, m["id"], lang, repo)
        return
    if action == "map":
        await cb.answer()
        await bot.send_venue(chat, m["lat"], m["lon"], title=m["name"], address="Buxoro")
        return

    # audio, video, more: bepul obida yoki City Pass kerak
    if not access.can_open(m, await repo.active_pass(chat)):
        await cb.answer()
        await offer_pass(bot, chat, lang, repo, locked=True)
    elif action == "more":
        await cb.answer()
        await send_full_text(bot, chat, m)
    elif action == "audio":
        await cb.answer(t(lang, "audio_wait"))
        await send_audio(bot, chat, m, lang, repo)
    elif action == "video":
        await send_video(cb, bot, m, lang, repo)


async def send_full_text(bot: Bot, chat: int, m: dict):
    await bot.send_message(chat, f"📖 <b>{escape(m['name'])}</b>\n\n{escape(m['full_text'])}")


async def send_audio(bot: Bot, chat: int, m: dict, lang: str, repo):
    await bot.send_chat_action(chat, ChatAction.UPLOAD_VOICE)
    path = await tts.monument_audio(repo, m, lang)
    if path is None:
        await bot.send_message(chat, t(lang, "audio_failed"))
        await send_full_text(bot, chat, m)
        return
    caption = f"🎧 {escape(m['name'])}"
    try:
        await bot.send_voice(chat, FSInputFile(path), caption=caption)
    except TelegramBadRequest:  # foydalanuvchi ovozli xabarlarni cheklagan bo'lishi mumkin
        await bot.send_audio(chat, FSInputFile(path), caption=caption, title=m["name"], performer="TimeScope")


async def send_video(cb: CallbackQuery, bot: Bot, m: dict, lang: str, repo):
    path = access.video_path(m["slug"])
    if not m["video_file_id"] and path is None:
        await cb.answer(t(lang, "video_soon"), show_alert=True)
        return
    await cb.answer()
    caption = f"🎬 {escape(m['name'])}"
    if m["video_file_id"]:
        try:
            await bot.send_video(cb.from_user.id, m["video_file_id"], caption=caption)
            return
        except TelegramBadRequest:  # token almashgan bo'lsa eski file_id yaramaydi
            await repo.set_video_file_id(m["id"], None)
            if path is None:
                await bot.send_message(cb.from_user.id, t(lang, "video_soon"))
                return
    await bot.send_chat_action(cb.from_user.id, ChatAction.UPLOAD_VIDEO)
    sent = await bot.send_video(cb.from_user.id, FSInputFile(path), caption=caption, supports_streaming=True)
    if sent.video:
        await repo.set_video_file_id(m["id"], sent.video.file_id)


def build_router() -> Router:
    r = Router(name="scan")
    r.message.register(cmd_scan, Command("scan"))
    r.message.register(cmd_scan, F.text.in_(variants("btn_scan")))
    r.message.register(got_location, F.location)
    r.message.register(got_photo, F.photo)
    r.message.register(got_photo, F.document.mime_type.startswith("image/"))
    r.callback_query.register(pick, MonCb.filter(F.action == "pick"))
    r.callback_query.register(monument_action, MonCb.filter())
    return r
