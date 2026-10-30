"""
Ecological and Biodiversity Analytics Engine
Implements quantitative ecological indices, IUCN Red List spatial metrics (Criterion B),
Himalayan altitudinal zonation modeling, and protected area conservation gap analysis.
"""

import math
from collections import Counter
from shapely.geometry import MultiPoint, Polygon, Point, mapping, box
import numpy as np

from .outliers import filter_spatial_outliers, filter_elevation_outliers


def geodesic_polygon_area_km2(coords):
    """
    Computes geodesic surface area of a polygon on the WGS84 Earth sphere (radius = 6371.0088 km).
    coords: list of [lon, lat] pairs (exterior ring)
    """
    R = 6371.0088
    if len(coords) < 3:
        return 0.0
    
    total = 0.0
    n = len(coords)
    for i in range(n):
        lon1 = math.radians(coords[i][0])
        lat1 = math.radians(coords[i][1])
        lon2 = math.radians(coords[(i + 1) % n][0])
        lat2 = math.radians(coords[(i + 1) % n][1])
        total += (lon2 - lon1) * (2.0 + math.sin(lat1) + math.sin(lat2))
    
    area_km2 = abs(total * R * R / 2.0)
    return round(area_km2, 2)


MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def calculate_monthly_phenology(months_list):
    """
    Computes temporal phenology / seasonal observation distribution:
    - Monthly distribution across 12 calendar months (Jan to Dec)
    - Himalayan seasonal breakdown:
      - Winter (Dec - Feb)
      - Pre-Monsoon / Spring (Mar - May)
      - Monsoon (Jun - Aug)
      - Post-Monsoon / Autumn (Sep - Nov)
    - Peak observation month and seasonality percentage
    """
    if not months_list:
        return {
            "total_dated_records": 0,
            "monthly_distribution": {m: 0 for m in MONTH_NAMES},
            "monthly_percentages": {m: 0.0 for m in MONTH_NAMES},
            "seasons_breakdown": {
                "Winter (Dec-Feb)": 0,
                "Pre-Monsoon / Spring (Mar-May)": 0,
                "Monsoon (Jun-Aug)": 0,
                "Post-Monsoon / Autumn (Sep-Nov)": 0
            },
            "seasons_percentages": {
                "Winter (Dec-Feb)": 0.0,
                "Pre-Monsoon / Spring (Mar-May)": 0.0,
                "Monsoon (Jun-Aug)": 0.0,
                "Post-Monsoon / Autumn (Sep-Nov)": 0.0
            },
            "peak_month": "N/A"
        }

    valid_months = []
    for m in months_list:
        try:
            if m is not None:
                val = int(m)
                if 1 <= val <= 12:
                    valid_months.append(val)
        except (ValueError, TypeError):
            continue

    total_dated = len(valid_months)
    counts = Counter(valid_months)
    monthly_dist = {MONTH_NAMES[i - 1]: counts.get(i, 0) for i in range(1, 13)}
    
    if total_dated == 0:
        return {
            "total_dated_records": 0,
            "monthly_distribution": monthly_dist,
            "monthly_percentages": {m: 0.0 for m in MONTH_NAMES},
            "seasons_breakdown": {
                "Winter (Dec-Feb)": 0,
                "Pre-Monsoon / Spring (Mar-May)": 0,
                "Monsoon (Jun-Aug)": 0,
                "Post-Monsoon / Autumn (Sep-Nov)": 0
            },
            "seasons_percentages": {
                "Winter (Dec-Feb)": 0.0,
                "Pre-Monsoon / Spring (Mar-May)": 0.0,
                "Monsoon (Jun-Aug)": 0.0,
                "Post-Monsoon / Autumn (Sep-Nov)": 0.0
            },
            "peak_month": "N/A"
        }

    monthly_pct = {
        m: round(counts.get(i, 0) / total_dated * 100.0, 1) for i, m in enumerate(MONTH_NAMES, start=1)
    }

    winter = counts.get(12, 0) + counts.get(1, 0) + counts.get(2, 0)
    spring = counts.get(3, 0) + counts.get(4, 0) + counts.get(5, 0)
    monsoon = counts.get(6, 0) + counts.get(7, 0) + counts.get(8, 0)
    autumn = counts.get(9, 0) + counts.get(10, 0) + counts.get(11, 0)

    peak_m_idx = counts.most_common(1)[0][0]
    peak_name = MONTH_NAMES[peak_m_idx - 1]

    return {
        "total_dated_records": total_dated,
        "monthly_distribution": monthly_dist,
        "monthly_percentages": monthly_pct,
        "seasons_breakdown": {
            "Winter (Dec-Feb)": winter,
            "Pre-Monsoon / Spring (Mar-May)": spring,
            "Monsoon (Jun-Aug)": monsoon,
            "Post-Monsoon / Autumn (Sep-Nov)": autumn
        },
        "seasons_percentages": {
            "Winter (Dec-Feb)": round(winter / total_dated * 100.0, 1),
            "Pre-Monsoon / Spring (Mar-May)": round(spring / total_dated * 100.0, 1),
            "Monsoon (Jun-Aug)": round(monsoon / total_dated * 100.0, 1),
            "Post-Monsoon / Autumn (Sep-Nov)": round(autumn / total_dated * 100.0, 1)
        },
        "peak_month": f"{peak_name} ({counts[peak_m_idx]} records, {monthly_pct[peak_name]}%)"
    }


