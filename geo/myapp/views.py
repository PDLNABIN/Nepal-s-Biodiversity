import json
import requests
import math
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt

from .models import Location
from .scientific import (
    NEPAL_PROTECTED_AREAS,
    calculate_biodiversity_indices,
    calculate_iucn_eoo_aoo,
    classify_altitudinal_distribution,
    compute_gap_analysis,
    CURATED_SPECIES_DATASETS,
    NEPAL_INDIA_TRANSBOUNDARY_DATA,
    ALL_INDIAN_BORDER_DISTRICTS_DATA,
    ALL_INDIAN_BORDER_OCCURRENCES,
    compute_least_cost_corridor,
    GUILD_RESISTANCE_PROFILES,
    filter_spatial_outliers,
    filter_elevation_outliers,
    clean_occurrence_collection
)


def map_view(request):
    """Renders the primary scientific WebGIS workbench."""
    return render(request, 'myapp/map_view.html')


def index(request):
    """Renders the landing page."""
    return render(request, 'myapp/index.html')


def about(request):
    """Renders the about page."""
    return render(request, 'myapp/about.html')


def conservation_effort(request):
    """Renders conservation initiatives and protected area networks."""
    return render(request, 'myapp/conservation_effort.html')


def documentation(request):
    """Renders technical documentation and scientific methodology."""
    return render(request, 'myapp/documentation.html')


def species(request):
    """Renders species catalog with ecological profiles."""
    return render(request, 'myapp/species.html')


def newsletter(request):
    """Renders newsletter subscription."""
    return render(request, 'myapp/newsletter.html')


def get_locations(request):
    """Returns local user-pinned locations from SQLite as GeoJSON."""
    locations = Location.objects.all()
    features = [loc.to_geojson() for loc in locations]
    return JsonResponse({
        "type": "FeatureCollection",
        "features": features
    })


@require_GET
def get_protected_areas_view(request):
    """
    Returns authentic polygon boundaries and scientific metadata for Nepal's
    Protected Area Network (National Parks and Conservation Areas).
    """
    return JsonResponse(NEPAL_PROTECTED_AREAS)


@require_GET
def get_transboundary_corridors_view(request):
    """
    Returns authentic transboundary corridors, contiguous Indian Tiger Reserves,
    and cross-border ecological movement linkages across the Nepal-India open border.
    """
    return JsonResponse(NEPAL_INDIA_TRANSBOUNDARY_DATA)


@require_GET
def get_indian_border_districts_view(request):
    """
    Returns authentic boundaries, connected Nepal districts, and ecological metadata
    for all 20 Indian border districts physically connected to Nepal across 5 Indian states.
    """
    district_id = request.GET.get('district_id')
    state = request.GET.get('state')
    
    if district_id:
        filtered = [f for f in ALL_INDIAN_BORDER_DISTRICTS_DATA["features"] if f["properties"]["id"] == district_id]
        return JsonResponse({
            "type": "FeatureCollection",
            "features": filtered
        })
        
    if state:
        filtered = [f for f in ALL_INDIAN_BORDER_DISTRICTS_DATA["features"] if state.lower() in f["properties"]["state"].lower()]
        return JsonResponse({
            "type": "FeatureCollection",
            "features": filtered
        })
        
    return JsonResponse(ALL_INDIAN_BORDER_DISTRICTS_DATA)


@require_GET
def get_indian_border_occurrences_view(request):
    """
    Returns the 660+ georeferenced GBIF occurrence records across all 20 Indian border districts.
    """
    district_filter = request.GET.get('district')
    results = ALL_INDIAN_BORDER_OCCURRENCES
    if district_filter:
        results = [r for r in results if district_filter.lower() in r.get('indian_district', '').lower()]
        
    features = []
    for r in results:
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [r["lon"], r["lat"]]
            },
            "properties": r
        })
    return JsonResponse({"type": "FeatureCollection", "features": features})


