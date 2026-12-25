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

class TestStartupLayersOff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.gis = GISService()

    def test_01_initial_website_loading_all_overlays_off(self):
        """Verifies initial website loading: basemap and search bar visible, all GIS overlays OFF."""
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        html = resp.data.decode("utf-8")

        # 1. Full-screen interactive GIS map and OpenStreetMap base map active
        self.assertIn('<div id="map"></div>', html)
        self.assertIn('name="basemap" value="osm" checked', html)

        # 2. Large centered search bar
        self.assertIn('id="map-search-bar"', html)
        self.assertIn('placeholder="Search village, plot, survey number or location..."', html)

        # 3. Floating legend and village panels are initially hidden
        self.assertIn('id="urban-zones-legend"', html)
        self.assertIn('id="village-active-toolbar" style="display: none;"', html)
        self.assertIn('id="village-layer-panel" style="display: none;"', html)

        # 4. In JS logic, startup auto-loading is removed
        app_js_path = os.path.join(parent_dir, "static", "js", "app.js")
        with open(app_js_path, "r", encoding="utf-8") as f:
            js_code = f.read()

        # Ensure loadCatalog() does NOT auto-toggle layers on startup
        self.assertNotIn('toggleLayer("bagalkot_taluks", true);', js_code)
        self.assertIn('// GIS overlays are DISABLED (OFF) by default on initial website startup', js_code)

        # Ensure renderLayerAccordion sets unchecked by default
        self.assertIn('// All GIS layers in Layer Manager are OFF (unchecked) by default on startup', js_code)
        self.assertNotIn('const isChecked = (layer.id === "bagalkot_taluks" || layer.id.startsWith("urban_zone")) ? "checked" : "";', js_code)

    def test_02_all_overlay_checkboxes_off_by_default(self):
        """Verifies all GIS overlay checkboxes in HTML default to unchecked."""
        resp = self.client.get("/")
        html = resp.data.decode("utf-8")

        # Urban Development Zones (4 independent zones) - MUST NOT be checked
        self.assertNotIn('id="vquick-urban_zone1" checked', html)
        self.assertNotIn('id="vquick-urban_zone2" checked', html)
        self.assertNotIn('id="vquick-urban_zone3" checked', html)
        self.assertNotIn('id="vquick-urban_zone4" checked', html)

        self.assertNotIn('id="vchk-urban_zone1" checked', html)
        self.assertNotIn('id="vchk-urban_zone2" checked', html)
        self.assertNotIn('id="vchk-urban_zone3" checked', html)
        self.assertNotIn('id="vchk-urban_zone4" checked', html)

        self.assertNotIn('id="vpanel-chk-urban_zone1" checked', html)
        self.assertNotIn('id="vpanel-chk-urban_zone2" checked', html)
        self.assertNotIn('id="vpanel-chk-urban_zone3" checked', html)
        self.assertNotIn('id="vpanel-chk-urban_zone4" checked', html)

        # Road infrastructure & proximity buffers - MUST NOT be checked
        self.assertNotIn('id="vpanel-chk-roads" checked', html)
        self.assertNotIn('id="vpanel-chk-road_proximity_100m" checked', html)
        self.assertNotIn('id="vpanel-chk-road_proximity_250m" checked', html)
        self.assertNotIn('id="vpanel-chk-road_proximity_500m" checked', html)
        self.assertNotIn('id="vpanel-chk-road_proximity_1km" checked', html)

        # 6 LULC Parcel options - MUST NOT be checked
        for lulc_id in ["lulc_agriculture", "lulc_builtup", "lulc_water", "lulc_forest", "lulc_barren", "lulc_other"]:
            self.assertNotIn(f'id="vpanel-chk-{lulc_id}" checked', html)
            self.assertNotIn(f'id="vchk-{lulc_id}" checked', html)

        # Active layer badge on village panel defaults to 1 Active Layer (boundary only)
        self.assertIn('id="vpanel-layer-count">1 Active Layer</span>', html)

    def test_03_search_functionality_all_modalities(self):
        """Verifies unified search functionality works across all 5 modalities."""
        # Modality 1: Village Name
        resp = self.client.get("/api/search?q=Muchakhandi")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data.get("found"))
        results = data.get("results", [])
        self.assertTrue(len(results) > 0)
        self.assertTrue(any("Muchakhandi" in r.get("name", "") for r in results))

        # Modality 2: Survey / Plot Number
        resp = self.client.get("/api/search?q=102")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data.get("found"))
        results = data.get("results", [])
        self.assertTrue(len(results) > 0)

        # Modality 3: Geographic Coordinates (Lat/Lon)
        resp = self.client.get("/api/search?q=16.18,+75.70")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data.get("found"))
        results = data.get("results", [])
        self.assertTrue(len(results) > 0)
        self.assertTrue(any(r.get("type") == "Geographic Coordinates" for r in results))

        # Modality 4: Plot Parcel ID (LULC 45,743 feature index)
        resp = self.client.get("/api/search?q=PL-LULC-35686")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data.get("found"))
        results = data.get("results", [])
        self.assertTrue(len(results) > 0)

        # Modality 5: Taluk / Location Landmark
        resp = self.client.get("/api/search?q=Mudhol")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data.get("found"))
        results = data.get("results", [])
        self.assertTrue(len(results) > 0)

    def test_04_village_selection_does_not_autoload_zones_or_overlays(self):
        """Verifies selecting a village does NOT automatically load any urban zones or overlays."""
        app_js_path = os.path.join(parent_dir, "static", "js", "app.js")
        with open(app_js_path, "r", encoding="utf-8") as f:
            js_code = f.read()

        # In selectAndAnalyzeVillage():
        # 1. Boundary is conditional on boundaryControl.checked
        self.assertIn('const boundaryControl = document.getElementById("vpanel-chk-boundary");', js_code)
        self.assertIn('const showBoundary = !boundaryControl || boundaryControl.checked;', js_code)

        # 2. Zone auto-loading Promise.all is REMOVED
        self.assertNotIn('toggleVillageMapLayer("urban_zone1", true, true)', js_code)
        self.assertNotIn('toggleVillageMapLayer("urban_zone2", true, true)', js_code)
        self.assertNotIn('toggleVillageMapLayer("urban_zone3", true, true)', js_code)
        self.assertNotIn('toggleVillageMapLayer("urban_zone4", true, true)', js_code)

        # 3. Zone checkboxes are reset to unchecked
        self.assertIn('"urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4"', js_code)
        self.assertIn('qchk.checked = false;', js_code)

    def test_05_independent_layer_endpoints_functional(self):
        """Verifies each individual layer endpoint can be requested and toggled independently."""
        village = "Muchakhandi"

        # Boundary endpoint (returns Feature or FeatureCollection)
        resp = self.client.get(f"/api/village/{village}/geojson")
        self.assertEqual(resp.status_code, 200)
        b_data = resp.get_json()
        self.assertIn(b_data["type"], ["Feature", "FeatureCollection"])
        if b_data["type"] == "FeatureCollection":
            self.assertTrue(len(b_data["features"]) > 0)
        else:
            self.assertIn("geometry", b_data)

        # Urban Zones 1-4 independent endpoints
        for z in [1, 2, 3, 4]:
            resp = self.client.get(f"/api/village/{village}/layer/urban_zone{z}/geojson")
            self.assertEqual(resp.status_code, 200)
            data = resp.get_json()
            self.assertEqual(data["type"], "FeatureCollection")
            self.assertEqual(data.get("layer_id"), f"urban_zone{z}")
            self.assertGreater(len(data.get("features", [])), 0)

        # Road network endpoint
        resp = self.client.get(f"/api/village/{village}/layer/roads/geojson")
        self.assertEqual(resp.status_code, 200)

        # 100m, 250m, 500m, 1km Proximity endpoints
        for dist in [100, 250, 500, 1000]:
            resp = self.client.get(f"/api/village/{village}/layer/road_proximity_{dist}m/geojson?buffer={dist}")
            self.assertEqual(resp.status_code, 200)

        # 6 LULC Parcel layer endpoints
        for lulc_id in ["lulc_agriculture", "lulc_builtup", "lulc_water", "lulc_forest", "lulc_barren", "lulc_other"]:
            resp = self.client.get(f"/api/village/{village}/layer/{lulc_id}/geojson")
            self.assertEqual(resp.status_code, 200)

    def test_06_village_switching_safety(self):
        """Verifies switching villages cleans up sublayers and does not unexpectedly enable layers."""
        app_js_path = os.path.join(parent_dir, "static", "js", "app.js")
        with open(app_js_path, "r", encoding="utf-8") as f:
            js_code = f.read()

        # In clearActiveVillage():
        # Urban zones must only be restored if explicitly checked in Layer Manager
        self.assertIn('if (chk && chk.checked)', js_code)
        self.assertNotIn('if (!chk || chk.checked)', js_code)

    def test_07_gis_inventory_and_backend_health(self):
        """Verifies backend GIS catalog, 20 compatible layers, and health status remain intact."""
        resp = self.client.get("/api/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "healthy")
        self.assertGreaterEqual(data["total_compatible_layers"], 20)

        resp = self.client.get("/api/inventory")
        self.assertEqual(resp.status_code, 200)
        inv = resp.get_json()
        self.assertGreaterEqual(len(inv["compatible_layers"]), 20)

if __name__ == "__main__":
    unittest.main()
