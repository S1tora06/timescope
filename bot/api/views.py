"""REST endpointlar (TZ 9.1). Foydalanuvchi request["user"] da, til request["lang"] da."""
import json
import math

from aiohttp import web

from bot import config
from bot.db.repo import OrderError
from bot.services import access, tts
from bot.services.cities import CITIES
from bot.services.geo import nearby, with_distance
from bot.services.orders import notify_artisan

routes = web.RouteTableDef()
_WALK = json.loads((config.DATA_DIR / "walk.json").read_text(encoding="utf-8"))
_CREDITS = json.loads((config.DATA_DIR / "photos.json").read_text(encoding="utf-8"))


# --- Yordamchilar ---
def bad(code: str) -> web.HTTPBadRequest:
    return web.HTTPBadRequest(text=code)


def _id(request: web.Request) -> int:
    return int(request.match_info["id"])


def _float(request: web.Request, name: str, low: float, high: float) -> float | None:
    raw = request.query.get(name)
    if not raw:
        return None
    try:
        value = float(raw)
    except ValueError:
        raise bad(f"bad_{name}")
    if not math.isfinite(value) or not low <= value <= high:
        raise bad(f"bad_{name}")
    return value


def _location(request: web.Request) -> tuple[float | None, float | None]:
    lat, lon = _float(request, "lat", -90, 90), _float(request, "lon", -180, 180)
    return (lat, lon) if lat is not None and lon is not None else (None, None)


async def _body(request: web.Request) -> dict:
    try:
        data = await request.json()
    except ValueError:
        raise bad("bad_json")
    if not isinstance(data, dict):
        raise bad("bad_json")
    return data


def _text(data: dict, key: str, limit: int = 500) -> str | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > limit:
        raise bad(f"bad_{key}")
    return value.strip() or None


def _positive_int(value, limit: int = 10**9) -> bool:
    return type(value) is int and 0 < value <= limit


def _pass(city_pass: dict | None) -> dict | None:
    if not city_pass:
        return None
    return {"expires_at": access.iso(city_pass["expires_at"]), "days_left": access.days_left(city_pass["expires_at"])}


async def _active_pass(request: web.Request, city: str | None = None) -> dict | None:
    """Shahar uchun faol City Pass (aytilmasa foydalanuvchi tanlagan shahar)."""
    return await request.app["repo"].active_pass(request["user"]["id"], city or request["user"]["city"])


def _credit(url: str | None) -> dict | None:
    """Namuna surat: muallifi va litsenziyasi."""
    return _CREDITS.get(url.rsplit("/", 1)[1].removesuffix(".jpg")) if url else None


# --- Foydalanuvchi ---
async def _me(request: web.Request) -> web.Response:
    repo = request.app["repo"]
    user = await repo.user(request["user"]["id"])
    lang, city, plan = user["lang"], user["city"], await repo.plan(user["city"])
    monuments = await repo.monuments(lang)
    return web.json_response({
        "id": user["id"], "name": user["full_name"], "lang": lang, "city": city, "role": user["role"],
        "pass": _pass(await _active_pass(request, city)),
        "plan": {"days": plan["days"], "price_cents": plan["price_cents"], "currency": plan["currency"]},
        "cities": [{"slug": s, "icon": c["icon"], "lat": c["lat"], "lon": c["lon"], "name": c["name"][lang], "in": c["in"][lang],
                    "monuments": sum(m["city"] == s for m in monuments),
                    "free": sum(m["city"] == s and m["is_free"] for m in monuments)} for s, c in CITIES.items()],
        "scans": [{**s, "created_at": access.iso(s["created_at"])}
                  for s in await repo.user_scans(user["id"], lang)]})


@routes.get("/api/me")
async def get_me(request):
    return await _me(request)


@routes.patch("/api/me")
async def patch_me(request):
    data, repo, user_id = await _body(request), request.app["repo"], request["user"]["id"]
    lang, city = data.get("lang"), data.get("city")
    if lang is None and city is None or lang is not None and lang not in config.LANGS:
        raise bad("bad_lang")
    if city is not None and (not isinstance(city, str) or city not in CITIES):
        raise bad("bad_city")
    if lang:
        await repo.set_lang(user_id, lang)
    if city:
        await repo.set_city(user_id, city)
    return await _me(request)


# --- Obidalar ---
def _monument(m: dict, city_pass: dict | None, lang: str, full: bool = False) -> dict:
    """Yopiq obidada full_text umuman yuborilmaydi, faqat locked: true."""
    unlocked = access.can_open(m, city_pass)
    out = {k: m[k] for k in ("id", "slug", "city", "name", "period", "lat", "lon", "image_url", "short_text")}
    out.update(locked=not unlocked, is_hidden=bool(m["is_hidden"]), distance_m=m.get("distance_m"),
               has_video=access.video_path(m["slug"], lang) is not None)
    if full and unlocked:
        out["full_text"] = m["full_text"]
    return out


