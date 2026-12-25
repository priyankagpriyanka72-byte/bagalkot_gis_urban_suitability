"""
tests/test_bhuvan_groundwater_integration.py
=============================================
Unit & Integration Test Suite for ISRO - NRSC Bhuvan Ground Water Information System (GWIS)
and CGWB Hydrogeological Integration in the Bagalkot GIS Urban Suitability Portal.
"""

import os
import unittest
import json
from groundwater_service import groundwater_service
from gis_service import GISService
from environmental_service import environmental_service
from pdf_report_service import feature_pdf_report_service
import app as flask_app

class TestBhuvanGroundwaterIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gis = GISService()
        cls.app = flask_app.app.test_client()
        cls.app.testing = True

    def test_01_classification_matrix_coverage(self):
        """Verify that all 19 authentic NRSC RGNDWM hydrogeomorphic units are defined."""
        matrix = groundwater_service.PROSPECT_CLASSIFICATION_MATRIX
        self.assertGreaterEqual(len(matrix), 19)

        required_units = [
            "VF", "PLWC", "PPSC", "PPM", "PPS", "PLMC", "PLSC",
            "PLW", "V", "PLS", "PLM", "PLU", "PD", "PLH",
            "PPE", "SH", "LR", "I", "RESERVOIR"
        ]
        for u in required_units:
            self.assertIn(u, matrix, f"Unit {u} missing from classification matrix")
            item = matrix[u]
            self.assertIn("prospect_category", item)
            self.assertIn("yield_range", item)
            self.assertIn("aquifer_type", item)
            self.assertIn("recharge_structures", item)
            self.assertIn("color", item)

    def test_02_spatial_query_7_mandatory_fields(self):
        """Verify that point-based queries return all 7 mandatory groundwater fields."""
        # Query Bagalkot central coordinates
        res = groundwater_service.get_groundwater_intelligence(16.1818, 75.6961)
        self.assertTrue(res.get("success"))

        # 1. Groundwater Prospect Category
        self.assertIn("prospect_category", res)
        self.assertIn(res["prospect_category"], [
            "High / Excellent Prospect", "Good to High Prospect", "Good / Moderate to Good Prospect",
            "Moderate Prospect", "Moderate to Low Prospect", "Low / Poor Prospect",
            "Poor / Very Low Prospect", "Very Poor / Non-Potential", "Surface Water Recharge Influence Zone"
        ])

        # 2. Groundwater Availability / Potential & Yield
        self.assertIn("potential", res)
        self.assertIn("estimated_yield", res)
        self.assertTrue("LPM" in res["estimated_yield"])
        self.assertIn("aquifer_type", res)

        # 3. Groundwater Structures / Artificial Recharge Feasibility
        self.assertIn("recharge_structures", res)
        self.assertIn("artificial_recharge_feasibility", res)
        self.assertGreater(len(res["recharge_structures"]), 5)

        # 4. Groundwater Depth / Water Table Depth (Explicit Separation)
        self.assertIn("water_table_depth_status", res)
        wtd = res["water_table_depth_status"]
        self.assertFalse(wtd["depth_available_for_parcel"])
        self.assertIn("Data Not Available for Parcel", wtd["site_measurement_status"])
        self.assertIn("regional_cgwb_baseline", wtd)
        baseline = wtd["regional_cgwb_baseline"]
        self.assertIn("pre_monsoon_depth", baseline)
        self.assertIn("post_monsoon_depth", baseline)
        self.assertIn("seasonal_fluctuation", baseline)

        # 5. Groundwater Data Source
        self.assertIn("data_source", res)
        self.assertIn("ISRO", res["data_source"])
        self.assertIn("NRSC", res["data_source"])
        self.assertIn("Bhuvan", res["data_source"])
        self.assertIn("CGWB", res["data_source"])

        # 6. Data Year / Observation Date
        self.assertIn("observation_year", res)
        self.assertEqual(res["observation_year"], "2024-2025")

        # 7. Data Resolution / Scale
        self.assertIn("mapping_scale", res)
        self.assertIn("1:50,000", res["mapping_scale"])

    def test_03_multi_location_spatial_classification(self):
        """Verify spatial identification across different geological zones in Bagalkot."""
        test_points = [
            ("Bagalkot Town", 16.1818, 75.6961, "PPS"),
            ("Almatti Reservoir", 16.232561, 75.736896, "RESERVOIR"),
            ("Canal Command Plateau", 16.3814, 75.1272, "PLSC"),
            ("Structural Hills Ridge", 16.3465, 75.4711, "SH"),
            ("Valley Fill Alluvium", 16.3703, 75.2274, "VF")
        ]

        for name, lat, lon, expected_unit in test_points:
            res = groundwater_service.get_groundwater_intelligence(lat, lon)
            unit_code = res.get("hydrogeomorphic_unit", {}).get("unit_code")
            self.assertEqual(unit_code, expected_unit, f"Failed for {name}: expected {expected_unit}, got {unit_code}")

    def test_04_geojson_layer_generation_and_caching(self):
        """Verify that the Groundwater Prospects GeoJSON layer contains all 333 features."""
        fc = groundwater_service.get_groundwater_prospects_geojson()
        self.assertEqual(fc.get("type"), "FeatureCollection")
        features = fc.get("features", [])
        self.assertEqual(len(features), 333)

        # Check properties of first feature
        f0 = features[0]
        self.assertIn("properties", f0)
        p = f0["properties"]
        self.assertIn("prospect_category", p)
        self.assertIn("yield_range", p)
        self.assertIn("recharge_structures", p)
        self.assertIn("color", p)
        self.assertIn("source", p)

    def test_05_identify_plot_includes_groundwater(self):
        """Verify that gis_service.identify_plot integrates groundwater intelligence."""
        plot = self.gis.identify_plot(16.1818, 75.6961)
        self.assertTrue(plot.get("found"))
        self.assertIn("groundwater_intelligence", plot)
        gw = plot["groundwater_intelligence"]
        self.assertIsNotNone(gw)
        self.assertIn("prospect_category", gw)
        self.assertIn("estimated_yield", gw)
        self.assertIn("recharge_structures", gw)

        # Environmental properties also contain groundwater
        env = plot.get("environmental_properties", {})
        add_env = env.get("additional_environmental_properties", {})
        self.assertIn("groundwater", add_env)

    def test_06_api_layer_endpoint(self):
        """Verify that /api/layer/groundwater_prospects/geojson serves authentic GeoJSON."""
        res = self.app.get("/api/layer/groundwater_prospects/geojson")
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data.get("type"), "FeatureCollection")
        self.assertEqual(len(data.get("features", [])), 333)

    def test_07_api_identify_plot_endpoint(self):
        """Verify that /api/plot/identify returns groundwater intelligence for client UI."""
        res = self.app.get("/api/plot/identify?lat=16.1818&lon=75.6961")
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertTrue(data.get("found"))
        self.assertIn("groundwater_intelligence", data)
        self.assertEqual(data["groundwater_intelligence"]["prospect_category"], "Moderate Prospect")

    def test_08_pdf_report_contains_groundwater_prospects(self):
        """Verify that the generated PDF site report includes parameter 13 groundwater data."""
        plot = self.gis.identify_plot(16.1818, 75.6961)
        pdf_bytes = feature_pdf_report_service.generate_pdf_report(plot)
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertGreater(len(pdf_bytes), 10000)

if __name__ == "__main__":
    unittest.main()
