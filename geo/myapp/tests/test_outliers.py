import unittest
from myapp.scientific.outliers import (
    filter_geographic_outliers,
    filter_spatial_outliers,
    filter_elevation_outliers,
    clean_occurrence_collection,
    SPECIES_BIOLOGICAL_LIMITS
)

class OutlierRemovalTestCase(unittest.TestCase):
    def test_biological_limits_defined(self):
        self.assertIn("panthera_tigris", SPECIES_BIOLOGICAL_LIMITS)
        self.assertIn("ailurus_fulgens", SPECIES_BIOLOGICAL_LIMITS)
        self.assertIn("panthera_uncia", SPECIES_BIOLOGICAL_LIMITS)
        self.assertIn("lophophorus_impejanus", SPECIES_BIOLOGICAL_LIMITS)

    def test_geographic_outlier_filtering(self):
        # A tight cluster in Chitwan plus a point in Sindhupalchok high mountains and one in South India
        cluster_points = [[84.40 + i*0.01, 27.50 + i*0.01] for i in range(40)]
        outliers = [[85.91, 27.84], [78.0, 15.0]]
        all_points = cluster_points + outliers

        clean_pts, removed_pts, stats = filter_geographic_outliers(
            all_points, species_key="panthera_tigris"
        )
        self.assertLess(len(clean_pts), len(all_points))
        self.assertGreater(len(removed_pts), 0)
        self.assertTrue(any(p == [85.91, 27.84] for p in removed_pts))

    def test_elevation_outlier_filtering(self):
        # Lowland tiger elevations (60m to 2200m) with 2 crazy GPS errors at 6500m and 10m
        elevations = [120, 150, 180, 250, 400, 800, 1200, 1500, 6500, 10]
        clean_el, removed_el, stats = filter_elevation_outliers(
            elevations, species_key="panthera_tigris"
        )
        self.assertNotIn(6500, clean_el)
        self.assertNotIn(10, clean_el)
        self.assertIn(6500, removed_el)
        self.assertIn(10, removed_el)
        self.assertEqual(stats["outliers_removed"], 2)

    def test_clean_occurrence_collection(self):
        features = [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [84.45, 27.50]},
                "properties": {"species": "Panthera tigris", "elevation_m": 180}
            },
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [84.48, 27.52]},
                "properties": {"species": "Panthera tigris", "elevation_m": 220}
            },
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [80.10, 25.00]},  # Outlier
                "properties": {"species": "Panthera tigris", "elevation_m": 6200}  # Outlier
            }
        ]
        clean_feats, outlier_feats, meta = clean_occurrence_collection(
            features, species_key="panthera_tigris"
        )
        self.assertGreaterEqual(len(clean_feats), 2)
        self.assertGreaterEqual(len(outlier_feats), 1)
        self.assertIn("outlier_reason", outlier_feats[0]["properties"])
