"""Uncertainty semantic attributes attached to every historical building entity.

Uncertainty is a first-class semantic payload (NOT decorative):
all attributes must be validated and preserved verbatim across intermediate JSON
and any downstream CityJSON / 3D Tiles exports.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping

VALID_HEIGHT_SOURCES = ("gazetteer", "typology", "default")
REQUIRED_UNCERTAINTY_KEYS = (
    "height_min",
    "height_max",
    "height_confidence",
    "height_source",
    "evidence_refs",
    "roof_type_confidence",
)


@dataclass(frozen=True)
class UncertaintyAttributes:
    """Mandatory uncertainty metadata for every generated historical building."""

    height_min: float
    height_max: float
    height_confidence: float
    height_source: str  # 'gazetteer' | 'typology' | 'default'
    evidence_refs: list[str]
    roof_type_confidence: float
    conflict_notes: list[str] | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        if data["conflict_notes"] is None:
            del data["conflict_notes"]
        validate_uncertainty_attributes(data)
        return data


def validate_uncertainty_attributes(attrs: Mapping[str, Any]) -> None:
    """Validate that all mandatory uncertainty attributes exist and have valid ranges."""
    if not isinstance(attrs, Mapping):
        raise ValueError("Uncertainty attributes must be a mapping.")

    missing = [k for k in REQUIRED_UNCERTAINTY_KEYS if k not in attrs]
    if missing:
        raise ValueError(f"Missing required uncertainty attribute(s): {', '.join(missing)}")

    h_min = float(attrs["height_min"])
    h_max = float(attrs["height_max"])
    if h_min <= 0 or h_max < h_min:
        raise ValueError(f"Invalid height interval: height_min={h_min}, height_max={h_max}")

    h_conf = float(attrs["height_confidence"])
    if not (0.0 <= h_conf <= 1.0):
        raise ValueError(f"height_confidence must be within [0, 1], got {h_conf}")

    r_conf = float(attrs["roof_type_confidence"])
    if not (0.0 <= r_conf <= 1.0):
        raise ValueError(f"roof_type_confidence must be within [0, 1], got {r_conf}")

    h_src = attrs["height_source"]
    if h_src not in VALID_HEIGHT_SOURCES:
        raise ValueError(f"height_source must be one of {VALID_HEIGHT_SOURCES}, got {h_src!r}")

    refs = attrs["evidence_refs"]
    if not isinstance(refs, list) or not all(isinstance(r, str) and r.strip() for r in refs):
        raise ValueError("evidence_refs must be a list of non-empty strings.")
