"""Building footprint loading and geometric cleaning (GeoJSON polygons -> valid footprints).

Vector input ONLY (no raster-to-vector image tracing).
Invalid geometries (self-intersecting, empty) are explicitly dropped with recorded reasons
and are NEVER silently repaired into different shapes.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from shapely.geometry import Polygon, shape


@dataclass(frozen=True)
class Footprint:
    """Cleaned building footprint record."""

    building_id: str
    building_type: str  # 'wall' | 'tower' | 'house' (or custom)
    source: str
    coords: tuple[tuple[float, float], ...]  # exterior ring (open, CCW)
    area_m2: float


def _ensure_ccw_open_ring(poly: Polygon) -> tuple[tuple[float, float], ...]:
    ring = list(poly.exterior.coords)
    if len(ring) >= 2 and ring[0] == ring[-1]:
        ring = ring[:-1]
    pts = [(float(x), float(y)) for x, y in ring]
    # Compute signed area; reverse if clockwise so exterior ring is CCW
    signed_area = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        signed_area += x0 * y1 - x1 * y0
    if signed_area < 0:
        pts.reverse()
    return tuple(pts)


def clean_footprints(
    geojson: Mapping[str, Any],
    *,
    min_area_m2: float = 4.0,
) -> tuple[list[Footprint], dict[str, Any]]:
    """Validate and clean a GeoJSON FeatureCollection of building footprints.

    Rules:
    1. Reject empty, non-Polygon, or invalid/self-intersecting geometries (drop + record reason).
    2. Reject polygons with area < min_area_m2 (default 4.0 m^2) (drop + record reason).
    3. Resolve overlapping polygons by retaining the larger-area polygon and dropping the smaller one (+ record reason).
    """
    if not isinstance(geojson, Mapping) or geojson.get("type") != "FeatureCollection":
        raise ValueError("Input must be a GeoJSON FeatureCollection mapping.")

    features = geojson.get("features")
    if not isinstance(features, list):
        raise ValueError("GeoJSON FeatureCollection must contain a 'features' list.")

    dropped: list[dict[str, Any]] = []
    candidates: list[tuple[str, str, str, Polygon, float]] = []

    for idx, feat in enumerate(features):
        props = feat.get("properties") if isinstance(feat, Mapping) else {}
        props = props if isinstance(props, Mapping) else {}
        bid = str(props.get("id") or f"feature_{idx}")
        btype = str(props.get("type") or "house")
        source = str(props.get("source") or "unknown")
        geom_dict = feat.get("geometry") if isinstance(feat, Mapping) else None

        if not geom_dict:
            dropped.append({"id": bid, "reason": "empty_geometry"})
            continue

        try:
            geom = shape(geom_dict)
        except Exception as exc:
            dropped.append({"id": bid, "reason": f"invalid_geometry_parse: {exc}"})
            continue

        if geom.is_empty:
            dropped.append({"id": bid, "reason": "empty_geometry"})
            continue

        if not isinstance(geom, Polygon):
            dropped.append({"id": bid, "reason": f"unsupported_geometry_type:{geom.geom_type}"})
            continue

        if not geom.is_valid:
            dropped.append({"id": bid, "reason": "invalid_or_self_intersecting_geometry"})
            continue

        area = float(geom.area)
        if area < float(min_area_m2):
            dropped.append({"id": bid, "reason": f"area_below_threshold:{area:.3f}<{min_area_m2}"})
            continue

        candidates.append((bid, btype, source, geom, area))

    # Deduplicate overlapping polygons: sort by area descending, keep larger
    candidates.sort(key=lambda item: (-item[4], item[0]))
    kept_polys: list[tuple[str, str, str, Polygon, float]] = []

    for item in candidates:
        bid, btype, source, geom, area = item
        overlapped_by: str | None = None
        for k_id, _, _, k_geom, _ in kept_polys:
            inter = geom.intersection(k_geom)
            if not inter.is_empty and inter.area > 1e-6:
                overlapped_by = k_id
                break
        if overlapped_by is not None:
            dropped.append({"id": bid, "reason": f"overlaps_larger_polygon:{overlapped_by}"})
        else:
            kept_polys.append(item)

    # Restore deterministic ordering by building_id
    kept_polys.sort(key=lambda item: item[0])
    valid_footprints = [
        Footprint(
            building_id=bid,
            building_type=btype,
            source=source,
            coords=_ensure_ccw_open_ring(geom),
            area_m2=area,
        )
        for bid, btype, source, geom, area in kept_polys
    ]

    report = {
        "input_count": len(features),
        "valid_count": len(valid_footprints),
        "dropped_count": len(dropped),
        "min_area_m2": float(min_area_m2),
        "dropped_records": dropped,
    }
    return valid_footprints, report


def load_footprints_geojson(path: str | Path, *, min_area_m2: float = 4.0) -> tuple[list[Footprint], dict[str, Any]]:
    """Read a GeoJSON file from disk and clean building footprints."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return clean_footprints(raw, min_area_m2=min_area_m2)
