"""Bot oqimlari: haqiqiy Dispatcher, lekin Telegram o'rniga soxta sessiya."""
import io
import itertools

import pytest
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import TelegramForbiddenError
from aiogram.types import Chat, File, Message, PhotoSize, Update, Video
from PIL import Image

from bot import config
from bot.handlers import build_dispatcher
from bot.i18n import t
from bot.keyboards import LangCb, MonCb, OrderCb, PassCb, RouteCb
from bot.services import tts, vision
from bot.services.orders import notify_artisan
from bot.services.vision import VisionResult

ARK = {"latitude": 39.77789, "longitude": 64.41109}
LYABI = {"latitude": 39.77316, "longitude": 64.42026}


class FakeSession(BaseSession):
    """So'rovlarni yozib boradi va Telegram kabi javob qaytaradi."""

    def __init__(self):
        super().__init__()
        self.calls, self.blocked, self._ids = [], set(), itertools.count(1000)

    async def make_request(self, bot, method, timeout=None):
        self.calls.append(method)
        name, chat = type(method).__name__, getattr(method, "chat_id", None)
        if chat in self.blocked:
            raise TelegramForbiddenError(method=method, message="bot was blocked by the user")
        if name == "GetFile":
            return File(file_id="f", file_unique_id="u", file_path="photo.jpg")
        if name.startswith("Send") and name != "SendChatAction" or name == "EditMessageText":
            extra = {}
            if name == "SendPhoto":
                extra["photo"] = [PhotoSize(file_id="PHOTO", file_unique_id="u", width=1, height=1)]
            if name == "SendVideo":
                extra["video"] = Video(file_id="VIDEO", file_unique_id="u", width=1, height=1, duration=1)
            return Message(message_id=next(self._ids), date=0, chat=Chat(id=chat or 1, type="private"),
                           **extra).as_(bot)
        return True

    async def stream_content(self, url, headers=None, timeout=30, chunk_size=65536, raise_for_status=True):
        out = io.BytesIO()
        Image.new("RGB", (50, 50), "tan").save(out, "JPEG")
        yield out.getvalue()

    async def close(self):
        pass


class Client:
    def __init__(self, repo):
        self.session, self.repo = FakeSession(), repo
        self.bot = Bot(config.BOT_TOKEN, session=self.session, default=DefaultBotProperties(parse_mode="HTML"))
        self.dp, self._n = build_dispatcher(repo), itertools.count(1)

    async def feed(self, user=1, **payload):
        self.session.calls.clear()
        who = {"id": user, "is_bot": False, "first_name": "<Ali>"}
        base = {"message_id": next(self._n), "date": 1, "chat": {"id": user, "type": "private"}}
        if "cb" in payload:
            body = {"callback_query": {"id": "1", "from": who, "chat_instance": "1", "data": payload["cb"].pack(),
                                       "message": {**base, "text": "x"}}}
        else:
            body = {"message": {**base, "from": who, **payload}}
        await self.dp.feed_update(self.bot, Update(update_id=next(self._n), **body))
        return self.session.calls

    async def photo(self, user=1):
        return await self.feed(user, photo=[{"file_id": "a", "file_unique_id": "b", "width": 9, "height": 9}])

    def names(self):
        return [type(c).__name__ for c in self.session.calls if type(c).__name__ != "SendChatAction"]

    def texts(self):
        return " | ".join(str(getattr(c, "text", None) or getattr(c, "caption", "") or "") for c in self.session.calls)


@pytest.fixture
def client(repo):
    return Client(repo)


def fake_vision(monkeypatch, result):
    seen = []

    async def recognize(photo, candidates):
        seen.append([c["slug"] for c in candidates])
        return result
    monkeypatch.setattr(vision, "recognize", recognize)
    return seen


def cmd(text):
    return {"text": text, "entities": [{"type": "bot_command", "offset": 0, "length": len(text)}]}


async def test_start_language_and_menu(client):
    await client.feed(50, **cmd("/start"))
    assert len(client.session.calls[0].reply_markup.inline_keyboard) == 3   # 3 til
    await client.feed(50, cb=LangCb(lang="en"))
    assert "Hello, <b>&lt;Ali&gt;</b>" in client.texts()
    assert (await client.repo.user(50))["lang"] == "en"
    await client.feed(50, text=t("en", "btn_map"))
    assert client.session.calls[0].reply_markup.inline_keyboard[0][0].web_app.url.endswith("?screen=map")


async def test_scan_with_location_and_vision(client, monkeypatch):
    seen = fake_vision(monkeypatch, VisionResult("ark", 0.87))
    await client.feed(**cmd("/scan"))
    await client.feed(location=ARK)
    assert "Ark qal'asi" in client.texts() or "Ark qal&#x27;asi" in client.texts()
    await client.photo()
    assert seen == [["ark", "zindon"]]
    assert client.names() == ["SendMessage", "GetFile", "DeleteMessage", "SendPhoto"]
    scan = await client.repo.one("SELECT * FROM scans")
    assert (scan["monument_id"], scan["method"], scan["confidence"], scan["lat"]) == (1, "vision", 0.87, 39.77789)


async def test_scan_low_confidence_then_manual(client, monkeypatch):
    seen = fake_vision(monkeypatch, VisionResult("chor_minor", 0.3, ["mir_arab"]))
    await client.photo()   # lokatsiyasiz: barcha 8 obida bilan solishtiriladi
    assert len(seen[0]) == 8
    assert len(client.session.calls[-1].reply_markup.inline_keyboard) == 2
    await client.feed(cb=MonCb(action="pick", id=7))
    assert "SendPhoto" in client.names()
    assert (await client.repo.one("SELECT method FROM scans"))["method"] == "manual"


