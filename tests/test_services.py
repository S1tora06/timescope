"""Geo, City Pass, buyurtma, vision va skanerlash qarori testlari."""
import asyncio
import io
import sqlite3
from datetime import datetime, timezone

import pytest
from PIL import Image

from bot import config
from bot.db.repo import OrderError, Repo
from bot.db.seed import seed
from bot.services import access, cities, scan, vision
from bot.services.geo import haversine, nearby
from bot.services.vision import VisionResult

ARK = (39.77789, 64.41109)


# --- Geo ---
def test_haversine():
    assert haversine(*ARK, *ARK) == 0
    assert haversine(0, 0, 0, 1) == pytest.approx(111_195, abs=5)


async def test_nearby_sorted(repo):
    near = nearby(await repo.monuments(), *ARK, 300)
    assert [m["slug"] for m in near] == ["ark", "zindon"]
    assert nearby(await repo.monuments(), 41.3, 69.2, 300) == []  # Toshkent


# --- Seed ---
async def test_seed_twice_keeps_user_data(repo):
    await repo.activate_pass(1, "bukhara")
    await seed(repo)
    assert await repo.active_pass(1, "bukhara")
    assert len(await repo.monuments()) == 20 and len(await repo.monuments(city="khiva")) == 6


# --- City Pass ---
async def test_pass_lifecycle(repo):
    closed, free = await repo.monument(8), await repo.monument(1)
    assert not access.can_open(closed, await repo.active_pass(1, "bukhara"))
    assert access.can_open(free, None)
    first, created = await repo.activate_pass(1, "bukhara")
    assert created and access.days_left(first["expires_at"]) == 7
    again, created = await repo.activate_pass(1, "bukhara")
    assert not created and again["id"] == first["id"]
    assert access.can_open(closed, again)
    await repo.run("UPDATE passes SET expires_at=datetime('now','-1 minute')")
    assert await repo.active_pass(1, "bukhara") is None
    assert (await repo.activate_pass(1, "bukhara"))[1]


async def test_pass_parallel_activation(repo):
    results = await asyncio.gather(*(repo.activate_pass(1, "bukhara") for _ in range(5)))
    assert sum(created for _, created in results) == 1


def test_open_now():
    at = lambda h: datetime(2026, 12, 15, h, 0, tzinfo=timezone.utc)  # noqa: E731
    place = {"is_open": 1, "open_time": "08:00", "close_time": "23:00"}
    assert access.open_now(place, at(4))        # Toshkentda 09:00
    assert not access.open_now(place, at(19))   # 00:00
    assert access.open_now({**place, "open_time": "18:00", "close_time": "02:00"}, at(20))  # 01:00
    assert access.open_now({**place, "open_time": "00:00", "close_time": "24:00"}, at(19))
    assert not access.open_now({**place, "is_open": 0}, at(4))


# --- Buyurtma ---
async def test_order_total_and_commission(repo):
    order = await repo.order(await repo.create_order(1, {1: 2, 2: 1}, "pickup", None, None))
    assert (order["total_uzs"], order["commission_uzs"], order["status"]) == (285_000, 34_200, "new")


async def test_order_rejects_bad_items(repo):
    for items, code in [({}, "product_not_found"), ({777: 1}, "product_not_found"),
                        ({1: 1, 4: 1}, "one_artisan_per_order")]:
        with pytest.raises(OrderError, match=code):
            await repo.create_order(1, items, "pickup", None, None)
    assert await repo.user_orders(1, "uz") == []


async def test_order_status_flow(repo):
    oid = await repo.create_order(1, {1: 1}, "pickup", None, None)
    assert not await repo.change_order_status(oid, "new", "done")       # sakrash mumkin emas
    assert await repo.change_order_status(oid, "new", "accepted")
    assert not await repo.change_order_status(oid, "new", "accepted")   # ikki marta bosish
    for old, new in [("accepted", "preparing"), ("preparing", "ready"), ("ready", "done")]:
        assert await repo.change_order_status(oid, old, new)
    assert not await repo.change_order_status(oid, "done", "cancelled")


# --- Skanerlash qarori ---
async def test_decide(repo):
    mons = await repo.monuments()
    near = nearby(mons, *ARK, 300)
    d = scan.decide(mons, near, VisionResult("zindon", 0.9))
    assert (d.monument["slug"], d.method) == ("zindon", "vision")
    d = scan.decide(mons, near, VisionResult("zindon", 0.4))
    assert d.monument is None and [o["slug"] for o in d.options] == ["zindon", "ark"]
    d = scan.decide(mons, near[:1], None)
    assert (d.monument["slug"], d.method) == ("ark", "gps")
    assert len(scan.decide(mons, near, None).options) == 2
    assert {m["city"] for m in scan.decide(mons, [], None, "khiva").options} == {"khiva"}  # tanlangan shahar
    # Vision "bu obida emas" desa, ishonch yuqori bo'lsa ham tasdiqlanmaydi
    assert scan.decide(mons, near, VisionResult(None, 0.95)).monument is None
    d = scan.decide(mons, [], VisionResult("ark", 0.3, ["zindon", "chor_minor"]))
    assert len(d.options) == 3


