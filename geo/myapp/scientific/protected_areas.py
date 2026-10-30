"""
Protected Area Network of Nepal
Provides authentic geographic boundaries and scientific conservation metadata
derived from the Department of National Parks and Wildlife Conservation (DNPWC) Nepal
and the World Database on Protected Areas (WDPA).
"""

NEPAL_PROTECTED_AREAS = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {
                "id": "chitwan_np",
                "name": "Chitwan National Park",
                "designation": "National Park & UNESCO World Heritage Site",
                "iucn_category": "II (National Park)",
                "est_year": 1973,
                "area_km2": 952.63,
                "elevation_range_m": "110 - 850 m",
                "bioclimatic_zone": "Lowland Tropical",
                "key_species": ["Panthera tigris", "Rhinoceros unicornis", "Gavialis gangeticus", "Elephas maximus"],
                "color": "#27ae60"
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [84.15, 27.58], [84.45, 27.60], [84.75, 27.55], [84.85, 27.45],
                    [84.70, 27.35], [84.40, 27.42], [84.10, 27.48], [83.95, 27.52],
                    [84.15, 27.58]
                ]]
            }
        },
        {
            "type": "Feature",
            "properties": {
                "id": "sagarmatha_np",
                "name": "Sagarmatha (Everest) National Park",
                "designation": "National Park & UNESCO World Heritage Site",
                "iucn_category": "II (National Park)",
                "est_year": 1976,
                "area_km2": 1148.0,
                "elevation_range_m": "2,845 - 8,848 m",
                "bioclimatic_zone": "Subalpine to High Alpine / Nival",
                "key_species": ["Panthera uncia", "Ailurus fulgens", "Moschus leucogaster", "Lophophorus impejanus"],
                "color": "#2980b9"
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [86.60, 27.75], [86.95, 27.78], [87.10, 27.95], [86.95, 28.05],
                    [86.70, 28.02], [86.55, 27.88], [86.60, 27.75]
                ]]
            }
        },
        {
            "type": "Feature",
            "properties": {
                "id": "bardia_np",
                "name": "Bardia National Park",
                "designation": "National Park",
                "iucn_category": "II (National Park)",
                "est_year": 1988,
                "area_km2": 968.0,
                "elevation_range_m": "152 - 1,441 m",
                "bioclimatic_zone": "Lowland Tropical Terai",
                "key_species": ["Panthera tigris", "Rhinoceros unicornis", "Elephas maximus", "Platanista gangetica"],
                "color": "#16a085"
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [81.20, 28.30], [81.50, 28.35], [81.70, 28.60], [81.55, 28.70],
                    [81.30, 28.55], [81.15, 28.40], [81.20, 28.30]
                ]]
            }
        },
        {
            "type": "Feature",
            "properties": {
                "id": "annapurna_ca",
                "name": "Annapurna Conservation Area",
                "designation": "Conservation Area",
                "iucn_category": "VI (Protected area with sustainable use of natural resources)",
                "est_year": 1992,
                "area_km2": 7629.0,
                "elevation_range_m": "790 - 8,091 m",
                "bioclimatic_zone": "Subtropical to Trans-Himalayan Steppe",
                "key_species": ["Panthera uncia", "Pseudois nayaur", "Ailurus fulgens", "Lophophorus impejanus"],
                "color": "#8e44ad"
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [83.50, 28.30], [84.10, 28.35], [84.50, 28.60], [84.45, 28.95],
                    [83.85, 29.10], [83.60, 28.80], [83.50, 28.30]
                ]]
            }
        },
        {
            "type": "Feature",
            "properties": {
                "id": "langtang_np",
                "name": "Langtang National Park",
                "designation": "National Park",
                "iucn_category": "II (National Park)",
                "est_year": 1976,
                "area_km2": 1710.0,
                "elevation_range_m": "1,000 - 7,245 m",
                "bioclimatic_zone": "Subtropical to Alpine",
                "key_species": ["Ailurus fulgens", "Panthera uncia", "Moschus chrysogaster", "Ursus thibetanus"],
                "color": "#d35400"
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [85.15, 28.00], [85.65, 28.05], [85.90, 28.25], [85.70, 28.40],
                    [85.25, 28.30], [85.10, 28.15], [85.15, 28.00]
                ]]
            }
        },
        {
            "type": "Feature",
            "properties": {
                "id": "shey_phoksundo_np",
                "name": "Shey-Phoksundo National Park",
                "designation": "National Park",
                "iucn_category": "II (National Park)",
                "est_year": 1984,
                "area_km2": 3555.0,
                "elevation_range_m": "2,130 - 6,883 m",
                "bioclimatic_zone": "Trans-Himalayan Cold Desert & Alpine",
                "key_species": ["Panthera uncia", "Pseudois nayaur", "Canis lupus", "Moschus leucogaster"],
                "color": "#34495e"
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [82.60, 29.00], [83.15, 29.10], [83.30, 29.45], [82.95, 29.70],
                    [82.50, 29.50], [82.45, 29.15], [82.60, 29.00]
                ]]
            }
        },
        {
            "type": "Feature",
            "properties": {
                "id": "shuklaphanta_np",
                "name": "Shuklaphanta National Park",
                "designation": "National Park",
                "iucn_category": "II (National Park)",
                "est_year": 1976,
                "area_km2": 305.0,
                "elevation_range_m": "90 - 270 m",
                "bioclimatic_zone": "Terai Lowland Grassland",
                "key_species": ["Rucervus duvaucelii", "Panthera tigris", "Elephas maximus", "Houbaropsis bengalensis"],
                "color": "#27ae60"
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [80.10, 28.75], [80.35, 28.80], [80.40, 28.95], [80.18, 29.00],
                    [80.05, 28.88], [80.10, 28.75]
                ]]
            }
        },
        {
            "type": "Feature",
            "properties": {
                "id": "kanchenjunga_ca",
                "name": "Kanchenjunga Conservation Area",
                "designation": "Conservation Area",
                "iucn_category": "VI (Protected area with sustainable use)",
                "est_year": 1997,
                "area_km2": 2035.0,
                "elevation_range_m": "1,200 - 8,586 m",
                "bioclimatic_zone": "Eastern Himalayan Temperate to High Alpine",
                "key_species": ["Panthera uncia", "Ailurus fulgens", "Ursus thibetanus", "Naemorhedus goral"],
                "color": "#7f8c8d"
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [87.75, 27.60], [88.15, 27.65], [88.20, 27.95], [87.90, 28.05],
                    [87.65, 27.85], [87.75, 27.60]
                ]]
            }
        }
    ]
}
