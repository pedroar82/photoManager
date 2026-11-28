"""Offline reverse geocoding: GPS -> city / region / country (GeoNames data, no internet)."""
import threading

_lock = threading.Lock()
_geocoder = None


def _get():
    global _geocoder
    with _lock:
        if _geocoder is None:
            import reverse_geocoder as rg
            _geocoder = rg.RGeocoder(mode=1, verbose=False)  # mode=1: no multiprocessing
        return _geocoder


def _country_name(cc: str) -> str:
    import pycountry
    c = pycountry.countries.get(alpha_2=cc)
    if not c:
        return cc
    return getattr(c, "common_name", None) or c.name


def lookup_many(coords: list[tuple[float, float]]) -> list[dict]:
    if not coords:
        return []
    results = _get().query(coords)
    return [{"city": r.get("name") or None,
             "region": r.get("admin1") or None,
             "country": _country_name(r.get("cc", "")) if r.get("cc") else None}
            for r in results]
