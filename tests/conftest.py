import pytest_asyncio

from bot import config

# Testlar .env dagi haqiqiy kalit va token bilan ishlamasligi kerak
config.BOT_TOKEN = "123456:TEST-TOKEN"
config.ADMIN_ID = 999
config.DEMO_ARTISAN_TG_ID = 0
config.GEMINI_API_KEY = config.ANTHROPIC_API_KEY = ""
config.DEV_USER_ID = 0
config.PUBLIC_URL = ""
config.WEBAPP_URL = "https://example.com/app/"

from bot.db.repo import Repo  # noqa: E402
from bot.db.seed import seed  # noqa: E402
from bot.services import location  # noqa: E402


@pytest_asyncio.fixture
async def repo(tmp_path):
    location._points.clear()
    r = await Repo.open(tmp_path / "test.db")
    await seed(r)
    await r.upsert_user(1, "sayyoh", "Sayyoh Test")
    yield r
    await r.close()
