import unittest
import os
import sys
import re

# Add parent directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from app import app

class TestQuickToolsToolbarOrder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        resp = cls.client.get("/")
        cls.html = resp.data.decode("utf-8")

        css_path = os.path.join(parent_dir, "static", "css", "style.css")
        with open(css_path, "r", encoding="utf-8") as f:
            cls.css = f.read()

        js_path = os.path.join(parent_dir, "static", "js", "app.js")
        with open(js_path, "r", encoding="utf-8") as f:
            cls.js = f.read()

    def test_01_quick_tools_button_order(self):
        """Verifies top-right toolbar button order:
        1. Reset to Bagalkot Center
        2. Find My Location (Browser GPS)
        3. Other existing buttons in relative order
        4. Toggle Portal Navigation & Tools (LAST)
        """
        # Extract map-quick-tools container HTML
        self.assertIn('class="map-quick-tools"', self.html)
        start_idx = self.html.find('class="map-quick-tools"')
        end_idx = self.html.find('</div>', start_idx)
        toolbar_html = self.html[start_idx:end_idx]

        # Extract all button IDs or onclick handlers in order
        button_matches = re.findall(r'<button\s+([^>]+)>', toolbar_html)
        self.assertGreaterEqual(len(button_matches), 8, "Expected at least 8 buttons in top-right toolbar")

        # 1. First button must be Reset to Bagalkot Center
        first_btn = button_matches[0]
        self.assertIn('resetMapView()', first_btn, "First button must call resetMapView()")
        self.assertIn('Reset to Bagalkot Center', first_btn)

        # 2. Second button must be Find My Location
        second_btn = button_matches[1]
        self.assertIn('btn-quick-my-location', second_btn, "Second button must be btn-quick-my-location")
        self.assertIn('handleMyLocationClick()', second_btn)

        # 3. Last button must be Toggle Portal Navigation & Tools
        last_btn = button_matches[-1]
        self.assertIn('btn-toggle-portal-header', last_btn, "Last button must be btn-toggle-portal-header")
        self.assertIn('toggleAppHeader()', last_btn)

        # 4. Verify relative order of intermediate buttons
        idx_reset = toolbar_html.find('resetMapView()')
        idx_location = toolbar_html.find('btn-quick-my-location')
        idx_inspector = toolbar_html.find('btn-toggle-inspector-tool')
        idx_vlayers = toolbar_html.find('btn-toggle-vlayers-tool')
        idx_bhoomi = toolbar_html.find('bhoomi-quick-tool')
        idx_clear_plot = toolbar_html.find('clear-plot-btn')
        idx_eval = toolbar_html.find('eval-tool-btn')
        idx_basemap = toolbar_html.find('btn-switch-basemap')
        idx_header = toolbar_html.find('btn-toggle-portal-header')

        self.assertTrue(idx_reset < idx_location, "Reset must come before Location")
        self.assertTrue(idx_location < idx_inspector, "Location must come before Inspector")
        self.assertTrue(idx_inspector < idx_vlayers, "Inspector must come before Village Layers")
        self.assertTrue(idx_vlayers < idx_bhoomi, "Village Layers must come before Bhoomi")
        self.assertTrue(idx_bhoomi < idx_clear_plot, "Bhoomi must come before Clear Plot")
        self.assertTrue(idx_clear_plot < idx_eval, "Clear Plot must come before Evaluation")
        self.assertTrue(idx_eval < idx_basemap, "Evaluation must come before Basemap Switcher")
        self.assertTrue(idx_basemap < idx_header, "Basemap Switcher must come before Portal Header Toggle")

    def test_02_no_duplicate_buttons(self):
        """Verifies no duplicate buttons exist within toolbar or page."""
        self.assertEqual(self.html.count('id="btn-quick-my-location"'), 1)
        self.assertEqual(self.html.count('id="btn-toggle-inspector-tool"'), 1)
        self.assertEqual(self.html.count('id="btn-toggle-vlayers-tool"'), 1)
        self.assertEqual(self.html.count('id="bhoomi-quick-tool"'), 1)
        self.assertEqual(self.html.count('id="btn-toggle-portal-header"'), 1)

    def test_03_css_styling_and_spacing(self):
        """Verifies Apple Liquid Glass styling, 10-12px spacing, horizontal flex, and vertical alignment."""
        self.assertIn(".map-quick-tools {", self.css)
        self.assertIn("position: absolute;", self.css)
        self.assertIn("top: 18px;", self.css)
        self.assertIn("right: 18px;", self.css)
        self.assertIn("display: flex;", self.css)
        self.assertIn("flex-direction: row;", self.css)
        self.assertIn("align-items: center;", self.css)
        self.assertIn("gap: 11px;", self.css)

        # Button styling
        self.assertIn(".tool-btn {", self.css)
        self.assertIn(".tool-btn:hover {", self.css)
        self.assertIn(".tool-btn:active {", self.css)

    def test_04_responsive_styling(self):
        """Verifies toolbar media queries for mobile and tablet."""
        self.assertIn("@media (max-width: 1024px)", self.css)
        self.assertIn("@media (max-width: 768px)", self.css)

    def test_05_button_functionality_intact(self):
        """Verifies handlers resetMapView, handleMyLocationClick, and toggleAppHeader exist in app.js."""
        self.assertIn("function resetMapView()", self.js)
        self.assertIn("map.flyTo([16.18, 75.70], 10", self.js)
        self.assertIn("function handleMyLocationClick(", self.js)
        self.assertIn("function toggleAppHeader()", self.js)
        self.assertIn("hdr.classList.toggle(\"collapsed\")", self.js)

if __name__ == "__main__":
    unittest.main()
