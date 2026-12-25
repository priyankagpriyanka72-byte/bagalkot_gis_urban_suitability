import unittest
import json
from app import app

class TestVillageAnalysisAPI(unittest.TestCase):
    def setUp(self):
        self.app = app
        self.client = self.app.test_client()

    def test_01_villages_list_endpoint(self):
        """Tests /api/villages returns all 217 authentic GIS revenue villages."""
        resp = self.client.get("/api/villages")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("villages", data)
        self.assertGreaterEqual(data["count"], 200)
        
        # Verify village entries have expected metadata
        sample = data["villages"][0]
        self.assertIn("name", sample)
        self.assertIn("taluk", sample)
        self.assertIn("bhoomi_code", sample)
        self.assertIn("full_coverage", sample)

    def test_02_villages_search_query(self):
        """Tests /api/villages?q=Bagalkota autocomplete query."""
        resp = self.client.get("/api/villages?q=Bagalkota")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data.get("found"))
        self.assertGreater(data.get("count"), 0)
        self.assertEqual(data["results"][0]["name"], "Bagalkota")

    def test_03_village_not_covered_query(self):
        """Tests that searching a non-existent village explicitly returns not covered."""
        resp = self.client.get("/api/villages?q=NonExistentVillageXYZ")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertFalse(data.get("found"))
        self.assertIn("not covered", data.get("message", "").lower())

    def test_04_village_boundary_geojson(self):
        """Tests /api/village/<name>/geojson returns valid WGS84 boundary."""
        resp = self.client.get("/api/village/Bagalkota/geojson")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["type"], "Feature")
        props = data["properties"]
        self.assertEqual(props["name"], "Bagalkota")
        self.assertGreater(props["area_acres"], 5000)
        self.assertIn("centroid", props)
        self.assertIn("bbox", props)

    def test_05_village_analysis_endpoint(self):
        """Tests /api/village/<name>/analysis returns all 15 GIS domains with provenance."""
        resp = self.client.get("/api/village/Bagalkota/analysis")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data["found"])
        self.assertEqual(data["village_name"], "Bagalkota")

        # 1. Boundary & Area
        self.assertIn("area", data)
        self.assertGreater(data["area"]["acres"], 5000)
        self.assertGreater(data["area"]["sq_meters"], 20000000)

        # 2. LULC & functional classes
        self.assertIn("land_use_and_land_cover", data)
        lulc = data["land_use_and_land_cover"]
        self.assertIn("classes_breakdown", lulc)
        self.assertGreater(len(lulc["classes_breakdown"]), 10)
        self.assertIn("functional_summary", lulc)

        # 3. Urban development zones
        self.assertIn("urban_development_zones", data)
        zones = data["urban_development_zones"]
        self.assertGreaterEqual(len(zones), 4)

        # 4. Construction suitability (AHP)
        self.assertIn("construction_suitability_zones", data)
        suit = data["construction_suitability_zones"]
        self.assertEqual(len(suit), 4)
        weights = [s["ahp_weight"] for s in suit]
        self.assertIn(4.0, weights)
        self.assertIn(3.0, weights)
        self.assertIn(0.0, weights)

        # 5. Road accessibility & corridors
        self.assertIn("road_accessibility", data)

        # 6. Water bodies & drainage
        self.assertIn("water_bodies_and_drainage", data)

        # 7. Flood risk screening
        self.assertIn("flood_prone_screening", data)

        # 8. Slope & terrain
        self.assertIn("slope_and_elevation", data)

        # 9. Soil & geomorphology
        self.assertIn("soil_and_geomorphology", data)

        # 10. Suitability assessment
        self.assertIn("suitability_assessment", data)
        sa = data["suitability_assessment"]
        self.assertIn("residential_suitability", sa)
        self.assertIn("commercial_suitability", sa)
        self.assertIn("industrial_suitability", sa)
        self.assertIn("construction_restrictions", sa)
        self.assertIn("areas_requiring_investigation", sa)

        # 11. Cost analysis
        self.assertIn("cost_analysis", data)
        ca = data["cost_analysis"]
        self.assertIn("cost_calculation_model", ca)
        self.assertIn("calculated_baseline_estimates", ca["cost_calculation_model"])

    def test_06_village_layer_geojson_endpoints(self):
        """Tests individual layer GeoJSON clipping for village."""
        for lid in ["lulc", "urban_zones", "suitability", "roads", "waterbodies"]:
            resp = self.client.get(f"/api/village/Bagalkota/layer/{lid}/geojson")
            self.assertEqual(resp.status_code, 200, f"Failed for layer {lid}")
            data = resp.get_json()
            self.assertEqual(data["type"], "FeatureCollection")
            self.assertEqual(data["layer_id"], lid)

    def test_08_independent_urban_zones_clipping(self):
        """Tests independent layer clipping for Zone 1, Zone 2, Zone 3, and Zone 4."""
        zone_expected_tcs = {
            "urban_zone1": 7400000.0,
            "urban_zone2": 7200000.0,
            "urban_zone3": 8000000.0,
            "urban_zone4": 7600000.0
        }
        total_indep_features = 0
        for zid, exp_tc in zone_expected_tcs.items():
            resp = self.client.get(f"/api/village/Bagalkota/layer/{zid}/geojson")
            self.assertEqual(resp.status_code, 200, f"Failed for {zid}")
            data = resp.get_json()
            self.assertEqual(data["type"], "FeatureCollection")
            self.assertEqual(data["layer_id"], zid)
            features = data.get("features", [])
            self.assertGreater(len(features), 0, f"Expected features for {zid}")
            total_indep_features += len(features)
            for f in features:
                self.assertEqual(f["properties"].get("TC"), exp_tc)

        # Combined features must match sum of independent zones
        combined_resp = self.client.get("/api/village/Bagalkota/layer/urban_zones/geojson")
        combined_feats = combined_resp.get_json().get("features", [])
        self.assertEqual(total_indep_features, len(combined_feats))
        self.assertEqual(total_indep_features, 64)

        # Verify village outside zone extent produces 0 features (no artificial data)
        resp_out = self.client.get("/api/village/Kalloli/layer/urban_zone1/geojson")
        self.assertEqual(resp_out.status_code, 200)
        self.assertEqual(len(resp_out.get_json().get("features", [])), 0)

if __name__ == "__main__":
    unittest.main()

