"""End-to-end SYNTHETIC demonstration of hist-city-3d 0.1.0.

All footprints and gazetteer notes are synthetic. Writes NO external files
unless --output-json is explicitly provided.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]
REPO_SRC = REPO_ROOT / "src"
if str(REPO_SRC) not in sys.path:
    sys.path.insert(0, str(REPO_SRC))

from hist_city_3d.cityjson_export import is_cityjson_available
from hist_city_3d.footprints import load_footprints_geojson
from hist_city_3d.procedural import generate_city_meshes, load_gazetteer_notes_csv, save_intermediate_json
from hist_city_3d.tiles_export import is_py3dtiles_available


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Synthetic demo for hist-city-3d")
    parser.add_argument("--output-json", default=None, help="Optional path to write intermediate JSON")
    args = parser.parse_args(argv)

    fixtures_dir = REPO_ROOT / "fixtures"
    footprints, clean_report = load_footprints_geojson(fixtures_dir / "synthetic_footprints.geojson")
    notes = load_gazetteer_notes_csv(fixtures_dir / "synthetic_gazetteer_notes.csv")

    lod1_meshes = generate_city_meshes(footprints, notes, lod="LOD1")
    lod2_meshes = generate_city_meshes(footprints, notes, lod="LOD2")

    source_counts = Counter(m.uncertainty.height_source for m in lod2_meshes)
    mean_h_conf = sum(m.uncertainty.height_confidence for m in lod2_meshes) / len(lod2_meshes)
    mean_r_conf = sum(m.uncertainty.roof_type_confidence for m in lod2_meshes) / len(lod2_meshes)

    summary = {
        "data_origin": "SYNTHETIC",
        "cleaning": {
            "input_count": clean_report["input_count"],
            "valid_count": clean_report["valid_count"],
            "dropped_count": clean_report["dropped_count"],
        },
        "building_count": len(lod2_meshes),
        "lod1_count": len(lod1_meshes),
        "lod2_count": len(lod2_meshes),
        "height_source_distribution": dict(sorted(source_counts.items())),
        "mean_height_confidence": round(mean_h_conf, 4),
        "mean_roof_type_confidence": round(mean_r_conf, 4),
        "optional_exporters": {
            "cityjson_available": is_cityjson_available(),
            "py3dtiles_available": is_py3dtiles_available(),
        },
    }

    if args.output_json:
        save_intermediate_json(lod2_meshes, args.output_json)
        summary["intermediate_json_written"] = args.output_json

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
