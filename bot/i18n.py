"""Bot matnlari: locales/*.json. Yangi til qo'shish uchun fayl va config.LANGS yetarli."""
import json
from pathlib import Path

from bot import config

_TEXTS = {
    lang: json.loads((Path(__file__).parent / "locales" / f"{lang}.json").read_text(encoding="utf-8"))
    for lang in config.LANGS
}


def t(lang: str, key: str, **kw) -> str:
    text = _TEXTS.get(lang, _TEXTS["uz"])[key]
    return text.format(**kw) if kw else text


def variants(key: str) -> set[str]:
    """Tugma matnining barcha tillardagi ko'rinishi (reply klaviaturani tanish uchun)."""
    return {texts[key] for texts in _TEXTS.values()}


def money(amount: int) -> str:
    return f"{amount:,}".replace(",", " ")
