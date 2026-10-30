"""
Landscape Connectivity & "Pinch-Point" Corridor Router (Circuitscape-style)
=============================================================================
Computes least-cost ecological dispersal corridors between protected areas across
Nepal and contiguous Indian border zones.

Models guild-specific resistance surfaces, calculates least-cost paths through
landscape graph networks, generates resistance-inversed corridor swaths with Shapely,
identifies critical pinch-point bottlenecks, and validates corridors against GBIF records.

Theoretical foundations:
- Circuit Theory in Landscape Ecology (McRae et al., 2008, Ecology)
- Area of Habitat & Structural Connectivity (Brooks et al., 2019, Trends in Ecol & Evol)
- Terai Arc Landscape (TAL) Strategic Plan (GoN / DNPWC, 2015-2025)
"""

import math
import heapq
from shapely.geometry import Point, LineString, Polygon, mapping
from shapely.ops import unary_union

from .sample_data import CURATED_SPECIES_DATASETS
from .transboundary import ALL_INDIAN_BORDER_OCCURRENCES

# -------------------------------------------------------------------------
# 1. Ecological Guild Resistance Parameterization
# -------------------------------------------------------------------------
GUILD_RESISTANCE_PROFILES = {
    "terai_carnivore": {
        "name": "Lowland Terai Megafauna (Panthera tigris, Elephas maximus, Rhinoceros unicornis)",
        "target_species": ["Panthera tigris", "Elephas maximus", "Rhinoceros unicornis"],
        "optimal_elevation_m": (80, 850),
        "suboptimal_elevation_m": (850, 1600),
        "unsuitable_elevation_m": 1600,
        "base_buffer_km": 6.5,
        "min_buffer_km": 1.5,
        "description": "Prefers alluvial floodplains, riverine grasslands, and dense Sal forests. Severely obstructed by steep Churia ridges >1500m and highway settlements."
    },
    "alpine_felid": {
        "name": "Himalayan Alpine Specialists (Panthera uncia, Pseudois nayaur)",
        "target_species": ["Panthera uncia", "Gyps himalayensis"],
        "optimal_elevation_m": (3000, 5600),
        "suboptimal_elevation_m": (2400, 3000),
        "unsuitable_elevation_m": 1800,
        "base_buffer_km": 8.0,
        "min_buffer_km": 2.0,
        "description": "High-altitude cliff specialist. Obstructed by lowland tropical valleys, subtropical deforestation, and dense urban basins."
    },
    "temperate_mammal": {
        "name": "Temperate Mountain Mammals (Ailurus fulgens, Moschus leucogaster)",
        "target_species": ["Ailurus fulgens", "Lophophorus impejanus"],
        "optimal_elevation_m": (2000, 3800),
        "suboptimal_elevation_m": (1500, 2000),
        "unsuitable_elevation_m": 1000,
        "base_buffer_km": 5.0,
        "min_buffer_km": 1.2,
        "description": "Requires continuous subalpine fir, birch, bamboo understory and rhododendron forests. Highly vulnerable to road bisecting and grazing."
    }
}


