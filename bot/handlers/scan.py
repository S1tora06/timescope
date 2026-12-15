"""Obidani skanerlash oqimi va obida kartochkasi tugmalari (TZ 7.2)."""
import asyncio
import io
import logging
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
from bot.services import access, cities, location, tts, video
from bot.services import scan as scan_service
from bot.services.geo import nearby

log = logging.getLogger(__name__)
# Rasm va video Telegram'ga bir marta yuklanadi, keyin file_id orqali darhol boradi
_photo_ids: dict[str, str] = {}
_video_ids: dict[str, str] = {}


async def cmd_scan(message: Message, state: FSMContext, lang: str):
    await state.clear()
    if location.is_live(message.from_user.id):  # GPS yoniq: lokatsiya qayta so'ralmaydi
        await message.answer(t(lang, "scan_live"), reply_markup=main_menu(lang))
    else:
        await message.answer(t(lang, "scan_intro"), reply_markup=location_kb(lang))


async def got_location(message: Message, lang: str, repo):
    point = location.save(message)
    if here := cities.nearest(point.lat, point.lon):  # xarita va marshrutlar ham shu shaharga o'tadi
        await repo.set_city(message.from_user.id, here)
    near = nearby(await repo.monuments(lang), point.lat, point.lon, config.SCAN_RADIUS_M)
    if near:
        lines = "\n".join(f"• {escape(m['name'])} ({m['distance_m']} m)" for m in near[:3])
        text = t(lang, "location_near", list=lines)
    else:
        text = t(lang, "location_none")
    if point.live:
        text = f"{t(lang, 'live_on')}\n\n{text}"
    await message.answer(text, reply_markup=main_menu(lang))


async def location_moved(message: Message, lang: str):
    """Jonli lokatsiya yangilandi (jim saqlanadi) yoki foydalanuvchi uni o'chirdi."""
    was_live = location.is_live(message.from_user.id)
    if location.save(message) is None and was_live:
        await message.answer(t(lang, "live_off"))


async def _download(bot: Bot, file) -> bytes | None:
    buffer = io.BytesIO()
    try:
        await bot.download(file, buffer)
    except TelegramAPIError as e:
        log.warning("Fayl yuklanmadi: %s", e)
        return None
    return buffer.getvalue()


async def got_photo(message: Message, state: FSMContext, lang: str, repo, bot: Bot):
    wait = await message.answer(t(lang, "recognizing"))
    data = await _download(bot, message.photo[-1] if message.photo else message.document)
    if data is None:
        await wait.edit_text(t(lang, "file_error"))
        return
    await _recognize(message, wait, [data], state, lang, repo, bot)


async def got_video(message: Message, state: FSMContext, lang: str, repo, bot: Bot):
    """Qisqa video: bir nechta kadr olinadi va hammasi birga taniladi."""
    file = message.video or message.video_note or message.animation or message.document
    if (getattr(file, "duration", 0) or 0) > config.MAX_VIDEO_SECONDS or (file.file_size or 0) > config.MAX_FILE_BYTES:
        await message.answer(t(lang, "video_too_big", sec=config.MAX_VIDEO_SECONDS))
        return
    wait = await message.answer(t(lang, "recognizing_video"))
    data = await _download(bot, file)
    try:
        photos = await asyncio.wait_for(asyncio.to_thread(video.frames, data), 20) if data else []
    except Exception as e:  # buzilgan yoki noma'lum format
        log.warning("Videoni o'qib bo'lmadi: %s: %s", type(e).__name__, e)
        photos = []
    if not photos:
        await wait.edit_text(t(lang, "video_error"))
        return
    await _recognize(message, wait, photos, state, lang, repo, bot)


async def _recognize(message: Message, wait: Message, photos: list[bytes], state: FSMContext, lang: str, repo, bot: Bot):
    user_id = message.from_user.id
    place = location.get(user_id)
    decision = await scan_service.scan(await repo.monuments(lang), photos, place,
                                       (await repo.user(user_id))["city"])
    if decision.monument:
        await state.clear()
        await repo.add_scan(user_id, decision.monument["id"], decision.method,
                            decision.confidence, *(place or (None, None)))
        location.used(user_id)
        await wait.delete()
        await send_card(bot, message.chat.id, user_id, decision.monument["id"], lang, repo)
    else:
        await state.update_data(confidence=decision.confidence)
        await wait.edit_text(t(lang, "choose_monument"), reply_markup=options_kb(decision.options))


