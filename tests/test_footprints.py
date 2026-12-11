"""Tests for footprints.py (invalid geometry drop, overlap dedup, area filter)."""

from __future__ import annotations

import unittest
from pathlib import Path

from hist_city_3d.footprints import clean_footprints, load_footprints_geojson

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


class TestFootprints(unittest.TestCase):
    def test_synthetic_fixture_cleaning_drops_invalid_overlap_and_tiny(self) -> None:
        valid, report = load_footprints_geojson(FIXTURES / "synthetic_footprints.geojson", min_area_m2=4.0)
        self.assertEqual(report["input_count"], 20)
        self.assertEqual(report["valid_count"], 16)
        self.assertEqual(report["dropped_count"], 4)

        reasons_by_id = {rec["id"]: rec["reason"] for rec in report["dropped_records"]}
        self.assertIn("BAD_SELF_INT", reasons_by_id)
        self.assertIn("invalid_or_self_intersecting", reasons_by_id["BAD_SELF_INT"])
        self.assertIn("TINY01", reasons_by_id)
        self.assertIn("area_below_threshold", reasons_by_id["TINY01"])
        self.assertIn("OVL01", reasons_by_id)
        self.assertIn("overlaps_larger_polygon", reasons_by_id["OVL01"])
        self.assertIn("OVL02", reasons_by_id)
        self.assertIn("overlaps_larger_polygon", reasons_by_id["OVL02"])

    def test_empty_geometry_recorded_as_dropped(self) -> None:
        fc = {
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "properties": {"id": "EMPTY1", "type": "house", "source": "synthetic"}, "geometry": None}
            ],
        }
        valid, report = clean_footprints(fc)
        self.assertEqual(len(valid), 0)
        self.assertEqual(report["dropped_records"][0]["id"], "EMPTY1")
        self.assertEqual(report["dropped_records"][0]["reason"], "empty_geometry")


if __name__ == "__main__":
    unittest.main()
