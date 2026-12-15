"""Geo, City Pass, buyurtma, vision va skanerlash qarori testlari."""
import asyncio
import io
from datetime import datetime, timezone

import pytest
from PIL import Image

from bot import config
from bot.db.repo import OrderError
from bot.db.seed import seed
from bot.services import access, scan, vision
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
    await repo.activate_pass(1)
    await repo.set_video_file_id(1, "FILE")
    await seed(repo)
    assert await repo.active_pass(1)
    assert (await repo.monument(1))["video_file_id"] == "FILE"
    assert len(await repo.monuments()) == 8


# --- City Pass ---
async def test_pass_lifecycle(repo):
    closed, free = await repo.monument(8), await repo.monument(1)
    assert not access.can_open(closed, await repo.active_pass(1))
    assert access.can_open(free, None)
    first, created = await repo.activate_pass(1)
    assert created and access.days_left(first["expires_at"]) == 7
    again, created = await repo.activate_pass(1)
    assert not created and again["id"] == first["id"]
    assert access.can_open(closed, again)
    await repo.run("UPDATE passes SET expires_at=datetime('now','-1 minute')")
    assert await repo.active_pass(1) is None
    assert (await repo.activate_pass(1))[1]


async def test_pass_parallel_activation(repo):
    results = await asyncio.gather(*(repo.activate_pass(1) for _ in range(5)))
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
    assert len(scan.decide(mons, [], None).options) == 8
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
    assert await vision.recognize(photo(), mons) is None  # kalit yo'q
    monkeypatch.setattr(config, "GEMINI_API_KEY", "x")
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "y")
    monkeypatch.setattr(config, "VISION_TIMEOUT", 5.0)

    async def slow(*_):
        await asyncio.sleep(30)

    async def good(*_):
        return '{"monument_id":"ark","confidence":0.9,"alternatives":[]}'

    monkeypatch.setattr(vision, "_gemini", slow)
    monkeypatch.setattr(vision, "_claude", good)
    assert (await vision.recognize(photo(), mons)).slug == "ark"   # zaxira ishladi
    monkeypatch.setattr(vision, "_claude", slow)
    start = asyncio.get_running_loop().time()
    assert await vision.recognize(photo(), mons) is None
    assert asyncio.get_running_loop().time() - start < 5.6
    assert await vision.recognize(b"rasm emas", mons) is None
