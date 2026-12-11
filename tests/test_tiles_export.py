"""Tests for tiles_export.py (graceful degradation when py3dtiles unavailable)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from hist_city_3d.footprints import load_footprints_geojson
from hist_city_3d.procedural import generate_city_meshes, load_gazetteer_notes_csv
from hist_city_3d.tiles_export import export_3dtiles, is_py3dtiles_available

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


class TestTilesExport(unittest.TestCase):
    def test_unavailable_raises_clear_error(self) -> None:
        if is_py3dtiles_available():
            self.skipTest("py3dtiles is installed; skip missing-dependency check")
        fps, _ = load_footprints_geojson(FIXTURES / "synthetic_footprints.geojson")
        notes = load_gazetteer_notes_csv(FIXTURES / "synthetic_gazetteer_notes.csv")
        meshes = generate_city_meshes(fps[:2], notes, lod="LOD2")
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ImportError) as ctx:
                export_3dtiles(meshes, Path(td) / "tiles")
            self.assertIn("未核验：缺 py3dtiles", str(ctx.exception))

    @unittest.skipIf(not is_py3dtiles_available(), "未核验：缺 py3dtiles")
    def test_3dtiles_live_export(self) -> None:  # pragma: no cover
        fps, _ = load_footprints_geojson(FIXTURES / "synthetic_footprints.geojson")
        notes = load_gazetteer_notes_csv(FIXTURES / "synthetic_gazetteer_notes.csv")
        meshes = generate_city_meshes(fps, notes, lod="LOD2")
        with tempfile.TemporaryDirectory() as td:
            res = export_3dtiles(meshes, Path(td) / "tiles")
            self.assertEqual(res["building_count"], len(meshes))


if __name__ == "__main__":
    unittest.main()
