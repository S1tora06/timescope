"""Masofa hisoblash va eng yaqin obyektlarni topish."""
from math import asin, cos, radians, sin, sqrt


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Ikki nuqta orasidagi masofa, metrda."""
    p1, p2 = radians(lat1), radians(lat2)
    a = sin((p2 - p1) / 2) ** 2 + cos(p1) * cos(p2) * sin(radians(lon2 - lon1) / 2) ** 2
    return 2 * 6_371_000 * asin(sqrt(min(1.0, a)))


def with_distance(items: list[dict], lat: float | None, lon: float | None) -> list[dict]:
    """Har elementga distance_m qo'shadi va yaqinidan boshlab saralaydi."""
    if lat is None or lon is None:
        return [{**i, "distance_m": None} for i in items]
    out = [{**i, "distance_m": round(haversine(lat, lon, i["lat"], i["lon"]))} for i in items]
    return sorted(out, key=lambda i: i["distance_m"])


def nearby(items: list[dict], lat: float, lon: float, radius_m: float) -> list[dict]:
    """Radius ichidagi elementlar, yaqinidan boshlab."""
    return [i for i in with_distance(items, lat, lon) if i["distance_m"] <= radius_m]