# -------------------------------------------------------------------------
# 2. Landscape Graph Network (Nodes & Stepping-Stone Corridors)
# -------------------------------------------------------------------------
LANDSCAPE_CONNECTIVITY_NETWORK = {
    "nodes": {
        # --- Western Terai ---
        "shuklaphanta_np": {
            "name": "Shuklaphanta National Park",
            "lon": 80.20, "lat": 28.85, "elevation_m": 175,
            "type": "protected_area", "country": "Nepal", "pa_id": "shuklaphanta_np"
        },
        "lagga_bagga_corridor": {
            "name": "Lagga-Bagga Transboundary Strip",
            "lon": 80.25, "lat": 28.75, "elevation_m": 180,
            "type": "corridor_stepping_stone", "country": "Transboundary",
            "pinch_point": True, "pinch_name": "Lagga-Bagga Riparian Bottleneck",
            "barrier_type": "Mahakali Embankment & Cross-Border Encroachment",
            "severity": "Moderate", "mitigation": "Bilateral joint patrol & riparian buffer restoration"
        },
        "pilibhit_tr": {
            "name": "Pilibhit Tiger Reserve (India)",
            "lon": 80.18, "lat": 28.52, "elevation_m": 170,
            "type": "protected_area", "country": "India (UP)", "pa_id": "pilibhit_tr"
        },
        "dudhwa_np": {
            "name": "Dudhwa National Park (India)",
            "lon": 80.65, "lat": 28.48, "elevation_m": 160,
            "type": "protected_area", "country": "India (UP)", "pa_id": "dudhwa_np"
        },
        "katarniaghat_wls": {
            "name": "Katarniaghat Wildlife Sanctuary (India)",
            "lon": 81.20, "lat": 28.18, "elevation_m": 145,
            "type": "protected_area", "country": "India (UP)", "pa_id": "katarniaghat_wls"
        },
        "khata_corridor": {
            "name": "Khata Transboundary Corridor",
            "lon": 81.22, "lat": 28.32, "elevation_m": 150,
            "type": "corridor_stepping_stone", "country": "Transboundary",
            "pinch_point": True, "pinch_name": "Khata Corridor Geruwa Bottleneck",
            "barrier_type": "Postal Highway & Community Farmland Encroachment",
            "severity": "High", "mitigation": "Elevated road passages, community forest stewardship"
        },
        "bardia_np": {
            "name": "Bardia National Park",
            "lon": 81.33, "lat": 28.38, "elevation_m": 152,
            "type": "protected_area", "country": "Nepal", "pa_id": "bardia_np"
        },
        "banke_np": {
            "name": "Banke National Park",
            "lon": 81.85, "lat": 28.15, "elevation_m": 165,
            "type": "protected_area", "country": "Nepal", "pa_id": "banke_np"
        },
        
        # --- Central Terai & Churia Corridor ---
        "dang_churia_bottleneck": {
            "name": "Dang-Deukhuri Churia Gap",
            "lon": 82.45, "lat": 27.85, "elevation_m": 350,
            "type": "corridor_stepping_stone", "country": "Nepal",
            "pinch_point": True, "pinch_name": "Dang Churia Bottleneck",
            "barrier_type": "Mahendra Highway Bisecting & Churia Deforestation",
            "severity": "Moderate", "mitigation": "Ecological underpasses along Mahendra Highway"
        },
        "kapilvastu_sal_belt": {
            "name": "Kapilvastu Sal Forest Corridor",
            "lon": 83.05, "lat": 27.65, "elevation_m": 130,
            "type": "corridor_stepping_stone", "country": "Nepal"
        },
        "butwal_mahendra_crossing": {
            "name": "Butwal-Tinau Urban Bottleneck",
            "lon": 83.45, "lat": 27.70, "elevation_m": 185,
            "type": "corridor_stepping_stone", "country": "Nepal",
            "pinch_point": True, "pinch_name": "Tinau River Urban Pinch-Point",
            "barrier_type": "High-Density Urban Expansion & Riverbed Gravel Mining",
            "severity": "Critical", "mitigation": "Canopy bridges, river corridor protection, mining moratorium"
        },
        "daunne_hills_pinch": {
            "name": "Daunne Churia Pass",
            "lon": 83.82, "lat": 27.55, "elevation_m": 480,
            "type": "corridor_stepping_stone", "country": "Nepal",
            "pinch_point": True, "pinch_name": "Daunne Pass Highway Bisect",
            "barrier_type": "Four-lane Highway Expansion on Steep Churia Ridge",
            "severity": "Critical", "mitigation": "Dedicated wildlife overpasses & retaining wall mitigation"
        },
        "nawalpur_riverine": {
            "name": "Nawalpur Narayani Riverine Belt",
            "lon": 84.15, "lat": 27.58, "elevation_m": 160,
            "type": "corridor_stepping_stone", "country": "Nepal"
        },
        "chitwan_np": {
            "name": "Chitwan National Park",
            "lon": 84.45, "lat": 27.50, "elevation_m": 180,
            "type": "protected_area", "country": "Nepal", "pa_id": "chitwan_np"
        },
        "valmiki_tr": {
            "name": "Valmiki Tiger Reserve (India)",
            "lon": 84.25, "lat": 27.35, "elevation_m": 140,
            "type": "protected_area", "country": "India (Bihar)", "pa_id": "valmiki_tr"
        },
        "parsa_np": {
            "name": "Parsa National Park",
            "lon": 84.85, "lat": 27.42, "elevation_m": 200,
            "type": "protected_area", "country": "Nepal", "pa_id": "parsa_np"
        },

        # --- Eastern Terai Corridors ---
        "rautahat_sarlahi_sal_belt": {
            "name": "Rautahat-Sarlahi Forest Stepping Stone",
            "lon": 85.45, "lat": 27.08, "elevation_m": 115,
            "type": "corridor_stepping_stone", "country": "Nepal",
            "pinch_point": True, "pinch_name": "Bagmati River Forest Pinch",
            "barrier_type": "Dense settlements & Bagmati irrigation barrage",
            "severity": "Moderate", "mitigation": "Riparian buffer planting and canal wildlife escapes"
        },
        "koshi_tappu_wr": {
            "name": "Koshi Tappu Wildlife Reserve",
            "lon": 86.95, "lat": 26.65, "elevation_m": 80,
            "type": "protected_area", "country": "Nepal", "pa_id": "koshi_tappu_wr"
        },
        "bahundangi_corridor": {
            "name": "Bahundangi Elephant Migratory Strip",
            "lon": 88.15, "lat": 26.75, "elevation_m": 135,
            "type": "corridor_stepping_stone", "country": "Transboundary",
            "pinch_point": True, "pinch_name": "Mechi River Elephant Bottleneck",
            "barrier_type": "Electric Solar Fencing & High-Density Farmland",
            "severity": "Critical", "mitigation": "Transboundary elephant corridor zone with crop-insurance"
        },

        # --- Himalayan Alpine & Subalpine Complex ---
        "shey_phoksundo_np": {
            "name": "Shey-Phoksundo National Park",
            "lon": 82.95, "lat": 29.35, "elevation_m": 3600,
            "type": "protected_area", "country": "Nepal", "pa_id": "shey_phoksundo_np"
        },
        "dhorpatan_hr": {
            "name": "Dhorpatan Hunting Reserve",
            "lon": 83.05, "lat": 28.55, "elevation_m": 3100,
            "type": "protected_area", "country": "Nepal", "pa_id": "dhorpatan_hr"
        },
        "annapurna_ca": {
            "name": "Annapurna Conservation Area",
            "lon": 83.95, "lat": 28.60, "elevation_m": 3800,
            "type": "protected_area", "country": "Nepal", "pa_id": "annapurna_ca"
        },
        "manaslu_ca": {
            "name": "Manaslu Conservation Area",
            "lon": 84.75, "lat": 28.55, "elevation_m": 3500,
            "type": "protected_area", "country": "Nepal", "pa_id": "manaslu_ca"
        },
        "langtang_np": {
            "name": "Langtang National Park",
            "lon": 85.55, "lat": 28.18, "elevation_m": 3400,
            "type": "protected_area", "country": "Nepal", "pa_id": "langtang_np"
        },
        "shyapru_bensi_gorge": {
            "name": "Trishuli Gorge Highway Choke",
            "lon": 85.32, "lat": 28.15, "elevation_m": 2100,
            "type": "corridor_stepping_stone", "country": "Nepal",
            "pinch_point": True, "pinch_name": "Trishuli Valley Bottleneck",
            "barrier_type": "Hydropower construction & steep canyon road",
            "severity": "Moderate", "mitigation": "High-altitude cliff corridor preservation"
        },
        "gaurishankar_ca": {
            "name": "Gaurishankar Conservation Area",
            "lon": 86.25, "lat": 27.85, "elevation_m": 3600,
            "type": "protected_area", "country": "Nepal", "pa_id": "gaurishankar_ca"
        },
        "sagarmatha_np": {
            "name": "Sagarmatha National Park",
            "lon": 86.75, "lat": 27.95, "elevation_m": 4200,
            "type": "protected_area", "country": "Nepal", "pa_id": "sagarmatha_np"
        },
        "makalu_barun_np": {
            "name": "Makalu-Barun National Park",
            "lon": 87.15, "lat": 27.80, "elevation_m": 3900,
            "type": "protected_area", "country": "Nepal", "pa_id": "makalu_barun_np"
        },
        "kanchenjunga_ca": {
            "name": "Kanchenjunga Conservation Area",
            "lon": 87.95, "lat": 27.65, "elevation_m": 4100,
            "type": "protected_area", "country": "Nepal", "pa_id": "kanchenjunga_ca"
        },
        "singalila_ridge": {
            "name": "Singalila Ridge Corridor (Nepal/India)",
            "lon": 88.08, "lat": 27.32, "elevation_m": 3100,
            "type": "corridor_stepping_stone", "country": "Transboundary",
            "pinch_point": True, "pinch_name": "Singalila Tourism & Fence Pinch",
            "barrier_type": "Unregulated cross-border vehicular trail and feral dogs",
            "severity": "Moderate", "mitigation": "Community-managed Red Panda safe zones & dog vaccination"
        }
    },
    "edges": [
        # Western Terai connections
        ("shuklaphanta_np", "lagga_bagga_corridor", {"dist_km": 15.0, "base_resistance": 1.2}),
        ("lagga_bagga_corridor", "pilibhit_tr", {"dist_km": 28.0, "base_resistance": 1.5, "is_transboundary": True}),
        ("pilibhit_tr", "dudhwa_np", {"dist_km": 52.0, "base_resistance": 2.0}),
        ("dudhwa_np", "katarniaghat_wls", {"dist_km": 60.0, "base_resistance": 1.8}),
        ("katarniaghat_wls", "khata_corridor", {"dist_km": 18.0, "base_resistance": 1.3, "is_transboundary": True}),
        ("shuklaphanta_np", "bardia_np", {"dist_km": 120.0, "base_resistance": 3.2}),
        ("khata_corridor", "bardia_np", {"dist_km": 14.0, "base_resistance": 1.1}),
        ("bardia_np", "banke_np", {"dist_km": 58.0, "base_resistance": 1.4}),

        # Central Terai & Churia connections
        ("banke_np", "dang_churia_bottleneck", {"dist_km": 65.0, "base_resistance": 2.2}),
        ("dang_churia_bottleneck", "kapilvastu_sal_belt", {"dist_km": 62.0, "base_resistance": 2.4}),
        ("kapilvastu_sal_belt", "butwal_mahendra_crossing", {"dist_km": 42.0, "base_resistance": 4.5}),
        ("butwal_mahendra_crossing", "daunne_hills_pinch", {"dist_km": 40.0, "base_resistance": 5.0}),
        ("daunne_hills_pinch", "nawalpur_riverine", {"dist_km": 35.0, "base_resistance": 2.5}),
        ("nawalpur_riverine", "chitwan_np", {"dist_km": 32.0, "base_resistance": 1.3}),
        ("chitwan_np", "valmiki_tr", {"dist_km": 24.0, "base_resistance": 1.1, "is_transboundary": True}),
        ("chitwan_np", "parsa_np", {"dist_km": 42.0, "base_resistance": 1.0}),
        ("valmiki_tr", "parsa_np", {"dist_km": 58.0, "base_resistance": 1.4, "is_transboundary": True}),

        # Eastern Terai connections
        ("parsa_np", "rautahat_sarlahi_sal_belt", {"dist_km": 65.0, "base_resistance": 3.8}),
        ("rautahat_sarlahi_sal_belt", "koshi_tappu_wr", {"dist_km": 155.0, "base_resistance": 4.8}),
        ("koshi_tappu_wr", "bahundangi_corridor", {"dist_km": 125.0, "base_resistance": 4.2}),

        # Direct shortcuts in Terai Arc
        ("bardia_np", "chitwan_np", {"dist_km": 315.0, "base_resistance": 3.5}),

        # Himalayan Alpine / Subalpine connections
        ("shey_phoksundo_np", "dhorpatan_hr", {"dist_km": 92.0, "base_resistance": 2.1}),
        ("dhorpatan_hr", "annapurna_ca", {"dist_km": 90.0, "base_resistance": 2.4}),
        ("shey_phoksundo_np", "annapurna_ca", {"dist_km": 130.0, "base_resistance": 2.8}),
        ("annapurna_ca", "manaslu_ca", {"dist_km": 78.0, "base_resistance": 1.8}),
        ("manaslu_ca", "shyapru_bensi_gorge", {"dist_km": 68.0, "base_resistance": 2.9}),
        ("shyapru_bensi_gorge", "langtang_np", {"dist_km": 25.0, "base_resistance": 2.2}),
        ("annapurna_ca", "langtang_np", {"dist_km": 165.0, "base_resistance": 2.3}),
        ("langtang_np", "gaurishankar_ca", {"dist_km": 75.0, "base_resistance": 2.0}),
        ("gaurishankar_ca", "sagarmatha_np", {"dist_km": 55.0, "base_resistance": 1.9}),
        ("langtang_np", "sagarmatha_np", {"dist_km": 128.0, "base_resistance": 2.2}),
        ("sagarmatha_np", "makalu_barun_np", {"dist_km": 42.0, "base_resistance": 1.7}),
        ("makalu_barun_np", "kanchenjunga_ca", {"dist_km": 82.0, "base_resistance": 2.2}),
        ("kanchenjunga_ca", "singalila_ridge", {"dist_km": 40.0, "base_resistance": 1.6, "is_transboundary": True}),
        ("sagarmatha_np", "kanchenjunga_ca", {"dist_km": 122.0, "base_resistance": 2.4})
    ]
}