async def _get_monument(request: web.Request) -> dict:
    m = await request.app["repo"].monument(_id(request), request["lang"])
    if m is None:
        raise web.HTTPNotFound()
    return m


@routes.get("/api/monuments")
async def list_monuments(request):
    lat, lon = _location(request)
    radius = _float(request, "radius", 0, 1_000_000)
    items = await request.app["repo"].monuments(request["lang"], request["user"]["city"])
    items = nearby(items, lat, lon, radius) if radius and lat is not None else with_distance(items, lat, lon)
    city_pass = await _active_pass(request)
    return web.json_response([_monument(m, city_pass, request["lang"]) for m in items])


@routes.get(r"/api/monuments/{id:\d{1,9}}")
async def get_monument(request):
    m = await _get_monument(request)
    return web.json_response(_monument(m, await _active_pass(request, m["city"]), request["lang"], full=True))


async def _media(request: web.Request, kind: str) -> web.StreamResponse:
    # Til havolaning o'zida bo'lishi shart: aks holda brauzer keshdan oldingi tildagi faylni qo'yadi
    if request.query.get("lang") in config.LANGS:
        request["lang"] = request.query["lang"]
    m = await _get_monument(request)
    if not access.can_open(m, await _active_pass(request, m["city"])):
        raise web.HTTPForbidden(reason="pass_required")
    if kind == "video":
        path = access.video_path(m["slug"], request["lang"])
        if path is None:
            raise web.HTTPNotFound()
    else:
        path = await tts.monument_audio(request.app["repo"], m, request["lang"])
        if path is None:
            raise web.HTTPServiceUnavailable(reason="audio_unavailable")
    return web.FileResponse(path, headers={"Cache-Control": "private, max-age=3600"})


@routes.get(r"/api/monuments/{id:\d{1,9}}/audio")
async def monument_audio(request):
    return await _media(request, "audio")


@routes.get(r"/api/monuments/{id:\d{1,9}}/video")
async def monument_video(request):
    return await _media(request, "video")


# --- Kafe, restoran, mehmonxona ---
def _place(p: dict) -> dict:
    keys = ("id", "type", "city", "photo_url", "name", "lat", "lon", "address", "phone", "open_time", "close_time", "price_level", "rating")
    return {**{k: p[k] for k in keys}, "distance_m": p.get("distance_m"), "is_top": bool(p["is_top"]),
            "is_sample": bool(p["is_sample"]), "open_now": access.open_now(p),
            "photo_credit": _credit(p["photo_url"])}


@routes.get("/api/places")
async def list_places(request):
    type_ = request.query.get("type") or None
    if type_ not in (None, "cafe", "restaurant", "hotel"):
        raise bad("bad_type")
    repo = request.app["repo"]
    items = with_distance(await repo.places(type_, request["lang"], request["user"]["city"]), *_location(request))
    items.sort(key=lambda p: not p["is_top"])  # TOP birinchi, ichki tartib (masofa/reyting) saqlanadi
    await repo.bump_place_stats([p["id"] for p in items], "map_views")
    return web.json_response([_place(p) for p in items])


async def _get_place(request: web.Request) -> dict:
    p = await request.app["repo"].place(_id(request), request["lang"])
    if p is None:
        raise web.HTTPNotFound()
    return p


@routes.get(r"/api/places/{id:\d{1,9}}")
async def get_place(request):
    place = with_distance([await _get_place(request)], *_location(request))[0]
    await request.app["repo"].bump_place_stats([place["id"]], "card_opens")
    return web.json_response(_place(place))


@routes.post(r"/api/places/{id:\d{1,9}}/route-click")
async def place_route_click(request):
    place = await _get_place(request)
    await request.app["repo"].bump_place_stats([place["id"]], "route_clicks")
    return web.json_response({"ok": True})


# --- Hunarmandlar va buyurtmalar ---
@routes.get("/api/artisans")
async def list_artisans(request):
    keys = ("id", "city", "name", "craft", "icon", "lat", "lon", "address", "photo_url", "rating", "distance_m")
    items = with_distance(await request.app["repo"].artisans(request["lang"], request["user"]["city"]), *_location(request))
    return web.json_response([{**{k: a[k] for k in keys}, "is_sample": bool(a["is_sample"]),
                               "photo_credit": _credit(a["photo_url"])} for a in items])


@routes.get(r"/api/artisans/{id:\d{1,9}}/products")
async def list_products(request):
    repo = request.app["repo"]
    if not await repo.target_exists("artisan", _id(request)):
        raise web.HTTPNotFound()
    keys = ("id", "name", "description", "price_uzs", "photo_url")
    return web.json_response([{**{k: p[k] for k in keys}, "in_stock": bool(p["in_stock"]),
                               "photo_credit": _credit(p["photo_url"])}
                              for p in await repo.products(_id(request), request["lang"])])


