"""Bot va REST API bitta jarayonda.

Lokalda polling, PUBLIC_URL (yoki Render) bo'lsa webhook. Ishga tushirish: python -m bot.main
"""
import asyncio
import hashlib
import logging
from logging.handlers import RotatingFileHandler

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.exceptions import TelegramAPIError, TelegramNotFound, TelegramUnauthorizedError
from aiogram.types import BotCommand, MenuButtonWebApp, WebAppInfo
from aiogram.utils.token import TokenValidationError
from aiogram.webhook.aiohttp_server import SimpleRequestHandler
from aiohttp import web

from bot import config
from bot.api import build_app
from bot.db.repo import Repo
from bot.db.seed import seed
from bot.handlers import build_dispatcher
from bot.i18n import t
from bot.services import tts, vision

log = logging.getLogger("timescope")
WEBHOOK_PATH = "/telegram/webhook"


def setup_logging():
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.StreamHandler(),
                  RotatingFileHandler(config.ROOT / "timescope.log", maxBytes=1_000_000, backupCount=2,
                                      encoding="utf-8")])
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)


async def setup_bot(bot: Bot):
    """Buyruqlar ro'yxati va Mini App tugmasi. Xato bo'lsa ham bot ishlayveradi."""
    names = ("start", "scan", "map", "walk", "routes", "city", "pass", "orders", "lang", "help")
    try:
        for lang in config.LANGS:
            commands = [BotCommand(command=n, description=t(lang, f"cmd_{n}")) for n in names]
            await bot.set_my_commands(commands, language_code=None if lang == "uz" else lang)
        if config.WEBAPP_URL.startswith("https://"):
            await bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(text="TimeScope", web_app=WebAppInfo(url=config.WEBAPP_URL)))
    except TelegramAPIError as e:
        log.warning("Bot menyusi sozlanmadi: %s", e)


async def prepare_audio(repo: Repo):
    """Barcha audiogidlarni oldindan yaratadi, foydalanuvchi 10-30 soniya kutmasin."""
    ready = total = 0
    for lang in config.LANGS:
        for m in await repo.monuments(lang):
            total += 1
            ready += await tts.monument_audio(repo, m, lang) is not None
    log.info("Audiogidlar tayyor: %s/%s", ready, total)


async def main():
    setup_logging()
    repo = await Repo.open(config.DB_PATH)
    await seed(repo)  # bepul hostingda disk tozalansa ham kontent qaytadi
    if not vision.enabled():
        log.warning("AI vision kaliti yo'q: faqat GPS va qo'lda tanlash ishlaydi")

    bot = dp = None
    if config.BOT_TOKEN:
        try:
            bot = Bot(config.BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
            dp = build_dispatcher(repo)
        except TokenValidationError:
            log.error("BOT_TOKEN formati noto'g'ri (123456:ABC... bo'lishi kerak): faqat API va Mini App ishlaydi")
    else:
        log.warning("BOT_TOKEN yo'q: faqat API va Mini App ishlaydi")

    app = build_app(repo, bot)
    secret = hashlib.sha256(f"webhook:{config.BOT_TOKEN}".encode()).hexdigest()
    if bot and config.USE_WEBHOOK:
        SimpleRequestHandler(dp, bot, secret_token=secret).register(app, path=WEBHOOK_PATH)

    runner = web.AppRunner(app)
    await runner.setup()
    # Lokalda faqat shu kompyuterga ochiq: DEV rejimi tarmoqdagi boshqalarga ko'rinmasin
    await web.TCPSite(runner, "0.0.0.0" if config.PUBLIC_URL else "127.0.0.1", config.PORT).start()
    log.info("API: http://localhost:%s  Mini App: http://localhost:%s/app/", config.PORT, config.PORT)

    audio_task = asyncio.create_task(prepare_audio(repo))
    try:
        if bot:
            await setup_bot(bot)
            if config.USE_WEBHOOK:
                await bot.set_webhook(config.PUBLIC_URL + WEBHOOK_PATH, secret_token=secret,
                                      allowed_updates=dp.resolve_used_update_types())
                log.info("Webhook o'rnatildi: %s", config.PUBLIC_URL)
            else:
                await bot.delete_webhook()
                await dp.start_polling(bot)
                return
        await asyncio.Event().wait()
    except (TelegramUnauthorizedError, TelegramNotFound):  # token bekor qilingan yoki bot o'chirilgan
        log.error("BOT_TOKEN noto'g'ri. @BotFather'dan olingan tokenni .env faylida yoki Render'ning Environment bo'limida tekshiring")
        raise SystemExit(1)
    finally:
        audio_task.cancel()
        await runner.cleanup()
        if bot:
            await bot.session.close()
        await repo.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