# -------------------------------------------------------------------------
# 3. Helper Functions: Haversine & Interpolation
# -------------------------------------------------------------------------
def haversine_distance_km(lon1, lat1, lon2, lat2):
    """Calculates spherical distance between two points in km."""
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


def calculate_segment_resistance(u_node, v_node, edge_meta, guild_profile):
    """
    Computes effective edge resistance based on guild elevation suitability,
    barrier intensity, and base distance.
    """
    mean_elev = (u_node.get("elevation_m", 500) + v_node.get("elevation_m", 500)) / 2.0
    opt_min, opt_max = guild_profile["optimal_elevation_m"]
    sub_min, sub_max = guild_profile["suboptimal_elevation_m"]
    
    elev_multiplier = 1.0
    if opt_min <= mean_elev <= opt_max:
        elev_multiplier = 1.0
    elif sub_min <= mean_elev <= sub_max:
        elev_multiplier = 3.5
    else:
        elev_multiplier = 25.0

    base_r = edge_meta.get("base_resistance", 1.0)
    effective_resistance = base_r * elev_multiplier
    return effective_resistance


# -------------------------------------------------------------------------
# 4. Dijkstra Least-Cost Path Routing
# -------------------------------------------------------------------------
def find_least_cost_path(source_id, target_id, guild_profile):
    """
    Finds the minimum cumulative resistance path through the landscape graph.
    """
    nodes = LANDSCAPE_CONNECTIVITY_NETWORK["nodes"]
    if source_id not in nodes:
        raise ValueError(f"Unknown source protected area or node: {source_id}")
    if target_id not in nodes:
        raise ValueError(f"Unknown target protected area or node: {target_id}")

    # Build adjacency list
    adj = {n: [] for n in nodes}
    for u, v, meta in LANDSCAPE_CONNECTIVITY_NETWORK["edges"]:
        u_node, v_node = nodes[u], nodes[v]
        r_cost = calculate_segment_resistance(u_node, v_node, meta, guild_profile)
        dist_km = meta.get("dist_km") or haversine_distance_km(u_node["lon"], u_node["lat"], v_node["lon"], v_node["lat"])
        weight = dist_km * r_cost

        adj[u].append((v, weight, dist_km, r_cost, meta))
        adj[v].append((u, weight, dist_km, r_cost, meta))

    # Priority queue: (cumulative_weight, current_node, path, total_dist, total_resistance)
    pq = [(0.0, source_id, [source_id], 0.0, 0.0)]
    best_costs = {source_id: 0.0}

    while pq:
        cost, curr, path, cum_dist, cum_res = heapq.heappop(pq)

        if curr == target_id:
            return path, cum_dist, cum_res, cost

        if cost > best_costs.get(curr, float('inf')):
            continue

        for neighbor, weight, dist_km, r_cost, meta in adj[curr]:
            new_cost = cost + weight
            if new_cost < best_costs.get(neighbor, float('inf')):
                best_costs[neighbor] = new_cost
                heapq.heappush(pq, (new_cost, neighbor, path + [neighbor], cum_dist + dist_km, cum_res + r_cost))

    raise ValueError(f"No viable ecological corridor found between {source_id} and {target_id} for this guild.")