def calculate_biodiversity_indices(species_list, months_list=None):
    """
    Computes rigorous alpha-diversity, true diversity (Hill numbers), equitability,
    and monthly phenology seasonality distribution:
    - Species Richness (S = ⁰D)
    - Shannon-Wiener Diversity Index (H')
    - Effective Species Numbers (Hill numbers: ¹D = exp(H'), ²D = 1/D)
    - Simpson's Index of Diversity (1 - D, Gini-Simpson)
    - Simpson's Dominance Index (D = sum(p_i²))
    - Inverse Simpson Index (1/D)
    - Pielou's Evenness Index (J' = H'/ln(S); undefined/None for monotypic S=1)
    - Margalef's Richness Index (D_mg = (S-1)/ln(N))
    - Menhinick's Richness Index (D_mn = S / sqrt(N))
    - Berger-Parker Dominance Index (d = max(p_i))
    - Chao1 Richness Estimator (estimated asymptotic richness)
    - Monthly & Seasonal Phenology Breakdown (12 Months Jan-Dec)
    """
    phenology = calculate_monthly_phenology(months_list or [])

    if not species_list:
        return {
            "species_richness": 0,
            "total_observations": 0,
            "shannon_index": 0.0,
            "simpson_index": 0.0,
            "simpson_dominance": 0.0,
            "inverse_simpson": 0.0,
            "hill_numbers": {"hill_0": 0, "hill_1": 0.0, "hill_2": 0.0},
            "pielou_evenness": None,
            "pielou_evenness_display": "N/A",
            "margalef_richness": 0.0,
            "menhinick_richness": 0.0,
            "berger_parker_dominance": 0.0,
            "chao1_richness": 0.0,
            "is_monotypic": True,
            "species_breakdown": [],
            "monthly_phenology": phenology
        }
    
    counts = Counter(species_list)
    total_n = len(species_list)
    s = len(counts)
    is_monotypic = (s <= 1)
    
    # Proportions p_i
    proportions = {sp: count / total_n for sp, count in counts.items()}
    
    # Shannon-Wiener Index: H' = - sum(p_i * ln(p_i))
    raw_h = -sum(p * math.log(p) for p in proportions.values() if p > 0)
    h_prime = 0.0 if abs(raw_h) < 1e-12 else raw_h
    
    # Simpson's Dominance Index: D = sum(p_i^2)
    simpson_dominance = sum(p ** 2 for p in proportions.values())
    
    # Simpson's Diversity Index (Gini-Simpson): 1 - D
    simpson_diversity = 1.0 - simpson_dominance
    if abs(simpson_diversity) < 1e-12:
        simpson_diversity = 0.0
        
    # Inverse Simpson Index: 1 / D
    inv_simpson = (1.0 / simpson_dominance) if simpson_dominance > 0 else 0.0
    
    # Hill Numbers (True Diversity / Effective Number of Species):
    # ⁰D = S (Richness)
    # ¹D = exp(H') (Effective species based on Shannon)
    # ²D = 1 / sum(p_i²) = Inverse Simpson
    hill_0 = s
    hill_1 = round(math.exp(h_prime), 4) if h_prime > 0 else 1.0
    hill_2 = round(inv_simpson, 4)
    
    # Pielou's Evenness: J' = H' / ln(S) for S > 1
    # For monotypic datasets (S=1), evenness is mathematically undefined (0/0)
    if s > 1:
        raw_j = h_prime / math.log(s)
        pielou_j = round(min(max(raw_j, 0.0), 1.0), 4)
        pielou_display = f"{pielou_j:.4f}"
    else:
        pielou_j = None
        pielou_display = "N/A (Monotypic S=1)"
        
    # Margalef's Species Richness: (S - 1) / ln(N)
    if total_n > 1:
        margalef = (s - 1) / math.log(total_n)
    else:
        margalef = 0.0
        
    # Menhinick's Species Richness: S / sqrt(N)
    menhinick = s / math.sqrt(total_n) if total_n > 0 else 0.0
    
    # Berger-Parker Dominance: d = max(p_i)
    berger_parker = max(proportions.values()) if proportions else 0.0
    
    # Chao1 Non-Parametric Richness Estimator:
    # S_chao1 = S_obs + (f1 * (f1 - 1)) / (2 * (f2 + 1))
    abundance_freq = Counter(counts.values())
    f1 = abundance_freq.get(1, 0)  # Singletons
    f2 = abundance_freq.get(2, 0)  # Doubletons
    if f2 > 0:
        chao1 = s + (f1 * (f1 - 1)) / (2.0 * (f2 + 1))
    else:
        chao1 = s + (f1 * (f1 - 1)) / 2.0 if f1 > 1 else float(s)
        
    sorted_breakdown = [
        {
            "species": sp,
            "count": count,
            "relative_abundance": round(count / total_n, 4),
            "percentage": round(count / total_n * 100.0, 2)
        }
        for sp, count in counts.most_common()
    ]
    
    return {
        "species_richness": s,
        "total_observations": total_n,
        "is_monotypic": is_monotypic,
        "shannon_index": round(h_prime, 4),
        "simpson_index": round(simpson_diversity, 4),
        "simpson_dominance": round(simpson_dominance, 4),
        "inverse_simpson": round(inv_simpson, 4),
        "hill_numbers": {
            "hill_0": hill_0,
            "hill_1": hill_1,
            "hill_2": hill_2
        },
        "pielou_evenness": pielou_j,
        "pielou_evenness_display": pielou_display,
        "margalef_richness": round(margalef, 4),
        "menhinick_richness": round(menhinick, 4),
        "berger_parker_dominance": round(berger_parker, 4),
        "chao1_richness": round(chao1, 2),
        "species_breakdown": sorted_breakdown,
        "monthly_phenology": phenology
    }


