import os
import sys
import unittest
import json

# Add parent directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from app import app
from gis_service import GISService

class TestBagalkotGISPortal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.gis = GISService()

    def test_01_health_endpoint(self):
        """Tests /api/health endpoint returns 200 and healthy status."""
        resp = self.client.get("/api/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "healthy")
        self.assertIn("primary_data_paths", data)
        self.assertGreater(data["total_compatible_layers"], 0)

    def test_02_index_html(self):
        """Tests that the main Leaflet map page renders correctly."""
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn("Bagalkot GIS Urban Suitability", html)
        self.assertIn("leaflet", html.lower())
        self.assertIn("Layer Manager", html)

    def test_03_inventory_endpoint(self):
        """Tests /api/inventory returns full catalog and data health audit."""
        resp = self.client.get("/api/inventory")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("compatible_layers", data)
        self.assertIn("missing_data_report", data)
        self.assertGreater(len(data["compatible_layers"]), 5)

        # Verify layer structure
        for layer in data["compatible_layers"]:
            self.assertIn("id", layer)
            self.assertIn("name", layer)
            self.assertIn("category", layer)
            self.assertIn("filename", layer)
            self.assertIn("crs_name", layer)
            self.assertIn("capabilities", layer)

    def test_04_taluks_geojson_and_crs(self):
        """Tests Bagalkot Taluks GeoJSON generation and UTM Zone 43N to WGS84 transformation."""
        resp = self.client.get("/api/layer/bagalkot_taluks/geojson")
        self.assertEqual(resp.status_code, 200)
        gj = resp.get_json()
        self.assertEqual(gj["type"], "FeatureCollection")
        self.assertEqual(len(gj["features"]), 3)

        # Check Mudhol, Bagalkote, Badami
        taluks = [f["properties"].get("KGISTalukN") for f in gj["features"]]
        self.assertIn("Bagalkote", taluks)
        self.assertIn("Mudhol", taluks)
        self.assertIn("Badami", taluks)

        # Check coordinates are in WGS84 [75.x, 16.x]
        coords = gj["features"][0]["geometry"]["coordinates"]
        while isinstance(coords[0], list):
            coords = coords[0]
        lon, lat = coords[0], coords[1]
        self.assertTrue(74.5 <= lon <= 76.5, f"Lon {lon} out of Bagalkot range")
        self.assertTrue(15.5 <= lat <= 17.0, f"Lat {lat} out of Bagalkot range")

    def test_05_villages_geojson_and_bhoomi(self):
        """Tests 77 Study Area Villages GeoJSON and Bhoomi linkage attributes."""
        resp = self.client.get("/api/layer/study_area_villages/geojson")
        self.assertEqual(resp.status_code, 200)
        gj = resp.get_json()
        self.assertEqual(len(gj["features"]), 77)

        # Verify village attributes
        sample_props = gj["features"][0]["properties"]
        self.assertIn("KGISVill_2", sample_props) # Village name
        self.assertIn("BhoomiVill", sample_props) # Bhoomi linkage code
        self.assertIn("_village_name", sample_props)

    def test_06_urban_affordability_and_costs(self):
        """Tests Urban Affordability Map and strict cost valuation handling."""
        resp = self.client.get("/api/layer/urban_affordability_final/geojson?limit=20")
        self.assertEqual(resp.status_code, 200)
        gj = resp.get_json()
        self.assertGreater(len(gj["features"]), 0)

        sample = gj["features"][0]["properties"]
        self.assertIn("COST1", sample)
        self.assertIn("COST2", sample)
        self.assertIn("TC", sample)
        # Verify TC = COST1 + COST2
        self.assertAlmostEqual(sample["TC"], sample["COST1"] + sample["COST2"])

        # Check cost audit properties
        audit = sample.get("_cost_audit")
        self.assertIsNotNone(audit)
        self.assertTrue(audit["is_source_value"])
        self.assertFalse(audit["is_calculated_estimate"])
        self.assertIn("missing_attributes", audit)
        self.assertIn("unit_rate_per_sqm", audit["missing_attributes"])

    def test_07_agricultural_analysis_endpoint(self):
        """Tests /api/agricultural-analysis returns verified category counts."""
        resp = self.client.get("/api/agricultural-analysis")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("categories", data)

        cat_names = [c["category"] for c in data["categories"]]
        self.assertIn("Agricultural Land", cat_names)
        self.assertIn("Built-up Land", cat_names)
        self.assertIn("Vacant / Wasteland", cat_names)
        self.assertIn("Water Bodies & Wetlands", cat_names)

        # Find Agricultural Land
        agri = next(c for c in data["categories"] if c["category"] == "Agricultural Land")
        self.assertEqual(agri["feature_count"], 9966)
        self.assertAlmostEqual(agri["percentage"], 21.8, places=1)

    def test_08_cost_analysis_endpoint(self):
        """Tests /api/cost-analysis returns transparent zonal audit."""
        resp = self.client.get("/api/cost-analysis")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("zones", data)
        self.assertEqual(len(data["zones"]), 4)

        zone1 = next(z for z in data["zones"] if z["zone"] == "Zone 1")
        self.assertEqual(zone1["cost1"], 4000000.0)
        self.assertEqual(zone1["cost2"], 3400000.0)
        self.assertEqual(zone1["total_cost"], 7400000.0)

        health = data["data_health_and_missing_attributes"]
        self.assertFalse(health["unit_rate_present"])
        self.assertFalse(health["guidance_value_present"])
        self.assertIn("prerequisites_for_reliable_estimate", health)

    def test_09_everest_polyconic_crs_transform(self):
        """Tests conversion of Everest Bangladesh Polyconic layers (SLOPEMAP) to EPSG:4326."""
        resp = self.client.get("/api/layer/slope_map/geojson?limit=10")
        self.assertEqual(resp.status_code, 200)
        gj = resp.get_json()
        self.assertGreater(len(gj["features"]), 0)

        coords = gj["features"][0]["geometry"]["coordinates"]
        while isinstance(coords[0], list):
            coords = coords[0]
        lon, lat = coords[0], coords[1]
        self.assertTrue(74.5 <= lon <= 76.5, f"Transformed Lon {lon} out of Bagalkot bounds")
        self.assertTrue(15.5 <= lat <= 17.0, f"Transformed Lat {lat} out of Bagalkot bounds")

    def test_10_not_for_sale_classification(self):
        """Verifies that all features explicitly state NOT_FOR_SALE in classification."""
        resp = self.client.get("/api/layer/lulc_map/geojson?category=crop&limit=10")
        self.assertEqual(resp.status_code, 200)
        gj = resp.get_json()
        self.assertGreater(len(gj["features"]), 0)
        for f in gj["features"]:
            self.assertIn("_market_availability", f["properties"])
            self.assertIn("NOT_FOR_SALE", f["properties"]["_market_availability"])

    def test_11_fixed_layers_boundary_and_waterbody(self):
        """Tests that study_area_boundary and waterbody_proximity load successfully from corrected paths."""
        resp_b = self.client.get("/api/layer/study_area_boundary/geojson")
        self.assertEqual(resp_b.status_code, 200)
        gj_b = resp_b.get_json()
        self.assertGreater(len(gj_b["features"]), 0)

        resp_w = self.client.get("/api/layer/waterbody_proximity/geojson")
        self.assertEqual(resp_w.status_code, 200)
        gj_w = resp_w.get_json()
        self.assertGreater(len(gj_w["features"]), 0)

    def test_12_subwatersheds_and_rainfall(self):
        """Tests that subwatersheds layer contains units with rainfall attributes."""
        resp = self.client.get("/api/layer/subwatersheds/geojson")
        self.assertEqual(resp.status_code, 200)
        gj = resp.get_json()
        self.assertGreaterEqual(len(gj["features"]), 5)
        for f in gj["features"]:
            p = f["properties"]
            self.assertIn("Rainfallav", p)
            self.assertGreater(p["Rainfallav"], 500)

    def test_13_crs_geometry_audit_endpoint(self):
        """Tests /api/crs-geometry-audit reports validated status for all GIS layers."""
        resp = self.client.get("/api/crs-geometry-audit")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "ALL_LAYERS_VALIDATED")
        self.assertGreaterEqual(data["total_audited_layers"], 17)
        for layer in data["layers"]:
            self.assertEqual(layer["target_crs"], "EPSG:4326 (WGS 84)")
            self.assertIn("VALIDATED", layer["geometry_health"])

    def test_14_area_search_endpoint(self):
        """Tests /api/search endpoint with village names, taluks, and Bhoomi codes."""
        # Search by village name
        resp = self.client.get("/api/search?q=Bambalawada")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertGreater(data["count"], 0)
        self.assertEqual(data["results"][0]["name"], "Bambalawada")
        self.assertIn("lat", data["results"][0])
        self.assertIn("lon", data["results"][0])

        # Search by taluk
        resp_taluk = self.client.get("/api/search?q=Mudhol")
        self.assertEqual(resp_taluk.status_code, 200)
        data_t = resp_taluk.get_json()
        self.assertGreater(data_t["count"], 0)

        # Search by Bhoomi code
        resp_bhoomi = self.client.get("/api/search?q=2955505433597220")
        self.assertEqual(resp_bhoomi.status_code, 200)
        data_b = resp_bhoomi.get_json()
        self.assertGreater(data_b["count"], 0)

    def test_15_suitability_summary_endpoint(self):
        """Tests /api/suitability-summary returns verified AHP classes and documented weights."""
        resp = self.client.get("/api/suitability-summary")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("criteria_weights", data)
        self.assertIn("suitability_classes", data)
        self.assertIn("verified_results_vs_assumptions", data)

        # Verify AHP weight averages (4.0, 3.0, 2.2, 0.0)
        ahp_scores = [c["ahp_weight_avg"] for c in data["suitability_classes"]]
        self.assertIn(4.0, ahp_scores)
        self.assertIn(3.0, ahp_scores)
        self.assertIn(2.2, ahp_scores)
        self.assertIn(0.0, ahp_scores)

        # Verify criteria weights sum to 100%
        total_weight = sum(cw["weight_percent"] for cw in data["criteria_weights"])
        self.assertEqual(total_weight, 100)

    def test_16_land_availability_endpoint(self):
        """Tests /api/land-availability distinguishes physical availability from statutory rules."""
        resp = self.client.get("/api/land-availability")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("market_status", data)
        self.assertIn("NOT_FOR_SALE", data["market_status"])
        self.assertIn("categories", data)

        cat_names = [c["category"] for c in data["categories"]]
        self.assertTrue(any("Agricultural" in c for c in cat_names))
        self.assertTrue(any("Vacant" in c for c in cat_names))
        self.assertTrue(any("Water" in c for c in cat_names))

    def test_17_evaluate_location_endpoint(self):
        """Tests /api/evaluate-location point query returns containing administrative and zonal info."""
        # Query Bagalkot central coordinates
        resp = self.client.get("/api/evaluate-location?lat=16.1817&lon=75.6958")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["administrative"]["taluk"], "Bagalkote")
        self.assertEqual(data["urban_development_zone"]["zone"], "Urban Zone 2")
        self.assertEqual(data["urban_development_zone"]["total_cost"], 7200000.0)
        self.assertIn("NOT_FOR_SALE", data["land_availability"]["market_listing"])
        self.assertIn("data_health_and_assumptions", data)

        # Query Zone 1 centroid coordinates
        resp_z1 = self.client.get("/api/evaluate-location?lat=16.02397&lon=75.51871")
        self.assertEqual(resp_z1.status_code, 200)
        data_z1 = resp_z1.get_json()
        self.assertEqual(data_z1["urban_development_zone"]["zone"], "Urban Zone 1")
        self.assertEqual(data_z1["urban_development_zone"]["total_cost"], 7400000.0)
        self.assertEqual(data_z1["urban_suitability"]["suitability_score"], 4.0)

if __name__ == "__main__":
    unittest.main()
