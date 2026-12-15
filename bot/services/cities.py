"""Shaharlar ro'yxati (data/cities.json). Yangi shahar qo'shish uchun shu fayl va kontent yetarli."""
import json

from bot import config
from bot.services.geo import haversine

CITIES: dict[str, dict] = {c["slug"]: c for c in json.loads(
    (config.DATA_DIR / "cities.json").read_text(encoding="utf-8"))}
NEAR_M = 40_000  # shundan yaqin bo'lsa, foydalanuvchi shu shaharda deb hisoblanadi


def name(slug: str, lang: str) -> str:
    return CITIES[slug]["name"][lang]


def nearest(lat: float, lon: float) -> str | None:
    """GPS bo'yicha shahar yoki None (hech bir shaharga yaqin emas)."""
    dist, slug = min((haversine(lat, lon, c["lat"], c["lon"]), s) for s, c in CITIES.items())
    return slug if dist <= NEAR_M else None