def calculate_iucn_eoo_aoo(points_lon_lat, remove_outliers=False):
    """
    Calculates IUCN Red List Spatial Criterion B metrics:
    1. Extent of Occurrence (EOO): Minimum Convex Polygon (MCP).
       When remove_outliers=True, computes the IUCN Core 95% MCP, excluding
       isolated peripheral vagrants and georeferencing artifacts.
    2. Area of Occupancy (AOO): Standard IUCN 2km x 2km grid cell occupancy.
    
    points_lon_lat: list of [longitude, latitude] pairs.
    """
    if len(points_lon_lat) < 3:
        return {
            "error": "At least 3 distinct geographic coordinates are required to compute a convex hull (EOO).",
            "points_count": len(points_lon_lat),
            "eoo_km2": 0.0,
            "aoo_km2": len(points_lon_lat) * 4.0,
            "iucn_eoo_category": "Data Deficient / Insufficient Points",
            "iucn_aoo_category": "Data Deficient",
            "eoo_geojson": None,
            "aoo_grid_geojson": None,
            "outliers_removed": 0
        }

    active_points = points_lon_lat
    outlier_points = []

    if remove_outliers and len(points_lon_lat) >= 10:
        active_points, outlier_points, _ = filter_spatial_outliers(points_lon_lat, method="core_95")

    mp = MultiPoint(active_points if len(active_points) >= 3 else points_lon_lat)
    hull = mp.convex_hull

    # Handle degenerate hull (e.g. collinear points)
    if hull.geom_type == 'Polygon':
        hull_coords = list(hull.exterior.coords)
        eoo_area = geodesic_polygon_area_km2(hull_coords)
        method_label = "Core Minimum Convex Polygon (95% Core - Outliers Excluded)" if remove_outliers else "Minimum Convex Polygon (MCP 100%)"
        eoo_geojson = {
            "type": "Feature",
            "geometry": mapping(hull),
            "properties": {
                "metric": "Extent of Occurrence (EOO)",
                "method": method_label,
                "area_km2": eoo_area,
                "outliers_excluded": len(outlier_points)
            }
        }
    else:
        eoo_area = 0.0
        eoo_geojson = None

    # Calculate Area of Occupancy (AOO) using standard 2km x 2km cells
    # At ~28 deg N latitude (Nepal):
    # 2 km in latitude ≈ 2 / 110.852 ≈ 0.018042 degrees
    # 2 km in longitude ≈ 2 / (111.320 * cos(28°)) ≈ 0.020346 degrees
    lat_step = 2.0 / 110.852
    ref_lat_rad = math.radians(28.0)
    lon_step = 2.0 / (111.320 * math.cos(ref_lat_rad))

    occupied_cells = set()
    grid_features = []

    # Standard IUCN 2km x 2km grid occupancy (computed on active clean points)
    for lon, lat in active_points:
        cell_x = math.floor(lon / lon_step)
        cell_y = math.floor(lat / lat_step)
        cell_key = (cell_x, cell_y)
        
        if cell_key not in occupied_cells:
            occupied_cells.add(cell_key)
            min_x = cell_x * lon_step
            min_y = cell_y * lat_step
            max_x = min_x + lon_step
            max_y = min_y + lat_step
            
            grid_poly = box(min_x, min_y, max_x, max_y)
            grid_features.append({
                "type": "Feature",
                "geometry": mapping(grid_poly),
                "properties": {
                    "cell_x": cell_x,
                    "cell_y": cell_y,
                    "cell_area_km2": 4.0
                }
            })

    aoo_area = len(occupied_cells) * 4.0

    # IUCN Criterion B thresholds:
    # CR: EOO < 100 km² or AOO < 10 km²
    # EN: EOO < 5,000 km² or AOO < 500 km²
    # VU: EOO < 20,000 km² or AOO < 2,000 km²
    # LC/NT: EOO >= 20,000 km² or AOO >= 2,000 km²
    if eoo_area < 100:
        eoo_status = "Critically Endangered (CR)"
        eoo_rank = 4
    elif eoo_area < 5000:
        eoo_status = "Endangered (EN)"
        eoo_rank = 3
    elif eoo_area < 20000:
        eoo_status = "Vulnerable (VU)"
        eoo_rank = 2
    else:
        eoo_status = "Least Concern / Near Threatened (LC/NT)"
        eoo_rank = 1

    if aoo_area < 10:
        aoo_status = "Critically Endangered (CR)"
        aoo_rank = 4
    elif aoo_area < 500:
        aoo_status = "Endangered (EN)"
        aoo_rank = 3
    elif aoo_area < 2000:
        aoo_status = "Vulnerable (VU)"
        aoo_rank = 2
    else:
        aoo_status = "Least Concern / Near Threatened (LC/NT)"
        aoo_rank = 1

    # IUCN Red List Criterion B overall: highest risk between B1 (EOO) and B2 (AOO)
    rank_to_status = {
        4: "Critically Endangered (CR)",
        3: "Endangered (EN)",
        2: "Vulnerable (VU)",
        1: "Least Concern / Near Threatened (LC/NT)"
    }
    overall_rank = max(eoo_rank, aoo_rank)
    overall_status = rank_to_status[overall_rank]
    
    criterion_reasons = []
    if eoo_rank == overall_rank and overall_rank > 1:
        criterion_reasons.append(f"EOO B1: {eoo_area:.1f} km²")
    if aoo_rank == overall_rank and overall_rank > 1:
        criterion_reasons.append(f"AOO B2: {aoo_area:.1f} km²")

    return {
        "points_count": len(active_points),
        "total_points_input": len(points_lon_lat),
        "outliers_removed": len(outlier_points),
        "eoo_km2": round(eoo_area, 2),
        "aoo_km2": round(aoo_area, 2),
        "occupied_2km_cells": len(occupied_cells),
        "iucn_eoo_category": eoo_status,
        "iucn_aoo_category": aoo_status,
        "iucn_criterion_b_overall": overall_status,
        "iucn_trigger_criteria": criterion_reasons or ["Range parameters exceed threatened thresholds"],
        "eoo_geojson": eoo_geojson,
        "aoo_grid_geojson": {
            "type": "FeatureCollection",
            "features": grid_features
        }
    }


