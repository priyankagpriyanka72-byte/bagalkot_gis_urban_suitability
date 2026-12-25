import unittest
import json
import os
from app import app
from utilities_service import UtilitiesService
import config

class TestUtilitiesModule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.service = UtilitiesService(config.BASE_DIR)

    def test_utilities_layers_endpoint(self):
        """Verifies /api/utilities/layers lists all 4 infrastructure sectors."""
        resp = self.client.get("/api/utilities/layers")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        layers = data.get("layers", [])
        self.assertGreaterEqual(len(layers), 4)

        layer_ids = [l["layer_id"] for l in layers]
        self.assertIn("water_supply_mains", layer_ids)
        self.assertIn("sewerage_network_ugd", layer_ids)
        self.assertIn("electricity_lines", layer_ids)
        self.assertIn("stormwater_channels", layer_ids)

    def test_water_supply_geojson_endpoint(self):
        """Verifies water supply mains GeoJSON returns authentic assets."""
        resp = self.client.get("/api/utilities/layer/water_supply_mains/geojson")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertEqual(data.get("type"), "FeatureCollection")
        self.assertGreater(len(data.get("features", [])), 0)

        first = data["features"][0]
        self.assertIn("geometry", first)
        self.assertIn("properties", first)
        self.assertIn("name", first["properties"])
        self.assertIn("KUWSDB", first["properties"]["source"])

    def test_plot_utility_proximity_calculation(self):
        """Tests high-precision projected metric distance calculations (EPSG:32643)."""
        # Coordinate near Navanagar center (lat 16.175, lon 75.698)
        lat, lon = 16.175, 75.698
        resp = self.client.get(f"/api/utilities/proximity?lat={lat}&lon={lon}")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)

        for sector in ["water_supply", "underground_drainage", "electricity_grid", "stormwater_drainage"]:
            self.assertIn(sector, data)
            sec = data[sector]
            self.assertIn("distance_m", sec)
            self.assertIn("distance_km", sec)
            self.assertIn("rating", sec)
            self.assertIn("nearest_asset", sec)
            self.assertIn("statutory_caution", sec)
            self.assertIsInstance(sec["distance_m"], (int, float))
            self.assertGreater(sec["distance_m"], 0)
            self.assertIn(sec["rating"], ["Optimal (< 250m)", "Feasible (250m - 1km)", "Major Extension Required (> 1km)"])

    def test_village_utility_coverage_metrics(self):
        """Tests village-level infrastructure coverage and network density analytics."""
        resp = self.client.get("/api/village/Bagalkota/utilities")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)

        self.assertEqual(data.get("village_name"), "Bagalkota")
        self.assertIn("water_network_km", data)
        self.assertIn("ugd_network_km", data)
        self.assertIn("power_lines_km", data)
        self.assertIn("stormwater_density_km_per_sqkm", data)

    def test_utility_geojson_import(self):
        """Tests importing a custom utility GeoJSON line feature."""
        sample_pipe = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {
                        "name": "Extension Feeder 250mm DI",
                        "material": "Ductile Iron",
                        "diameter_mm": 250
                    },
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [[75.68, 16.17], [75.69, 16.18]]
                    }
                }
            ]
        }
        resp = self.client.post("/api/utilities/import", json={
            "layer_id": "custom_water_extension",
            "geojson": sample_pipe,
            "metadata": {"source": "KUWSDB Extension Project 2026"}
        })
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertEqual(data.get("status"), "success")

    def test_utilities_audit_summary_status(self):
        """Verifies audit summary returns PARTIALLY COMPLETE with all 9 mandatory fields."""
        audit = self.service.get_audit_summary()
        self.assertEqual(audit["status"], "PARTIALLY COMPLETE")
        for key in ["data_present", "missing_data", "source_department", "last_updated",
                    "geographic_coverage", "coordinate_reference_system", "geometry_validation_status",
                    "verification_status", "analytical_limitations"]:
            self.assertIn(key, audit, f"Missing required audit field: {key}")

if __name__ == "__main__":
    unittest.main()
