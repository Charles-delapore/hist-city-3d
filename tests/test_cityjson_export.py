"""Tests for cityjson_export.py (graceful degradation when cityjson/cjio unavailable)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from hist_city_3d.cityjson_export import export_cityjson, is_cityjson_available
from hist_city_3d.footprints import load_footprints_geojson
from hist_city_3d.procedural import generate_city_meshes, load_gazetteer_notes_csv

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


class TestCityJSONExport(unittest.TestCase):
    def test_unavailable_raises_clear_error(self) -> None:
        if is_cityjson_available():
            self.skipTest("cityjson/cjio is installed; skip missing-dependency check")
        fps, _ = load_footprints_geojson(FIXTURES / "synthetic_footprints.geojson")
        notes = load_gazetteer_notes_csv(FIXTURES / "synthetic_gazetteer_notes.csv")
        meshes = generate_city_meshes(fps[:2], notes, lod="LOD2")
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ImportError) as ctx:
                export_cityjson(meshes, Path(td) / "out.city.json")
            self.assertIn("未核验：缺 cityjson/cjio", str(ctx.exception))

    @unittest.skipIf(not is_cityjson_available(), "未核验：缺 cityjson/cjio")
    def test_cityjson_live_export(self) -> None:  # pragma: no cover
        fps, _ = load_footprints_geojson(FIXTURES / "synthetic_footprints.geojson")
        notes = load_gazetteer_notes_csv(FIXTURES / "synthetic_gazetteer_notes.csv")
        meshes = generate_city_meshes(fps, notes, lod="LOD2")
        with tempfile.TemporaryDirectory() as td:
            res = export_cityjson(meshes, Path(td) / "city.json")
            self.assertEqual(res["building_count"], len(meshes))


if __name__ == "__main__":
    unittest.main()
