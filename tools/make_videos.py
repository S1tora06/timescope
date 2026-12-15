"""Obida videolarini yasash: sayr suratlari, yozuvlar va audiogid ovozi -> media/video/{obida}_{til}.mp4

python tools/make_videos.py            # yo'q videolar
python tools/make_videos.py ark        # bitta obida, qaytadan
Yozuv uchun Arial shrifti kerak (Windows'da bor).
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import av
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "media" / "video"
LANGS = ("uz", "ru", "en")
SIZE, FPS, FADE = 640, 16, 0.8


def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def square(width, height, zoom, x, y):
    """Suratdan kvadrat kesim: zoom=1 eng kattasi, x va y markaz joyi (0..1)."""
    side = min(width, height) / zoom
    left, top = (width - side) * x, (height - side) * y
    return left, top, left + side, top + side


def shots(image, n):
    """Har suratdan ikki lavha: sekin yaqinlashish va yon (yoki tik) tomonga siljish."""
    wide = image.width >= image.height
    a, b = (0.2, 0.8) if n % 2 == 0 else (0.8, 0.2)
    pan = ((1.15, a, 0.5), (1.15, b, 0.5)) if wide else ((1.15, 0.5, b), (1.15, 0.5, a))
    return [((1.0, 0.5, 0.5), (1.18, 0.5, 0.5)), pan]


def overlay(title, caption, credit):
    """Pastdagi yozuv: shaffof qatlam (faqat pastki 190 piksel)."""
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    for y in range(190):
        layer.paste((0, 0, 0, int(190 * (y / 190) ** 1.2)), (0, SIZE - 190 + y, SIZE, SIZE - 189 + y))
    draw = ImageDraw.Draw(layer)
    bold, size = "arialbd.ttf", 38
    while draw.textlength(title, font=ImageFont.truetype(bold, size)) > SIZE - 56:
        size -= 2
    draw.text((28, SIZE - 124), title, font=ImageFont.truetype(bold, size), fill="white")
    draw.text((28, SIZE - 74), caption, font=ImageFont.truetype("arial.ttf", 25), fill=(235, 235, 235, 255))
    draw.text((28, SIZE - 34), credit, font=ImageFont.truetype("arial.ttf", 15), fill=(200, 200, 200, 255))
    return layer.crop((0, SIZE - 190, SIZE, SIZE))


def make(job):
    slug, lang = job
    n = LANGS.index(lang)
    name = next(m for m in load("monuments.json") if m["slug"] == slug)["i18n"][lang]["name"]
    photos = next(s for s in load("walk.json")["stops"] if s["slug"] == slug)["photos"]

    scenes = []
    for k, p in enumerate(photos):
        image = Image.open(ROOT / "media" / "walk" / p["file"]).convert("RGB")
        image.thumbnail((round(SIZE * 1.25 * max(image.size) / min(image.size)),) * 2)  # kichik surat tezroq ishlanadi
        text = overlay(name, p["caption"][n], f"Foto: {p['author']}, {p['license']}")
        scenes += [(image, move, text) for move in shots(image, k)]

    target, part = OUT / f"{slug}_{lang}.mp4", OUT / f"{slug}_{lang}.part"
    with av.open(str(ROOT / "media" / "audio" / f"{slug}_{lang}.mp3")) as voice, \
            av.open(str(part), "w", format="mp4", options={"movflags": "+faststart"}) as box:
        sound = [f for f in voice.decode(audio=0)]
        seconds = sum(f.samples for f in sound) / sound[0].sample_rate + 1.5
        video = box.add_stream("libx264", rate=FPS, options={"crf": "35", "preset": "slow"})
        video.width = video.height = SIZE
        video.pix_fmt = "yuv420p"
        audio = box.add_stream("aac", rate=44100, layout="mono")
        audio.bit_rate = 64000

        total, length = int(seconds * FPS), seconds / len(scenes)

        def picture(index, at):
            image, (start, end), text = scenes[index]
            t = min(1.0, max(0.0, (at - index * length + FADE) / (length + FADE)))
            t = t * t * (3 - 2 * t)  # silliq boshlanish va tugash
            frame = image.resize((SIZE, SIZE), Image.BILINEAR, box=square(
                image.width, image.height, *(s + (e - s) * t for s, e in zip(start, end))))
            frame.paste(text, (0, SIZE - 190), text)
            return frame

        for i in range(total):
            at = i / FPS
            index = min(len(scenes) - 1, int(at / length))
            frame = picture(index, at)
            left = (index + 1) * length - at
            if index + 1 < len(scenes) and left < FADE:
                frame = Image.blend(frame, picture(index + 1, at), 1 - left / FADE)
            if (edge := min(at, seconds - at)) < 0.6:  # boshida va oxirida qoradan
                frame = Image.blend(Image.new("RGB", frame.size), frame, max(0.0, edge / 0.6))
            box.mux(video.encode(av.VideoFrame.from_image(frame)))
        box.mux(video.encode())

        resampler = av.AudioResampler(format="fltp", layout="mono", rate=44100)
        for frame in [*sound, None]:
            for out in resampler.resample(frame):
                box.mux(audio.encode(out))
        box.mux(audio.encode())
    part.replace(target)
    return f"{target.name}: {seconds:.0f} s, {target.stat().st_size / 1e6:.1f} MB"


if __name__ == "__main__":
    only = sys.argv[1:]
    jobs = [(s["slug"], lang) for s in load("walk.json")["stops"] for lang in LANGS
            if (s["slug"] in only if only else not (OUT / f"{s['slug']}_{lang}.mp4").exists())]
    with ProcessPoolExecutor() as pool:
        for line in pool.map(make, jobs):
            print(line, flush=True)
