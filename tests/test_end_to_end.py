"""End-to-end tests: fixtures -> clean -> procedural LOD1/LOD2 -> intermediate JSON."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from hist_city_3d.footprints import load_footprints_geojson
from hist_city_3d.procedural import generate_city_meshes, load_gazetteer_notes_csv, save_intermediate_json
from hist_city_3d.uncertainty import REQUIRED_UNCERTAINTY_KEYS, validate_uncertainty_attributes

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


class TestEndToEnd(unittest.TestCase):
    def test_full_pipeline_and_intermediate_json_preserves_all_uncertainty(self) -> None:
        fps, report = load_footprints_geojson(FIXTURES / "synthetic_footprints.geojson")
        notes = load_gazetteer_notes_csv(FIXTURES / "synthetic_gazetteer_notes.csv")
        self.assertGreaterEqual(len(fps), 15)
        self.assertGreaterEqual(report["dropped_count"], 3)

        meshes = generate_city_meshes(fps, notes, lod="LOD2")
        sources = {m.uncertainty.height_source for m in meshes}
        self.assertEqual(sources, {"gazetteer", "typology", "default"})

        with tempfile.TemporaryDirectory() as td:
            out_json = Path(td) / "city_intermediate.json"
            save_intermediate_json(meshes, out_json)
            loaded = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(loaded["building_count"], len(meshes))
            for b in loaded["buildings"]:
                self.assertIn("vertices", b)
                self.assertIn("faces", b)
                self.assertIn("attributes", b)
                validate_uncertainty_attributes(b["attributes"])
                for key in REQUIRED_UNCERTAINTY_KEYS:
                    self.assertIn(key, b["attributes"])


if __name__ == "__main__":
    unittest.main()
