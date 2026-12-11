"""Tests for procedural.py (3-tier height priority, LOD1/LOD2 meshes, roof fallback)."""

from __future__ import annotations

import unittest

from hist_city_3d.footprints import Footprint
from hist_city_3d.procedural import generate_lod1_mesh, generate_lod2_mesh, infer_height_and_uncertainty


def _rect_fp(bid: str, btype: str = "house", w: float = 10.0, h: float = 8.0) -> Footprint:
    return Footprint(
        building_id=bid,
        building_type=btype,
        source="synthetic",
        coords=((0.0, 0.0), (w, 0.0), (w, h), (0.0, h)),
        area_m2=w * h,
    )


class TestProcedural(unittest.TestCase):
    def test_three_tier_height_source_priority(self) -> None:
        # Tier 1: gazetteer explicit height
        h1, roof1, u1 = infer_height_and_uncertainty(
            _rect_fp("B1", "tower"),
            {"height_m": "14.5", "note": "三层楼", "roof_type": "xieshan", "confidence": "0.9", "source": "synthetic"},
        )
        self.assertEqual(u1.height_source, "gazetteer")
        self.assertAlmostEqual(h1, 14.5)
        self.assertEqual(roof1, "xieshan")

        # Tier 2: typology clue (empty height_m)
        h2, roof2, u2 = infer_height_and_uncertainty(
            _rect_fp("B2", "house"),
            {"height_m": "", "note": "三层楼合成线索", "roof_type": "", "confidence": "", "source": "synthetic"},
        )
        self.assertEqual(u2.height_source, "typology")
        self.assertGreater(h2, 10.0)
        # Unknown roof defaults to yingshan with low confidence
        self.assertEqual(roof2, "yingshan")
        self.assertLessEqual(u2.roof_type_confidence, 0.35)

        # Tier 3: default area-based height (no note, house type)
        h3, roof3, u3 = infer_height_and_uncertainty(_rect_fp("B3", "house", w=6.0, h=6.0), None)
        self.assertEqual(u3.height_source, "default")
        self.assertTrue(u3.height_min <= h3 <= u3.height_max)
        self.assertEqual(roof3, "yingshan")

    def test_lod1_and_lod2_mesh_geometry_and_uncertainty(self) -> None:
        fp = _rect_fp("B10", "house", w=12.0, h=8.0)
        eave_h, roof_type, unc = infer_height_and_uncertainty(
            fp, {"height_m": "6.0", "roof_type": "wudian", "confidence": "0.85", "source": "synthetic"}
        )
        m1 = generate_lod1_mesh(fp, eave_h, unc)
        self.assertEqual(m1.vertices.shape, (8, 3))
        self.assertEqual(m1.faces.shape[1], 3)
        self.assertAlmostEqual(m1.ridge_height, 6.0)

        m2 = generate_lod2_mesh(fp, eave_h, roof_type, unc, roof_slope_ratio=0.25)
        self.assertEqual(m2.vertices.shape, (9, 3))
        self.assertGreater(m2.ridge_height, m2.eave_height)
        self.assertEqual(m2.uncertainty.height_source, "gazetteer")


if __name__ == "__main__":
    unittest.main()
