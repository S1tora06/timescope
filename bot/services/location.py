"""Foydalanuvchining hozirgi joyi. Faqat xotirada turadi, bazaga yozilmaydi.

Jonli lokatsiya (Telegram'da "Share Live Location") bir marta yoqiladi va o'zi yangilanib turadi.
Oddiy yuborilgan lokatsiya bitta skanerlashga yetadi va 15 daqiqada eskiradi.
"""
import time
from dataclasses import dataclass

from aiogram.types import Message

ONCE_TTL = 15 * 60


@dataclass
class Point:
    lat: float
    lon: float
    until: float
    live: bool


_points: dict[int, Point] = {}


def save(message: Message) -> Point | None:
    """Yangi yoki yangilangan lokatsiya. Jonli lokatsiya o'chirilgan bo'lsa None."""
    loc, user_id = message.location, message.from_user.id
    if loc.live_period:
        until = message.date.timestamp() + loc.live_period
    elif message.edit_date:  # Telegram oxirgi yangilanishni live_period'siz yuboradi
        _points.pop(user_id, None)
        return None
    else:
        until = time.time() + ONCE_TTL
    _points[user_id] = Point(loc.latitude, loc.longitude, until, bool(loc.live_period))
    return _points[user_id]


def get(user_id: int) -> tuple[float, float] | None:
    point = _points.get(user_id)
    if point and point.until > time.time():
        return point.lat, point.lon
    _points.pop(user_id, None)
    return None


def is_live(user_id: int) -> bool:
    return get(user_id) is not None and _points[user_id].live


def used(user_id: int):
    """Skanerlash tugadi: bir martalik lokatsiya keyingi obidaga xalaqit bermasin."""
    if not is_live(user_id):
        _points.pop(user_id, None)
