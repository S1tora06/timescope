"""Barcha SQL so'rovlar shu yerda (PostgreSQL'ga ko'chish oson bo'lishi uchun)."""
import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path

import aiosqlite

from bot import config

ORDER_NEXT = {"new": "accepted", "accepted": "preparing", "preparing": "ready", "ready": "done"}


# Keyin qo'shilgan ustunlar: eski bazada ular yo'q bo'lsa ochilishda qo'shiladi
NEW_COLUMNS = [(table, "city", "TEXT NOT NULL DEFAULT 'bukhara'")
               for table in ("users", "monuments", "places", "artisans", "routes")] + [("places", "photo_url", "TEXT")]


class OrderError(ValueError):
    """Buyurtma ma'lumoti noto'g'ri. Matni API javobida xato kodi bo'ladi."""


def _localize(row: dict, lang: str) -> dict:
    """i18n JSON ustunidagi tarjimani asosiy ustunlar ustiga yozadi."""
    tr = json.loads(row.pop("i18n", None) or "{}")
    return {**row, **tr.get(lang, {})}


class Repo:
    def __init__(self, conn: aiosqlite.Connection):
        self.conn = conn
        # Ulanish bitta, shuning uchun yozishlar navbat bilan: tranzaksiyalar aralashib ketmaydi
        self._lock = asyncio.Lock()

    @classmethod
    async def open(cls, path: Path | str) -> "Repo":
        conn = await aiosqlite.connect(path)
        conn.row_factory = aiosqlite.Row
        await conn.execute("PRAGMA journal_mode=WAL")
        await conn.execute("PRAGMA foreign_keys=ON")
        await conn.executescript((Path(__file__).parent / "schema.sql").read_text(encoding="utf-8"))
        for table, column, kind in NEW_COLUMNS:
            async with conn.execute(f"PRAGMA table_info({table})") as cur:
                if column not in {r["name"] for r in await cur.fetchall()}:
                    await conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {kind}")
        await conn.commit()
        return cls(conn)

    async def close(self):
        await self.conn.close()

    async def all(self, sql: str, *args) -> list[dict]:
        async with self.conn.execute(sql, args) as cur:
            return [dict(r) for r in await cur.fetchall()]

    async def one(self, sql: str, *args) -> dict | None:
        async with self.conn.execute(sql, args) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    @asynccontextmanager
    async def tx(self):
        """Tranzaksiya: xato bo'lsa hammasi bekor qilinadi."""
        async with self._lock:
            try:
                yield self.conn
                await self.conn.commit()
            except BaseException:
                await self.conn.rollback()
                raise

    async def run(self, sql: str, *args) -> int:
        async with self.tx() as c:
            return (await c.execute(sql, args)).rowcount

    # --- Foydalanuvchilar ---
    async def upsert_user(self, user_id: int, username: str | None, full_name: str | None) -> dict:
        role = "admin" if user_id == config.ADMIN_ID else "tourist"
        await self.run(
            """INSERT INTO users(id, username, full_name, role) VALUES(?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET username=excluded.username, full_name=excluded.full_name""",
            user_id, username, full_name, role)
        return await self.user(user_id)

    async def user(self, user_id: int) -> dict | None:
        return await self.one("SELECT * FROM users WHERE id=?", user_id)

    async def set_lang(self, user_id: int, lang: str):
        await self.run("UPDATE users SET lang=? WHERE id=?", lang, user_id)

    async def set_city(self, user_id: int, city: str):
        await self.run("UPDATE users SET city=? WHERE id=?", city, user_id)

    # --- Obidalar (city=None: barcha shaharlar) ---
    _MON = """SELECT m.*, t.name, t.period, t.short_text, t.full_text
              FROM monuments m JOIN monument_i18n t ON t.monument_id=m.id AND t.lang=?"""

    async def monuments(self, lang: str = "uz", city: str | None = None) -> list[dict]:
        return await self.all(self._MON + " WHERE (?2 IS NULL OR m.city=?2) ORDER BY m.id", lang, city)

    async def monument(self, mid: int, lang: str = "uz") -> dict | None:
        return await self.one(self._MON + " WHERE m.id=?", lang, mid)

    async def set_audio_path(self, mid: int, lang: str, path: str):
        await self.run("UPDATE monument_i18n SET audio_path=? WHERE monument_id=? AND lang=?", path, mid, lang)

    # --- Kafe, restoran, mehmonxona ---
    async def places(self, type_: str | None, lang: str, city: str | None = None) -> list[dict]:
        rows = await self.all(
            """SELECT * FROM places WHERE (?1 IS NULL OR type=?1) AND (?2 IS NULL OR city=?2)
               ORDER BY is_top DESC, rating DESC""", type_, city)
        return [_localize(r, lang) for r in rows]

    async def place(self, pid: int, lang: str) -> dict | None:
        row = await self.one("SELECT * FROM places WHERE id=?", pid)
        return _localize(row, lang) if row else None

    async def bump_place_stats(self, ids: list[int], column: str):
        assert column in ("map_views", "card_opens", "route_clicks")  # ustun nomi tashqaridan kelmaydi
        async with self.tx() as c:
            await c.executemany(
                f"""INSERT INTO place_stats(place_id, date, {column}) VALUES(?, date('now'), 1)
                    ON CONFLICT(place_id, date) DO UPDATE SET {column}={column}+1""",
                [(i,) for i in ids])

    # --- Hunarmandlar ---
    async def artisans(self, lang: str, city: str | None = None) -> list[dict]:
        return [_localize(r, lang) for r in await self.all(
            "SELECT * FROM artisans WHERE (?1 IS NULL OR city=?1) ORDER BY rating DESC", city)]

    async def artisan(self, aid: int, lang: str = "uz") -> dict | None:
        row = await self.one("SELECT * FROM artisans WHERE id=?", aid)
        return _localize(row, lang) if row else None

    async def products(self, artisan_id: int, lang: str) -> list[dict]:
        return [_localize(r, lang) for r in
                await self.all("SELECT * FROM products WHERE artisan_id=? ORDER BY id", artisan_id)]

    # --- Buyurtmalar ---
    async def create_order(self, user_id: int, items: dict[int, int], delivery: str,
                           address: str | None, comment: str | None) -> int:
        """items = {product_id: soni}. Narx faqat bazadan olinadi, mijozdan emas."""
        async with self.tx() as c:
            marks = ",".join("?" * len(items))
            async with c.execute(f"SELECT * FROM products WHERE id IN ({marks})", list(items)) as cur:
                products = [dict(r) for r in await cur.fetchall()]
            if not items or len(products) != len(items):
                raise OrderError("product_not_found")
            if any(not p["in_stock"] for p in products):
                raise OrderError("out_of_stock")
            if len({p["artisan_id"] for p in products}) != 1:
                raise OrderError("one_artisan_per_order")
            total = sum(p["price_uzs"] * items[p["id"]] for p in products)
            cur = await c.execute(
                """INSERT INTO orders(user_id, artisan_id, delivery, address, comment, total_uzs, commission_uzs)
                   VALUES(?,?,?,?,?,?,?)""",
                (user_id, products[0]["artisan_id"], delivery, address, comment, total, total * 12 // 100))
            order_id = cur.lastrowid
            await c.executemany(
                "INSERT INTO order_items(order_id, product_id, qty, price_uzs) VALUES(?,?,?,?)",
                [(order_id, p["id"], items[p["id"]], p["price_uzs"]) for p in products])
            return order_id

    async def order(self, order_id: int, lang: str = "uz") -> dict | None:
        order = await self.one("SELECT * FROM orders WHERE id=?", order_id)
        return await self._fill_order(order, lang) if order else None

    async def _fill_order(self, order: dict, lang: str) -> dict:
        rows = await self.all(
            """SELECT i.product_id, i.qty, i.price_uzs, p.name, p.i18n FROM order_items i
               JOIN products p ON p.id=i.product_id WHERE i.order_id=?""", order["id"])
        order["items"] = [_localize(r, lang) for r in rows]
        artisan = await self.artisan(order["artisan_id"], lang)
        order["artisan_name"], order["artisan_user_id"] = artisan["name"], artisan["user_id"]
        return order

    async def user_orders(self, user_id: int, lang: str, limit: int = 20) -> list[dict]:
        rows = await self.all("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT ?", user_id, limit)
        return [await self._fill_order(r, lang) for r in rows]

    async def managed_orders(self, user_id: int, lang: str, limit: int = 10) -> list[dict]:
        """Hunarmand o'zinikini, admin esa egasi Telegram'da bo'lmagan buyurtmalarni ko'radi."""
        rows = await self.all(
            """SELECT o.* FROM orders o JOIN artisans a ON a.id=o.artisan_id
               WHERE o.status NOT IN ('done','cancelled') AND (a.user_id=?1 OR (a.user_id IS NULL AND ?1=?2))
               ORDER BY o.id DESC LIMIT ?3""", user_id, config.ADMIN_ID, limit)
        return [await self._fill_order(r, lang) for r in rows]

    async def change_order_status(self, order_id: int, old: str, new: str) -> bool:
        """Faqat ruxsat etilgan o'tish va holat hali 'old' bo'lsa. Ikki marta bosish xavfsiz."""
        if new != ORDER_NEXT.get(old) and not (new == "cancelled" and old in ORDER_NEXT):
            return False
        return await self.run(
            "UPDATE orders SET status=?, updated_at=datetime('now') WHERE id=? AND status=?",
            new, order_id, old) == 1

    # --- Marshrutlar ---
    async def routes(self, lang: str, city: str | None = None) -> list[dict]:
        assert lang in config.LANGS
        return await self.all(
            f"""SELECT r.id, r.slug, r.city, r.name_{lang} AS name, r.duration_min, r.distance_m, r.pass_required,
                (SELECT COUNT(*) FROM route_points p WHERE p.route_id=r.id) AS points_count
                FROM routes r WHERE (?1 IS NULL OR r.city=?1) ORDER BY r.id""", city)

    async def route(self, rid: int, lang: str) -> dict | None:
        return next((r for r in await self.routes(lang) if r["id"] == rid), None)

    async def route_points(self, rid: int, lang: str) -> list[dict]:
        rows = await self.all(
            """SELECT p.seq, p.monument_id, COALESCE(p.lat, m.lat) AS lat, COALESCE(p.lon, m.lon) AS lon,
                      p.note_i18n, t.name, t.short_text
               FROM route_points p LEFT JOIN monuments m ON m.id=p.monument_id
               LEFT JOIN monument_i18n t ON t.monument_id=m.id AND t.lang=?
               WHERE p.route_id=? ORDER BY p.seq""", lang, rid)
        for r in rows:
            r["note"] = json.loads(r.pop("note_i18n") or "{}").get(lang, "")
        return rows

    # --- Skanerlash va saqlanganlar ---
    async def add_scan(self, user_id: int, monument_id: int, method: str, confidence: float | None,
                       lat: float | None = None, lon: float | None = None):
        await self.run("INSERT INTO scans(user_id, monument_id, lat, lon, confidence, method) VALUES(?,?,?,?,?,?)",
                       user_id, monument_id, lat, lon, confidence, method)

    async def user_scans(self, user_id: int, lang: str, limit: int = 30) -> list[dict]:
        return await self.all(
            """SELECT s.id, s.monument_id, s.method, s.created_at, t.name, m.image_url
               FROM scans s JOIN monuments m ON m.id=s.monument_id
               JOIN monument_i18n t ON t.monument_id=m.id AND t.lang=?
               WHERE s.user_id=? ORDER BY s.id DESC LIMIT ?""", lang, user_id, limit)

    async def target_exists(self, type_: str, id_: int) -> bool:
        table = {"monument": "monuments", "place": "places", "artisan": "artisans"}[type_]
        return await self.one(f"SELECT 1 FROM {table} WHERE id=?", id_) is not None

    async def add_favorite(self, user_id: int, type_: str, id_: int):
        await self.run("INSERT OR IGNORE INTO favorites VALUES(?,?,?)", user_id, type_, id_)

    async def del_favorite(self, user_id: int, type_: str, id_: int):
        await self.run("DELETE FROM favorites WHERE user_id=? AND target_type=? AND target_id=?",
                       user_id, type_, id_)

    async def favorites(self, user_id: int, lang: str) -> list[dict]:
        return await self.all(
            """SELECT f.target_type, f.target_id, COALESCE(t.name, p.name, a.name) AS name,
                      COALESCE(m.city, p.city, a.city) AS city
               FROM favorites f
               LEFT JOIN monuments m ON f.target_type='monument' AND m.id=f.target_id
               LEFT JOIN monument_i18n t ON f.target_type='monument' AND t.monument_id=f.target_id AND t.lang=?
               LEFT JOIN places p ON f.target_type='place' AND p.id=f.target_id
               LEFT JOIN artisans a ON f.target_type='artisan' AND a.id=f.target_id
               WHERE f.user_id=?""", lang, user_id)

    # --- City Pass ---
    async def active_pass(self, user_id: int, city: str) -> dict | None:
        return await self.one(
            """SELECT * FROM passes WHERE user_id=? AND city=? AND status='active'
               AND expires_at > datetime('now') ORDER BY expires_at DESC LIMIT 1""", user_id, city)

    async def plan(self, city: str) -> dict | None:
        return await self.one("SELECT * FROM pass_plans WHERE city=? AND is_active=1 ORDER BY id LIMIT 1", city)

    async def activate_pass(self, user_id: int, city: str) -> tuple[dict, bool]:
        """(pass, yangimi). Faol pass bo'lsa yangisi yaratilmaydi; tekshiruv va yozish bitta so'rovda."""
        plan = await self.plan(city)
        async with self.tx() as c:
            await c.execute("""UPDATE passes SET status='expired'
                               WHERE user_id=? AND status='active' AND expires_at <= datetime('now')""", (user_id,))
            cur = await c.execute(
                """INSERT INTO passes(user_id, plan_id, city, starts_at, expires_at, status)
                   SELECT ?1, ?2, ?3, datetime('now'), datetime('now', ?4), 'active'
                   WHERE NOT EXISTS (SELECT 1 FROM passes WHERE user_id=?1 AND city=?3
                                     AND status='active' AND expires_at > datetime('now'))""",
                (user_id, plan["id"], plan["city"], f"+{plan['days']} days"))
            created = cur.rowcount == 1
        return await self.active_pass(user_id, city), created

    # --- Bepul foydalanishlar (City Pass'siz) ---
    async def free_left(self, user_id: int) -> dict[str, int]:
        used = {r["feature"]: r["used"] for r in await self.all("SELECT * FROM free_uses WHERE user_id=?", user_id)}
        return {f: max(0, config.FREE_USES - used.get(f, 0)) for f in ("audio", "video", "more", "route")}

    async def use_free(self, user_id: int, feature: str) -> int | None:
        """Bitta bepul foydalanishni yechadi va qolganini qaytaradi. Tugagan bo'lsa None."""
        changed = await self.run(
            """INSERT INTO free_uses(user_id, feature, used) SELECT ?1, ?2, 1 WHERE ?3 > 0
               ON CONFLICT(user_id, feature) DO UPDATE SET used=used+1 WHERE used < ?3""",
            user_id, feature, config.FREE_USES)
        return (await self.free_left(user_id))[feature] if changed == 1 else None

    async def return_free(self, user_id: int, feature: str):
        """Kontent yuborilmadi: foydalanish hisobdan chiqariladi."""
        await self.run("UPDATE free_uses SET used=used-1 WHERE user_id=? AND feature=? AND used > 0",
                       user_id, feature)

    # --- Statistika ---
    async def stats(self) -> dict:
        return await self.one(
            """SELECT (SELECT COUNT(*) FROM users) AS users,
                      (SELECT COUNT(*) FROM scans) AS scans,
                      (SELECT COUNT(*) FROM passes) AS passes,
                      (SELECT COUNT(*) FROM orders) AS orders,
                      (SELECT COALESCE(SUM(total_uzs),0) FROM orders WHERE status='done') AS sales_uzs""")
