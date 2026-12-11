"""Tests for uncertainty.py (strict semantic attribute presence & range validation)."""

from __future__ import annotations

import unittest

from hist_city_3d.uncertainty import (
    REQUIRED_UNCERTAINTY_KEYS,
    UncertaintyAttributes,
    validate_uncertainty_attributes,
)


class TestUncertainty(unittest.TestCase):
    def test_valid_uncertainty_attributes_pass(self) -> None:
        attrs = UncertaintyAttributes(
            height_min=8.0,
            height_max=10.0,
            height_confidence=0.85,
            height_source="gazetteer",
            evidence_refs=["synthetic:W01"],
            roof_type_confidence=0.80,
        ).to_dict()
        validate_uncertainty_attributes(attrs)
        for key in REQUIRED_UNCERTAINTY_KEYS:
            self.assertIn(key, attrs)

    def test_missing_any_required_attribute_fails(self) -> None:
        base = {
            "height_min": 4.0,
            "height_max": 6.0,
            "height_confidence": 0.6,
            "height_source": "typology",
            "evidence_refs": ["synthetic:H02"],
            "roof_type_confidence": 0.5,
        }
        for key in REQUIRED_UNCERTAINTY_KEYS:
            broken = dict(base)
            del broken[key]
            with self.assertRaises(ValueError, msg=f"Should fail when missing {key}"):
                validate_uncertainty_attributes(broken)

    def test_invalid_source_or_confidence_fails(self) -> None:
        bad_src = {
            "height_min": 4.0,
            "height_max": 6.0,
            "height_confidence": 0.6,
            "height_source": "guessed",
            "evidence_refs": ["synthetic:X"],
            "roof_type_confidence": 0.5,
        }
        with self.assertRaises(ValueError):
            validate_uncertainty_attributes(bad_src)


if __name__ == "__main__":
    unittest.main()
