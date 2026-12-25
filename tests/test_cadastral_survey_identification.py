import json
import unittest
from app import app, gis_service


class TestCadastralSurveyIdentification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()

    def test_01_muchakhandi_parcels_distinct_and_no_owner_leak(self):
        """Sy 31 and Sy 88 in Muchakhandi must return distinct polygons and NEVER leak Sy 88's owner onto Sy 31."""
        sy31 = gis_service.identify_plot(16.147569, 75.656947)
        sy88 = gis_service.identify_plot(16.167136, 75.656906)

        self.assertTrue(sy31.get("cadastral_available"))
        self.assertTrue(sy88.get("cadastral_available"))
        self.assertEqual(sy31.get("survey_number"), "31")
        self.assertEqual(sy88.get("survey_number"), "88")
        self.assertNotEqual(sy31.get("plot_id"), sy88.get("plot_id"))

        # Sy 31 has no RTC owner linked -> must NOT display Sy 88's Pattanashetti
        self.assertIn("Owner Information Not Available", sy31.get("owner_name", ""))
        self.assertFalse(sy31.get("bhoomi_details", {}).get("is_verified"))
        self.assertIn("Pattanashetti", sy88.get("owner_name", ""))
        self.assertTrue(sy88.get("bhoomi_details", {}).get("is_verified"))

    def test_02_bagalakota_sy102_vs_sy217_and_preferred_parcel_id(self):
        """Bagalakota Sy 102 and Sy 217 must return separate genuine Bhoomi polygons; preferred parcel_id works."""
        p102 = gis_service.identify_plot(16.162071, 75.688898)
        p217 = gis_service.identify_plot(16.180325, 75.689386)

        self.assertEqual(p102.get("survey_number"), "102")
        self.assertEqual(p217.get("survey_number"), "217")
        self.assertIn("Hugar", p102.get("owner_name", ""))
        self.assertIn("Owner Information Not Available", p217.get("owner_name", ""))
        self.assertNotIn("Hugar", p217.get("owner_name", ""))

        # Explicit preferred parcel_id lookup through Flask endpoint
        resp = self.client.get("/api/plot/identify?lat=16.180325&lon=75.689386&parcel_id=CAD-BHM-BGK-1-217")
        self.assertEqual(resp.status_code, 200)
        d = json.loads(resp.data)
        self.assertEqual(d.get("plot_id"), "CAD-BHM-BGK-1-217")
        self.assertEqual(d.get("survey_number"), "217")

    def test_03_cadastral_at_location_endpoint_returns_village_parcels(self):
        """/api/cadastral/at-location returns individual village survey boundaries for genuine villages."""
        resp = self.client.get("/api/cadastral/at-location?lat=16.147569&lon=75.656947")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertEqual(data.get("type"), "FeatureCollection")
        self.assertTrue(data.get("cadastral_available"))
        self.assertEqual(data.get("village"), "Muchakhandi")
        features = data.get("features", [])
        self.assertGreater(len(features), 400)
        # Ensure yellow overlay metadata includes label_text & hissa
        sample_props = next(f["properties"] for f in features if str(f["properties"].get("survey_no")) == "31")
        self.assertIn("label_text", sample_props)
        self.assertEqual(sample_props["survey_no"], "31")

    def test_04_bhoomi_strict_hissa_matching_never_leaks(self):
        """Explicit different hissa (e.g., 102 Hissa 2) must not inherit Hissa 1A's owners."""
        bhoomi = gis_service.bhoomi_service
        mismatch = bhoomi.match_survey_number(taluk="Bagalkot", hobli="Kasaba", village="Bagalkota", survey_no="102", surnoc="*", hissa="2")
        self.assertFalse(mismatch.get("matched"))
        exact = bhoomi.match_survey_number(taluk="Bagalkot", hobli="Kasaba", village="Bagalkota", survey_no="102", surnoc="*", hissa="1A")
        self.assertTrue(exact.get("matched"))
        self.assertIn("Basappa", exact.get("recorded_owner", ""))

    def test_05_area_comes_from_utm_cadastral_geometry(self):
        """Muchakhandi Sy 31 area must match projected UTM EPSG:32643 cadastral polygon (~18.08 Acres)."""
        sy31 = gis_service.identify_plot(16.147569, 75.656947)
        acres = sy31.get("land_area", {}).get("acres", 0)
        self.assertAlmostEqual(acres, 18.08, delta=0.15)

    def test_06_survey_boundaries_toggle_control_and_css(self):
        """Verify Survey Boundaries toggle exists above zoom controls, defaults OFF, and never blocks zoom."""
        import os
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(base, "static", "js", "app.js"), "r", encoding="utf-8") as f:
            js = f.read()
        with open(os.path.join(base, "static", "css", "style.css"), "r", encoding="utf-8") as f:
            css = f.read()

        self.assertIn("SurveyBoundariesControl", js)
        self.assertIn('id="btn-survey-boundaries"', js)
        self.assertIn("let showSurroundingSurveyBoundaries = false;", js)
        self.assertIn("toggleSurroundingSurveyBoundaries", js)
        self.assertIn("syncSurveyBoundariesControlState", js)
        self.assertLess(js.index("new SurveyBoundariesControl().addTo(map)"), js.index("L.control.zoom("))
        self.assertIn(".cadastral-boundaries-ctrl", css)
        self.assertIn(".cadastral-boundaries-toggle-btn.is-on", css)

    def test_07_inspector_and_owner_list_sync_fields(self):
        """Verify plot API returns complete survey/hissa/village/taluk/district/extent/RTC fields for sync."""
        sy102 = gis_service.identify_plot(16.162071, 75.688898)
        for k in ("survey_number", "hissa", "surnoc", "village_name", "taluk", "district", "recorded_extent", "owner_name"):
            self.assertIn(k, sy102)
        self.assertEqual(sy102["survey_number"], "102")
        self.assertEqual(sy102["hissa"], "1A")
        self.assertTrue(sy102["bhoomi_details"].get("rtc_reference"))

        # Adjacent unlinked parcel must display Owner Information Not Available
        sy217 = gis_service.identify_plot(16.180325, 75.689386)
        self.assertEqual(sy217["survey_number"], "217")
        self.assertEqual(sy217["owner_name"], "Owner Information Not Available")
        self.assertEqual(sy217["owners"], [])


if __name__ == "__main__":
    unittest.main()
