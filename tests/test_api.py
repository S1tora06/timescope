"""REST API: imzo tekshiruvi, yopiq kontent, buyurtma."""
import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import pytest_asyncio
from aiohttp.test_utils import TestClient, TestServer

from bot import config
from bot.api import build_app
from bot.services import local_link


def init_data(user_id=1, token=None, age=0) -> str:
    """Telegram qanday imzolasa, xuddi shunday."""
    data = {"auth_date": str(int(time.time()) - age), "query_id": "q",
            "user": json.dumps({"id": user_id, "first_name": "Ali"})}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    key = hmac.new(b"WebAppData", (token or config.BOT_TOKEN).encode(), hashlib.sha256).digest()
    return urlencode({**data, "hash": hmac.new(key, check.encode(), hashlib.sha256).hexdigest()})


@pytest_asyncio.fixture
async def api(repo):
    async with TestClient(TestServer(build_app(repo))) as client:
        client.repo = repo

        async def call(method, path, user=1, body=None, headers=None):
            head = {"X-Telegram-Init-Data": init_data(user)} if headers is None else headers
            async with client.request(method, path, json=body, headers=head) as r:
                return r.status, (await r.json() if "json" in r.content_type else await r.read())
        client.call = call
        yield client


async def test_auth(api, monkeypatch):
    good = init_data()
    for headers in ({}, {"X-Telegram-Init-Data": good.replace("Ali", "Vali")},
                    {"X-Telegram-Init-Data": init_data(token="1:OTHER")},
                    {"X-Telegram-Init-Data": init_data(age=90_000)}, {"X-Telegram-Init-Data": "axlat"}):
        assert (await api.call("GET", "/api/me", headers=headers))[0] == 401
    status, me = await api.call("GET", "/api/me", user=5)
    assert status == 200 and me["id"] == 5 and me["pass"] is None and me["plan"]["price_cents"] == 499
    # DEV rejimi ham soxta imzoni o'tkazmaydi
    monkeypatch.setattr(config, "DEV_USER_ID", 42)
    assert (await api.call("GET", "/api/me", headers={}))[1]["id"] == 42
    assert (await api.call("GET", "/api/me", headers={"X-Telegram-Init-Data": "axlat"}))[0] == 401


async def test_cors_preflight(api):
    async with api.options("/api/me") as r:
        assert r.status == 204 and "X-Telegram-Init-Data" in r.headers["Access-Control-Allow-Headers"]


async def test_language(api):
    assert (await api.call("PATCH", "/api/me", body={"lang": "ru"}))[1]["lang"] == "ru"
    assert (await api.call("GET", "/api/monuments/1"))[1]["name"] == "Крепость Арк"
    assert await api.call("PATCH", "/api/me", body={"lang": "xx"}) == (400, {"error": "bad_lang"})


async def test_monuments_and_lock(api):
    _, items = await api.call("GET", "/api/monuments?lat=39.77789&lon=64.41109&radius=300")
    assert [m["slug"] for m in items] == ["ark", "zindon"] and items[0]["distance_m"] == 0
    _, free = await api.call("GET", "/api/monuments/1")
    assert not free["locked"] and free["full_text"]
    _, closed = await api.call("GET", "/api/monuments/8")
    assert closed["locked"] and "full_text" not in closed
    for path in ("/api/monuments/8/audio", "/api/monuments/8/video", "/api/routes/1"):
        assert await api.call("GET", path) == (403, {"error": "pass_required"})
    assert (await api.call("GET", "/api/monuments/99"))[0] == 404
    assert (await api.call("GET", "/api/monuments?lat=nan&lon=1"))[0] == 400


async def test_pass_unlocks(api):
    status, p = await api.call("POST", "/api/pass/activate")
    assert status == 200 and p["created"] and p["days_left"] == 7
    assert not (await api.call("POST", "/api/pass/activate"))[1]["created"]
    assert "kanaxona" in (await api.call("GET", "/api/monuments/8"))[1]["full_text"]
    assert len((await api.call("GET", "/api/routes/1"))[1]["points"]) == 4
    assert (await api.call("GET", "/api/routes/1", user=2))[0] == 403  # boshqa odamga ochilmaydi


async def test_places_top_first_and_stats(api):
    _, items = await api.call("GET", "/api/places?type=cafe&lat=39.7749&lon=64.4163")
    assert items[0]["is_top"] and items[1]["distance_m"] == 0
    assert (await api.call("GET", "/api/places?type=bank"))[0] == 400
    await api.call("GET", "/api/places/1")
    await api.call("POST", "/api/places/1/route-click")
    row = await api.repo.one("SELECT * FROM place_stats WHERE place_id=1")
    assert (row["map_views"], row["card_opens"], row["route_clicks"]) == (1, 1, 1)


async def test_orders(api):
    body = {"items": [{"product_id": 1, "qty": 2}], "delivery": "pickup", "total_uzs": 1}
    status, order = await api.call("POST", "/api/orders", body=body)
    assert status == 201 and order["total_uzs"] == 240_000  # mijoz yuborgan summa e'tiborsiz
    assert len((await api.call("GET", "/api/orders"))[1]) == 1
    assert (await api.call("GET", "/api/orders", user=2))[1] == []
    for wrong in ({"items": []}, {"items": [{"product_id": 1, "qty": 0}]}, {"items": [{"product_id": 1, "qty": -5}]},
                  {"items": [{"product_id": 1, "qty": True}]}, {"items": [{"product_id": 999, "qty": 1}]},
                  {"items": "x"}, {"delivery": "teleport"}, {"delivery": "delivery"}, {"comment": "x" * 501}):
        assert (await api.call("POST", "/api/orders", body={**body, **wrong}))[0] == 400, wrong


