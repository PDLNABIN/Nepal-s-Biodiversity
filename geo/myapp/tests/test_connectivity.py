import unittest
from shapely.geometry import shape

from myapp.scientific.connectivity import (
    GUILD_RESISTANCE_PROFILES,
    LANDSCAPE_CONNECTIVITY_NETWORK,
    compute_least_cost_corridor
)

class ConnectivityEngineTestCase(unittest.TestCase):
    def test_guild_profiles_exist(self):
        self.assertIn("terai_carnivore", GUILD_RESISTANCE_PROFILES)
        self.assertIn("alpine_felid", GUILD_RESISTANCE_PROFILES)
        self.assertIn("temperate_mammal", GUILD_RESISTANCE_PROFILES)

    def test_network_nodes_exist(self):
        nodes = LANDSCAPE_CONNECTIVITY_NETWORK.get("nodes", {})
        self.assertIn("chitwan_np", nodes)
        self.assertIn("bardia_np", nodes)
        self.assertIn("parsa_np", nodes)
        self.assertIn("valmiki_tr", nodes)
        self.assertIn("langtang_np", nodes)
        self.assertIn("annapurna_ca", nodes)

    def test_terai_arc_corridor_chitwan_bardia(self):
        result = compute_least_cost_corridor("chitwan_np", "bardia_np", guild="terai_carnivore")
        self.assertEqual(result.get("type"), "FeatureCollection")
        features = result.get("features", [])
        self.assertGreaterEqual(len(features), 2)

        # Check swath polygon
        swath = features[0]
        self.assertEqual(swath["geometry"]["type"], "Polygon")
        self.assertEqual(swath["properties"]["feature_type"], "corridor_swath")
        geom = shape(swath["geometry"])
        self.assertTrue(geom.is_valid)
        self.assertGreater(geom.area, 0)

        # Check centerline
        centerline = features[1]
        self.assertEqual(centerline["geometry"]["type"], "LineString")
        self.assertEqual(centerline["properties"]["feature_type"], "corridor_centerline")

        # Check metadata
        meta = result.get("metadata", {})
        self.assertGreater(meta.get("total_distance_km", 0), 100)
        self.assertGreater(meta.get("cumulative_resistance", 0), 0)
        self.assertGreaterEqual(meta.get("pinch_point_count", 0), 1)

    def test_transboundary_corridor_chitwan_valmiki(self):
        result = compute_least_cost_corridor("chitwan_np", "valmiki_tr", guild="terai_carnivore")
        meta = result.get("metadata", {})
        self.assertTrue(meta.get("is_transboundary"))
        self.assertGreater(meta.get("total_distance_km", 0), 20)

    def test_alpine_corridor_annapurna_langtang(self):
        result = compute_least_cost_corridor("annapurna_ca", "langtang_np", guild="alpine_felid")
        self.assertEqual(result.get("type"), "FeatureCollection")
        meta = result.get("metadata", {})
        self.assertGreater(meta.get("total_distance_km", 0), 50)

    def test_invalid_source_or_target(self):
        with self.assertRaises(ValueError):
            compute_least_cost_corridor("non_existent_park", "bardia_np")
