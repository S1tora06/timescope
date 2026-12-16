"""Mini App uchun aiohttp ilovasi: API, autentifikatsiya, CORS va statik fayllar."""
import logging
import warnings
from datetime import datetime, timezone

from aiogram.utils.web_app import safe_parse_webapp_init_data
from aiohttp import web

from bot import config
from bot.api.views import routes
from bot.services import local_link

log = logging.getLogger(__name__)
warnings.filterwarnings("ignore", category=web.NotAppKeyWarning)  # oddiy kalitlar shu loyiha uchun yetarli
INIT_DATA_TTL = 24 * 3600
CORS = {
    "Access-Control-Allow-Origin": "*",  # cookie ishlatilmaydi, ruxsat faqat initData orqali
    "Access-Control-Allow-Headers": "X-Telegram-Init-Data, Content-Type",
    "Access-Control-Allow-Methods": "GET, POST, PATCH, DELETE, OPTIONS",
    "Access-Control-Max-Age": "86400",
}


def json_error(status: int, code: str) -> web.Response:
    return web.json_response({"error": code}, status=status)


async def _authenticate(request: web.Request) -> dict | None:
    """initData imzosini (HMAC-SHA256, bot tokeni) tekshiradi va foydalanuvchini qaytaradi."""
    repo = request.app["repo"]
    init_data = request.headers.get("X-Telegram-Init-Data", "")
    if init_data and config.BOT_TOKEN:
        try:
            data = safe_parse_webapp_init_data(config.BOT_TOKEN, init_data)
        except ValueError:
            return None
        age = (datetime.now(timezone.utc) - data.auth_date).total_seconds()
        if data.user is None or age > INIT_DATA_TTL:
            return None
        name = " ".join(filter(None, [data.user.first_name, data.user.last_name]))
        return await repo.upsert_user(data.user.id, data.user.username, name)
    if not init_data and (key := request.headers.get("X-Local-Key")):  # botdagi lokal havola
        user_id = local_link.check(key)
        if user_id and (user := await repo.user(user_id)):
            return user
    if config.DEV_USER_ID and not init_data:  # faqat lokal sinov, config.py ga qarang
        return await repo.user(config.DEV_USER_ID) or await repo.upsert_user(config.DEV_USER_ID, None, "Dev")
    return None


@web.middleware
async def api_middleware(request: web.Request, handler):
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=CORS)
    try:
        if request.path.startswith("/api/"):
            user = await _authenticate(request)
            if user is None:
                response = json_error(401, "unauthorized")
            else:
                request["user"], request["lang"] = user, user["lang"]
                response = await handler(request)
        else:
            response = await handler(request)
            if request.path.startswith("/app/"):  # yangilangan sahifa telefonda darhol ko'rinsin
                response.headers["Cache-Control"] = "no-cache"
    except web.HTTPException as e:
        if not request.path.startswith("/api/"):
            raise
        response = json_error(e.status, e.text if e.status == 400 and e.text else e.reason)
    except Exception:
        log.exception("API xatosi: %s %s", request.method, request.path)
        response = json_error(500, "server_error")
    response.headers.update(CORS)
    return response


async def _health(_):
    return web.json_response({"status": "ok"})


async def _index(_):
    return web.FileResponse(config.WEBAPP_DIR / "index.html", headers={"Cache-Control": "no-cache"})


async def _to_app(_):
    raise web.HTTPFound("/app/")


def build_app(repo, bot=None) -> web.Application:
    app = web.Application(middlewares=[api_middleware], client_max_size=64 * 1024)
    app["repo"], app["bot"] = repo, bot
    app.add_routes(routes)
    app.router.add_get("/healthz", _health)
    app.router.add_get("/", _to_app)
    app.router.add_get("/app", _to_app)
    app.router.add_get("/app/", _index)
    app.router.add_static("/app/", config.WEBAPP_DIR)
    # Faqat rasmlar (obida, sayr, kafe va mahsulotlar) ochiq. Audio va video City Pass tekshiruvi bilan /api/ orqali beriladi
    app.router.add_static("/media/images/", config.MEDIA_DIR / "images")
    app.router.add_static("/media/walk/", config.MEDIA_DIR / "walk")
    app.router.add_static("/media/photos/", config.MEDIA_DIR / "photos")
    return app
