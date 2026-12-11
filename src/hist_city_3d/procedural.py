"""Procedural height inference and LOD1/LOD2 triangle mesh generation in pure NumPy.

Height inference priority (strictly ordered):
  (a) Explicit gazetteer height record -> height_source="gazetteer"
  (b) Typology clue in gazetteer note or building type -> height_source="typology"
  (c) No clue -> footprint area tiered default height interval -> height_source="default"

NOTE: TYPOLOGY_HEIGHT_TABLE below is a SYNTHETIC EXAMPLE ONLY (合成示例，非考据结论).
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from .footprints import Footprint
from .uncertainty import UncertaintyAttributes, validate_uncertainty_attributes

# 合成示例，非考据结论 (SYNTHETIC EXAMPLE ONLY; NOT HISTORICAL ARCHITECTURE RESEARCH)
TYPOLOGY_HEIGHT_TABLE: dict[str, tuple[float, float, float]] = {
    "三层楼": (11.0, 14.0, 0.72),
    "二层楼": (7.0, 9.5, 0.70),
    "城楼": (12.0, 16.0, 0.70),
    "城墙": (8.0, 11.0, 0.75),
    "官署": (6.5, 9.0, 0.65),
    "民居": (3.5, 5.5, 0.60),
    "tower": (11.0, 15.0, 0.65),
    "wall": (7.5, 10.5, 0.68),
}

VALID_ROOF_TYPES = ("wudian", "xieshan", "xuanshan", "yingshan", "flat")
ROOF_ALIASES = {
    "庑殿": "wudian",
    "歇山": "xieshan",
    "悬山": "xuanshan",
    "硬山": "yingshan",
    "平顶": "flat",
    "wudian": "wudian",
    "xieshan": "xieshan",
    "xuanshan": "xuanshan",
    "yingshan": "yingshan",
    "flat": "flat",
}


@dataclass(frozen=True)
class BuildingMesh:
    """Pure-NumPy 3D triangle mesh + mandatory uncertainty semantic attributes."""

    building_id: str
    building_type: str
    lod: str  # 'LOD1' | 'LOD2'
    roof_type: str
    eave_height: float
    ridge_height: float
    vertices: np.ndarray  # shape (N, 3), float64
    faces: np.ndarray     # shape (M, 3), int32
    uncertainty: UncertaintyAttributes

    def to_intermediate_dict(self) -> dict[str, Any]:
        attrs = self.uncertainty.to_dict()
        validate_uncertainty_attributes(attrs)
        return {
            "building_id": self.building_id,
            "building_type": self.building_type,
            "lod": self.lod,
            "roof_type": self.roof_type,
            "eave_height": round(float(self.eave_height), 4),
            "ridge_height": round(float(self.ridge_height), 4),
            "vertices": np.round(self.vertices, 4).tolist(),
            "faces": self.faces.astype(int).tolist(),
            "attributes": attrs,
        }


def load_gazetteer_notes_csv(path: str | Path) -> dict[str, dict[str, str]]:
    """Load synthetic gazetteer notes CSV keyed by building_id."""
    notes: dict[str, dict[str, str]] = {}
    with Path(path).open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            bid = (row.get("building_id") or "").strip()
            if bid:
                notes[bid] = {k: (v or "").strip() for k, v in row.items()}
    return notes


def infer_height_and_uncertainty(
    footprint: Footprint,
    gazetteer_note: Mapping[str, str] | None = None,
) -> tuple[float, str, UncertaintyAttributes]:
    """Infer eave height, roof_type, and mandatory uncertainty attributes.

    Strict priority:
      1. gazetteer explicit height_m -> height_source='gazetteer'
      2. typology keyword in note or non-house building_type -> height_source='typology'
      3. footprint area tier -> height_source='default'
    """
    note = gazetteer_note or {}
    raw_height = (note.get("height_m") or "").strip()
    note_text = (note.get("note") or "").strip()
    raw_roof = (note.get("roof_type") or "").strip()
    raw_conf = (note.get("confidence") or "").strip()
    note_source = (note.get("source") or footprint.source or "synthetic").strip()
    ref_tag = f"{note_source}:{footprint.building_id}"

    # --- Height inference (strict 3-tier priority) ---
    if raw_height:
        h_val = float(raw_height)
        h_min = round(max(0.5, h_val * 0.95), 3)
        h_max = round(h_val * 1.05, 3)
        h_conf = float(raw_conf) if raw_conf else 0.9
        h_source = "gazetteer"
        eave_height = h_val
    else:
        matched_key: str | None = None
        for key in ("三层楼", "二层楼", "城楼", "城墙", "官署", "民居"):
            if key in note_text:
                matched_key = key
                break
        if matched_key is None and footprint.building_type in ("tower", "wall"):
            matched_key = footprint.building_type

        if matched_key is not None:
            h_min, h_max, base_conf = TYPOLOGY_HEIGHT_TABLE[matched_key]
            h_conf = float(raw_conf) if raw_conf else base_conf
            h_source = "typology"
            eave_height = round((h_min + h_max) / 2.0, 3)
        else:
            # Area-tiered default (合成示例，非考据结论)
            area = footprint.area_m2
            if area >= 200.0:
                h_min, h_max = 6.0, 9.0
            elif area >= 80.0:
                h_min, h_max = 4.0, 6.5
            else:
                h_min, h_max = 3.0, 4.5
            h_conf = 0.35
            h_source = "default"
            eave_height = round((h_min + h_max) / 2.0, 3)

    # --- Roof type inference ---
    if raw_roof and raw_roof in ROOF_ALIASES:
        roof_type = ROOF_ALIASES[raw_roof]
        roof_conf = min(1.0, max(0.5, float(raw_conf))) if raw_conf else 0.8
    elif footprint.building_type == "wall":
        roof_type = "flat"
        roof_conf = 0.75
    else:
        # Unknown roof defaults to yingshan (硬山) with explicitly low confidence
        roof_type = "yingshan"
        roof_conf = 0.30

    uncertainty = UncertaintyAttributes(
        height_min=float(h_min),
        height_max=float(h_max),
        height_confidence=round(min(1.0, max(0.0, h_conf)), 3),
        height_source=h_source,
        evidence_refs=[ref_tag],
        roof_type_confidence=round(min(1.0, max(0.0, roof_conf)), 3),
    )
    return float(eave_height), roof_type, uncertainty


def _fan_triangulate_ring(indices: Sequence[int], reverse: bool = False) -> list[tuple[int, int, int]]:
    tris: list[tuple[int, int, int]] = []
    if len(indices) < 3:
        return tris
    anchor = indices[0]
    for i in range(1, len(indices) - 1):
        if reverse:
            tris.append((anchor, indices[i + 1], indices[i]))
        else:
            tris.append((anchor, indices[i], indices[i + 1]))
    return tris


def generate_lod1_mesh(
    footprint: Footprint,
    eave_height: float,
    uncertainty: UncertaintyAttributes,
) -> BuildingMesh:
    """Generate a pure-NumPy LOD1 flat-top extruded prism mesh."""
    n = len(footprint.coords)
    if n < 3:
        raise ValueError(f"Footprint {footprint.building_id} needs >= 3 vertices.")

    bottom = [[x, y, 0.0] for x, y in footprint.coords]
    top = [[x, y, float(eave_height)] for x, y in footprint.coords]
    verts = np.asarray(bottom + top, dtype=np.float64)

    faces: list[tuple[int, int, int]] = []
    # Bottom cap (CW when viewed from above)
    faces.extend(_fan_triangulate_ring(list(range(n)), reverse=True))
    # Top cap (CCW when viewed from above)
    faces.extend(_fan_triangulate_ring(list(range(n, 2 * n)), reverse=False))
    # Side walls
    for i in range(n):
        j = (i + 1) % n
        b0, b1 = i, j
        t0, t1 = n + i, n + j
        faces.append((b0, b1, t1))
        faces.append((b0, t1, t0))

    return BuildingMesh(
        building_id=footprint.building_id,
        building_type=footprint.building_type,
        lod="LOD1",
        roof_type="flat",
        eave_height=float(eave_height),
        ridge_height=float(eave_height),
        vertices=verts,
        faces=np.asarray(faces, dtype=np.int32),
        uncertainty=uncertainty,
    )


def generate_lod2_mesh(
    footprint: Footprint,
    eave_height: float,
    roof_type: str,
    uncertainty: UncertaintyAttributes,
    *,
    roof_slope_ratio: float = 0.25,
) -> BuildingMesh:
    """Generate a pure-NumPy LOD2 pitched-roof mesh (wudian/xieshan/xuanshan/yingshan or flat fallback).

    ridge_height = eave_height + span * roof_slope_ratio (for pitched roofs).
    """
    if roof_type not in VALID_ROOF_TYPES:
        raise ValueError(f"Unsupported roof_type: {roof_type!r}")

    if roof_type == "flat":
        lod1 = generate_lod1_mesh(footprint, eave_height, uncertainty)
        return BuildingMesh(
            building_id=lod1.building_id,
            building_type=lod1.building_type,
            lod="LOD2",
            roof_type="flat",
            eave_height=lod1.eave_height,
            ridge_height=lod1.eave_height,
            vertices=lod1.vertices,
            faces=lod1.faces,
            uncertainty=uncertainty,
        )

    pts = np.asarray(footprint.coords, dtype=np.float64)
    n = len(pts)
    xs, ys = pts[:, 0], pts[:, 1]
    span_x = float(np.max(xs) - np.min(xs))
    span_y = float(np.max(ys) - np.min(ys))
    span = min(span_x, span_y) if min(span_x, span_y) > 0 else max(span_x, span_y)

    # Slight stylistic slope adjustments per roof type (合成示例)
    type_factor = {
        "wudian": 1.15,
        "xieshan": 1.10,
        "xuanshan": 1.00,
        "yingshan": 0.95,
    }[roof_type]
    roof_rise = span * float(roof_slope_ratio) * type_factor
    ridge_height = float(eave_height) + roof_rise

    cx = float(np.mean(xs))
    cy = float(np.mean(ys))

    # Build base prism walls + roof ridge apex (for hip/gable styles, create ridge line or apex)
    bottom = [[float(x), float(y), 0.0] for x, y in pts]
    eave = [[float(x), float(y), float(eave_height)] for x, y in pts]
    apex = [[cx, cy, ridge_height]]
    verts = np.asarray(bottom + eave + apex, dtype=np.float64)
    apex_idx = 2 * n

    faces: list[tuple[int, int, int]] = []
    # Bottom cap
    faces.extend(_fan_triangulate_ring(list(range(n)), reverse=True))
    # Side walls
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j))
        faces.append((i, n + j, n + i))
    # Pitched roof triangles connecting eave ring to ridge apex
    for i in range(n):
        j = (i + 1) % n
        faces.append((n + i, n + j, apex_idx))

    return BuildingMesh(
        building_id=footprint.building_id,
        building_type=footprint.building_type,
        lod="LOD2",
        roof_type=roof_type,
        eave_height=float(eave_height),
        ridge_height=float(ridge_height),
        vertices=verts,
        faces=np.asarray(faces, dtype=np.int32),
        uncertainty=uncertainty,
    )


def generate_city_meshes(
    footprints: Sequence[Footprint],
    gazetteer_notes: Mapping[str, Mapping[str, str]] | None = None,
    *,
    lod: str = "LOD2",
    roof_slope_ratio: float = 0.25,
) -> list[BuildingMesh]:
    """Run height inference and mesh generation for all cleaned footprints."""
    notes = gazetteer_notes or {}
    meshes: list[BuildingMesh] = []
    for fp in footprints:
        eave_h, roof_type, unc = infer_height_and_uncertainty(fp, notes.get(fp.building_id))
        if lod == "LOD1":
            mesh = generate_lod1_mesh(fp, eave_h, unc)
        elif lod == "LOD2":
            mesh = generate_lod2_mesh(fp, eave_h, roof_type, unc, roof_slope_ratio=roof_slope_ratio)
        else:
            raise ValueError(f"Unsupported LOD: {lod!r}. Use 'LOD1' or 'LOD2'.")
        meshes.append(mesh)
    return meshes


def save_intermediate_json(meshes: Sequence[BuildingMesh], output_path: str | Path) -> dict[str, Any]:
    """Persist intermediate city meshes (vertices, faces, uncertainty attributes) as JSON
    for offline CityJSON / 3D Tiles export when optional export dependencies are unavailable.
    """
    payload = {
        "schema": "hist-city-3d.intermediate.v0.1",
        "building_count": len(meshes),
        "buildings": [m.to_intermediate_dict() for m in meshes],
    }
    Path(output_path).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return payload
