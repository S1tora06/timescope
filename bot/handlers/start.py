"""/start, til, yordam, xarita va kabinet tugmalari."""
from html import escape

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from bot import config
from bot.i18n import t, variants
from bot.keyboards import LangCb, lang_kb, main_menu, webapp_btn


async def cmd_start(message: Message, state: FSMContext, lang: str, is_new: bool):
    await state.clear()
    if is_new:  # birinchi kirish: avval til
        await message.answer("\n".join(t(code, "choose_lang") for code in config.LANGS), reply_markup=lang_kb())
        return
    await send_welcome(message.bot, message.chat.id, message.from_user.full_name, lang)


async def send_welcome(bot: Bot, chat_id: int, name: str, lang: str):
    await bot.send_message(chat_id, t(lang, "start", name=escape(name)), reply_markup=main_menu(lang))


async def cmd_lang(message: Message, lang: str):
    await message.answer(t(lang, "choose_lang"), reply_markup=lang_kb())


async def set_lang(cb: CallbackQuery, callback_data: LangCb, bot: Bot, repo):
    lang = callback_data.lang if callback_data.lang in config.LANGS else "uz"
    await repo.set_lang(cb.from_user.id, lang)
    await cb.answer(t(lang, "lang_set"))
    await send_welcome(bot, cb.from_user.id, cb.from_user.full_name, lang)


async def cmd_help(message: Message, lang: str):
    await message.answer(t(lang, "help"), reply_markup=main_menu(lang))


async def to_menu(message: Message, state: FSMContext, lang: str):
    await state.clear()
    await message.answer(t(lang, "menu"), reply_markup=main_menu(lang))


async def _open_webapp(message: Message, lang: str, screen: str):
    btn = webapp_btn(t(lang, f"btn_open_{screen}"), screen=screen)
    if btn is None:
        await message.answer(t(lang, "no_webapp"))
        return
    await message.answer(t(lang, f"open_{screen}"), reply_markup=InlineKeyboardMarkup(inline_keyboard=[[btn]]))


async def cmd_map(message: Message, lang: str):
    await _open_webapp(message, lang, "map")


async def cmd_cabinet(message: Message, lang: str):
    await _open_webapp(message, lang, "cabinet")


async def unknown(message: Message, lang: str):
    await message.answer(t(lang, "unknown"), reply_markup=main_menu(lang))


def build_router() -> Router:
    r = Router(name="start")
    r.message.register(cmd_start, CommandStart())
    r.message.register(cmd_lang, Command("lang"))
    r.message.register(cmd_lang, F.text.in_(variants("btn_lang")))
    r.message.register(cmd_help, Command("help"))
    r.message.register(cmd_map, Command("map"))
    r.message.register(cmd_map, F.text.in_(variants("btn_map")))
    r.message.register(cmd_cabinet, F.text.in_(variants("btn_cabinet")))
    r.message.register(to_menu, F.text.in_(variants("btn_back")))
    r.callback_query.register(set_lang, LangCb.filter())
    r.message.register(unknown)
    return r
