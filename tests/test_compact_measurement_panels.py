import unittest
import os
import re

class TestCompactMeasurementPanels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(base_dir, "templates", "index.html"), "r", encoding="utf-8") as f:
            cls.html = f.read()
        with open(os.path.join(base_dir, "static", "css", "style.css"), "r", encoding="utf-8") as f:
            cls.css = f.read()
        with open(os.path.join(base_dir, "static", "js", "app.js"), "r", encoding="utf-8") as f:
            cls.js = f.read()

    def test_01_measure_length_compact_panel_dom(self):
        """Verify compact Measure Length panel elements and IDs."""
        self.assertIn('id="gis-measure-length-panel"', self.html)
        self.assertIn('id="gis-len-total-km"', self.html)
        self.assertIn('id="gis-len-total-m"', self.html)
        self.assertIn('id="gis-len-points-count"', self.html)
        self.assertIn('id="gis-len-segments-count"', self.html)
        self.assertIn('id="gis-len-instruction"', self.html)
        self.assertIn('id="btn-finish-len"', self.html)
        self.assertIn('onclick="finishMeasureLength()"', self.html)
        self.assertIn('onclick="resetMeasureLength()"', self.html)
        self.assertIn('onclick="deactivateMeasureTools()"', self.html)

    def test_02_measure_area_compact_panel_dom(self):
        """Verify compact Measure Area panel displays m², ha, acres, perimeter."""
        self.assertIn('id="gis-measure-area-panel"', self.html)
        self.assertIn('id="gis-area-acres"', self.html)
        self.assertIn('id="gis-area-hectares"', self.html)
        self.assertIn('id="gis-area-sqm"', self.html)
        self.assertIn('id="gis-area-perimeter"', self.html)
        self.assertIn('id="gis-area-instruction"', self.html)
        self.assertIn('id="btn-finish-area"', self.html)
        self.assertIn('onclick="finishMeasureArea()"', self.html)
        self.assertIn('onclick="resetMeasureArea()"', self.html)

    def test_03_draw_polygon_compact_panel_dom(self):
        """Verify compact Draw Polygon panel displays area and perimeter."""
        self.assertIn('id="gis-draw-poly-panel"', self.html)
        self.assertIn('id="gis-draw-acres"', self.html)
        self.assertIn('id="gis-draw-sqm"', self.html)
        self.assertIn('id="gis-draw-vertices"', self.html)
        self.assertIn('id="gis-draw-perimeter"', self.html)
        self.assertIn('id="gis-draw-status"', self.html)
        self.assertIn('id="gis-draw-instruction"', self.html)
        self.assertIn('id="btn-finish-draw"', self.html)
        self.assertIn('onclick="finishDrawPolygon()"', self.html)
        self.assertIn('onclick="resetDrawPolygon()"', self.html)

    def test_04_hud_css_styling_and_position(self):
        """Verify compact floating HUD CSS positioned directly above bottom measurement toolbar."""
        self.assertIn(".gis-floating-hud", self.css)
        self.assertIn("bottom: 78px;", self.css)
        self.assertIn("left: 50%;", self.css)
        self.assertIn("transform: translateX(-50%);", self.css)
        self.assertIn("width: 310px;", self.css)
        self.assertIn("backdrop-filter:", self.css)
        self.assertIn(".gis-hud-header", self.css)
        self.assertIn(".gis-hud-btn", self.css)
        self.assertIn(".gis-hud-stats-block", self.css)

    def test_05_hud_mobile_media_query(self):
        """Verify mobile CSS positioning for floating HUD."""
        self.assertIn("bottom: 70px;", self.css)
        self.assertIn("max-width: 320px;", self.css)

    def test_06_js_draw_polygon_metrics_update(self):
        """Verify JS calculates and renders perimeter in Draw Polygon tool."""
        self.assertIn('document.getElementById("gis-draw-perimeter")', self.js)
        self.assertIn('metrics.perimeter_m.toFixed(1)', self.js)

    def test_07_blue_location_pin_marker_implementation(self):
        """Verify Blue Location Pin Marker function and styles."""
        self.assertIn('function updateSelectedLocationMarker', self.js)
        self.assertIn('gis-selected-location-pin-wrapper', self.js)
        self.assertIn('gis-selected-location-pin-wrapper', self.css)
        self.assertIn('pointer-events: none !important;', self.css)
        self.assertIn('gis-pin-coords-badge', self.css)

    def test_08_dynamic_hud_positioning_above_toolbar(self):
        """Verify dynamic HUD positioning above bottom toolbar in app.js."""
        self.assertIn('function positionMeasureHudAboveToolbar', self.js)
        self.assertIn('.map-bottom-center-toolbar', self.js)

if __name__ == "__main__":
    unittest.main()