def classify_altitudinal_distribution(elevations, species_key=None, remove_outliers=False):
    """
    Classifies elevation records into Nepal's 5 official Himalayan bioclimatic zones:
    1. Lowland Tropical / Terai (< 1,000m)
    2. Mid-Hill Subtropical (1,000m - 2,000m)
    3. Temperate Belt (2,000m - 3,000m)
    4. Subalpine Belt (3,000m - 4,000m)
    5. High Alpine & Nival (> 4,000m)

    When remove_outliers=True, filters out biological/GPS altitude anomalies.
    """
    valid_elevations = [float(e) for e in elevations if e is not None and not math.isnan(float(e))]
    outliers_removed = 0

    if remove_outliers and valid_elevations:
        valid_elevations, _, stats = filter_elevation_outliers(
            valid_elevations, species_key=species_key
        )
        outliers_removed = stats["outliers_removed"]
    
    zones = {
        "Lowland Tropical (< 1000m)": 0,
        "Subtropical (1000 - 2000m)": 0,
        "Temperate (2000 - 3000m)": 0,
        "Subalpine (3000 - 4000m)": 0,
        "Alpine & Nival (> 4000m)": 0
    }
    
    if not valid_elevations:
        return {
            "total_records_with_elevation": 0,
            "outliers_removed": outliers_removed,
            "zones_breakdown": zones,
            "zones_percentage": {k: 0.0 for k in zones},
            "dominant_zone": "N/A",
            "statistics": {}
        }
        
    for el in valid_elevations:
        if el < 1000:
            zones["Lowland Tropical (< 1000m)"] += 1
        elif el < 2000:
            zones["Subtropical (1000 - 2000m)"] += 1
        elif el < 3000:
            zones["Temperate (2000 - 3000m)"] += 1
        elif el < 4000:
            zones["Subalpine (3000 - 4000m)"] += 1
        else:
            zones["Alpine & Nival (> 4000m)"] += 1
            
    total_valid = len(valid_elevations)
    zones_pct = {
        k: round(v / total_valid * 100.0, 1) for k, v in zones.items()
    }
    dominant_zone = max(zones.items(), key=lambda item: item[1])[0]

    min_val = float(np.min(valid_elevations))
    max_val = float(np.max(valid_elevations))
    q25_val = float(np.percentile(valid_elevations, 25))
    q75_val = float(np.percentile(valid_elevations, 75))

    stats = {
        "min_m": round(min_val, 1),
        "max_m": round(max_val, 1),
        "mean_m": round(float(np.mean(valid_elevations)), 1),
        "std_m": round(float(np.std(valid_elevations)), 1),
        "median_m": round(float(np.median(valid_elevations)), 1),
        "q25_m": round(q25_val, 1),
        "q75_m": round(q75_val, 1),
        "iqr_m": round(q75_val - q25_val, 1),
        "elevation_breadth_m": round(max_val - min_val, 1)
    }
    
    return {
        "total_records_with_elevation": total_valid,
        "outliers_removed": outliers_removed,
        "zones_breakdown": zones,
        "zones_percentage": zones_pct,
        "dominant_zone": dominant_zone,
        "statistics": stats
    }


