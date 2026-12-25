import unittest
import json
from app import app
from gis_service import GISService

class TestSearchBarReplacement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.gis = GISService()

    def test_search_endpoint_village_name(self):
        """Verifies village name search returns authentic village boundary data."""
        resp = self.client.get("/api/search?q=Bagalkota")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertTrue(data.get("found"))
        results = data.get("results", [])
        self.assertGreater(len(results), 0)
        v_res = next((r for r in results if r.get("is_village") and "Bagalkot" in r["name"]), None)
        self.assertIsNotNone(v_res, "Bagalkota village not found in search results")
        self.assertTrue(16.0 <= v_res["lat"] <= 16.5)
        self.assertTrue(75.5 <= v_res["lon"] <= 76.0)

    def test_search_endpoint_plot_id(self):
        """Verifies Plot ID search matches authentic LULC feature."""
        # Test full plot id
        resp = self.client.get("/api/search?q=PL-LULC-35686")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertTrue(data.get("found"))
        plot_res = next((r for r in data.get("results", []) if r.get("is_plot")), None)
        self.assertIsNotNone(plot_res, "Plot PL-LULC-35686 not found")
        self.assertEqual(plot_res["object_id"], 35686)
        self.assertEqual(plot_res["plot_id"], "PL-LULC-35686")

        # Test searching by number
        resp2 = self.client.get("/api/search?q=35686")
        self.assertEqual(resp2.status_code, 200)
        data2 = json.loads(resp2.data)
        plot_res2 = next((r for r in data2.get("results", []) if r.get("is_plot")), None)
        self.assertIsNotNone(plot_res2, "Plot 35686 not found by number")
        self.assertEqual(plot_res2["object_id"], 35686)

    def test_search_endpoint_survey_number(self):
        """Verifies Survey Number search against verified cadastral parcels."""
        resp = self.client.get("/api/search?q=102")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertTrue(data.get("found"))
        sy_res = next((r for r in data.get("results", []) if r.get("is_cadastral") and r.get("survey_no") == "102"), None)
        self.assertIsNotNone(sy_res, "Survey No. 102 not found in search results")
        self.assertEqual(sy_res["village"], "Bagalkota")

        # Test searching with 'Sy' prefix
        resp2 = self.client.get("/api/search?q=Sy+102")
        self.assertEqual(resp2.status_code, 200)
        data2 = json.loads(resp2.data)
        sy_res2 = next((r for r in data2.get("results", []) if r.get("is_cadastral")), None)
        self.assertIsNotNone(sy_res2, "Sy 102 prefix search not found")

    def test_search_endpoint_coordinates(self):
        """Verifies geographic coordinates search parsing."""
        resp = self.client.get("/api/search?q=16.1817,+75.6958")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertTrue(data.get("found"))
        coord_res = next((r for r in data.get("results", []) if r.get("type") == "Geographic Coordinates"), None)
        self.assertIsNotNone(coord_res, "Coordinates not parsed")
        self.assertAlmostEqual(coord_res["lat"], 16.1817, places=3)
        self.assertAlmostEqual(coord_res["lon"], 75.6958, places=3)

    def test_search_endpoint_location_name(self):
        """Verifies location / landmark search (e.g. Mudhol, Badami)."""
        resp = self.client.get("/api/search?q=Mudhol")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertTrue(data.get("found"))
        res = next((r for r in data.get("results", []) if "Mudhol" in r["name"]), None)
        self.assertIsNotNone(res, "Mudhol not found")

    def test_search_endpoint_no_match(self):
        """Verifies no results return found=False and empty list without hallucination."""
        resp = self.client.get("/api/search?q=random_nonexistent_xyz999")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertFalse(data.get("found"))
        self.assertEqual(len(data.get("results", [])), 0)

    def test_html_search_bar_structure(self):
        """Verifies index.html has the new map search bar and removed urban-zones-toolbar."""
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        html = resp.data.decode("utf-8")

        # Top search bar container exists
        self.assertIn('id="map-search-container"', html)
        self.assertIn('id="map-search-bar"', html)
        self.assertIn('id="map-search-input"', html)
        self.assertIn('placeholder="Search village, plot, survey number or location..."', html)
        self.assertIn('id="map-search-clear-btn"', html)
        self.assertIn('id="map-search-submit-btn"', html)
        self.assertIn('id="map-search-autocomplete"', html)

        # Top urban-zones-toolbar is removed
        self.assertNotIn('id="urban-zones-toolbar"', html)

        # Bhoomi Maps remains accessible in header nav and map tools
        self.assertIn('id="btn-bhoomi-nav"', html)
        self.assertIn('id="bhoomi-quick-tool"', html)

    def test_layer_manager_zones_preserved(self):
        """Verifies Urban Zones 1-4 remain fully available and independently controllable in Layer Manager."""
        zones = ["urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4"]
        for zid in zones:
            resp = self.client.get(f"/api/layer/{zid}/geojson")
            self.assertEqual(resp.status_code, 200)
            data = json.loads(resp.data)
            self.assertEqual(data.get("type"), "FeatureCollection")
            self.assertGreater(len(data.get("features", [])), 0)

if __name__ == "__main__":
    unittest.main()
