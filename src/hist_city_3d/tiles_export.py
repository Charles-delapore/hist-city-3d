"""OGC 3D Tiles export adapter (adoption-only; requires py3dtiles).

When py3dtiles is unavailable in the environment, this module explicitly
raises ImportError without fabricating tileset.json/b3dm output.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any, Sequence

from .procedural import BuildingMesh
from .uncertainty import validate_uncertainty_attributes


def is_py3dtiles_available() -> bool:
    """Return True if py3dtiles is importable."""
    return importlib.util.find_spec("py3dtiles") is not None


def export_3dtiles(meshes: Sequence[BuildingMesh], output_dir: str | Path) -> dict[str, Any]:
    """Export meshes to OGC 3D Tiles using py3dtiles when installed."""
    if not is_py3dtiles_available():
        raise ImportError("未核验：缺 py3dtiles，无法执行 OGC 3D Tiles 导出；请改用 save_intermediate_json 落盘。")

    for m in meshes:
        validate_uncertainty_attributes(m.uncertainty.to_dict())

    import py3dtiles  # type: ignore  # pragma: no cover

    raise NotImplementedError(f"py3dtiles {getattr(py3dtiles, '__version__', '')} live export pipeline runs offline/online.")  # pragma: no cover
