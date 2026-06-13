"""OSRM routing with haversine fallback."""

from __future__ import annotations

import math
from typing import Any

import requests

OSRM_URL = "https://router.project-osrm.org/route/v1/driving"
ROAD_FACTOR = 1.3


class RoutingError(Exception):
    pass


def haversine_miles(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 3958.8
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _decode_polyline(encoded: str) -> list[list[float]]:
    """Decode OSRM/Google polyline to [lat, lng] pairs."""
    coords: list[list[float]] = []
    index = 0
    lat = 0
    lng = 0
    while index < len(encoded):
        shift = 0
        result = 0
        while True:
            b = ord(encoded[index]) - 63
            index += 1
            result |= (b & 0x1F) << shift
            shift += 5
            if b < 0x20:
                break
        dlat = ~(result >> 1) if (result & 1) else (result >> 1)
        lat += dlat
        shift = 0
        result = 0
        while True:
            b = ord(encoded[index]) - 63
            index += 1
            result |= (b & 0x1F) << shift
            shift += 5
            if b < 0x20:
                break
        dlng = ~(result >> 1) if (result & 1) else (result >> 1)
        lng += dlng
        coords.append([lat / 1e5, lng / 1e5])
    return coords


def route_through_points(points: list[tuple[float, float]]) -> dict[str, Any]:
    """
    Route through ordered (lat, lng) points.
    Returns distance_miles, duration_sec, polyline [[lat,lng], ...].
    """
    if len(points) < 2:
        raise RoutingError("At least two points required for routing")

    coords_str = ";".join(f"{lng},{lat}" for lat, lng in points)
    try:
        response = requests.get(
            f"{OSRM_URL}/{coords_str}",
            params={"overview": "full", "geometries": "polyline"},
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()
        if data.get("code") != "Ok" or not data.get("routes"):
            raise RoutingError(data.get("message", "OSRM routing failed"))
        route = data["routes"][0]
        distance_miles = route["distance"] / 1609.34
        polyline = _decode_polyline(route["geometry"])
        return {
            "distance_miles": distance_miles,
            "duration_sec": route["duration"],
            "polyline": polyline,
            "source": "osrm",
        }
    except (requests.RequestException, RoutingError, KeyError, ValueError):
        return _haversine_fallback(points)


def route_legs(
    current: tuple[float, float],
    pickup: tuple[float, float],
    dropoff: tuple[float, float],
) -> dict[str, Any]:
    """Route current→pickup→dropoff, returning leg distances and full polyline."""
    full = route_through_points([current, pickup, dropoff])
    leg_a_miles = haversine_miles(*current, *pickup) * ROAD_FACTOR
    leg_b_miles = haversine_miles(*pickup, *dropoff) * ROAD_FACTOR

    if full.get("source") == "osrm":
        try:
            leg_a = route_through_points([current, pickup])
            leg_b = route_through_points([pickup, dropoff])
            leg_a_miles = leg_a["distance_miles"]
            leg_b_miles = leg_b["distance_miles"]
        except RoutingError:
            pass

    return {
        "distance_to_pickup_miles": leg_a_miles,
        "distance_to_dropoff_miles": leg_b_miles,
        "total_distance_miles": leg_a_miles + leg_b_miles,
        "polyline": full["polyline"],
        "source": full.get("source", "haversine"),
    }


def _haversine_fallback(points: list[tuple[float, float]]) -> dict[str, Any]:
    total_miles = 0.0
    polyline: list[list[float]] = []
    for i in range(len(points) - 1):
        lat1, lng1 = points[i]
        lat2, lng2 = points[i + 1]
        total_miles += haversine_miles(lat1, lng1, lat2, lng2) * ROAD_FACTOR
        polyline.append([lat1, lng1])
    polyline.append([points[-1][0], points[-1][1]])
    return {
        "distance_miles": total_miles,
        "duration_sec": (total_miles / 60) * 3600,
        "polyline": polyline,
        "source": "haversine",
    }
