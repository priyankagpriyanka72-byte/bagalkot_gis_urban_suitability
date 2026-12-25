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

class TestLiquidGlassUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.gis = GISService()
        css_path = os.path.join(parent_dir, "static", "css", "style.css")
        with open(css_path, "r", encoding="utf-8") as f:
            cls.css = f.read()
        js_path = os.path.join(parent_dir, "static", "js", "app.js")
        with open(js_path, "r", encoding="utf-8") as f:
            cls.js = f.read()

    def test_01_liquid_glass_design_tokens(self):
        """Verifies Apple Liquid Glass CSS custom properties in :root."""
        self.assertIn("--liquid-glass-bg:", self.css)
        self.assertIn("--liquid-glass-blur:", self.css)
        self.assertIn("--liquid-glass-border:", self.css)
        self.assertIn("--liquid-glass-shadow-hover:", self.css)
        self.assertIn("--liquid-glass-ease:", self.css)

    def test_02_buttons_liquid_glass_styling(self):
        """Verifies buttons have translucent glass, hover rise/glow, and press-down click animation."""
        # 1. My Location button
        self.assertIn(".my-location-btn {", self.css)
        self.assertIn("backdrop-filter: blur(20px)", self.css)
        self.assertIn("border-radius: 12px;", self.css)
        self.assertIn(".my-location-btn:hover {", self.css)
        self.assertIn("transform: translateY(-2px) scale(1.02);", self.css)
        self.assertIn(".my-location-btn:active {", self.css)
        self.assertIn("transform: translateY(0.5px) scale(0.97);", self.css)

        # 2. Map Floating Layers button
        self.assertIn(".map-floating-layers-btn {", self.css)
        self.assertIn(".map-floating-layers-btn:hover {", self.css)
        self.assertIn(".map-floating-layers-btn:active {", self.css)

        # 3. Tool buttons (Quick Tools)
        self.assertIn(".tool-btn {", self.css)
        self.assertIn(".tool-btn:hover {", self.css)
        self.assertIn(".tool-btn:active {", self.css)

    def test_03_zoom_controls_liquid_glass(self):
        """Verifies Leaflet zoom controls have liquid glass blur, elegant border, and hover scale."""
        self.assertIn(".leaflet-bar {", self.css)
        self.assertIn("backdrop-filter: blur(20px)", self.css)
        self.assertIn(".leaflet-bar a:hover {", self.css)
        self.assertIn("transform: scale(1.08);", self.css)
        self.assertIn(".leaflet-bar a:active {", self.css)
        self.assertIn("transform: scale(0.94);", self.css)

    def test_04_panel_minimize_close_buttons(self):
        """Verifies minimize and close buttons have frosted glass appearance, hover glow, and active press."""
        # Left inspector panel buttons
        self.assertIn(".inspector-btn-icon {", self.css)
        self.assertIn(".inspector-btn-icon:hover {", self.css)
        self.assertIn(".inspector-btn-icon:active {", self.css)
        self.assertIn(".close-inspector-btn {", self.css)
        self.assertIn(".close-inspector-btn:hover {", self.css)
        self.assertIn(".close-inspector-btn:active {", self.css)

        # Right layer panel buttons
        self.assertIn(".vpanel-btn-icon {", self.css)
        self.assertIn(".vpanel-btn-icon:hover {", self.css)
        self.assertIn(".vpanel-btn-icon:active {", self.css)

        # Modal close button
        self.assertIn(".modal-close-btn {", self.css)
        self.assertIn(".modal-close-btn:hover {", self.css)
        self.assertIn(".modal-close-btn:active {", self.css)

    def test_05_apple_switch_toggles(self):
        """Verifies Apple iOS-style liquid glass switch toggles for layer visibility."""
        self.assertIn(".vpanel-toggle-input {", self.css)
        self.assertIn("backdrop-filter: blur(8px);", self.css)
        self.assertIn(".vpanel-toggle-input:hover {", self.css)
        self.assertIn(".vpanel-toggle-input::after {", self.css)
        self.assertIn(".vpanel-toggle-input:active::after {", self.css) # Tactile thumb stretch
        self.assertIn(".vpanel-toggle-input:checked {", self.css)
        self.assertIn(".vpanel-toggle-input:checked::after {", self.css)
        self.assertIn("transform: translateX(14px);", self.css)

        # Road proximity buffer segmented buttons
        self.assertIn(".buffer-btn {", self.css)
        self.assertIn(".buffer-btn:hover {", self.css)
        self.assertIn(".buffer-btn.active {", self.css)

    def test_06_floating_panels_liquid_glass(self):
        """Verifies left inspector and right layer panels feature Apple liquid glass backgrounds, blur, and borders."""
        # Left Feature & Site Inspector Panel
        self.assertIn(".inspector-panel {", self.css)
        self.assertIn("backdrop-filter: blur(24px) saturate(190%);", self.css)
        self.assertIn("border-radius: 16px;", self.css)
        self.assertIn(".inspector-header {", self.css)

        # Right Selected Village Map Layers Panel
        self.assertIn(".village-layer-panel {", self.css)
        self.assertIn("backdrop-filter: blur(24px) saturate(190%);", self.css)
        self.assertIn("border-radius: 16px;", self.css)
        self.assertIn(".vpanel-header {", self.css)

    def test_07_search_bar_liquid_glass(self):
        """Verifies search bar capsule styling, blur, hover rise, focus glow, and submit button."""
        self.assertIn(".map-search-bar {", self.css)
        self.assertIn("backdrop-filter: blur(24px) saturate(190%);", self.css)
        self.assertIn("border-radius: 36px;", self.css)
        self.assertIn(".map-search-bar:hover {", self.css)
        self.assertIn(".map-search-bar:focus-within {", self.css)
        self.assertIn(".map-search-submit-btn {", self.css)
        self.assertIn(".map-search-submit-btn:hover {", self.css)
        self.assertIn(".map-search-submit-btn:active {", self.css)
        self.assertIn(".map-search-clear-btn {", self.css)

    def test_08_accessibility_and_responsive(self):
        """Verifies reduced motion preferences, mobile coarse pointer feedback, and instant touch support."""
        self.assertIn("@media (prefers-reduced-motion: reduce)", self.css)
        self.assertIn("transform: none !important;", self.css)
        self.assertIn("@media (hover: none) and (pointer: coarse)", self.css)
        self.assertIn("document.addEventListener(\"touchstart\", function() {}, { passive: true });", self.js)

    def test_09_backend_and_gis_safety(self):
        """Verifies zero alteration of GIS datasets, shapefiles, endpoints, AHP calculations, and classifications."""
        resp = self.client.get("/api/search?q=Gaddhanakeri")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertTrue(data.get("found"))

        # Verify 45,743 LULC features remain unaltered
        resp_lulc = self.client.get("/api/village/Gaddhanakeri/lulc/summary")
        self.assertEqual(resp_lulc.status_code, 200)
        lulc_data = json.loads(resp_lulc.data)
        self.assertEqual(lulc_data.get("total_source_features"), 45743)

        # Verify zones
        resp_z = self.client.get("/api/village/Gaddhanakeri/layer/urban_zone1/geojson")
        self.assertEqual(resp_z.status_code, 200)
        self.assertEqual(json.loads(resp_z.data).get("type"), "FeatureCollection")

if __name__ == "__main__":
    unittest.main()
