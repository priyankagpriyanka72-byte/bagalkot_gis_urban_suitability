import unittest
import json
import os
import sys

# Add parent directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from app import app
from gis_service import GISService

class TestUIRedesignFullScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.gis = GISService()

    def test_01_initial_layout_elements(self):
        """Verifies initial page has full-screen map, large search bar, and hidden initial panels."""
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        html = resp.data.decode("utf-8")

        # Full-screen interactive map
        self.assertIn('<div id="map"></div>', html)
        self.assertIn('class="map-viewport"', html)

        # Large prominent search bar at top
        self.assertIn('id="map-search-container"', html)
        self.assertIn('id="map-search-bar"', html)
        self.assertIn('id="map-search-input"', html)
        self.assertIn('placeholder="Search village, plot, survey number or location..."', html)
        self.assertIn('id="map-search-clear-btn"', html)
        self.assertIn('id="map-search-submit-btn"', html)
        self.assertIn('id="map-search-autocomplete"', html)

        # Removed top urban zones toolbar
        self.assertNotIn('id="urban-zones-toolbar"', html)

        # Left-side Layer Manager is hidden/collapsed on initial layout
        self.assertIn('class="sidebar collapsed" id="sidebar"', html)

        # Header bar is collapsed on initial layout for full-screen map experience
        self.assertIn('class="app-header collapsed" id="app-header"', html)

        # Urban zones legend starts hidden/collapsed
        self.assertIn('class="urban-zones-floating-legend collapsed" id="urban-zones-legend"', html)
        self.assertIn('style="display: none;"', html)

        # Selected village panel and toolbar start hidden
        self.assertIn('id="village-active-toolbar" style="display: none;"', html)
        self.assertIn('id="village-layer-panel" style="display: none;"', html)

    def test_02_map_layers_controls_accessible(self):
        """Verifies separate collapsible map-layers button and tools exist to open layer controls."""
        resp = self.client.get("/")
        html = resp.data.decode("utf-8")

        # Floating Map Layers pill button
        self.assertIn('id="btn-floating-layers"', html)
        self.assertIn("Map Layers", html)

        # Quick tool toggle buttons
        self.assertIn('id="btn-toggle-portal-header"', html)
        self.assertIn('id="bhoomi-quick-tool"', html)
        self.assertIn('id="eval-tool-btn"', html)

        # Layer Manager interior controls preserved
        self.assertIn('id="layer-accordion"', html)
        self.assertIn('id="quick-village-select"', html)
        self.assertIn('id="location-search-input"', html)

    def test_03_all_four_urban_zones_functional(self):
        """Verifies all 4 urban zones have independent controls and return valid features."""
        resp = self.client.get("/")
        html = resp.data.decode("utf-8")

        # Selected village panel zone checkboxes
        self.assertIn('id="vpanel-chk-urban_zone1"', html)
        self.assertIn('id="vpanel-chk-urban_zone2"', html)
        self.assertIn('id="vpanel-chk-urban_zone3"', html)
        self.assertIn('id="vpanel-chk-urban_zone4"', html)

        # Verify backend endpoints for all 4 zones
        for zid in ["urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4"]:
            z_resp = self.client.get(f"/api/layer/{zid}/geojson")
            self.assertEqual(z_resp.status_code, 200)
            data = json.loads(z_resp.data)
            self.assertGreater(len(data.get("features", [])), 0)

    def test_04_road_infrastructure_controls_functional(self):
        """Verifies road network and all 4 proximity buffer controls exist and work."""
        resp = self.client.get("/")
        html = resp.data.decode("utf-8")

        self.assertIn('id="vpanel-chk-roads"', html)
        self.assertIn('id="vpanel-chk-road_proximity_100m"', html)
        self.assertIn('id="vpanel-chk-road_proximity_250m"', html)
        self.assertIn('id="vpanel-chk-road_proximity_500m"', html)
        self.assertIn('id="vpanel-chk-road_proximity_1km"', html)

        # Backend road layer check
        r_resp = self.client.get("/api/layer/road_proximity_map/geojson")
        self.assertEqual(r_resp.status_code, 200)

    def test_05_all_six_lulc_parcel_controls_functional(self):
        """Verifies all six independent LULC parcel controls exist and LULC summary API works."""
        resp = self.client.get("/")
        html = resp.data.decode("utf-8")

        lulc_classes = [
            "lulc_agriculture",
            "lulc_builtup",
            "lulc_water",
            "lulc_forest",
            "lulc_barren",
            "lulc_other"
        ]
        for lc in lulc_classes:
            self.assertIn(f'id="vpanel-chk-{lc}"', html)

        # Backend LULC summary for Bagalkota
        v_resp = self.client.get("/api/village/Bagalkota/lulc/summary")
        self.assertEqual(v_resp.status_code, 200)
        v_data = json.loads(v_resp.data)
        self.assertTrue(v_data.get("found"))
        self.assertGreater(v_data.get("village_total_features", 0), 0)
        self.assertEqual(v_data.get("total_source_features"), 45743)
        self.assertIn("classes", v_data)

    def test_06_search_five_modalities(self):
        """Verifies search handles villages, plot IDs, survey numbers, locations, and coordinates."""
        # 1. Village search
        r1 = self.client.get("/api/search?q=Bagalkota")
        d1 = json.loads(r1.data)
        self.assertTrue(d1["found"])
        self.assertEqual(d1["results"][0]["name"], "Bagalkota")

        # 2. Plot ID search
        r2 = self.client.get("/api/search?q=PL-LULC-35686")
        d2 = json.loads(r2.data)
        self.assertTrue(d2["found"])
        self.assertEqual(d2["results"][0]["plot_id"], "PL-LULC-35686")

        # 3. Survey number search
        r3 = self.client.get("/api/search?q=Sy+102")
        d3 = json.loads(r3.data)
        self.assertTrue(d3["found"])

        # 4. Location search
        r4 = self.client.get("/api/search?q=Mudhol")
        d4 = json.loads(r4.data)
        self.assertTrue(d4["found"])

        # 5. Geographic coordinates search
        r5 = self.client.get("/api/search?q=16.18,75.70")
        d5 = json.loads(r5.data)
        self.assertTrue(d5["found"])
        self.assertIn("16.18", d5["results"][0]["name"])

        # 6. Empty / non-matching search (clean feedback without hallucination)
        r6 = self.client.get("/api/search?q=UnknownLocation999")
        d6 = json.loads(r6.data)
        self.assertFalse(d6["found"])
        self.assertEqual(len(d6["results"]), 0)

    def test_07_village_switching(self):
        """Verifies switching villages retrieves correct boundary and analysis for each."""
        for vname in ["Bagalkota", "Muchakhandi", "Achanura"]:
            b_resp = self.client.get(f"/api/village/{vname}/geojson")
            self.assertEqual(b_resp.status_code, 200)
            b_data = json.loads(b_resp.data)
            self.assertEqual(b_data["type"], "Feature")

            a_resp = self.client.get(f"/api/village/{vname}/analysis")
            self.assertEqual(a_resp.status_code, 200)
            a_data = json.loads(a_resp.data)
            self.assertTrue(a_data["found"])
            self.assertEqual(a_data["village_name"], vname)

    def test_08_bhoomi_and_inspector_preserved(self):
        """Verifies Feature Inspector, Bhoomi navigation, and RTC services remain functional."""
        resp = self.client.get("/")
        html = resp.data.decode("utf-8")

        self.assertIn('id="inspector-panel"', html)
        self.assertIn('Feature & Site Inspector', html)
        self.assertIn('id="btn-bhoomi-nav"', html)
        self.assertIn('id="bhoomi-quick-tool"', html)

        # Plot identification endpoint
        p_resp = self.client.get("/api/plot/identify?lat=16.18&lon=75.70")
        self.assertEqual(p_resp.status_code, 200)

if __name__ == "__main__":
    unittest.main()
