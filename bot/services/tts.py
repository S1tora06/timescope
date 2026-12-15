"""Audiogid: matnni ovozga aylantirish va MP3 faylni keshlash.

Asosiy xizmat edge-tts. Zaxira gTTS faqat rus va ingliz uchun: u o'zbek tilini qo'llamaydi.
"""
import asyncio
import logging
import os
from collections import defaultdict
from pathlib import Path

import edge_tts
from gtts import gTTS

from bot import config

log = logging.getLogger(__name__)

VOICES = {"uz": "uz-UZ-MadinaNeural", "ru": "ru-RU-SvetlanaNeural", "en": "en-US-AriaNeural"}
GTTS_LANGS = {"ru", "en"}
_locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)  # bitta fayl ikki marta yaratilmasin


async def _edge(text: str, lang: str, path: Path):
    await edge_tts.Communicate(text, VOICES[lang]).save(str(path))


async def _gtts(text: str, lang: str, path: Path):
    await asyncio.to_thread(lambda: gTTS(text, lang=lang).save(str(path)))


async def audio_file(slug: str, lang: str, text: str) -> Path | None:
    """Tayyor MP3 yo'li. Hech bir xizmat ishlamasa None."""
    path = config.MEDIA_DIR / "audio" / f"{slug}_{lang}.mp3"
    async with _locks[path.name]:
        if path.exists():
            return path
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        for engine in [_edge] + ([_gtts] if lang in GTTS_LANGS else []):
            try:
                await asyncio.wait_for(engine(text, lang, tmp), 60)
                if tmp.stat().st_size < 1000:
                    raise RuntimeError("bo'sh audio")
                os.replace(tmp, path)  # yarim yozilgan fayl keshga tushmaydi
                return path
            except Exception as e:
                log.warning("TTS %s ishlamadi (%s): %s", engine.__name__, lang, e)
        tmp.unlink(missing_ok=True)
        return None


async def monument_audio(repo, monument: dict, lang: str) -> Path | None:
    path = await audio_file(monument["slug"], lang, f"{monument['name']}.\n\n{monument['full_text']}")
    if path:
        await repo.set_audio_path(monument["id"], lang, path.relative_to(config.ROOT).as_posix())
    return path
