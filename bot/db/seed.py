"""Namunaviy ma'lumotlarni yuklash. Takror ishga tushirish xavfsiz.

Foydalanuvchi, buyurtma va passlar o'zgarmaydi.
Ishga tushirish: python -m bot.db.seed
"""
import asyncio
import json

from bot import config
from bot.db.repo import Repo
from bot.services.cities import CITIES
from bot.services.geo import haversine

LANGS = config.LANGS


def _load(name: str) -> list[dict]:
    return json.loads((config.DATA_DIR / name).read_text(encoding="utf-8"))


def _i18n(**fields: list[str]) -> str:
    """{"craft": [uz, ru, en]} -> {"uz": {"craft": ...}, "ru": ...} JSON."""
    return json.dumps({lang: {k: v[n] for k, v in fields.items()} for n, lang in enumerate(LANGS)},
                      ensure_ascii=False)


def _photo(row: dict) -> str | None:
    """Surat fayli. Muallifi va litsenziyasi data/photos.json da."""
    return f"/media/photos/{row['photo']}.jpg" if row.get("photo") else None


async def _upsert(c, table: str, keys: tuple, row: dict):
    cols = list(row)
    updates = ",".join(f"{k}=excluded.{k}" for k in cols if k not in keys)
    await c.execute(
        f"INSERT INTO {table}({','.join(cols)}) VALUES({','.join('?' * len(cols))}) "
        f"ON CONFLICT({','.join(keys)}) DO UPDATE SET {updates}", list(row.values()))


async def seed(repo: Repo):
    monuments = _load("monuments.json")
    by_slug = {m["slug"]: m for m in monuments}
    async with repo.tx() as c:
        for m in monuments:
            await _upsert(c, "monuments", ("id",), {
                **{k: m[k] for k in ("id", "slug", "city", "lat", "lon", "built_year", "is_free", "is_hidden", "vision_hint")},
                "image_url": f"/media/images/{m['slug']}.jpg"})
            for lang, t in m["i18n"].items():
                await _upsert(c, "monument_i18n", ("monument_id", "lang"), {
                    "monument_id": m["id"], "lang": lang, "name": t["name"], "period": t["period"],
                    "short_text": t["short"], "full_text": t["full"]})

        for p in _load("places.json"):
            # Telefonlar ataylab mavjud bo'lmagan raqamlar: namuna real odamga tushmasin
            await _upsert(c, "places", ("id",), {
                "id": p["id"], "city": p["city"], "type": p["type"], "photo_url": _photo(p), "name": p["name"][0], "lat": p["lat"], "lon": p["lon"],
                "address": p["addr"][0], "phone": f"+998 00 000 00 {p['id']:02d}",
                "open_time": p["open"], "close_time": p["close"], "price_level": p["price"],
                "rating": p["rating"], "is_top": p["top"], "is_sample": 1, "i18n": _i18n(name=p["name"], address=p["addr"])})

        for a in _load("artisans.json"):
            await _upsert(c, "artisans", ("id",), {
                "id": a["id"], "city": a["city"], "photo_url": _photo(a), "name": a["name"][0], "craft": a["craft"][0], "icon": a["icon"],
                "lat": a["lat"], "lon": a["lon"], "address": a["addr"][0], "rating": a["rating"],
                "is_verified": 1, "is_sample": 1, "user_id": config.DEMO_ARTISAN_TG_ID or None,
                "i18n": _i18n(name=a["name"], craft=a["craft"], address=a["addr"])})
            for p in a["products"]:
                await _upsert(c, "products", ("id",), {
                    "id": p["id"], "artisan_id": a["id"], "name": p["name"][0], "description": p["desc"][0],
                    "price_uzs": p["price"], "photo_url": _photo(p), "i18n": _i18n(name=p["name"], description=p["desc"])})

        for r in _load("routes.json"):
            stops = [by_slug[slug] for slug, _ in r["points"]]
            straight = sum(haversine(a["lat"], a["lon"], b["lat"], b["lon"]) for a, b in zip(stops, stops[1:]))
            await _upsert(c, "routes", ("id",), {
                "id": r["id"], "slug": r["slug"], "city": stops[0]["city"], "name_uz": r["name"][0], "name_ru": r["name"][1],
                "name_en": r["name"][2], "duration_min": r["duration"],
                # Ko'cha bo'ylab yurish to'g'ri chiziqdan taxminan 1,3 baravar uzun
                "distance_m": round(straight * 1.3 / 50) * 50, "pass_required": 1})
            await c.execute("DELETE FROM route_points WHERE route_id=?", (r["id"],))
            for seq, (slug, note) in enumerate(r["points"], 1):
                await _upsert(c, "route_points", ("route_id", "seq"), {
                    "route_id": r["id"], "seq": seq, "monument_id": by_slug[slug]["id"],
                    "note_i18n": json.dumps(dict(zip(LANGS, note)), ensure_ascii=False)})

        # Narx bazada tahrirlanadi, shuning uchun mavjud tarif ustidan yozilmaydi
        for n, city in enumerate(CITIES, 1):
            await c.execute("INSERT OR IGNORE INTO pass_plans(id, city, days, price_cents) VALUES(?, ?, 7, 499)",
                            (n, city))


async def main():
    repo = await Repo.open(config.DB_PATH)
    await seed(repo)
    for table in ("monuments", "monument_i18n", "places", "artisans", "products", "routes", "route_points"):
        print(table, (await repo.one(f"SELECT COUNT(*) AS n FROM {table}"))["n"])
    await repo.close()


if __name__ == "__main__":
    asyncio.run(main())