# -------------------------------------------------------------------------
# 5. Swath Polygon & Pinch-Point Detection
# -------------------------------------------------------------------------
def generate_corridor_swath(path_node_ids, guild_profile):
    """
    Constructs a resistance-inversed corridor swath polygon using Shapely,
    varying the width based on local permeability and bottleneck constrictions.
    """
    nodes = LANDSCAPE_CONNECTIVITY_NETWORK["nodes"]
    coords = [[nodes[nid]["lon"], nodes[nid]["lat"]] for nid in path_node_ids]
    
    if len(coords) < 2:
        pt = Point(coords[0])
        buffer_deg = guild_profile["base_buffer_km"] / 111.0
        return pt.buffer(buffer_deg)

    # Generate segment-specific buffers to simulate pinch-points narrowing
    segment_buffers = []
    base_km = guild_profile["base_buffer_km"]
    min_km = guild_profile["min_buffer_km"]

    for i in range(len(coords) - 1):
        u_id = path_node_ids[i]
        v_id = path_node_ids[i + 1]
        u_node = nodes[u_id]
        v_node = nodes[v_id]

        is_pinch = u_node.get("pinch_point", False) or v_node.get("pinch_point", False)
        width_km = min_km if is_pinch else base_km
        buffer_deg = width_km / 111.0  # Approx degrees at Nepal latitude

        seg_line = LineString([coords[i], coords[i + 1]])
        buf = seg_line.buffer(buffer_deg, cap_style=1, join_style=1)
        segment_buffers.append(buf)

    # Combine into unified corridor polygon
    union_poly = unary_union(segment_buffers)
    # Simplify slightly for fast web rendering while preserving natural curvature
    simplified_poly = union_poly.simplify(0.005, preserve_topology=True)
    return simplified_poly


