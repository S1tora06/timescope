"""Videodan kadrlar olish: har bir kadr keyin oddiy rasm kabi taniladi. Diskka hech narsa yozilmaydi."""
import io

import av


def frames(data: bytes, count: int = 3) -> list[bytes]:
    """Video bo'ylab teng oraliqdagi kadrlar (JPEG). Video ochilmasa xato tashlaydi."""
    out = []
    with av.open(io.BytesIO(data)) as box:
        stream = box.streams.video[0]
        stream.thread_type = "AUTO"
        seconds = (box.duration or 0) / av.time_base
        targets = [seconds * (n + 0.5) / count for n in range(count)]
        start = float((stream.start_time or 0) * stream.time_base)
        last = None
        for frame in box.decode(stream):
            last = frame
            if targets and (frame.time or 0) - start >= targets[0]:
                out.append(_jpeg(frame))
                targets.pop(0)
                if not targets:
                    break
        if not out and last is not None:  # davomiyligi yozilmagan juda qisqa video
            out.append(_jpeg(last))
    return out


def _jpeg(frame) -> bytes:
    image = frame.to_image()
    if frame.rotation:  # telefon videosi ko'pincha yonboshlab saqlanadi
        image = image.rotate(frame.rotation, expand=True)
    image.thumbnail((640, 640))  # bir nechta kadr birga ketadi, yengil bo'lsin
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=80)
    return buffer.getvalue()