@require_GET
def get_curated_species_list_view(request):
    """Returns catalog of pre-curated scientific indicator taxa."""
    species_catalog = []
    for key, data in CURATED_SPECIES_DATASETS.items():
        species_catalog.append({
            "key": key,
            "scientific_name": data["scientific_name"],
            "common_name": data["common_name"],
            "class": data["class"],
            "iucn_status": data["iucn_status"],
            "elevation_envelope_m": data["elevation_envelope_m"],
            "records_count": len(data["occurrences"])
        })
    return JsonResponse({"species": species_catalog})


@require_GET
def get_species_occurrences_view(request):
    """
    Retrieves occurrences for a specified species key (from curated datasets)
    or searches live via GBIF API. Supports dynamic outlier removal (95% Core / Biological Envelope).
    """
    species_key = request.GET.get('species_key')
    remove_outliers = request.GET.get('remove_outliers', 'true').lower() in ['true', '1', 'yes']
    
    if species_key == 'all_curated':
        features = []
        for key, spec in CURATED_SPECIES_DATASETS.items():
            for occ in spec["occurrences"]:
                is_tb = occ.get("is_transboundary", False)
                country = occ.get("country", "Nepal")
                features.append({
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [occ["lon"], occ["lat"]]
                    },
                    "properties": {
                        "species_key": key,
                        "species": spec["common_name"],
                        "scientific_name": spec["scientific_name"],
                        "common_name": spec["common_name"],
                        "elevation_m": occ.get("elevation_m"),
                        "year": occ.get("year"),
                        "month": occ.get("month"),
                        "locality": occ.get("locality"),
                        "iucn_status": spec["iucn_status"],
                        "country": country,
                        "is_transboundary": is_tb,
                        "border_sector": occ.get("border_sector")
                    }
                })

        clean_feats, outlier_feats, clean_meta = clean_occurrence_collection(
            features,
            species_key=None,
            filter_spatial=remove_outliers,
            filter_elevation=remove_outliers
        )

        active_features = clean_feats if remove_outliers else features

        return JsonResponse({
            "type": "FeatureCollection",
            "metadata": {
                "source": "Nepal Biodiversity Curated Atlas (All 11 Taxa Multi-Species Assemblage)",
                "species_key": "all_curated",
                "common_name": "All Curated Indicator Species (Landscape Assemblage)",
                "total_species_count": len(CURATED_SPECIES_DATASETS),
                "outliers_filtered": remove_outliers,
                "outliers_removed_count": len(outlier_feats),
                "cleaning_audit": clean_meta
            },
            "features": active_features,
            "outlier_features": outlier_feats
        })

    if species_key and species_key in CURATED_SPECIES_DATASETS:
        spec = CURATED_SPECIES_DATASETS[species_key]
        features = []
        for occ in spec["occurrences"]:
            is_tb = occ.get("is_transboundary", False)
            country = occ.get("country", "Nepal")
            features.append({
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [occ["lon"], occ["lat"]]
                },
                    "properties": {
                        "species_key": species_key,
                        "species": spec["common_name"],
                        "scientific_name": spec["scientific_name"],
                        "common_name": spec["common_name"],
                        "elevation_m": occ.get("elevation_m"),
                        "year": occ.get("year"),
                        "month": occ.get("month"),
                        "locality": occ.get("locality"),
                    "iucn_status": spec["iucn_status"],
                    "country": country,
                    "is_transboundary": is_tb,
                    "border_sector": occ.get("border_sector")
                }
            })

        clean_feats, outlier_feats, clean_meta = clean_occurrence_collection(
            features,
            species_key=species_key,
            filter_spatial=remove_outliers,
            filter_elevation=remove_outliers
        )

        active_features = clean_feats if remove_outliers else features

        return JsonResponse({
            "type": "FeatureCollection",
            "metadata": {
                "source": "Curated DNPWC/Peer-Reviewed Records",
                "species_key": species_key,
                "common_name": spec["common_name"],
                "iucn_status": spec["iucn_status"],
                "outliers_filtered": remove_outliers,
                "outliers_removed_count": len(outlier_feats),
                "cleaning_audit": clean_meta
            },
            "features": active_features,
            "outlier_features": outlier_feats
        })
    
    # Fallback to general GBIF query
    return get_occurrences_data(request)


