import unittest
import os
import re
from app import app

class TestToolbarAndInspectorUpdate(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.client.testing = True
        
        with open("templates/index.html", "r", encoding="utf-8") as f:
            self.html = f.read()
            
        with open("static/js/app.js", "r", encoding="utf-8") as f:
            self.js = f.read()

        with open("static/css/style.css", "r", encoding="utf-8") as f:
            self.css = f.read()

    def test_01_top_left_toolbar_and_bottom_center_toolbar(self):
        """
        Verify Requirement 1:
        Top-left toolbar has ONLY Map Layers and My Location.
        Bottom-center toolbar has Measure Length, Measure Area, Draw Polygon.
        """
        top_left_idx = self.html.find('id="map-top-left-toolbar"')
        self.assertNotEqual(top_left_idx, -1, "Top-left toolbar must exist")
        
        btn_layers = self.html.find('id="btn-floating-layers"', top_left_idx)
        btn_my_loc = self.html.find('id="btn-my-location"', top_left_idx)
        self.assertTrue(top_left_idx < btn_layers < btn_my_loc, "Top-left toolbar must contain Map Layers then My Location")

        # Bottom-center toolbar
        bottom_toolbar_idx = self.html.find('id="map-bottom-center-toolbar"')
        self.assertNotEqual(bottom_toolbar_idx, -1, "Bottom-center toolbar must exist")

        btn_m_len = self.html.find('id="btn-tool-measure-length"', bottom_toolbar_idx)
        btn_m_area = self.html.find('id="btn-tool-measure-area"', bottom_toolbar_idx)
        btn_draw = self.html.find('id="btn-tool-draw-polygon"', bottom_toolbar_idx)

        self.assertTrue(bottom_toolbar_idx < btn_m_len < btn_m_area < btn_draw,
                        "Bottom-center toolbar order: Measure Length -> Measure Area -> Draw Polygon")

        # Verify measurement tools are NOT in top-left toolbar
        top_left_end = self.html.find('</div>', btn_my_loc)
        top_left_block = self.html[top_left_idx:top_left_end+6]
        self.assertNotIn('id="btn-tool-measure-length"', top_left_block)
        self.assertNotIn('id="btn-tool-measure-area"', top_left_block)
        self.assertNotIn('id="btn-tool-draw-polygon"', top_left_block)

    def test_02_bhuvan_menu_removed_but_gwis_dataset_supported(self):
        """Verify old Bhuvan toolbar/menus are completely removed from DOM."""
        self.assertNotIn("bhuvan-gis-toolbar-wrapper", self.html)
        self.assertNotIn("btn-quick-bhuvan-tools", self.html)
        self.assertNotIn("bhuvan-gw-modal", self.html)
        self.assertNotIn("bhuvan-add-layer-modal", self.html)
        self.assertNotIn("bhuvan-aoi-modal", self.html)

    def test_03_floating_measurement_panels_and_actions(self):
        """Verify floating HUD panels exist for the 3 measurement/drawing tools."""
        self.assertIn('id="gis-measure-length-panel"', self.html)
        self.assertIn('id="gis-measure-area-panel"', self.html)
        self.assertIn('id="gis-draw-poly-panel"', self.html)

        # Verify action buttons inside panels
        self.assertIn('onclick="finishMeasureLength()"', self.html)
        self.assertIn('onclick="resetMeasureLength()"', self.html)
        self.assertIn('onclick="finishMeasureArea()"', self.html)
        self.assertIn('onclick="resetMeasureArea()"', self.html)
        self.assertIn('onclick="finishDrawPolygon()"', self.html)
        self.assertIn('onclick="resetDrawPolygon()"', self.html)

    def test_04_js_measurement_engine_functions(self):
        """Verify all required measurement and draw JS functions are declared."""
        functions = [
            "function toggleMeasureLengthTool()",
            "function onMeasureLengthMapClick(",
            "function finishMeasureLength()",
            "function resetMeasureLength()",
            "function toggleMeasureAreaTool()",
            "function onMeasureAreaMapClick(",
            "function finishMeasureArea()",
            "function resetMeasureArea()",
            "function toggleDrawPolygonTool()",
            "function onDrawPolyMapClick(",
            "function finishDrawPolygon()",
            "function resetDrawPolygon()",
            "function deactivateMeasureTools(",
            "function calculatePolygonGeodesicMetrics("
        ]
        for fn in functions:
            self.assertIn(fn, self.js, f"Missing function: {fn}")

    def test_05_map_zoom_capability(self):
        """Verify map maxZoom has been configured to 22 without artificial zoom caps."""
        self.assertIn("maxZoom: 22", self.js)
        self.assertIn("maxNativeZoom: 19", self.js)

    def test_06_groundwater_table_depth_information(self):
        """
        Verify Requirement 2:
        Groundwater table depth displays:
        'Groundwater table depth: Not available for this parcel in the connected dataset.'
        and includes regional estimate with source and scale.
        """
        resp = self.client.get("/api/plot/identify?lat=16.18241&lon=75.69875")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data.get("found"))
        
        env = data.get("environmental_properties", {})
        add_env = env.get("additional_environmental_properties", {})
        gw = add_env.get("groundwater", {})
        
        self.assertIn("Groundwater table depth: Not available for this parcel in the connected dataset.", gw.get("depth_to_groundwater_table", ""))
        self.assertTrue(gw.get("is_regional_estimate", False))
        self.assertIn("8.0 m", gw.get("regional_pre_monsoon_depth", ""))
        self.assertIn("3.5 m", gw.get("regional_post_monsoon_depth", ""))
        self.assertIn("ISRO/NRSC Bhuvan GWIS", gw.get("source", ""))

    def test_07_depth_of_hard_rock_strata_information(self):
        """
        Verify Requirement 3:
        Depth of hard-rock strata displays:
        'Depth to hard-rock strata: Not available in the connected datasets.'
        and includes regional GSI weathered rock / overburden estimate.
        """
        resp = self.client.get("/api/plot/identify?lat=16.18241&lon=75.69875")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data.get("found"))
        
        env = data.get("environmental_properties", {})
        geo = env.get("geology", {})
        
        self.assertIn("Depth to hard-rock strata: Not available in the connected datasets.", geo.get("depth_to_hard_rock_strata", ""))
        self.assertTrue(geo.get("is_regional_estimate", False))
        self.assertIn("Kaladgi", geo.get("geological_formation", ""))
        self.assertIn("2.0 m – 6.5 m", geo.get("regional_weathered_rock_zone", ""))
        self.assertIn("1.2 m – 3.8 m", geo.get("regional_overburden_depth", ""))
        self.assertIn("Geological Survey of India (GSI)", geo.get("geological_source", ""))

    def test_08_building_foundation_preliminary_assessment_and_disclaimer(self):
        """
        Verify Requirement 4:
        Preliminary Foundation Site Assessment contains mandatory statutory disclaimer:
        'GIS-based site information is intended for preliminary planning and screening.
        Actual foundation design requires site-specific geotechnical investigation,
        soil testing, groundwater assessment and qualified engineering evaluation.'
        """
        resp = self.client.get("/api/plot/identify?lat=16.18241&lon=75.69875")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        env = data.get("environmental_properties", {})
        found = env.get("foundation_assessment", {})
        
        expected_disclaimer = (
            "GIS-based site information is intended for preliminary planning and screening. "
            "Actual foundation design requires site-specific geotechnical investigation, "
            "soil testing, groundwater assessment and qualified engineering evaluation."
        )
        self.assertEqual(found.get("mandatory_disclaimer"), expected_disclaimer)
        self.assertIn("IS 1893:2016 Zone II", found.get("seismic_zone", ""))

    def test_09_current_landowner_information_2026_and_unverified(self):
        """
        Verify Requirement 5:
        Verified demo parcel returns 2026 record date and 'Officially verified'.
        Unverified parcel returns 'Current landowner details could not be verified from the connected official records.'
        and links to official Bhoomi portal (https://landrecords.karnataka.gov.in/).
        """
        # Verified plot
        resp_ver = self.client.get("/api/plot/identify?lat=16.18241&lon=75.69875")
        self.assertEqual(resp_ver.status_code, 200)
        data_ver = resp_ver.get_json()
        bhoomi_ver = data_ver.get("bhoomi_details", {})
        self.assertTrue(bhoomi_ver.get("is_verified"))
        self.assertEqual(bhoomi_ver.get("rtc_year"), "2026")
        self.assertEqual(bhoomi_ver.get("verification_status"), "Officially verified")
        self.assertIn("Hugar", bhoomi_ver.get("recorded_owner", ""))

        # Unverified plot
        resp_unver = self.client.get("/api/plot/identify?lat=16.195&lon=75.72")
        self.assertEqual(resp_unver.status_code, 200)
        data_unver = resp_unver.get_json()
        bhoomi_unver = data_unver.get("bhoomi_details", {})
        self.assertFalse(bhoomi_unver.get("is_verified"))
        self.assertEqual(
            bhoomi_unver.get("recorded_owner"),
            "Current landowner details could not be verified from the connected official records."
        )
        self.assertEqual(
            bhoomi_unver.get("verification_status"),
            "Official source linked – not verified within the portal"
        )
        self.assertEqual(
            bhoomi_unver.get("bhoomi_portal_url"),
            "https://landrecords.karnataka.gov.in/"
        )

    def test_10_land_parcel_ownership_record_assessment_table(self):
        """Verify Land Parcel & Ownership Assessment Table in app.js."""
        self.assertIn('gis-assessment-container', self.js)
        self.assertIn('gis-assessment-table', self.js)
        self.assertIn('Property / Parameter', self.js)
        self.assertIn('Owner Name', self.js)
        self.assertIn('Bhoomi', self.js)
        self.assertIn('Open Official Bhoomi Land Records', self.js)

    def test_11_feature_and_site_inspector_single_structured_table(self):
        """Verify single structured 24-parameter assessment table in app.js."""
        self.assertIn('gis-assessment-table', self.js)
        self.assertIn('Groundwater Table Depth (GWT)', self.js)
        self.assertIn('Hard-Rock Strata Depth', self.js)
        self.assertIn('RL / Ground Elevation', self.js)
        self.assertIn('Estimated Land Value', self.js)
        self.assertIn('Urban Suitability Zone', self.js)
        self.assertIn('Environmental Constraints', self.js)

    def test_12_css_styling_bottom_center_toolbar_and_hud(self):
        """Verify styling for .map-bottom-center-toolbar, accordion, and compact floating HUD in style.css."""
        self.assertIn(".map-bottom-center-toolbar", self.css)
        self.assertIn(".inspector-accordion", self.css)
        self.assertIn(".inspector-accordion-section", self.css)
        self.assertIn(".geotechnical-disclaimer-box", self.css)
        self.assertIn(".bhoomi-7section-card", self.css)
        self.assertIn(".gis-floating-hud", self.css)
        self.assertIn("bottom: 78px;", self.css)

if __name__ == "__main__":
    unittest.main()
