import unittest
import json
import os
from app import app
from hydrodynamic_service import HydrodynamicFloodService
import config

class TestHydrodynamicFloodModule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.service = HydrodynamicFloodService(config.BASE_DIR)

    def test_original_flood_map_shapefile_preserved(self):
        """Verifies that the original FLOOD_MAP.shp dataset is preserved and accessible."""
        path1 = os.path.join(config.DATA_DIR, "flood_risk_map", "FLOOD_MAP.shp")
        path2 = os.path.join(config.DATA_DIR, "flood_map", "FLOOD_MAP.shp")
        self.assertTrue(os.path.exists(path1) or os.path.exists(path2), "Original FLOOD_MAP.shp must be preserved")

    def test_hec_ras_checklist_endpoint(self):
        """Verifies HEC-RAS 2D engineering checklist returns all 7 required components."""
        resp = self.client.get("/api/flood/checklist")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertIn("checklist_items", data)
        self.assertIn("river_basin", data)
        self.assertIn("design_peak_discharge", data)
        self.assertIn("model_readiness", data)
        self.assertGreaterEqual(len(data["checklist_items"]), 7)

        params = [it["parameter"] for it in data["checklist_items"]]
        self.assertIn("Digital Elevation Model (DEM)", params)
        self.assertIn("River Bathymetry & Cross-Sections", params)
        self.assertIn("Hydrologic Inflow Hydrographs", params)
        self.assertIn("Downstream Almatti Reservoir Stage Boundary", params)

    def test_flood_scenarios_listing_and_geojson(self):
        """Verifies 10-year, 25-year, and 50-year hydrodynamic flood scenarios."""
        resp = self.client.get("/api/flood/scenarios")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        scenarios = data.get("scenarios", [])
        self.assertGreaterEqual(len(scenarios), 3)

        s_ids = [s["scenario_id"] for s in scenarios]
        self.assertIn("flood_10yr", s_ids)
        self.assertIn("flood_25yr", s_ids)
        self.assertIn("flood_50yr", s_ids)

        # Test GeoJSON for 50-year scenario
        resp50 = self.client.get("/api/flood/scenario/flood_50yr/geojson")
        self.assertEqual(resp50.status_code, 200)
        data50 = json.loads(resp50.data)
        self.assertEqual(data50.get("type"), "FeatureCollection")
        self.assertGreater(len(data50.get("features", [])), 0)

    def test_plot_flood_risk_evaluation(self):
        """Tests point flood risk evaluation for depth, velocity, and hazard class."""
        # Coordinate inside Ghataprabha river reach / Almatti backwater (lat 16.20, lon 75.70)
        lat, lon = 16.20, 75.70
        resp = self.client.get(f"/api/flood/evaluate?lat={lat}&lon={lon}")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)

        self.assertIn("is_inundated", data)
        self.assertIn("highest_scenario", data)
        self.assertIn("flood_depth_estimate_m", data)
        self.assertIn("flood_velocity_estimate_mps", data)
        self.assertIn("hazard_class", data)
        self.assertIn("hazard_description", data)
        self.assertIn("civil_foundation_requirement", data)
        self.assertTrue(data.get("is_inundated"))
        self.assertIn(data["hazard_class"], ["Low Hazard", "Moderate Hazard", "High Hazard", "Extreme Hazard"])

    def test_plot_flood_evaluation_outside_floodplain(self):
        """Tests point flood evaluation for an elevated safe site."""
        # Safe coordinate high in Vidyagiri (lat 16.15, lon 75.68)
        lat, lon = 16.15, 75.68
        resp = self.client.get(f"/api/flood/evaluate?lat={lat}&lon={lon}")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertFalse(data.get("is_inundated"))
        self.assertEqual(data.get("hazard_class"), "None / Safe")
        self.assertFalse(data.get("almatti_backwater_influence"))

    def test_flood_scenario_import(self):
        """Tests importing a custom flood scenario GeoJSON polygon."""
        sample_poly = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {
                        "depth_max_m": 1.2,
                        "velocity_avg_mps": 0.5
                    },
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [[[75.69, 16.19], [75.71, 16.19], [75.71, 16.20], [75.69, 16.20], [75.69, 16.19]]]
                    }
                }
            ]
        }
        resp = self.client.post("/api/flood/import", json={
            "scenario_id": "flood_10yr",
            "geojson": sample_poly,
            "metadata": {"modeling_software": "HEC-RAS 2D v6.3.1"}
        })
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertEqual(data.get("status"), "success")

    def test_flood_audit_summary_status(self):
        """Verifies audit summary returns PARTIALLY COMPLETE with all 9 mandatory fields."""
        audit = self.service.get_audit_summary()
        self.assertEqual(audit["status"], "PARTIALLY COMPLETE")
        for key in ["data_present", "missing_data", "source_department", "last_updated",
                    "geographic_coverage", "coordinate_reference_system", "geometry_validation_status",
                    "verification_status", "analytical_limitations"]:
            self.assertIn(key, audit, f"Missing required audit field: {key}")

if __name__ == "__main__":
    unittest.main()
