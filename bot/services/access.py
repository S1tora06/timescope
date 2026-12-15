"""City Pass huquqlari va vaqt bilan ishlash."""
from datetime import datetime, timedelta, timezone
from math import ceil
from pathlib import Path

from bot import config

TASHKENT = timezone(timedelta(hours=5))


def parse_utc(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)


def iso(value: str) -> str:
    """Bazadagi UTC vaqt -> ISO 8601 (Mini App uchun)."""
    return value.replace(" ", "T") + "Z"


def local_date(value: str) -> str:
    """Bazadagi UTC vaqt -> Toshkent vaqtidagi sana."""
    return parse_utc(value).astimezone(TASHKENT).strftime("%d.%m.%Y %H:%M")


def days_left(expires_at: str, now: datetime | None = None) -> int:
    seconds = (parse_utc(expires_at) - (now or datetime.now(timezone.utc))).total_seconds()
    return max(0, ceil(seconds / 86400))


def can_open(monument: dict, city_pass: dict | None) -> bool:
    """To'liq matn, audio va video: bepul obida yoki faol City Pass."""
    return bool(monument["is_free"] or city_pass)


def video_path(slug: str, lang: str) -> Path | None:
    """Shu tildagi video, bo'lmasa hamma til uchun umumiy {slug}.mp4."""
    folder = config.MEDIA_DIR / "video"
    return next((p for p in (folder / f"{slug}_{lang}.mp4", folder / f"{slug}.mp4") if p.exists()), None)


def open_now(place: dict, now: datetime | None = None) -> bool:
    """Egasi yopmagan va hozir ish vaqti ichida (yarim tundan o'tadigan jadval ham to'g'ri)."""
    if not place["is_open"]:
        return False
    start, end = place["open_time"], place["close_time"]
    if not start or not end:
        return True
    current = (now or datetime.now(timezone.utc)).astimezone(TASHKENT).strftime("%H:%M")
    return start <= current < end if start < end else current >= start or current < end
