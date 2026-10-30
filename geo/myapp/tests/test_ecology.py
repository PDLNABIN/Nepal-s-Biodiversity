import unittest
import math
from myapp.scientific.ecology import (
    calculate_biodiversity_indices,
    calculate_monthly_phenology,
    calculate_iucn_eoo_aoo,
    classify_altitudinal_distribution,
    compute_gap_analysis
)
from myapp.scientific.sample_data import CURATED_SPECIES_DATASETS
from myapp.scientific.protected_areas import NEPAL_PROTECTED_AREAS


class BiodiversityIndicesTestCase(unittest.TestCase):
    def test_empty_species_list(self):
        res = calculate_biodiversity_indices([])
        self.assertEqual(res["species_richness"], 0)
        self.assertEqual(res["total_observations"], 0)
        self.assertEqual(res["shannon_index"], 0.0)
        self.assertEqual(res["simpson_index"], 0.0)
        self.assertIsNone(res["pielou_evenness"])
        self.assertTrue(res["is_monotypic"])

    def test_monotypic_single_species(self):
        # When user selects a single species, S=1
        taxa = ["Panthera tigris"] * 100
        res = calculate_biodiversity_indices(taxa)
        self.assertEqual(res["species_richness"], 1)
        self.assertEqual(res["total_observations"], 100)
        self.assertEqual(res["shannon_index"], 0.0)
        self.assertGreaterEqual(res["shannon_index"], 0.0)  # No negative zero
        self.assertEqual(res["simpson_index"], 0.0)
        self.assertEqual(res["simpson_dominance"], 1.0)
        self.assertEqual(res["inverse_simpson"], 1.0)
        self.assertIsNone(res["pielou_evenness"])  # Undefined for S=1
        self.assertIn("N/A", res["pielou_evenness_display"])
        self.assertEqual(res["margalef_richness"], 0.0)
        self.assertTrue(res["is_monotypic"])
        self.assertEqual(res["hill_numbers"]["hill_0"], 1)
        self.assertEqual(res["hill_numbers"]["hill_1"], 1.0)
        self.assertEqual(res["hill_numbers"]["hill_2"], 1.0)

    def test_perfectly_even_community(self):
        # 4 species with equal abundance: H' = ln(4) ≈ 1.3863, J' = 1.0
        taxa = ["SpA"] * 25 + ["SpB"] * 25 + ["SpC"] * 25 + ["SpD"] * 25
        res = calculate_biodiversity_indices(taxa)
        self.assertEqual(res["species_richness"], 4)
        self.assertEqual(res["total_observations"], 100)
        self.assertAlmostEqual(res["shannon_index"], math.log(4), places=3)
        self.assertAlmostEqual(res["simpson_index"], 1.0 - 4 * (0.25 ** 2), places=3)  # 0.75
        self.assertAlmostEqual(res["pielou_evenness"], 1.0, places=3)
        self.assertFalse(res["is_monotypic"])
        # Hill numbers for 4 equally abundant species should equal 4
        self.assertAlmostEqual(res["hill_numbers"]["hill_0"], 4)
        self.assertAlmostEqual(res["hill_numbers"]["hill_1"], 4.0, places=2)
        self.assertAlmostEqual(res["hill_numbers"]["hill_2"], 4.0, places=2)

    def test_all_curated_species_assemblage(self):
        all_taxa = []
        all_months = []
        for spec in CURATED_SPECIES_DATASETS.values():
            all_taxa.extend([spec["scientific_name"]] * len(spec["occurrences"]))
            for occ in spec["occurrences"]:
                if occ.get("month"):
                    all_months.append(occ["month"])
        res = calculate_biodiversity_indices(all_taxa, months_list=all_months)
        self.assertEqual(res["species_richness"], 11)
        self.assertGreater(res["shannon_index"], 2.0)
        self.assertGreater(res["simpson_index"], 0.85)
        self.assertGreater(res["pielou_evenness"], 0.8)
        self.assertGreater(res["hill_numbers"]["hill_1"], 7.0)
        self.assertIn("monthly_phenology", res)
        self.assertEqual(res["monthly_phenology"]["total_dated_records"], len(all_months))
        self.assertIn("Apr", res["monthly_phenology"]["peak_month"])

    def test_monthly_phenology_seasons(self):
        # Sample months: 3 in winter (Jan, Jan, Feb), 4 in spring (Mar, Mar, Mar, Apr), 1 in autumn (Oct)
        sample_months = [1, 1, 2, 3, 3, 3, 4, 10]
        phen = calculate_monthly_phenology(sample_months)
        self.assertEqual(phen["total_dated_records"], 8)
        self.assertEqual(phen["monthly_distribution"]["Mar"], 3)
        self.assertEqual(phen["monthly_distribution"]["Jan"], 2)
        self.assertEqual(phen["monthly_distribution"]["Jul"], 0)
        self.assertEqual(phen["seasons_breakdown"]["Winter (Dec-Feb)"], 3)
        self.assertEqual(phen["seasons_breakdown"]["Pre-Monsoon / Spring (Mar-May)"], 4)
        self.assertEqual(phen["seasons_breakdown"]["Post-Monsoon / Autumn (Sep-Nov)"], 1)
        self.assertEqual(phen["seasons_breakdown"]["Monsoon (Jun-Aug)"], 0)
        self.assertAlmostEqual(sum(phen["seasons_percentages"].values()), 100.0, places=1)
        self.assertIn("Mar", phen["peak_month"])

    def test_curated_species_have_valid_months(self):
        for key, spec in CURATED_SPECIES_DATASETS.items():
            for occ in spec["occurrences"]:
                self.assertIn("month", occ, f"Record in {key} missing month")
                self.assertIn(occ["month"], range(1, 13), f"Invalid month in {key}: {occ['month']}")


