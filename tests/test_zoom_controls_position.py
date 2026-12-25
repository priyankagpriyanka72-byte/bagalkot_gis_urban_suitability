import unittest
import os
import sys

# Add parent directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from app import app
from gis_service import GISService

class TestZoomControlsPosition(unittest.TestCase):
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
        html_path = os.path.join(parent_dir, "templates", "index.html")
        with open(html_path, "r", encoding="utf-8") as f:
            cls.html = f.read()

    def test_01_leaflet_init_map_right_side_zoom(self):
        """Verifies Leaflet map initialization removes default controls and adds right-side zoom controls."""
        # 1. zoomControl disabled in L.map options
        self.assertIn("zoomControl: false", self.js, "zoomControl: false must be configured in L.map options")
        
        # 2. L.control.zoom added with position topright (further down via CSS)
        self.assertIn('position: "topright"', self.js, "L.control.zoom must have position 'topright'")
        self.assertIn('zoomInTitle: "Zoom in"', self.js, "L.control.zoom should set Zoom in title")
        self.assertIn('zoomOutTitle: "Zoom out"', self.js, "L.control.zoom should set Zoom out title")

    def test_02_zoom_controls_css_right_side_further_down(self):
        """Verifies right-side centered placement (further down from top), vertical alignment, and spacing."""
        self.assertIn(".leaflet-top.leaflet-right {", self.css)
        self.assertIn("top: 50%;", self.css)
        self.assertIn("transform: translateY(-50%);", self.css)
        self.assertIn("right: 20px;", self.css)
        self.assertIn("flex-direction: column;", self.css)
        self.assertIn("align-items: center;", self.css)
        self.assertIn("gap: 11px;", self.css) # 10-12px vertical spacing

    def test_03_zoom_in_and_zoom_out_spacing(self):
        """Verifies 10-12px vertical spacing between Zoom In (+) and Zoom Out (-) buttons."""
        self.assertIn(".leaflet-control-zoom {", self.css)
        self.assertIn("gap: 11px !important;", self.css) # 10-12px spacing between Zoom In and Zoom Out
        self.assertIn("flex-direction: column !important;", self.css)

    def test_04_bottom_right_wide_rectangular_legend_button(self):
        """Verifies bottom-right wide rectangular Legend button aligned at 12px right and bottom spacing."""
        # HTML Verification - EXACTLY ONE Legend button in the DOM
        self.assertIn('class="map-floating-legend-btn"', self.html)
        self.assertIn('id="btn-toggle-legend"', self.html)
        self.assertEqual(self.html.count('id="btn-toggle-legend"'), 1, "There must be exactly ONE Legend button in the DOM")
        self.assertIn('onclick="toggleZonesLegend()"', self.html)
        self.assertIn('fa-layer-group', self.html)
        self.assertIn('<span>Legend</span>', self.html)
        
        # CSS Verification: aligned with bottom edge of map using approx 12px right and bottom spacing
        self.assertIn(".map-floating-legend-btn {", self.css)
        self.assertIn("bottom: 12px;", self.css)
        self.assertIn("right: 12px;", self.css)
        self.assertIn("border-radius: 20px;", self.css)
        self.assertIn("padding: 8px 18px;", self.css)
        self.assertIn("height: 38px;", self.css)
        self.assertIn("backdrop-filter: blur(20px)", self.css)

    def test_05_apple_liquid_glass_styling_and_hover_states(self):
        """Verifies Apple Liquid Glass translucent blur, border, shadow, hover elevation and active press animations."""
        # Zoom controls
        self.assertIn(".leaflet-bar {", self.css)
        self.assertIn("border-radius: 12px", self.css)
        self.assertIn("backdrop-filter: blur(20px)", self.css)
        self.assertIn(".leaflet-bar a:hover {", self.css)
        self.assertIn("transform: scale(1.08);", self.css)
        self.assertIn(".leaflet-bar a:active {", self.css)
        self.assertIn("transform: scale(0.94);", self.css)
        
        # Legend button
        self.assertIn(".map-floating-legend-btn:hover {", self.css)
        self.assertIn("transform: translateY(-2px) scale(1.03);", self.css)
        self.assertIn(".map-floating-legend-btn:active {", self.css)
        self.assertIn("transform: translateY(0.5px) scale(0.97);", self.css)

    def test_06_vertical_clearance_and_attribution_separation(self):
        """Verifies clear separation between zoom controls (top: 50%), legend (bottom: 12px), and attribution."""
        # Zoom container is centered at top: 50%
        self.assertIn(".leaflet-top.leaflet-right {", self.css)
        self.assertIn("top: 50%;", self.css)
        
        # Legend button is aligned at bottom: 12px; right: 12px;
        self.assertIn(".map-floating-legend-btn {", self.css)
        self.assertIn("bottom: 12px;", self.css)
        self.assertIn("right: 12px;", self.css)
        
        # Floating legend panel docks directly above the Legend button at bottom: 58px; right: 12px;
        self.assertIn(".urban-zones-floating-legend {", self.css)
        self.assertIn("bottom: 58px;", self.css)
        self.assertIn("right: 12px;", self.css)

        # Attribution control is shifted left of the Legend button so it is never covered
        self.assertIn(".leaflet-bottom.leaflet-right {", self.css)
        self.assertIn("right: 135px !important;", self.css)

    def test_07_responsive_mobile_rules_for_zoom_and_legend(self):
        """Verifies responsive adaptations for mobile screens in @media (max-width: 768px)."""
        self.assertIn("@media (max-width: 768px)", self.css)
        self.assertIn(".leaflet-top.leaflet-right {", self.css)
        self.assertIn("right: 12px;", self.css)
        self.assertIn(".map-floating-legend-btn {", self.css)
        self.assertIn("bottom: 12px;", self.css)
        self.assertIn("right: 12px;", self.css)

    def test_08_no_legend_in_top_right_toolbar_and_no_obsolete_margin(self):
        """Verifies top-right toolbar has no Legend button and does not keep obsolete layout space (margin-right: 48px)."""
        # Obsolete margin-right: 48px removed
        self.assertNotIn("margin-right: 48px;", self.css, "Obsolete margin-right: 48px must be removed from style.css")
        
        # Ensure btn-toggle-legend is NOT inside map-quick-tools
        idx_quick_tools = self.html.find('class="map-quick-tools"')
        idx_quick_tools_end = self.html.find('</div>', idx_quick_tools)
        quick_tools_html = self.html[idx_quick_tools:idx_quick_tools_end]
        self.assertNotIn('id="btn-toggle-legend"', quick_tools_html, "Legend button must NOT be in map-quick-tools")

    def test_09_zoom_limits_and_gis_dataset_integrity(self):
        """Ensures zoom limits minZoom 7, maxZoom (at least 19, enhanced to 22) are configured and GIS service functions remain operational."""
        self.assertIn("minZoom: 7", self.js)
        self.assertTrue("maxZoom: 22" in self.js or "maxZoom: 19" in self.js)
        
        # Verify GIS health endpoint returns healthy
        health_resp = self.client.get("/api/health")
        self.assertEqual(health_resp.status_code, 200)
        self.assertEqual(health_resp.get_json()["status"], "healthy")
        
        # Verify portal index loads 200 OK
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)

if __name__ == "__main__":
    unittest.main()
