"""
Integration and Unit Tests for Bagalkot Land-Price Model, Row 11 Consolidation,
Property Owner Details & Joint Khatedars Synchronization, and PDF Export.
"""

import json
import unittest
import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import app
from valuation_service import ValuationService
from cadastral_service import CadastralService
from gis_service import GISService
from pdf_report_service import FeaturePDFReportService


class TestBagalkotLandCostAndOwnerSync(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.val_svc = ValuationService(BASE_DIR)
        cls.cad_svc = CadastralService(BASE_DIR)
        cls.gis_svc = GISService()
        cls.pdf_svc = FeaturePDFReportService()

    # -------------------------------------------------------------------------
    # 1. BAGALKOT LAND-PRICE MODEL UNIT TESTS
    # -------------------------------------------------------------------------
    def test_01_all_seven_baseline_rates(self):
        """Verify baseline rates for all 7 land classifications."""
        baselines = [
            ("Irrigated crop land", 3500000.0),
            ("Rainfed crop land", 1800000.0),
            ("Dry black-soil agricultural land", 2200000.0),
            ("Fallow agricultural land", 1500000.0),
            ("Scrubland", 900000.0),
            ("Barren / wasteland", 600000.0),
            ("Orchard / garden land", 4000000.0),
        ]
        for category, expected_base in baselines:
            with self.subTest(category=category):
                res = self.val_svc.calculate_bagalkot_land_cost(
                    land_category=category,
                    highway_dist_m=1500.0,  # 1-2 km => multiplier 1.00
                    area_acres=1.0,
                    area_sqm=4046.856
                )
                self.assertIsNotNone(res)
                self.assertEqual(res["baseline_rate_inr_acre"], expected_base)
                self.assertEqual(res["highway_multiplier"], 1.00)
                self.assertEqual(res["rate_per_acre"], expected_base)
                self.assertEqual(res["total_estimated_land_cost_inr"], expected_base)

    def test_02_all_five_highway_distance_multipliers(self):
        """Verify distance multipliers: 0-100m (1.30), 100-500m (1.20), 500m-1km (1.10), 1-2km (1.00), >2km (0.90)."""
        distances = [
            (50.0, 1.30),
            (250.0, 1.20),
            (750.0, 1.10),
            (1500.0, 1.00),
            (3000.0, 0.90),
        ]
        base_rate = 2200000.0  # Dry black-soil
        for dist_m, expected_mult in distances:
            with self.subTest(dist_m=dist_m):
                res = self.val_svc.calculate_bagalkot_land_cost(
                    land_category="Dry black-soil agricultural land",
                    highway_dist_m=dist_m,
                    area_acres=2.0
                )
                self.assertEqual(res["highway_multiplier"], expected_mult)
                expected_rate_acre = base_rate * expected_mult
                self.assertEqual(res["rate_per_acre"], expected_rate_acre)
                self.assertEqual(res["total_estimated_land_cost_inr"], expected_rate_acre * 2.0)
                self.assertAlmostEqual(res["rate_per_gunta"], expected_rate_acre / 40.0, delta=1.0)
                self.assertAlmostEqual(res["rate_per_sqm"], expected_rate_acre / 4046.8564224, delta=1.0)

    def test_03_building_valuation_separation(self):
        """Verify building valuation is distinguished from agricultural land (PWD SR ₹22,500/m²)."""
        res = self.val_svc.calculate_bagalkot_land_cost(
            land_category="Commercial Built-up Building",
            highway_dist_m=80.0,
            area_acres=0.25,
            area_sqm=1011.7,
            is_building=True
        )
        self.assertTrue(res["is_building"])
        self.assertIn("building_structure_valuation_inr", res)
        self.assertIn("land_valuation_inr", res)
        expected_struct = 1011.7 * 22500.0
        self.assertEqual(res["building_structure_valuation_inr"], expected_struct)
        self.assertGreater(res["total_estimated_cost_inr"], expected_struct)

    # -------------------------------------------------------------------------
    # 2. CADASTRAL & PROPERTY OWNER SYNCHRONIZATION TESTS
    # -------------------------------------------------------------------------
    def test_04_authenticated_cadastral_parcel_with_joint_khatedars(self):
        """Verify genuine Bagalakota Sy 102 parcel returns Survey 102 and joint khatedars Basappa & Sangappa Hugar."""
        plot = self.gis_svc.identify_plot(16.162071, 75.688898)
        self.assertTrue(plot.get("found"))
        self.assertEqual(plot.get("plot_id"), "CAD-BHM-BGK-1-102")
        self.assertEqual(plot.get("survey_number"), "102")
        self.assertIn(plot.get("hissa"), ("*", "1A"))

        # Verify Owner details
        self.assertIn("Hugar", plot.get("owner_name", ""))
        owners = plot.get("owners", [])
        self.assertGreaterEqual(len(owners), 2)
        owner_names = [o["name"] for o in owners]
        self.assertIn("Basappa Mallappa Hugar", owner_names)
        self.assertIn("Sangappa Mallappa Hugar", owner_names)

        # Verify Bagalkot Land Cost
        blc = plot.get("bagalkot_land_cost", {})
        self.assertGreater(blc.get("total_estimated_land_cost_inr", 0), 0)
        self.assertIn("rate_per_acre_formatted", blc)
        self.assertIn("rate_per_gunta_formatted", blc)
        self.assertIn("rate_per_sqm_formatted", blc)

    def test_05_authenticated_garden_land_parcel(self):
        """Verify genuine Muchakhandi Sy 88 parcel returns Survey 88 and Pattanashetti RTC record."""
        plot = self.gis_svc.identify_plot(16.167136, 75.656906)
        self.assertTrue(plot.get("found"))
        self.assertEqual(plot.get("plot_id"), "CAD-BHM-BGK-15-88-XX")
        self.assertEqual(plot.get("survey_number"), "88")
        self.assertIn("Pattanashetti", plot.get("owner_name", ""))

        blc = plot.get("bagalkot_land_cost", {})
        self.assertEqual(blc.get("rate_per_acre"), blc.get("baseline_rate_inr_acre") * blc.get("highway_multiplier"))
        self.assertGreater(blc.get("total_estimated_land_cost_inr", 0), 0)

    def test_06_unlinked_plot_honest_disclosure(self):
        """Verify unlinked coordinates return 'Owner Information Not Available'."""
        plot = self.gis_svc.identify_plot(16.195, 75.72)
        self.assertTrue(plot.get("found"))
        self.assertIn("Owner Information Not Available", plot.get("owner_name", ""))

    # -------------------------------------------------------------------------
    # 3. PDF REPORT GENERATION WITH BAGALKOT MODEL & JOINT KHATEDARS
    # -------------------------------------------------------------------------
    def test_07_pdf_generation_with_bagalkot_land_cost_and_owners(self):
        """Verify PDF export includes Bagalkot land-price model and joint khatedars."""
        plot = self.gis_svc.identify_plot(16.162071, 75.688898)
        pdf_bytes = self.pdf_svc.generate_pdf_report(plot)
        self.assertIsNotNone(pdf_bytes)
        self.assertGreater(len(pdf_bytes), 10000)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))

    def test_08_muchakhandi_5_61_acre_parcel_valuation(self):
        """Verify 5.61-acre formula computes ~₹90.88 Lakhs (not ₹80.41 Crores) AND Muchakhandi click selects genuine Sy 31."""
        direct = self.val_svc.calculate_bagalkot_land_cost(
            land_category="Rainfed Crop Land",
            highway_dist_m=2500.0,
            area_acres=5.61,
            area_sqm=22704.03,
            is_building=False,
            village="Muchakhandi"
        )
        expected_rate_acre = 1800000.0 * 0.90
        expected_total = expected_rate_acre * 5.610
        self.assertEqual(direct.get("rate_per_acre"), expected_rate_acre)
        self.assertEqual(direct.get("rate_per_gunta"), expected_rate_acre / 40.0)
        self.assertAlmostEqual(direct.get("rate_per_sqm"), expected_rate_acre / 4046.8564224, delta=0.5)
        self.assertEqual(direct.get("total_estimated_land_cost_inr"), expected_total)
        self.assertIn("90.88 Lakhs", direct.get("total_estimated_land_cost_formatted"))
        self.assertLess(direct.get("total_estimated_land_cost_inr"), 20000000.0)

        plot = self.gis_svc.identify_plot(16.147569, 75.656947)
        self.assertTrue(plot.get("found"))
        self.assertEqual(plot.get("plot_id"), "CAD-BHM-BGK-15-31-XX")
        self.assertEqual(plot.get("survey_number"), "31")
        self.assertEqual(plot.get("village_name"), "Muchakhandi")
        self.assertFalse(plot.get("is_building"))
        # Different survey parcel in Muchakhandi must NOT leak Survey 88/2's Pattanashetti owner
        self.assertIn("Owner Information Not Available", plot.get("owner_name", ""))

        blc = plot.get("bagalkot_land_cost", {})
        self.assertFalse(blc.get("is_building"))
        self.assertEqual(blc.get("rate_per_acre"), blc.get("baseline_rate_inr_acre") * blc.get("highway_multiplier"))

        pdf_bytes = self.pdf_svc.generate_pdf_report(plot)
        self.assertIsNotNone(pdf_bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))

    def test_09_multi_plot_valuation_consistency(self):
        """Verify dynamic valuation across genuine study area cadastral parcels without hardcoded values."""
        test_plots = [
            (16.162071, 75.688898, "CAD-BHM-BGK-1-102"),
            (16.167136, 75.656906, "CAD-BHM-BGK-15-88-XX"),
            (16.147569, 75.656947, "CAD-BHM-BGK-15-31-XX"),
        ]
        for lat, lon, expected_id in test_plots:
            with self.subTest(plot_id=expected_id):
                p = self.gis_svc.identify_plot(lat, lon)
                self.assertTrue(p.get("found"))
                self.assertEqual(p.get("plot_id"), expected_id)
                blc = p.get("bagalkot_land_cost", {})
                self.assertIsNotNone(blc.get("rate_per_acre"))
                self.assertGreater(blc.get("total_estimated_land_cost_inr"), 0)
                base = blc.get("baseline_rate_inr_acre")
                mult = blc.get("highway_multiplier")
                self.assertEqual(blc.get("rate_per_acre"), base * mult)


if __name__ == "__main__":
    unittest.main()
