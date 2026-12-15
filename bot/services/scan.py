"""Skanerlash qarori (TZ 7.2): GPS nomzodlari va vision natijasini birlashtiradi.

Telegram'ga bog'liq emas, shuning uchun alohida test qilinadi.
"""
from dataclasses import dataclass, field

from bot import config
from bot.services import vision
from bot.services.cities import nearest
from bot.services.geo import nearby


@dataclass
class Decision:
    monument: dict | None = None                        # tasdiqlangan obida
    options: list[dict] = field(default_factory=list)   # yoki foydalanuvchi tanlaydigan nomzodlar
    method: str = "manual"
    confidence: float | None = None


def decide(monuments: list[dict], near: list[dict], result: vision.VisionResult | None,
           city: str | None = None) -> Decision:
    """city: hech narsa aniqlanmasa, qo'lda tanlash uchun shu shahar obidalari taklif qilinadi."""
    local = [m for m in monuments if m["city"] == city] or monuments
    by_slug = {m["slug"]: m for m in monuments}

    if result is None:  # vision yo'q yoki ishlamadi: faqat GPS
        if len(near) == 1:
            return Decision(near[0], method="gps")
        # Yaqinda bir nechta bo'lsa 3 tasi; lokatsiya ham yo'q bo'lsa shahar obidalari qo'lda tanlanadi
        return Decision(options=near[:3] or local)

    if result.slug and result.confidence >= config.MIN_CONFIDENCE:
        return Decision(by_slug[result.slug], method="vision", confidence=result.confidence)

    # Ishonch past: avval vision variantlari, keyin eng yaqinlari, jami 3 tagacha
    slugs = ([result.slug] if result.slug else []) + result.alternatives + [m["slug"] for m in near]
    options = [by_slug[s] for s in dict.fromkeys(slugs)][:3]
    return Decision(options=options or local, confidence=result.confidence)


async def scan(monuments: list[dict], photos: list[bytes], location: tuple[float, float] | None,
               city: str | None = None) -> Decision:
    near = nearby(monuments, *location, config.SCAN_RADIUS_M) if location else []
    # 300 m ichida obida topilmasa shu shahar obidalari, GPS umuman bo'lmasa hammasi bilan solishtiriladi
    here = nearest(*location) if location else None
    candidates = near or [m for m in monuments if m["city"] == here] or monuments
    return decide(monuments, near, await vision.recognize(photos, candidates, here or city), here or city)