def get_occurrences_data(request):
    """
    Fetches real-time occurrence records from GBIF API spanning the entire
    Nepal-India Transboundary Landscape (Nepal + connected Indian border reserves)
    with optional scientificName, class, or taxonomic filter and up to 1,000 points.
    """
    import urllib.parse
    query = request.GET.get('name') or request.GET.get('q')
    limit = min(int(request.GET.get('limit', 300)), 1000)
    
    # Transboundary geographic envelope: Nepal + contiguous Indian border zones (79.8°E to 88.8°E, 26.0°N to 30.6°N)
    gbif_url = f'https://api.gbif.org/v1/occurrence/search?decimalLatitude=26.0,30.6&decimalLongitude=79.8,88.8&hasCoordinate=true&limit={limit}'
    if query:
        q_lower = query.strip().lower()
        if q_lower in ['aves', 'birds', 'bird']:
            gbif_url += '&class=Aves'
        elif q_lower in ['mammalia', 'mammals', 'mammal']:
            gbif_url += '&class=Mammalia'
        elif q_lower in ['plantae', 'plants', 'plant']:
            gbif_url += '&kingdom=Plantae'
        elif q_lower in ['reptilia', 'reptiles', 'reptile']:
            gbif_url += '&class=Reptilia'
        elif q_lower in ['insecta', 'insects', 'insect']:
            gbif_url += '&class=Insecta'
        else:
            gbif_url += f'&scientificName={urllib.parse.quote(query.strip())}'
    else:
        # Default to rich vertebrate observations across the transboundary landscape
        gbif_url += '&taxon_key=212&year=2010,2025'

    try:
        response = requests.get(gbif_url, timeout=12)
        if response.status_code == 200:
            data = response.json()
            features = []
            for result in data.get('results', []):
                lon = result.get('decimalLongitude')
                lat = result.get('decimalLatitude')
                if lon is not None and lat is not None:
                    # Validate coordinate bounds in Nepal and connected Indian border zones
                    if 79.8 <= lon <= 88.8 and 26.0 <= lat <= 30.6:
                        country_code = result.get("countryCode")
                        is_india = (country_code == "IN")
                        country_label = "India (Border Zone)" if is_india else "Nepal"

                        features.append({
                            "type": "Feature",
                            "geometry": {
                                "type": "Point",
                                "coordinates": [lon, lat]
                            },
                            "properties": {
                                "species": result.get("species", result.get("scientificName", "Unknown taxon")),
                                "scientificName": result.get("scientificName"),
                                "elevation": result.get("elevation"),
                                "year": result.get("year"),
                                "month": result.get("month"),
                                "basisOfRecord": result.get("basisOfRecord"),
                                "institutionCode": result.get("institutionCode", "GBIF"),
                                "country": country_label,
                                "is_transboundary": is_india
                            }
                        })
            remove_outliers = request.GET.get('remove_outliers', 'true').lower() in ['true', '1', 'yes']
            clean_feats, outlier_feats, clean_meta = clean_occurrence_collection(
                features,
                filter_spatial=remove_outliers,
                filter_elevation=remove_outliers
            )
            active_feats = clean_feats if remove_outliers else features
            return JsonResponse({
                "type": "FeatureCollection",
                "metadata": {
                    "total_retrieved": len(features),
                    "clean_records": len(active_feats),
                    "outliers_removed": len(outlier_feats),
                    "outliers_filtered": remove_outliers
                },
                "features": active_feats,
                "outlier_features": outlier_feats
            })
        else:
            return JsonResponse({'error': 'Unable to fetch occurrences from GBIF'}, status=response.status_code)
    except Exception as e:
        # Graceful fallback to curated data when offline
        all_features = []
        for key, spec in CURATED_SPECIES_DATASETS.items():
            for occ in spec["occurrences"]:
                all_features.append({
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [occ["lon"], occ["lat"]]
                    },
                    "properties": {
                        "species": spec["common_name"],
                        "scientificName": spec["scientific_name"],
                        "elevation": occ.get("elevation_m"),
                        "year": occ.get("year"),
                        "month": occ.get("month"),
                        "locality": occ.get("locality"),
                        "iucn_status": spec["iucn_status"]
                    }
                })
        return JsonResponse({
            "type": "FeatureCollection",
            "warning": f"Offline mode activated: {str(e)}",
            "features": all_features
        })