def _order(o: dict) -> dict:
    keys = ("id", "status", "delivery", "address", "comment", "total_uzs", "artisan_id", "artisan_name", "items")
    return {**{k: o[k] for k in keys}, "created_at": access.iso(o["created_at"])}


@routes.post("/api/orders")
async def create_order(request):
    data, repo = await _body(request), request.app["repo"]
    raw = data.get("items")
    if not isinstance(raw, list) or not 0 < len(raw) <= 30:
        raise bad("bad_items")
    items: dict[int, int] = {}
    for item in raw:
        if not isinstance(item, dict) or not _positive_int(item.get("product_id")) \
                or not _positive_int(item.get("qty"), 50) or item["product_id"] in items:
            raise bad("bad_items")
        items[item["product_id"]] = item["qty"]
    delivery, address = data.get("delivery"), _text(data, "address", 300)
    if delivery not in ("pickup", "delivery"):
        raise bad("bad_delivery")
    if delivery == "delivery" and not address:
        raise bad("address_required")
    try:
        order_id = await repo.create_order(request["user"]["id"], items, delivery, address, _text(data, "comment"))
    except OrderError as e:
        raise bad(str(e))
    await notify_artisan(request.app["bot"], repo, order_id)
    return web.json_response(_order(await repo.order(order_id, request["lang"])), status=201)


@routes.get("/api/orders")
async def list_orders(request):
    orders = await request.app["repo"].user_orders(request["user"]["id"], request["lang"])
    return web.json_response([_order(o) for o in orders])


# --- Marshrutlar ---
def _route(r: dict, city_pass: dict | None) -> dict:
    return {**{k: r[k] for k in ("id", "slug", "city", "name", "duration_min", "distance_m", "points_count")},
            "locked": bool(r["pass_required"]) and not city_pass}


@routes.get("/api/routes")
async def list_routes(request):
    city_pass = await _active_pass(request)
    routes_ = await request.app["repo"].routes(request["lang"], request["user"]["city"])
    return web.json_response([_route(r, city_pass) for r in routes_])


@routes.get(r"/api/routes/{id:\d{1,9}}")
async def get_route(request):
    repo = request.app["repo"]
    route = await repo.route(_id(request), request["lang"])
    if route is None:
        raise web.HTTPNotFound()
    out = _route(route, await _active_pass(request, route["city"]))
    if out["locked"]:
        raise web.HTTPForbidden(reason="pass_required")
    return web.json_response({**out, "points": await repo.route_points(route["id"], request["lang"])})


# --- Virtual sayr: obidalar bo'ylab suratlar va ko'cha yo'li ---
@routes.get("/api/walk")
async def get_walk(request):
    lang, city_pass = request["lang"], await _active_pass(request)
    by_slug = {m["slug"]: m for m in await request.app["repo"].monuments(lang, request["user"]["city"])}
    stops = []
    for stop in _WALK["stops"]:
        if (m := by_slug.get(stop["slug"])) is None:
            continue  # boshqa shahar
        stops.append({
            **_monument(m, city_pass, lang), "leg": stop["leg"],
            "photos": [{"url": f"/media/walk/{p['file']}", "caption": p["caption"][config.LANGS.index(lang)],
                        "author": p["author"], "license": p["license"], "source": p["source"]} for p in stop["photos"]]})
    return web.json_response(stops)


# --- Saqlanganlar ---
async def _target(request: web.Request) -> tuple[str, int]:
    data = await _body(request)
    type_, id_ = data.get("target_type"), data.get("target_id")
    if type_ not in ("monument", "place", "artisan") or not _positive_int(id_):
        raise bad("bad_target")
    return type_, id_


@routes.get("/api/favorites")
async def list_favorites(request):
    return web.json_response(await request.app["repo"].favorites(request["user"]["id"], request["lang"]))


@routes.post("/api/favorites")
async def add_favorite(request):
    target = await _target(request)
    if not await request.app["repo"].target_exists(*target):
        raise web.HTTPNotFound()
    await request.app["repo"].add_favorite(request["user"]["id"], *target)
    return web.json_response({"ok": True})


@routes.delete("/api/favorites")
async def delete_favorite(request):
    await request.app["repo"].del_favorite(request["user"]["id"], *await _target(request))
    return web.json_response({"ok": True})


# --- City Pass ---
@routes.post("/api/pass/activate")
async def activate_pass(request):
    """MVP: to'lovsiz demo. To'lov qo'shilganda shu endpoint sendInvoice oqimi bilan almashtiriladi."""
    city_pass, created = await request.app["repo"].activate_pass(request["user"]["id"], request["user"]["city"])
    return web.json_response({**_pass(city_pass), "created": created})
