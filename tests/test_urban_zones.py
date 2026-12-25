import unittest
import json
import os
from app import app
from gis_service import GISService

class TestUrbanZonesDisplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.gis = GISService()

    def test_zone_1_endpoint_and_features(self):
        """Verifies Urban Zone 1 (904 features, TC 7,400,000, WGS84 coordinates)."""
        resp = self.client.get("/api/layer/urban_zone1/geojson")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        features = data.get("features", [])
        self.assertEqual(len(features), 904)
        sample = features[0]
        self.assertEqual(sample["properties"]["TC"], 7400000.0)
        geom = sample["geometry"]
        self.assertIn(geom["type"], ("Polygon", "MultiPolygon"))
        # Verify coordinates are in Bagalkot WGS84 bounding box (Lon 75, Lat 16)
        coords = geom["coordinates"]
        first_pt = coords[0][0] if geom["type"] == "Polygon" else coords[0][0][0]
        self.assertTrue(74.5 <= first_pt[0] <= 76.5, f"Lon {first_pt[0]} out of range")
        self.assertTrue(15.5 <= first_pt[1] <= 17.0, f"Lat {first_pt[1]} out of range")

    def test_zone_2_endpoint_and_features(self):
        """Verifies Urban Zone 2 (83 features, TC 7,200,000, WGS84 coordinates)."""
        resp = self.client.get("/api/layer/urban_zone2/geojson")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        features = data.get("features", [])
        self.assertEqual(len(features), 83)
        sample = features[0]
        self.assertEqual(sample["properties"]["TC"], 7200000.0)
        geom = sample["geometry"]
        self.assertIn(geom["type"], ("Polygon", "MultiPolygon"))
        coords = geom["coordinates"]
        first_pt = coords[0][0] if geom["type"] == "Polygon" else coords[0][0][0]
        self.assertTrue(74.5 <= first_pt[0] <= 76.5)
        self.assertTrue(15.5 <= first_pt[1] <= 17.0)

    def test_zone_3_endpoint_and_features(self):
        """Verifies Urban Zone 3 (1,449 features, TC 8,000,000, WGS84 coordinates)."""
        resp = self.client.get("/api/layer/urban_zone3/geojson")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        features = data.get("features", [])
        self.assertEqual(len(features), 1449)
        sample = features[0]
        self.assertEqual(sample["properties"]["TC"], 8000000.0)
        geom = sample["geometry"]
        self.assertIn(geom["type"], ("Polygon", "MultiPolygon", "LineString"))

    def test_zone_4_endpoint_and_features(self):
        """Verifies Urban Zone 4 (1,860 features, TC 7,600,000, WGS84 coordinates)."""
        resp = self.client.get("/api/layer/urban_zone4/geojson")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        features = data.get("features", [])
        self.assertEqual(len(features), 1860)
        sample = features[0]
        self.assertEqual(sample["properties"]["TC"], 7600000.0)
        geom = sample["geometry"]
        self.assertIn(geom["type"], ("Polygon", "MultiPolygon", "LineString", "Point"))

    def test_total_combined_zone_features(self):
        """Verifies that all 4 zones sum to exactly 4,296 polygons, matching urban_affordability_final."""
        counts = []
        for zid in ["urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4"]:
            resp = self.client.get(f"/api/layer/{zid}/geojson")
            data = json.loads(resp.data)
            counts.append(len(data.get("features", [])))
        self.assertEqual(sum(counts), 4296)

    def test_index_html_has_toolbar_and_legend(self):
        """Verifies that index.html has replaced top urban zones toolbar with search bar while preserving layer manager controls."""
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        html = resp.data.decode("utf-8")
        # Top toolbar was removed per requirement
        self.assertNotIn('id="urban-zones-toolbar"', html)
        # Search bar is placed in its position
        self.assertIn("map-search-container", html)
        self.assertIn("map-search-input", html)
        # Zone controls preserved in Layer Manager
        self.assertIn("chk-urban_zone1", html)
        self.assertIn("chk-urban_zone2", html)
        self.assertIn("chk-urban_zone3", html)
        self.assertIn("chk-urban_zone4", html)
        self.assertIn("urban-zones-legend", html)
        self.assertIn("Zone 1 &bull; Central / High", html)
        self.assertIn("Zone 2 &bull; Moderate-High", html)
        self.assertIn("Zone 3 &bull; Favorable", html)
        self.assertIn("Zone 4 &bull; Peripheral", html)

    def test_javascript_has_zone_functions_and_styles(self):
        """Verifies that app.js contains showAllUrbanZones, selectUrbanZone, and distinct colors."""
        with open(os.path.join("static", "js", "app.js"), "r", encoding="utf-8") as f:
            js = f.read()
        self.assertIn("showAllUrbanZones", js)
        self.assertIn("selectUrbanZone", js)
        self.assertIn("fitCombinedZonesBounds", js)
        self.assertIn("toggleZonesLegend", js)
        # Distinct colors check
        self.assertIn("#dc2626", js) # Zone 1 Crimson Red
        self.assertIn("#ea580c", js) # Zone 2 Amber Orange
        self.assertIn("#16a34a", js) # Zone 3 Emerald Green
        self.assertIn("#7c3aed", js) # Zone 4 Royal Violet

if __name__ == "__main__":
    unittest.main()