# --- Vision ---
def photo() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (3000, 2000), "tan").save(out, "JPEG")
    return out.getvalue()


def test_shrink():
    assert Image.open(io.BytesIO(vision.shrink(photo()))).size == (1024, 683)


def test_parse():
    cand = [{"slug": "ark"}, {"slug": "zindon"}]
    r = vision.parse('```json\n{"monument_id":"ark","confidence":1.7,"alternatives":["zindon","xxx","ark"]}\n```', cand)
    assert (r.slug, r.confidence, r.alternatives) == ("ark", 1.0, ["zindon"])
    assert vision.parse('{"monument_id":"none","confidence":0.9}', cand).slug is None
    with pytest.raises(ValueError):
        vision.parse('{"monument_id":"taj_mahal","confidence":1}', cand)


async def test_recognize_fallback_and_timeout(repo, monkeypatch):
    mons = await repo.monuments()
    assert await vision.recognize([photo()], mons) is None  # kalit yo'q
    monkeypatch.setattr(config, "GEMINI_API_KEY", "x")
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "y")
    monkeypatch.setattr(config, "VISION_TIMEOUT", 3.0)
    monkeypatch.setattr(config, "VISION_HEDGE", 0.2)

    async def slow(*_):
        await asyncio.sleep(30)

    async def good(*_):
        return '{"monument_id":"ark","confidence":0.9,"alternatives":[]}'

    monkeypatch.setattr(vision, "_gemini", slow)
    monkeypatch.setattr(vision, "_claude", good)
    assert (await vision.recognize([photo()], mons)).slug == "ark"   # zaxira ishladi

    async def busy(model, *_):
        if model == config.GEMINI_MODEL:
            raise RuntimeError("503")
        return '{"monument_id":"zindon","confidence":0.9,"alternatives":[]}'
    monkeypatch.setattr(vision, "_gemini", busy)
    monkeypatch.setattr(vision, "_claude", slow)
    assert (await vision.recognize([photo()], mons)).slug == "zindon"   # asosiy Gemini band: yengili javob berdi
    monkeypatch.setattr(vision, "_gemini", slow)
    start = asyncio.get_running_loop().time()
    assert await vision.recognize([photo()], mons) is None
    assert asyncio.get_running_loop().time() - start < 3.6
    assert await vision.recognize([b"rasm emas"], mons) is None


# --- Shaharlar ---
def test_nearest_city():
    assert [cities.nearest(*p) for p in ((39.7747, 64.4286), (39.66, 66.98), (41.378, 60.36), (41.3, 69.2))] == [
        "bukhara", "samarkand", "khiva", None]


async def test_every_city_is_complete(repo):
    """Har shaharda obida, bepul obida, yashirin joy, marshrut, joylar, hunarmandlar va narx bor."""
    for city in cities.CITIES:
        mons = await repo.monuments(city=city)
        assert len(mons) >= 6 and any(m["is_free"] for m in mons) and any(m["is_hidden"] for m in mons)
        assert await repo.routes("uz", city) and await repo.plan(city) and await repo.artisans("uz", city)
        assert {p["type"] for p in await repo.places(None, "uz", city)} == {"cafe", "restaurant", "hotel"}
    for m in await repo.monuments():
        assert cities.nearest(m["lat"], m["lon"]) == m["city"]
        assert (config.MEDIA_DIR / "images" / f"{m['slug']}.jpg").exists()


async def test_pass_is_per_city(repo):
    await repo.activate_pass(1, "khiva")
    assert await repo.active_pass(1, "khiva") and await repo.active_pass(1, "bukhara") is None


async def test_old_database_is_upgraded(tmp_path):
    """Shaharlar qo'shilishidan oldingi baza: ustunlar qo'shiladi, foydalanuvchi qoladi."""
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, full_name TEXT, lang TEXT NOT NULL "
                   "DEFAULT 'uz', role TEXT NOT NULL DEFAULT 'tourist', created_at TEXT NOT NULL DEFAULT (datetime('now')))")
        db.execute("INSERT INTO users(id, lang) VALUES(7, 'ru')")
    db.close()  # "with" faqat tranzaksiyani yopadi
    r = await Repo.open(path)
    await seed(r)
    assert (await r.user(7))["city"] == "bukhara" and (await r.user(7))["lang"] == "ru"
    await r.close()
