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

class TestPanelRepositioning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.gis = GISService()

    def test_01_initial_state_panels_hidden_basemap_fullscreen(self):
        """Verifies initial website view: full-screen basemap, top search bar, all overlays OFF, both panels hidden."""
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        html = resp.data.decode("utf-8")

        # 1. Full-screen GIS map & OSM standard basemap
        self.assertIn('<div id="map"></div>', html)
        self.assertIn('name="basemap" value="osm" checked', html)

        # 2. Large centered search bar
        self.assertIn('id="map-search-bar"', html)
        self.assertIn('placeholder="Search village, plot, survey number or location..."', html)

        # 3. Both side panels are hidden on initial startup
        self.assertIn('id="inspector-panel" style="display: none;"', html)
        self.assertIn('id="village-layer-panel" style="display: none;"', html)
        self.assertIn('id="village-active-toolbar" style="display: none;"', html)

    def test_02_panel_css_positions_left_and_right(self):
        """Verifies CSS positions: Inspector on LEFT (16px), Layer Panel on RIGHT (16px), Map in CENTRE."""
        css_path = os.path.join(parent_dir, "static", "css", "style.css")
        with open(css_path, "r", encoding="utf-8") as f:
            css = f.read()

        # Left side: Feature & Site Inspector Panel
        self.assertIn(".inspector-panel {", css)
        self.assertIn("position: absolute;", css)
        self.assertIn("left: 16px;", css)
        self.assertIn("top: 84px;", css)
        self.assertIn("width: 360px;", css)
        self.assertIn("z-index: 1000;", css)

        # Right side: Selected Village – Map Layers Panel
        self.assertIn(".village-layer-panel {", css)
        self.assertIn("right: 16px;", css)
        self.assertIn("top: 84px;", css)
        self.assertIn("width: 340px;", css)

        # Independent scrolling
        self.assertIn(".inspector-content {", css)
        self.assertIn("overflow-y: auto;", css)
        self.assertIn(".vpanel-scrollable {", css)

        # Collapsed states
        self.assertIn(".inspector-panel.collapsed {", css)
        self.assertIn(".village-layer-panel.collapsed {", css)

        # Header buttons & quick tools row (above panels, avoiding overlap)
        self.assertIn(".map-floating-layers-btn {", css)
        self.assertIn("top: 18px;", css)
        self.assertIn("left: 18px;", css)
        self.assertIn(".map-quick-tools {", css)
        self.assertIn("top: 18px;", css)
        self.assertIn("right: 18px;", css)
        self.assertIn("flex-direction: row;", css)

        # Responsive media queries
        self.assertIn("@media (max-width: 1024px)", css)
        self.assertIn("@media (max-width: 768px)", css)

    def test_03_panel_controls_minimize_close_reopen(self):
        """Verifies separate minimize/close buttons on both panels and independent reopen buttons."""
        resp = self.client.get("/")
        html = resp.data.decode("utf-8")

        # 1. Left Inspector panel has collapse and close buttons
        self.assertIn('id="inspector-collapse-btn"', html)
        self.assertIn('onclick="toggleInspectorCollapse()"', html)
        self.assertIn('onclick="closeInspector()"', html)

        # 2. Right Village Layer panel has collapse and close buttons
        self.assertIn('id="vpanel-collapse-btn"', html)
        self.assertIn('onclick="toggleVillageLayerPanelCollapse()"', html)
        self.assertIn('onclick="closeVillageLayerPanel()"', html)
        # Crucial: Right panel close button must NOT clear active village
        self.assertNotIn('onclick="clearActiveVillage()" title="Close Map Layers Panel"', html)

        # 3. Village Active Toolbar has reopen buttons for both panels
        self.assertIn('id="btn-toggle-inspector"', html)
        self.assertIn('onclick="toggleInspector()"', html)
        self.assertIn('id="btn-toggle-vpanel"', html)
        self.assertIn('onclick="toggleVillageLayerPanel()"', html)

        # 4. Map Quick Tools has reopen buttons for both panels
        self.assertIn('id="btn-toggle-inspector-tool"', html)
        self.assertIn('onclick="toggleInspector()"', html)
        self.assertIn('id="btn-toggle-vlayers-tool"', html)
        self.assertIn('onclick="toggleVillageLayerPanel()"', html)

    def test_04_js_panel_behavior_independent_toggles(self):
        """Verifies JavaScript logic: independent close/reopen, both panels opened on search, plot click left only."""
        js_path = os.path.join(parent_dir, "static", "js", "app.js")
        with open(js_path, "r", encoding="utf-8") as f:
            js = f.read()

        # 1. Panel toggle and collapse functions exist
        self.assertIn("function toggleInspector()", js)
        self.assertIn("function openInspector()", js)
        self.assertIn("function closeInspector()", js)
        self.assertIn("function toggleInspectorCollapse()", js)
        self.assertIn("function toggleVillageLayerPanel()", js)
        self.assertIn("function closeVillageLayerPanel()", js)
        self.assertIn("function toggleVillageLayerPanelCollapse()", js)

        # 2. closeVillageLayerPanel() only hides village-layer-panel
        self.assertIn('function closeVillageLayerPanel() {\n    const vp = document.getElementById("village-layer-panel");\n    if (vp) {\n        vp.style.display = "none";\n    }\n}', js)

        # 3. selectAndAnalyzeVillage displays BOTH panels
        self.assertIn('vpanel.style.display = "flex";', js)
        self.assertIn('updateInspectorForVillage(anData);', js)

        # 4. updateInspectorForVillage ensures panel visibility and explicitly shows District: Bagalkote
        self.assertIn('District: <strong>Bagalkote</strong>', js)
        self.assertIn('panel.style.display = "flex";', js)
        self.assertIn('panel.classList.add("open");', js)

        # 5. identifyAndInspectPlot updates left inspector without touching right panel
        self.assertIn('async function identifyAndInspectPlot(lat, lon)', js)
        self.assertIn('panel.style.display = "flex";', js)
        self.assertIn('panel.classList.add("open");', js)

    def test_05_village_layer_panel_switches_intact(self):
        """Verifies all required independent layer controls remain present in Selected Village – Map Layers."""
        resp = self.client.get("/")
        html = resp.data.decode("utf-8")

        # 1. Village Boundary
        self.assertIn('id="vpanel-chk-boundary"', html)

        # 2. 4 Urban Development Zones
        self.assertIn('id="vpanel-chk-urban_zone1"', html)
        self.assertIn('id="vpanel-chk-urban_zone2"', html)
        self.assertIn('id="vpanel-chk-urban_zone3"', html)
        self.assertIn('id="vpanel-chk-urban_zone4"', html)

        # 3. Road Infrastructure
        self.assertIn('id="vpanel-chk-roads"', html)
        self.assertIn('id="vpanel-chk-road_proximity_100m"', html)
        self.assertIn('id="vpanel-chk-road_proximity_250m"', html)
        self.assertIn('id="vpanel-chk-road_proximity_500m"', html)
        self.assertIn('id="vpanel-chk-road_proximity_1km"', html)

        # 4. Land Use / Land Cover (6 independent controls for 45,743 source features)
        self.assertIn('id="vpanel-chk-lulc_agriculture"', html)
        self.assertIn('id="vpanel-chk-lulc_builtup"', html)
        self.assertIn('id="vpanel-chk-lulc_water"', html)
        self.assertIn('id="vpanel-chk-lulc_forest"', html)
        self.assertIn('id="vpanel-chk-lulc_barren"', html)
        self.assertIn('id="vpanel-chk-lulc_other"', html)

    def test_06_backend_apis_and_datasets_unaffected(self):
        """Verifies GIS datasets, shapefiles, APIs, AHP calculations, and Bhoomi integration are completely preserved."""
        # 1. 217 authentic villages API
        v_resp = self.client.get("/api/villages")
        self.assertEqual(v_resp.status_code, 200)
        v_data = json.loads(v_resp.data)
        self.assertEqual(v_data["count"], 217)

        # 2. Village analysis API
        an_resp = self.client.get("/api/village/Bagalkota/analysis")
        self.assertEqual(an_resp.status_code, 200)
        an_data = json.loads(an_resp.data)
        self.assertTrue(an_data["found"])
        self.assertIn("environmental_properties", an_data)
        self.assertIn("suitability_assessment", an_data)
        self.assertIn("cost_analysis", an_data)

        # 3. Village GeoJSON boundary API
        b_resp = self.client.get("/api/village/Bagalkota/geojson")
        self.assertEqual(b_resp.status_code, 200)
        b_data = json.loads(b_resp.data)
        self.assertIn(b_data["type"], ["Feature", "FeatureCollection"])

        # 4. 6-Class LULC summary API (45,743 features)
        l_resp = self.client.get("/api/village/Bagalkota/lulc/summary")
        self.assertEqual(l_resp.status_code, 200)
        l_data = json.loads(l_resp.data)
        self.assertTrue(l_data["found"])
        self.assertIn("classes", l_data)
        self.assertEqual(len(l_data["classes"]), 6)
        self.assertEqual(l_data["total_source_features"], 45743)

        # 5. Plot identify API with Bhoomi integration
        p_resp = self.client.get("/api/plot/identify?lat=16.1819&lon=75.6980")
        self.assertEqual(p_resp.status_code, 200)
        p_data = json.loads(p_resp.data)
        self.assertTrue(p_data["found"])
        self.assertIn("bhoomi_details", p_data)
        self.assertIn("environmental_properties", p_data)

if __name__ == "__main__":
    unittest.main()
