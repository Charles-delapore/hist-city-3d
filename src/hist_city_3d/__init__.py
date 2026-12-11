"""hist-city-3d: procedural historical city LOD1/LOD2 3D generator."""

from .cityjson_export import export_cityjson, is_cityjson_available
from .footprints import Footprint, clean_footprints, load_footprints_geojson
from .procedural import (
    BuildingMesh,
    TYPOLOGY_HEIGHT_TABLE,
    generate_city_meshes,
    generate_lod1_mesh,
    generate_lod2_mesh,
    infer_height_and_uncertainty,
    load_gazetteer_notes_csv,
    save_intermediate_json,
)
from .tiles_export import export_3dtiles, is_py3dtiles_available
from .uncertainty import UncertaintyAttributes, validate_uncertainty_attributes

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "Footprint",
    "clean_footprints",
    "load_footprints_geojson",
    "UncertaintyAttributes",
    "validate_uncertainty_attributes",
    "BuildingMesh",
    "TYPOLOGY_HEIGHT_TABLE",
    "infer_height_and_uncertainty",
    "generate_lod1_mesh",
    "generate_lod2_mesh",
    "generate_city_meshes",
    "load_gazetteer_notes_csv",
    "save_intermediate_json",
    "is_cityjson_available",
    "export_cityjson",
    "is_py3dtiles_available",
    "export_3dtiles",
]