async def test_favorites(api):
    target = {"target_type": "place", "target_id": 2}
    for _ in range(2):
        assert (await api.call("POST", "/api/favorites", body=target))[0] == 200
    assert [f["name"] for f in (await api.call("GET", "/api/favorites"))[1]] == ["Ipak yo'li qahvasi"]
    await api.call("DELETE", "/api/favorites", body=target)
    assert (await api.call("GET", "/api/favorites"))[1] == []
    assert (await api.call("POST", "/api/favorites", body={"target_type": "place", "target_id": 999}))[0] == 404


async def test_static(api):
    assert (await api.call("GET", "/media/images/ark.jpg", headers={}))[0] == 200
    assert (await api.call("GET", "/healthz", headers={}))[0] == 200
    for secret in ("/media/audio/ark_uz.mp3", "/app/../.env", "/media/images/..%2f..%2fbot%2fconfig.py"):
        assert (await api.call("GET", secret, headers={}))[0] in (403, 404), secret


async def test_walk(api):
    _, stops = await api.call("GET", "/api/walk")
    assert len(stops) == 8 and [s["leg"] is None for s in stops] == [False] * 7 + [True]
    assert all((config.MEDIA_DIR / "walk" / p["url"].rsplit("/", 1)[1]).exists() and p["author"] and p["license"]
               for s in stops for p in s["photos"])
    assert "full_text" not in stops[0]
    await api.call("PATCH", "/api/me", body={"lang": "en"})
    assert (await api.call("GET", "/api/walk"))[1][2]["photos"][0]["caption"] == "The fortress from Registan square"


async def test_place_names_follow_language(api):
    names = []
    for lang in config.LANGS:
        await api.call("PATCH", "/api/me", body={"lang": lang})
        names.append([x["name"] for path in ("places", "artisans") for x in (await api.call("GET", f"/api/{path}"))[1]])
    assert all(len(set(three)) >= 2 for three in zip(*names))


async def test_local_key(api, monkeypatch):
    key = local_link.make(1)
    assert (await api.call("GET", "/api/me", headers={"X-Local-Key": key}))[1]["id"] == 1
    for bad in (key[:-1] + ("0" if key[-1] != "0" else "1"), "2" + key[1:], "axlat", "."):
        assert (await api.call("GET", "/api/me", headers={"X-Local-Key": bad}))[0] == 401
    monkeypatch.setattr(config, "PUBLIC_URL", "https://x.onrender.com")   # serverda bu yo'l yopiq
    assert (await api.call("GET", "/api/me", headers={"X-Local-Key": key}))[0] == 401


async def test_city_switch(api):
    _, me = await api.call("GET", "/api/me")
    assert me["city"] == "bukhara" and [(c["slug"], c["monuments"]) for c in me["cities"]] == [
        ("bukhara", 8), ("samarkand", 6), ("khiva", 6)]
    for city, first in (("samarkand", "registon"), ("khiva", "kalta_minor")):
        assert (await api.call("PATCH", "/api/me", body={"city": city}))[1]["city"] == city
        for path in ("monuments", "places", "artisans", "routes", "walk"):
            items = (await api.call("GET", f"/api/{path}"))[1]
            assert items and {i["city"] for i in items} == {city}, path
        assert (await api.call("GET", "/api/monuments"))[1][0]["slug"] == first
        assert (await api.call("GET", "/api/walk"))[1][-1]["leg"] is None
    for wrong in ({"city": "tashkent"}, {"city": 5}, {}):
        assert (await api.call("PATCH", "/api/me", body=wrong))[0] == 400


async def test_pass_opens_only_its_city(api):
    await api.call("PATCH", "/api/me", body={"city": "khiva"})
    await api.call("POST", "/api/pass/activate")
    assert not (await api.call("GET", "/api/monuments/16"))[1]["locked"]   # Ko'hna Ark, Xiva
    assert (await api.call("GET", "/api/monuments/12"))[1]["locked"]       # Shohi Zinda, Samarqand
    assert (await api.call("GET", "/api/routes/4"))[0] == 200 and (await api.call("GET", "/api/routes/3"))[0] == 403


async def test_sample_photos(api):
    """Har bir joy, hunarmand va mahsulot surati mavjud, muallifi ko'rsatilgan."""
    for city in ("bukhara", "samarkand", "khiva"):
        await api.call("PATCH", "/api/me", body={"city": city})
        artisans = (await api.call("GET", "/api/artisans"))[1]
        items = (await api.call("GET", "/api/places"))[1] + artisans
        for a in artisans:
            items += (await api.call("GET", f"/api/artisans/{a['id']}/products"))[1]
        for x in items:
            assert x["photo_url"], x["name"]
            assert (await api.call("GET", x["photo_url"], headers={}))[0] == 200
            assert x["photo_credit"]["author"] and x["photo_credit"]["license"] and x["photo_credit"]["source"]


async def test_media_follows_link_language(api):
    """Til almashganda keshdagi eski tildagi audio yoki video chiqmasin: har tilning havolasi alohida."""
    for kind, ext in (("audio", "mp3"), ("video", "mp4")):
        for lang in config.LANGS:
            status, body = await api.call("GET", f"/api/monuments/1/{kind}?lang={lang}")
            assert status == 200
            assert body == (config.MEDIA_DIR / kind / f"ark_{lang}.{ext}").read_bytes()
    assert (await api.call("GET", "/api/monuments/8/audio?lang=ru"))[0] == 403  # til yopiq kontentni ochmaydi