def compute_gap_analysis(occurrence_features, protected_areas_geojson):
    """
    Conducts spatial overlay / in-situ gap analysis:
    Determines which species occurrences fall inside existing Protected Areas vs. outside.
    Computes Protection Percentage and Protection Deficit Index (PDI).
    """
    pa_polygons = []
    for feat in protected_areas_geojson.get("features", []):
        geom = feat.get("geometry", {})
        props = feat.get("properties", {})
        if geom.get("type") == "Polygon":
            poly = Polygon(geom["coordinates"][0])
            pa_polygons.append((poly, props.get("name", "Protected Area"), props.get("id")))

    inside_count = 0
    outside_count = 0
    pa_counts = Counter()
    unprotected_points = []
    protected_points = []

    for item in occurrence_features:
        geom = item.get("geometry", {})
        props = item.get("properties", {})
        if geom.get("type") == "Point":
            coords = geom.get("coordinates", [])
            pt = Point(coords[0], coords[1])
            is_protected = False
            assigned_pa = None
            
            for poly, name, pa_id in pa_polygons:
                if poly.contains(pt) or poly.intersects(pt):
                    is_protected = True
                    assigned_pa = name
                    pa_counts[name] += 1
                    break
                    
            if is_protected:
                inside_count += 1
                protected_points.append({
                    "coordinates": coords,
                    "species": props.get("species") or props.get("scientificName"),
                    "protected_area": assigned_pa
                })
            else:
                outside_count += 1
                unprotected_points.append({
                    "coordinates": coords,
                    "species": props.get("species") or props.get("scientificName")
                })

    total = inside_count + outside_count
    pct_inside = round((inside_count / total * 100.0), 2) if total > 0 else 0.0
    pdi = round((outside_count / total), 4) if total > 0 else 0.0

    return {
        "total_occurrences": total,
        "inside_protected_areas": inside_count,
        "outside_protected_areas": outside_count,
        "protection_percentage": pct_inside,
        "protection_deficit_index": pdi,
        "occurrences_by_protected_area": dict(pa_counts),
        "conservation_assessment": (
            "Well Protected (>60% in PAs)" if pct_inside >= 60 else
            "Moderate Protection (30-60% in PAs)" if pct_inside >= 30 else
            "High Conservation Gap (<30% in PAs, heavily reliant on unprotected habitat matrix)"
        )
    }
