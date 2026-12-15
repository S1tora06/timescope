"""Lokal sinov: botdagi tugma Mini App'ni shu kompyuter brauzerida foydalanuvchining o'z nomidan ochadi.

Havolada imzo bor, shuning uchun til, pass va buyurtmalar botdagi bilan bir xil. Serverda ishlamaydi.
"""
import hashlib
import hmac
import time

from bot import config

TTL = 7 * 24 * 3600


def _sign(payload: str) -> str:
    return hmac.new(config.BOT_TOKEN.encode(), f"local:{payload}".encode(), hashlib.sha256).hexdigest()


def make(user_id: int) -> str:
    payload = f"{user_id}.{int(time.time())}"
    return f"{payload}.{_sign(payload)}"


def check(key: str) -> int | None:
    """Kalit to'g'ri bo'lsa foydalanuvchi ID si."""
    if config.PUBLIC_URL or not config.BOT_TOKEN:
        return None
    payload, _, signature = key.rpartition(".")
    if not hmac.compare_digest(_sign(payload).encode(), signature.encode()):
        return None
    user_id, issued = map(int, payload.split("."))
    return user_id if time.time() - issued < TTL else None