async def test_scan_gps_only_when_vision_fails(client, monkeypatch):
    fake_vision(monkeypatch, None)
    await client.feed(location=LYABI)
    await client.photo()
    assert (await client.repo.one("SELECT * FROM scans"))["method"] == "gps"


async def test_ten_scans_in_a_row(client, monkeypatch):
    fake_vision(monkeypatch, VisionResult("poi_kalon", 0.9))
    for _ in range(10):
        await client.photo()
    assert (await client.repo.stats())["scans"] == 10


async def test_locked_content_and_pass(client, monkeypatch, tmp_path):
    for action in ("audio", "video", "more"):
        await client.feed(cb=MonCb(action=action, id=8))
        assert "City Pass" in client.texts()
    await client.feed(cb=RouteCb(id=1))
    assert "City Pass" in client.texts()
    await client.feed(cb=PassCb(action="activate"))
    assert "faollashdi" in client.texts()
    await client.feed(cb=MonCb(action="more", id=8))
    assert "kanaxona" in client.texts()
    await client.feed(cb=RouteCb(id=1))
    assert "4. Zindon" in client.texts()
    await client.feed(**cmd("/pass"))
    assert "7 kun" in client.texts()


async def test_audio_and_fallback(client, monkeypatch, tmp_path):
    mp3 = tmp_path / "a.mp3"
    mp3.write_bytes(b"x" * 2000)

    async def ok(*_):
        return mp3

    async def fail(*_):
        return None
    monkeypatch.setattr(tts, "monument_audio", ok)
    await client.feed(cb=MonCb(action="audio", id=1))
    assert client.names()[-1] == "SendVoice"
    monkeypatch.setattr(tts, "monument_audio", fail)
    await client.feed(cb=MonCb(action="audio", id=1))
    assert client.names()[-2:] == ["SendMessage", "SendMessage"]


async def test_video_file_id_cached(client, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path)
    await client.feed(cb=MonCb(action="video", id=1))
    assert client.session.calls[0].show_alert          # video hali yo'q
    (tmp_path / "video").mkdir()
    (tmp_path / "video" / "ark.mp4").write_bytes(b"x")
    await client.feed(cb=MonCb(action="video", id=1))
    assert client.names()[-1] == "SendVideo"
    await client.feed(cb=MonCb(action="video", id=1))
    assert client.session.calls[-1].video == "VIDEO"   # ikkinchi marta qayta yuklanmaydi


async def test_order_messages(client):
    repo = client.repo
    await repo.run("UPDATE artisans SET user_id=77 WHERE id=1")
    await repo.upsert_user(77, None, "Usta")
    oid = await repo.create_order(1, {1: 2}, "delivery", "<Hotel>", "tez & oson")
    client.session.calls.clear()
    assert await notify_artisan(client.bot, repo, oid)
    call = client.session.calls[-1]
    assert call.chat_id == 77 and "&lt;Hotel&gt;" in call.text and "tez &amp; oson" in call.text

    await client.feed(1, cb=OrderCb(id=oid, old="new", new="accepted"))   # begona odam
    assert (await repo.order(oid))["status"] == "new"
    for old, new in [("new", "accepted"), ("accepted", "preparing"), ("preparing", "ready"), ("ready", "done")]:
        await client.feed(77, cb=OrderCb(id=oid, old=old, new=new))
        assert client.session.calls[-1].chat_id == 1
        assert t("uz", f"st_{new}") in client.session.calls[-1].text
    assert (await repo.order(oid))["status"] == "done"


async def test_order_falls_back_to_admin(client):
    repo = client.repo
    oid = await repo.create_order(1, {4: 1}, "pickup", None, None)
    assert await notify_artisan(client.bot, repo, oid)
    assert client.session.calls[-1].chat_id == config.ADMIN_ID
    await repo.run("UPDATE artisans SET user_id=77")
    client.session.blocked.add(77)
    assert await notify_artisan(client.bot, repo, oid)
    assert client.session.calls[-1].chat_id == config.ADMIN_ID
    await client.feed(config.ADMIN_ID, cb=OrderCb(id=oid, old="new", new="cancelled"))
    assert (await repo.order(oid))["status"] == "cancelled"


async def test_stats_only_admin(client):
    await client.feed(1, **cmd("/stats"))
    assert "Statistika" not in client.texts()
    await client.feed(config.ADMIN_ID, **cmd("/stats"))
    assert "Statistika" in client.texts()


async def test_error_is_reported(client, monkeypatch):
    async def boom(*_):
        raise RuntimeError("sinov")
    monkeypatch.setattr(client.repo, "routes", boom)
    await client.feed(1, **cmd("/routes"))
    assert [c.chat_id for c in client.session.calls] == [1, config.ADMIN_ID]


def test_locales_have_same_keys():
    from bot.i18n import _TEXTS
    import string
    fields = lambda s: {f for _, f, _, _ in string.Formatter().parse(s) if f}  # noqa: E731
    for lang in ("ru", "en"):
        assert _TEXTS[lang].keys() == _TEXTS["uz"].keys()
        for key, text in _TEXTS["uz"].items():
            assert fields(text) == fields(_TEXTS[lang][key]), (lang, key)
