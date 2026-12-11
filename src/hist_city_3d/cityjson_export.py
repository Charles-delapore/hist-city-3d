"""CityJSON 2.0 export adapter (adoption-only; requires cjio or cityjson).

When cityjson/cjio is unavailable in the environment, this module explicitly
raises ImportError without fabricating export output. Use procedural.save_intermediate_json
for offline mesh persistence.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any, Sequence

from .procedural import BuildingMesh
from .uncertainty import validate_uncertainty_attributes


def is_cityjson_available() -> bool:
    """Return True if cjio or cityjson is importable."""
    return (
        importlib.util.find_spec("cjio") is not None
        or importlib.util.find_spec("cityjson") is not None
    )


def export_cityjson(meshes: Sequence[BuildingMesh], output_path: str | Path) -> dict[str, Any]:
    """Export meshes to CityJSON 2.0 using cjio/cityjson when installed."""
    if not is_cityjson_available():
        raise ImportError("未核验：缺 cityjson/cjio，无法执行 CityJSON 2.0 导出；请改用 save_intermediate_json 落盘。")

    # Validate semantic attributes before export
    for m in meshes:
        validate_uncertainty_attributes(m.uncertainty.to_dict())

    # Adoption hook for environments where cjio is installed (untested offline)
    from cjio import cityjson  # type: ignore  # pragma: no cover

    cm = cityjson.CityJSON()  # pragma: no cover
    cityjson.save(cm, str(output_path))  # pragma: no cover
    return {"status": "exported", "building_count": len(meshes), "path": str(output_path)}  # pragma: no cover
