"""Sozlamalar: hammasi .env fayldan yoki muhit o'zgaruvchilaridan olinadi."""
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _str(name: str) -> str:
    """Panelga qo'lda ko'chirilgan qiymat: ortiqcha bo'sh joy, qo'shtirnoq va "NOM=" yozuvi olib tashlanadi."""
    return os.getenv(name, "").strip().removeprefix(f"{name}=").strip().strip("\"'").strip()


def _int(name: str, default: int = 0) -> int:
    value = _str(name)
    if value and not value.lstrip("-").isdigit():
        logging.getLogger("timescope").error("%s raqam bo'lishi kerak, hozircha hisobga olinmadi", name)
        return default
    return int(value) if value else default


BOT_TOKEN = _str("BOT_TOKEN")
ADMIN_ID = _int("ADMIN_ID")
# Demo: barcha namunaviy hunarmandlar shu akkauntga bog'lanadi (bo'sh bo'lsa xabar adminga boradi)
DEMO_ARTISAN_TG_ID = _int("DEMO_ARTISAN_TG_ID")

# Server manzili. Render RENDER_EXTERNAL_URL ni o'zi beradi.
PUBLIC_URL = (os.getenv("PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
# Mini App manzili: GitHub Pages yoki backend'ning o'zidagi /app/
WEBAPP_URL = os.getenv("WEBAPP_URL", "").strip() or (f"{PUBLIC_URL}/app/" if PUBLIC_URL else "")
USE_WEBHOOK = bool(BOT_TOKEN and PUBLIC_URL.startswith("https://"))
PORT = _int("PORT", 8080)
# Lokalda Telegram 'localhost' so'zini qabul qilmaydi, 127.0.0.1 esa o'sha manzilning o'zi
LOCAL_URL = "" if PUBLIC_URL else f"http://127.0.0.1:{PORT}/app/"

DB_PATH = Path(os.getenv("DB_PATH") or ROOT / "timescope.db")
DATA_DIR = ROOT / "data"
MEDIA_DIR = ROOT / "media"
WEBAPP_DIR = ROOT / "webapp"

# AI vision: asosiy Gemini, yengil Gemini, Claude
GEMINI_API_KEY = _str("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "").strip() or "gemini-flash-latest"
GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "").strip() or "gemini-flash-lite-latest"
ANTHROPIC_API_KEY = _str("ANTHROPIC_API_KEY")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "").strip() or "claude-haiku-5-5"
VISION_TIMEOUT = 25.0     # soniya, barcha modellar uchun birga
VISION_HEDGE = 1.0        # shuncha vaqtda javob bo'lmasa keyingi model ham parallel so'raladi
MIN_CONFIDENCE = 0.6
SCAN_RADIUS_M = 300
MAX_VIDEO_SECONDS = 30    # tanish uchun yuborilgan video
MAX_FILE_BYTES = 20 * 1024 * 1024  # Telegram bot yuklab oladigan chegara
FREE_USES = 5             # City Pass'siz: audio, video, matn va marshrutning har biridan necha marta

# Faqat lokal sinov: brauzerda initData'siz shu foydalanuvchi nomidan kirish.
# PUBLIC_URL berilgan (ya'ni internetga chiqqan) serverda hech qachon ishlamaydi.
DEV_USER_ID = 0 if PUBLIC_URL else _int("DEV_USER_ID")

LANGS = ("uz", "ru", "en")