async def send_card(bot: Bot, chat_id: int, user_id: int, monument_id: int, lang: str, repo):
    m = await repo.monument(monument_id, lang)
    await repo.set_city(user_id, m["city"])  # sayt ham shu shaharda ochiladi
    caption = f"🏛 <b>{escape(m['name'])}</b>\n📍 {cities.name(m['city'], lang)}\n🗓 {escape(m['period'])}\n\n{escape(m['short_text'])}"
    kb = monument_kb(lang, m, user_id, access.can_open(m, await repo.active_pass(user_id, m["city"])),
                     await repo.free_left(user_id))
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
                        *(location.get(cb.from_user.id) or (None, None)))
    location.used(cb.from_user.id)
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
        await bot.send_venue(chat, m["lat"], m["lon"], title=m["name"], address=cities.name(m["city"], lang))
        return

    if action == "video" and access.video_path(m["slug"], lang) is None:
        await cb.answer(t(lang, "video_soon"), show_alert=True)
        return
    # audio, video, more: bepul obida, City Pass yoki bepul foydalanishlardan biri
    note = ""
    if not access.can_open(m, await repo.active_pass(chat, m["city"])):
        left = await repo.use_free(chat, action)
        if left is None:
            await cb.answer()
            await offer_pass(bot, chat, lang, repo, m["city"], locked=True)
            return
        note = "\n\n" + t(lang, "free_left", n=left)
    await cb.answer(t(lang, "audio_wait") if action == "audio" else None)
    if action == "more":
        await send_full_text(bot, chat, m, note)
    else:
        sent = await (send_audio(bot, chat, m, lang, repo, note) if action == "audio"
                      else send_video(bot, chat, m, lang, note))
        if note and not sent:
            await repo.return_free(chat, action)


async def send_full_text(bot: Bot, chat: int, m: dict, note: str = ""):
    await bot.send_message(chat, f"📖 <b>{escape(m['name'])}</b>\n\n{escape(m['full_text'])}{note}")


async def send_audio(bot: Bot, chat: int, m: dict, lang: str, repo, note: str) -> bool:
    await bot.send_chat_action(chat, ChatAction.UPLOAD_VOICE)
    path = await tts.monument_audio(repo, m, lang)
    if path is None:
        await bot.send_message(chat, t(lang, "audio_failed"))
        await send_full_text(bot, chat, m)
        return False
    caption = f"🎧 {escape(m['name'])}{note}"
    try:
        await bot.send_voice(chat, FSInputFile(path), caption=caption)
    except TelegramBadRequest:  # foydalanuvchi ovozli xabarlarni cheklagan bo'lishi mumkin
        await bot.send_audio(chat, FSInputFile(path), caption=caption, title=m["name"], performer="TimeScope")
    return True


async def send_video(bot: Bot, chat: int, m: dict, lang: str, note: str) -> bool:
    path = access.video_path(m["slug"], lang)
    await bot.send_chat_action(chat, ChatAction.UPLOAD_VIDEO)
    sent = await bot.send_video(chat, _video_ids.get(path.name) or FSInputFile(path),
                                caption=f"🎬 {escape(m['name'])}{note}", supports_streaming=True, request_timeout=180)
    if sent.video:
        _video_ids[path.name] = sent.video.file_id
    return True


def build_router() -> Router:
    r = Router(name="scan")
    r.message.register(cmd_scan, Command("scan"))
    r.message.register(cmd_scan, F.text.in_(variants("btn_scan")))
    r.message.register(got_location, F.location)
    r.edited_message.register(location_moved, F.location)
    r.message.register(got_photo, F.photo)
    r.message.register(got_photo, F.document.mime_type.startswith("image/"))
    r.message.register(got_video, F.video | F.video_note | F.animation)
    r.message.register(got_video, F.document.mime_type.startswith("video/"))
    r.callback_query.register(pick, MonCb.filter(F.action == "pick"))
    r.callback_query.register(monument_action, MonCb.filter())
    return r
