"""Nominatim geocoding with in-memory LRU cache."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "truck-dispatch-logger/1.0"


class GeocodingError(Exception):
    pass


@lru_cache(maxsize=128)
def geocode(location: str) -> dict[str, Any]:
    """Geocode a location string to lat/lng using Nominatim."""
    response = requests.get(
        NOMINATIM_URL,
        params={"q": location, "format": "json", "limit": 1},
        headers={"User-Agent": USER_AGENT},
        timeout=15,
    )
    response.raise_for_status()
    results = response.json()
    if not results:
        raise GeocodingError(f"Could not geocode location: {location}")
    item = results[0]
    return {
        "lat": float(item["lat"]),
        "lng": float(item["lon"]),
        "display_name": item.get("display_name", location),
    }