def detect_pinch_points(path_node_ids):
    """
    Identifies all pinch-point bottlenecks located along the selected route.
    """
    nodes = LANDSCAPE_CONNECTIVITY_NETWORK["nodes"]
    pinch_points = []

    for nid in path_node_ids:
        node = nodes[nid]
        if node.get("pinch_point"):
            pinch_points.append({
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [node["lon"], node["lat"]]
                },
                "properties": {
                    "feature_type": "pinch_point",
                    "id": nid,
                    "name": node.get("pinch_name", node["name"]),
                    "barrier_type": node.get("barrier_type", "Habitat Constriction"),
                    "severity": node.get("severity", "Moderate"),
                    "recommended_mitigation": node.get("mitigation", "Maintain canopy and minimize highway lighting"),
                    "elevation_m": node.get("elevation_m"),
                    "country": node.get("country", "Nepal")
                }
            })

    return pinch_points


# -------------------------------------------------------------------------
# 6. GBIF Occurrences Validation
# -------------------------------------------------------------------------
def validate_occurrences_in_corridor(corridor_poly, target_species_list):
    """
    Checks spatial intersection of real GBIF occurrences within the corridor polygon.
    """
    verified_count = 0
    species_sightings = {}

    # Check curated Nepal occurrences
    for spec_key, spec_data in CURATED_SPECIES_DATASETS.items():
        spec_name = spec_data.get("scientific_name")
        if spec_name in target_species_list:
            for occ in spec_data.get("occurrences", []):
                pt = Point(occ["lon"], occ["lat"])
                if corridor_poly.contains(pt):
                    verified_count += 1
                    species_sightings[spec_name] = species_sightings.get(spec_name, 0) + 1

    # Check Indian border occurrences
    for occ in ALL_INDIAN_BORDER_OCCURRENCES:
        spec_name = occ.get("scientific_name")
        if spec_name in target_species_list:
            pt = Point(occ["lon"], occ["lat"])
            if corridor_poly.contains(pt):
                verified_count += 1
                species_sightings[spec_name] = species_sightings.get(spec_name, 0) + 1

    return verified_count, species_sightings


