"""Sozlamalar: hammasi .env fayldan yoki muhit o'zgaruvchilaridan olinadi."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _int(name: str, default: int = 0) -> int:
    value = os.getenv(name, "").strip()
    return int(value) if value else default


BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = _int("ADMIN_ID")
# Demo: barcha namunaviy hunarmandlar shu akkauntga bog'lanadi (bo'sh bo'lsa xabar adminga boradi)
DEMO_ARTISAN_TG_ID = _int("DEMO_ARTISAN_TG_ID")

# Server manzili. Render RENDER_EXTERNAL_URL ni o'zi beradi.
PUBLIC_URL = (os.getenv("PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
# Mini App manzili: GitHub Pages yoki backend'ning o'zidagi /app/
WEBAPP_URL = os.getenv("WEBAPP_URL", "").strip() or (f"{PUBLIC_URL}/app/" if PUBLIC_URL else "")
USE_WEBHOOK = bool(BOT_TOKEN and PUBLIC_URL.startswith("https://"))
PORT = _int("PORT", 8080)

DB_PATH = Path(os.getenv("DB_PATH") or ROOT / "timescope.db")
DATA_DIR = ROOT / "data"
MEDIA_DIR = ROOT / "media"
WEBAPP_DIR = ROOT / "webapp"

# AI vision: birinchisi ishlamasa ikkinchisi sinaladi
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "").strip() or "gemini-flash-latest"
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "").strip() or "claude-haiku-5-5"
VISION_TIMEOUT = 8.0      # soniya, ikkala provayder uchun birga
MIN_CONFIDENCE = 0.6
SCAN_RADIUS_M = 300

# Faqat lokal sinov: brauzerda initData'siz shu foydalanuvchi nomidan kirish.
# PUBLIC_URL berilgan (ya'ni internetga chiqqan) serverda hech qachon ishlamaydi.
DEV_USER_ID = 0 if PUBLIC_URL else _int("DEV_USER_ID")

CITY = "bukhara"
LANGS = ("uz", "ru", "en")
