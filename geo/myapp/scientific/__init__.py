"""
Scientific Module for Nepal Biodiversity Chronicles
"""
from .protected_areas import NEPAL_PROTECTED_AREAS
from .ecology import (
    calculate_biodiversity_indices,
    calculate_iucn_eoo_aoo,
    classify_altitudinal_distribution,
    compute_gap_analysis
)
from .sample_data import CURATED_SPECIES_DATASETS
from .transboundary import (
    NEPAL_INDIA_TRANSBOUNDARY_DATA,
    ALL_INDIAN_BORDER_DISTRICTS_DATA,
    ALL_INDIAN_BORDER_OCCURRENCES
)
from .connectivity import (
    GUILD_RESISTANCE_PROFILES,
    LANDSCAPE_CONNECTIVITY_NETWORK,
    compute_least_cost_corridor
)
from .outliers import (
    SPECIES_BIOLOGICAL_LIMITS,
    filter_spatial_outliers,
    filter_elevation_outliers,
    clean_occurrence_collection
)

__all__ = [
    "NEPAL_PROTECTED_AREAS",
    "calculate_biodiversity_indices",
    "calculate_iucn_eoo_aoo",
    "classify_altitudinal_distribution",
    "compute_gap_analysis",
    "CURATED_SPECIES_DATASETS",
    "NEPAL_INDIA_TRANSBOUNDARY_DATA",
    "ALL_INDIAN_BORDER_DISTRICTS_DATA",
    "ALL_INDIAN_BORDER_OCCURRENCES",
    "GUILD_RESISTANCE_PROFILES",
    "LANDSCAPE_CONNECTIVITY_NETWORK",
    "compute_least_cost_corridor",
    "SPECIES_BIOLOGICAL_LIMITS",
    "filter_spatial_outliers",
    "filter_elevation_outliers",
    "clean_occurrence_collection"
]