def get_gbif_species_data(request):
    """Fetches species checklist records from GBIF."""
    return get_occurrences_data(request)


@csrf_exempt
def calculate_biodiversity_indices_view(request):
    """
    Computes mathematical biodiversity indices:
    - Species Richness (S)
    - Shannon-Wiener Index (H')
    - Hill Numbers (⁰D, ¹D, ²D)
    - Simpson's Diversity (1 - D) and Dominance (D)
    - Pielou's Evenness (J')
    - Margalef Richness
    - Menhinick Richness
    - Chao1 Richness
    Includes landscape reference baseline for context when filtering single taxa.
    """
    species_list = []
    months_list = []
    
    if request.method == 'POST':
        try:
            body = json.loads(request.body)
            species_list = body.get('species_list', [])
            months_list = body.get('months_list', [])
        except Exception:
            pass

    # If no species provided via POST, compute across curated species records
    if not species_list:
        for spec in CURATED_SPECIES_DATASETS.values():
            for occ in spec["occurrences"]:
                species_list.append(spec["scientific_name"])
                if occ.get("month"):
                    months_list.append(occ["month"])

    indices = calculate_biodiversity_indices(species_list, months_list=months_list)

    # Reference community baseline across all curated taxa
    curated_all = []
    curated_months = []
    for spec in CURATED_SPECIES_DATASETS.values():
        for occ in spec["occurrences"]:
            curated_all.append(spec["scientific_name"])
            if occ.get("month"):
                curated_months.append(occ["month"])
    indices["landscape_reference"] = calculate_biodiversity_indices(curated_all, months_list=curated_months)

    return JsonResponse(indices)


@csrf_exempt
def calculate_eoo_aoo_view(request):
    """
    Computes IUCN Red List Criterion B spatial metrics:
    - Minimum Convex Polygon (MCP) Extent of Occurrence (EOO)
    - 2km x 2km Area of Occupancy (AOO)
    - IUCN Criterion B status assessment (B1, B2, and combined overall)
    Supports remove_outliers=true/false for sensitivity assessment.
    """
    points = []
    species_key = request.GET.get('species_key')
    remove_outliers = True
    
    if request.method == 'POST':
        try:
            body = json.loads(request.body)
            points = body.get('points', [])
            if 'remove_outliers' in body:
                remove_outliers = bool(body['remove_outliers'])
        except Exception:
            pass

    if 'remove_outliers' in request.GET:
        remove_outliers = request.GET.get('remove_outliers', 'true').lower() in ['true', '1', 'yes']

    if species_key == 'all_curated':
        points = []
        for spec in CURATED_SPECIES_DATASETS.values():
            for occ in spec["occurrences"]:
                points.append([occ["lon"], occ["lat"]])
    elif species_key and species_key in CURATED_SPECIES_DATASETS:
        spec = CURATED_SPECIES_DATASETS[species_key]
        points = [[occ["lon"], occ["lat"]] for occ in spec["occurrences"]]
            
    if not points:
        # Default to all curated points as reference
        points = []
        for spec in CURATED_SPECIES_DATASETS.values():
            for occ in spec["occurrences"]:
                points.append([occ["lon"], occ["lat"]])

    result = calculate_iucn_eoo_aoo(points, remove_outliers=remove_outliers)
    return JsonResponse(result)