# -------------------------------------------------------------------------
# 7. Main Execution Pipeline
# -------------------------------------------------------------------------
def compute_least_cost_corridor(source_id, target_id, guild="terai_carnivore"):
    """
    End-to-end corridor calculation engine.
    Returns GeoJSON FeatureCollection with swath polygon, centerline,
    pinch-point markers, and diagnostic metadata.
    """
    if guild not in GUILD_RESISTANCE_PROFILES:
        guild = "terai_carnivore"

    guild_profile = GUILD_RESISTANCE_PROFILES[guild]
    nodes = LANDSCAPE_CONNECTIVITY_NETWORK["nodes"]

    # 1. Dijkstra least-cost routing
    path_nodes, total_dist_km, cum_resistance, total_cost = find_least_cost_path(source_id, target_id, guild_profile)

    # Calculate rigorous resistance and permeability indices
    mean_resistance = (total_cost / total_dist_km) if total_dist_km > 0 else 1.0
    permeability_pct = round((1.0 / max(mean_resistance, 1.0)) * 100.0, 1)

    if permeability_pct >= 70.0:
        permeability_status = "High Permeability (Uninhibited dispersal corridor)"
    elif permeability_pct >= 40.0:
        permeability_status = "Moderate Permeability (Minor topographic/anthropogenic friction)"
    else:
        permeability_status = "Restricted Permeability (Severe pinch-point constriction)"

    # 2. Build centerline linestring
    centerline_coords = [[nodes[nid]["lon"], nodes[nid]["lat"]] for nid in path_nodes]
    centerline_geom = LineString(centerline_coords)

    # 3. Generate variable swath polygon
    swath_poly = generate_corridor_swath(path_nodes, guild_profile)

    # 4. Detect pinch-point bottlenecks along path
    pinch_point_features = detect_pinch_points(path_nodes)

    # 5. Verify against GBIF occurrences
    verified_occ_count, breakdown = validate_occurrences_in_corridor(swath_poly, guild_profile["target_species"])

    # 6. Check if path is transboundary
    is_transboundary = any(nodes[nid].get("country") != "Nepal" for nid in path_nodes)

    # 7. Compile GeoJSON FeatureCollection
    swath_feature = {
        "type": "Feature",
        "geometry": mapping(swath_poly),
        "properties": {
            "feature_type": "corridor_swath",
            "source": nodes[source_id]["name"],
            "target": nodes[target_id]["name"],
            "guild": guild_profile["name"],
            "area_approx_km2": round(swath_poly.area * 111.0 * 111.0 * math.cos(math.radians(28.0)), 1),
            "color": "#f39c12"
        }
    }

    centerline_feature = {
        "type": "Feature",
        "geometry": mapping(centerline_geom),
        "properties": {
            "feature_type": "corridor_centerline",
            "length_km": round(total_dist_km, 1),
            "cumulative_resistance": round(total_cost, 1),
            "mean_friction_factor": round(mean_resistance, 2),
            "permeability_index_pct": permeability_pct,
            "path_waypoints": [nodes[nid]["name"] for nid in path_nodes],
            "color": "#d35400"
        }
    }

    features = [swath_feature, centerline_feature] + pinch_point_features

    return {
        "type": "FeatureCollection",
        "metadata": {
            "source_id": source_id,
            "source_name": nodes[source_id]["name"],
            "target_id": target_id,
            "target_name": nodes[target_id]["name"],
            "guild": guild,
            "guild_title": guild_profile["name"],
            "total_distance_km": round(total_dist_km, 1),
            "cumulative_resistance": round(total_cost, 1),
            "mean_resistance": round(mean_resistance, 2),
            "pinch_point_count": len(pinch_point_features),
            "verified_gbif_occurrences": verified_occ_count,
            "species_breakdown": breakdown,
            "is_transboundary": is_transboundary,
            "corridor_permeability_index": permeability_pct,
            "corridor_permeability_display": f"{permeability_pct}%",
            "permeability_status": permeability_status
        },
        "features": features
    }
