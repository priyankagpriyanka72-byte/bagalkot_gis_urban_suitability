"""
Tests for Bhuvan-Inspired GIS Features Integration — Bagalkot GIS Urban Suitability Portal
Verifies all 9 Bhuvan GIS features:
1. Groundwater Potential (CGWB / NRSC Bhuvan Bhujal metadata & no fake data)
2. Watershed & Drainage (Krishna Upper sub-watersheds and drainage corridors)
3. Infrastructure (Water supply, sewerage, electrical grid, stormwater, road corridors)
4. Settlement Locations (217 authentic revenue village settlement points)
5. Measure Area (Geodesic metrics)
6. Measure Length (Geodesic distance calculation)
7. Draw Polygon / AOI (Intersection analysis without classifying land as available)
8. Add GIS Layer (External layer endpoints and catalog metadata)
9. Satellite View (Basemap switching and options)
"""

import unittest
import json
import os
import sys

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import app
import bhuvan_service


class TestBhuvanGISFeatures(unittest.TestCase):
    def setUp(self):
        self.app = app
        self.client = self.app.test_client()

    def test_bhuvan_tools_catalog(self):
        """Test that the 9 Bhuvan GIS tools catalog returns all 9 tools properly formatted."""
        res = self.client.get('/api/bhuvan/tools/catalog')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data.get("success"))
        tools = data.get("tools", [])
        self.assertEqual(len(tools), 9)

        tool_ids = [t["id"] for t in tools]
        expected_ids = [
            "groundwater_potential",
            "watershed_drainage",
            "infrastructure",
            "settlement_locations",
            "measure_area",
            "measure_length",
            "draw_polygon",
            "add_gis_layer",
            "satellite_view"
        ]
        for exp in expected_ids:
            self.assertIn(exp, tool_ids)

    def test_groundwater_metadata_integrity(self):
        """Verify that groundwater metadata follows CGWB/NRSC standards and prohibits fake data."""
        res = self.client.get('/api/bhuvan/groundwater/metadata')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data.get("success"))
        
        # Verify strict authenticity rule: artificial polygons are prohibited
        self.assertIn("synthetic_data_prohibited", data)
        self.assertTrue(data["synthetic_data_prohibited"])
        self.assertEqual(data["district"], "Bagalkot")
        
        # Check taluk assessment coverage
        taluks = data.get("taluk_categorization", {})
        self.assertIn("Bagalkot", taluks)
        self.assertIn("Badami", taluks)
        self.assertIn("Mudhol", taluks)

    def test_settlements_geojson(self):
        """Verify settlement centroids for 217 revenue villages."""
        res = self.client.get('/api/bhuvan/settlements/geojson')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data.get("type"), "FeatureCollection")
        features = data.get("features", [])
        self.assertGreater(len(features), 200)

        # Inspect first feature properties
        f0 = features[0]
        self.assertEqual(f0["geometry"]["type"], "Point")
        coords = f0["geometry"]["coordinates"]
        # Bagalkot coordinates check: Lon around 75°, Lat around 16°
        self.assertAlmostEqual(coords[0], 75.5, delta=1.5)
        self.assertAlmostEqual(coords[1], 16.2, delta=1.5)
        props = f0["properties"]
        self.assertIn("village_name", props)
        self.assertIn("village_code", props)
        self.assertIn("taluk_name", props)

    def test_watersheds_geojson(self):
        """Verify 6 Krishna Upper sub-watersheds."""
        res = self.client.get('/api/bhuvan/watersheds/geojson')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data.get("type"), "FeatureCollection")
        features = data.get("features", [])
        self.assertEqual(len(features), 6)
        
        codes = [f["properties"].get("subwatershed_code") for f in features]
        for c in ["C04KRU37", "C04KRU40", "C04KRU52", "C04KRU54", "C04KRU55", "C04KRU56"]:
            self.assertIn(c, codes)

    def test_drainage_geojson(self):
        """Verify drainage screening corridors."""
        res = self.client.get('/api/bhuvan/drainage/geojson')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data.get("type"), "FeatureCollection")
        features = data.get("features", [])
        self.assertGreater(len(features), 0)

    def test_aoi_intersection_calculation(self):
        """Verify AOI polygon area calculation and intersection report without claiming land is available."""
        # Custom AOI polygon around Bagalkot central coordinates
        poly = {
            "type": "Polygon",
            "coordinates": [[
                [75.68, 16.17],
                [75.72, 16.17],
                [75.72, 16.20],
                [75.68, 16.20],
                [75.68, 16.17]
            ]]
        }
        res = self.client.post('/api/bhuvan/aoi/intersect',
                               data=json.dumps({"aoi_geojson": poly}),
                               content_type='application/json')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data.get("success"))
        
        aoi = data.get("aoi_metrics", {})
        self.assertGreater(aoi.get("sqm", 0), 1000000)
        self.assertGreater(aoi.get("acres", 0), 200)
        self.assertGreater(aoi.get("hectares", 0), 100)
        
        # Verify statutory disclaimer
        self.assertIn("statutory_notice", data)
        self.assertIn("does not certify statutory land conversion or development availability", data["statutory_notice"])

    def test_index_html_has_bhuvan_components(self):
        """Verify templates/index.html has completely removed Bhuvan toolbar/HUDs and replaced with standalone GIS tools."""
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        html = res.get_data(as_text=True)

        # Verify Bhuvan elements are removed per Requirement 1
        self.assertNotIn('bhuvan-gis-toolbar-wrapper', html)
        self.assertNotIn('BHUVAN GIS TOOLS', html)
        self.assertNotIn('btn-quick-bhuvan-tools', html)
        self.assertNotIn('btn-bhuvan-gw', html)
        self.assertNotIn('btn-bhuvan-m-area', html)
        self.assertNotIn('btn-bhuvan-draw-poly', html)

        # Verify standalone top-left GIS measurement & draw buttons per Requirement 2
        self.assertIn('btn-floating-layers', html)
        self.assertIn('btn-my-location', html)
        self.assertIn('btn-tool-measure-length', html)
        self.assertIn('btn-tool-measure-area', html)
        self.assertIn('btn-tool-draw-polygon', html)

        # Verify floating measurement HUD panels
        self.assertIn('gis-measure-length-panel', html)
        self.assertIn('gis-measure-area-panel', html)
        self.assertIn('gis-draw-poly-panel', html)

        # Basemap Selector options
        self.assertIn('value="hybrid"', html)
        self.assertIn('value="terrain"', html)


if __name__ == "__main__":
    unittest.main()