@csrf_exempt
def altitudinal_zonation_view(request):
    """
    Computes Himalayan altitudinal distribution across 5 bioclimatic zones.
    Supports remove_outliers=true/false to eliminate GPS altitude anomalies.
    """
    elevations = []
    species_key = request.GET.get('species_key')
    remove_outliers = True

    if request.method == 'POST':
        try:
            body = json.loads(request.body)
            elevations = body.get('elevations', [])
            if 'remove_outliers' in body:
                remove_outliers = bool(body['remove_outliers'])
        except Exception:
            pass

    if 'remove_outliers' in request.GET:
        remove_outliers = request.GET.get('remove_outliers', 'true').lower() in ['true', '1', 'yes']
    
    if species_key == 'all_curated':
        elevations = []
        for spec in CURATED_SPECIES_DATASETS.values():
            for occ in spec["occurrences"]:
                if occ.get("elevation_m"):
                    elevations.append(occ["elevation_m"])
    elif species_key and species_key in CURATED_SPECIES_DATASETS:
        spec = CURATED_SPECIES_DATASETS[species_key]
        elevations = [occ["elevation_m"] for occ in spec["occurrences"] if occ.get("elevation_m")]

    if not elevations:
        # Default: aggregate all curated records
        for spec in CURATED_SPECIES_DATASETS.values():
            for occ in spec["occurrences"]:
                if occ.get("elevation_m"):
                    elevations.append(occ["elevation_m"])

    result = classify_altitudinal_distribution(elevations, species_key=species_key, remove_outliers=remove_outliers)
    return JsonResponse(result)


@csrf_exempt
def conservation_gap_analysis_view(request):
    """
    Conducts spatial overlay gap analysis between species occurrence points
    and Nepal's Protected Area Network boundaries.
    """
    features = []
    species_key = request.GET.get('species_key')
    
    if species_key == 'all_curated':
        features = []
        for spec in CURATED_SPECIES_DATASETS.values():
            for occ in spec["occurrences"]:
                features.append({
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [occ["lon"], occ["lat"]]
                    },
                    "properties": {
                        "species": spec["common_name"],
                        "scientificName": spec["scientific_name"]
                    }
                })
    elif species_key and species_key in CURATED_SPECIES_DATASETS:
        spec = CURATED_SPECIES_DATASETS[species_key]
        for occ in spec["occurrences"]:
            features.append({
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [occ["lon"], occ["lat"]]
                },
                "properties": {
                    "species": spec["common_name"],
                    "scientificName": spec["scientific_name"]
                }
            })
    elif request.method == 'POST':
        try:
            body = json.loads(request.body)
            features = body.get('features', [])
        except Exception:
            pass

    if not features:
        # Aggregate all curated species occurrences
        for spec in CURATED_SPECIES_DATASETS.values():
            for occ in spec["occurrences"]:
                features.append({
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [occ["lon"], occ["lat"]]
                    },
                    "properties": {
                        "species": spec["common_name"],
                        "scientificName": spec["scientific_name"]
                    }
                })

    gap_result = compute_gap_analysis(features, NEPAL_PROTECTED_AREAS)
    return JsonResponse(gap_result)


@require_GET
def corridor_router_view(request):
    """
    Computes least-cost ecological dispersal corridors between protected areas,
    detects pinch points, and validates against GBIF records.
    """
    source_id = request.GET.get('source_id')
    target_id = request.GET.get('target_id')
    guild = request.GET.get('guild', 'terai_carnivore')

    if not source_id or not target_id:
        return JsonResponse({
            'error': 'Missing required query parameters: source_id and target_id are required.'
        }, status=400)

    try:
        result = compute_least_cost_corridor(source_id, target_id, guild=guild)
        return JsonResponse(result)
    except ValueError as e:
        return JsonResponse({
            'error': str(e)
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'error': f'Corridor computation error: {str(e)}'
        }, status=500)

