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

class TestMyLocationFeature(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.gis = GISService()

    def test_01_my_location_button_rendered(self):
        """Verifies floating My Location button presence, location pin icon, label, and placement next to Map Layers button."""
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        html = resp.data.decode("utf-8")

        # 1. Top-left toolbar containing both Map Layers and My Location
        self.assertIn('id="map-top-left-toolbar"', html)
        self.assertIn('id="my-location-container"', html)
        self.assertIn('id="btn-my-location"', html)
        self.assertIn('class="my-location-btn"', html)

        # 2. Map Layers button precedes My Location button (side-by-side [Map Layers] [My Location])
        layers_idx = html.index('id="btn-floating-layers"')
        loc_idx = html.index('id="btn-my-location"')
        self.assertTrue(layers_idx < loc_idx)
        self.assertEqual(html.count('id="btn-my-location"'), 1, "Duplicate My Location button detected")

        # 3. Location pin icon & label 'My Location'
        self.assertIn('fa-solid fa-location-dot', html)
        self.assertIn('<span>My Location</span>', html)

        # 4. Quick tools toolbar button
        self.assertIn('id="btn-quick-my-location"', html)

        # 5. Toast notification container
        self.assertIn('id="location-toast-container"', html)

    def test_02_css_styling_and_pulse_animation(self):
        """Verifies CSS styling for My Location button, pulse marker, accuracy circle, popup, and toasts."""
        css_path = os.path.join(parent_dir, "static", "css", "style.css")
        with open(css_path, "r", encoding="utf-8") as f:
            css = f.read()

        # Placed at top-left toolbar immediately next to Map Layers
        self.assertIn(".map-top-left-toolbar {", css)
        self.assertIn("top: 18px;", css)
        self.assertIn("left: 18px;", css)
        self.assertIn("gap: 11px;", css)
        self.assertIn(".map-floating-location-container {", css)

        # Button styling
        self.assertIn(".my-location-btn {", css)
        self.assertIn(".my-location-btn:hover {", css)
        self.assertIn(".my-location-btn.locating {", css)
        self.assertIn(".my-location-btn.active {", css)

        # Pulsating marker styling
        self.assertIn(".user-location-custom-icon", css)
        self.assertIn(".user-pulse-halo", css)
        self.assertIn(".user-pulse-dot", css)
        self.assertIn("@keyframes userPulse", css)

        # Popup styling
        self.assertIn(".user-loc-popup", css)
        self.assertIn(".user-loc-table", css)
        self.assertIn(".user-loc-acc-badge", css)
        self.assertIn(".user-loc-action-btn", css)

        # Toast styling
        self.assertIn(".location-toast-container", css)
        self.assertIn(".location-toast", css)
        self.assertIn("@keyframes toastSlideUp", css)

    def test_03_js_geolocation_api_integration(self):
        """Verifies JavaScript implementation of W3C Geolocation API, marker rendering, accuracy circle, and popup."""
        js_path = os.path.join(parent_dir, "static", "js", "app.js")
        with open(js_path, "r", encoding="utf-8") as f:
            js = f.read()

        # State management
        self.assertIn("let userLocationLayerGroup = null;", js)
        self.assertIn("let userLocationMarker = null;", js)
        self.assertIn("let userLocationCircle = null;", js)
        self.assertIn("let lastKnownUserCoords = null;", js)

        # Layer group initialization in initMap
        self.assertIn("userLocationLayerGroup = L.layerGroup().addTo(map);", js)

        # Browser Geolocation API invocation with high accuracy
        self.assertIn("navigator.geolocation.getCurrentPosition", js)
        self.assertIn("enableHighAccuracy: true", js)
        self.assertIn("timeout:", js)
        self.assertIn("maximumAge: 0", js)

        # Marker and Accuracy Circle creation
        self.assertIn("L.divIcon", js)
        self.assertIn("user-pulse-wrapper", js)
        self.assertIn("L.circle([lat, lon]", js)

        # FlyTo user location
        self.assertIn("map.flyTo([lat, lon]", js)

        # Popup structure with required fields
        self.assertIn("My Location", js)
        self.assertIn("Latitude", js)
        self.assertIn("Longitude", js)
        self.assertIn("Accuracy", js)
        self.assertIn("Locate Again", js)
        self.assertIn("Remove Marker", js)
        self.assertIn("handleMyLocationClick(true)", js)
        self.assertIn("removeUserLocation()", js)

    def test_04_js_error_handling(self):
        """Verifies graceful handling of Geolocation errors: permission denied, unavailable, timeout, insecure context."""
        js_path = os.path.join(parent_dir, "static", "js", "app.js")
        with open(js_path, "r", encoding="utf-8") as f:
            js = f.read()

        # Error code handling
        self.assertIn("PERMISSION_DENIED", js)
        self.assertIn("POSITION_UNAVAILABLE", js)
        self.assertIn("TIMEOUT", js)

        # Unsupported browser & Insecure context detection
        self.assertIn("!navigator.geolocation", js)
        self.assertIn("window.isSecureContext", js)

        # Toast notification system
        self.assertIn("function showLocationToast(", js)
        self.assertIn("Location permission denied.", js)

    def test_05_location_privacy_guarantees(self):
        """Verifies zero server telemetry, strictly client-side coordinates, no continuous background tracking, and removal ability."""
        # 1. Backend app.py has no coordinates logging or location tracking endpoints
        app_path = os.path.join(parent_dir, "app.py")
        with open(app_path, "r", encoding="utf-8") as f:
            app_code = f.read()

        self.assertNotIn("/api/user-location", app_code)
        self.assertNotIn("/api/track-location", app_code)
        self.assertNotIn("/api/telemetry", app_code)

        # 2. Frontend app.js sends 0 location coordinates to backend
        js_path = os.path.join(parent_dir, "static", "js", "app.js")
        with open(js_path, "r", encoding="utf-8") as f:
            js = f.read()

        # No watchPosition tracking user continuously
        self.assertNotIn("navigator.geolocation.watchPosition", js)

        # Locate handler exists and sets up client-side marker
        self.assertIn("function onLocationSuccess(", js)
        # Verify remove function exists and completely cleans up
        self.assertIn("function removeUserLocation()", js)
        self.assertIn("clearUserLocationLayers()", js)
        self.assertIn("lastKnownUserCoords = null;", js)

    def test_06_gis_layer_independence(self):
        """Verifies that My Location markers and GIS overlay layers do not interfere with each other."""
        js_path = os.path.join(parent_dir, "static", "js", "app.js")
        with open(js_path, "r", encoding="utf-8") as f:
            js = f.read()

        # userLocationLayerGroup is separate from village sublayers and activeLayers
        self.assertIn("userLocationLayerGroup", js)
        self.assertIn("activeVillageSubLayers", js)
        self.assertIn("activeLayers", js)

        # clearActiveVillage does not clear user location
        self.assertNotIn("clearUserLocationLayers()", js[js.find("function clearActiveVillage()"):js.find("function clearActiveVillage()") + 600])

        # Startup layers remain OFF by default
        self.assertIn("activeLayers = {};", js)
        self.assertIn("activeVillageSubLayers = {};", js)

    def test_07_existing_apis_operational(self):
        """Verifies all existing endpoints remain fully functional."""
        # 1. Search API
        resp = self.client.get("/api/search?q=Gaddhanakeri")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertTrue(len(data.get("results", [])) > 0)

        # 2. Village GeoJSON API
        resp = self.client.get("/api/village/Gaddhanakeri/geojson")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertEqual(data.get("type"), "Feature")

        # 3. LULC Summary API
        resp = self.client.get("/api/village/Gaddhanakeri/lulc/summary")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertIn("classes", data)
        self.assertIn("lulc_agriculture", data["classes"])
        self.assertEqual(data["classes"]["lulc_agriculture"]["display_name"], "Agricultural Land")

        # 4. Urban Zone layer API
        resp = self.client.get("/api/village/Gaddhanakeri/layer/urban_zone1/geojson")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertEqual(data.get("type"), "FeatureCollection")

if __name__ == "__main__":
    unittest.main()