class IucnSpatialMetricsTestCase(unittest.TestCase):
    def test_insufficient_points(self):
        pts = [[84.0, 27.5], [84.1, 27.6]]
        res = calculate_iucn_eoo_aoo(pts)
        self.assertIn("error", res)
        self.assertEqual(res["eoo_km2"], 0.0)

    def test_eoo_aoo_tiger_range(self):
        tiger_pts = [[o["lon"], o["lat"]] for o in CURATED_SPECIES_DATASETS["panthera_tigris"]["occurrences"]]
        res = calculate_iucn_eoo_aoo(tiger_pts, remove_outliers=True)
        self.assertGreater(res["eoo_km2"], 20000)  # EOO ~ 29,574 km²
        self.assertGreater(res["aoo_km2"], 1000)   # AOO ~ 1,156 km²
        self.assertEqual(res["iucn_eoo_category"], "Least Concern / Near Threatened (LC/NT)")
        self.assertEqual(res["iucn_aoo_category"], "Vulnerable (VU)")
        self.assertEqual(res["iucn_criterion_b_overall"], "Vulnerable (VU)")

    def test_aoo_computed_on_active_points_only(self):
        # Monal has outliers outside Nepal/Himalaya
        monal_pts = [[o["lon"], o["lat"]] for o in CURATED_SPECIES_DATASETS["lophophorus_impejanus"]["occurrences"]]
        res_clean = calculate_iucn_eoo_aoo(monal_pts, remove_outliers=True)
        res_raw = calculate_iucn_eoo_aoo(monal_pts, remove_outliers=False)
        self.assertLess(res_clean["eoo_km2"], res_raw["eoo_km2"])


class AltitudinalZonationTestCase(unittest.TestCase):
    def test_zonation_percentages_sum_to_100(self):
        elevs = [500, 800, 1200, 1800, 2500, 3200, 4500]
        res = classify_altitudinal_distribution(elevs)
        total_pct = sum(res["zones_percentage"].values())
        self.assertAlmostEqual(total_pct, 100.0, places=0)
        self.assertEqual(res["statistics"]["min_m"], 500)
        self.assertEqual(res["statistics"]["max_m"], 4500)
        self.assertEqual(res["statistics"]["elevation_breadth_m"], 4000)

    def test_tiger_lowland_dominance(self):
        tiger_elevs = [o["elevation_m"] for o in CURATED_SPECIES_DATASETS["panthera_tigris"]["occurrences"] if o.get("elevation_m")]
        res = classify_altitudinal_distribution(tiger_elevs, species_key="panthera_tigris", remove_outliers=True)
        self.assertIn("Lowland Tropical", res["dominant_zone"])
        self.assertGreater(res["zones_percentage"]["Lowland Tropical (< 1000m)"], 75.0)


class GapAnalysisTestCase(unittest.TestCase):
    def test_gap_analysis_deficit_index(self):
        features = [{
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [o["lon"], o["lat"]]},
            "properties": {"species": "Panthera tigris"}
        } for o in CURATED_SPECIES_DATASETS["panthera_tigris"]["occurrences"]]
        gap = compute_gap_analysis(features, NEPAL_PROTECTED_AREAS)
        self.assertGreater(gap["protection_percentage"], 50.0)
        self.assertLess(gap["protection_deficit_index"], 0.50)
        self.assertAlmostEqual(gap["protection_percentage"] / 100.0 + gap["protection_deficit_index"], 1.0, places=2)
