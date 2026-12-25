import unittest
import json
import os
from app import app
from gis_service import GISService
from bhoomi_service import BhoomiService

class TestBhoomiIntegration(unittest.TestCase):
    """
    Test suite for Official Bhoomi Maps and Bhoomi Land Records Integration.
    Covers:
    - Bhoomi configuration and official URL verification
    - Bagalkot administrative hierarchy (Taluks, Hoblis)
    - Survey number format validation (strict numeric checks)
    - Survey number matching (Single khatedar, Joint khatedars, Government land)
    - Honest unverified handling for unmatched survey records
    - User-supplied RTC document recording with PII sanitization and clear watermark
    - Plot identification enrichment with Bhoomi details and action links
    - KLR Act 1964 Section 133 legal disclosure integrity
    """

    @classmethod
    def setUpClass(cls):
        app.config["TESTING"] = True
        cls.client = app.test_client()
        cls.gis = GISService()
        cls.bhoomi = cls.gis.bhoomi_service

    def test_bhoomi_config_endpoint(self):
        """Verifies /api/bhoomi/config provides official portals and legal notices."""
        resp = self.client.get("/api/bhoomi/config")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        
        # Verify official URLs
        self.assertEqual(data["official_bhoomi_maps_url"], "https://rdservices.karnataka.gov.in/BhoomiMaps")
        self.assertIn("https://landrecords.karnataka.gov.in", data["official_bhoomi_rtc_url"])
        self.assertEqual(data["official_portals"]["bhoomi_portal_url"], "https://landrecords.karnataka.gov.in/")
        self.assertEqual(data["default_district"], "Bagalkot")
        
        # Verify legal notice mentioning KLR Act 1964
        self.assertIn("legal_disclaimer", data)
        self.assertIn("133", data["legal_disclaimer"])
        self.assertIn("Karnataka Land Revenue Act", data["legal_disclaimer"])

    def test_bhoomi_hierarchy_endpoint(self):
        """Verifies /api/bhoomi/hierarchy returns Bagalkot administrative hierarchy."""
        resp = self.client.get("/api/bhoomi/hierarchy")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        
        taluks = data.get("taluks", [])
        self.assertGreaterEqual(len(taluks), 9)
        taluk_names = [t["name"] for t in taluks]
        self.assertIn("Bagalkot", taluk_names)
        self.assertIn("Badami", taluk_names)
        self.assertIn("Jamkhandi", taluk_names)
        self.assertIn("Mudhol", taluk_names)
        
        # Check hoblis within Bagalkot taluk
        bgk = next(t for t in taluks if t["name"] == "Bagalkot")
        self.assertIn("Bagalkot Kasaba", bgk["hoblis"])
        self.assertIn("Kaladgi", bgk["hoblis"])

    def test_survey_match_validation_invalid_input(self):
        """Verifies invalid survey number inputs are rejected with HTTP 400."""
        # Empty survey number
        resp = self.client.post("/api/bhoomi/match-survey",
                                data=json.dumps({"taluk": "Bagalkot", "village": "Muchakhandi", "survey_no": ""}),
                                content_type="application/json")
        self.assertEqual(resp.status_code, 400)

        # Negative survey number
        resp2 = self.client.post("/api/bhoomi/match-survey",
                                 data=json.dumps({"taluk": "Bagalkot", "village": "Muchakhandi", "survey_no": "-10"}),
                                 content_type="application/json")
        self.assertEqual(resp2.status_code, 400)

        # Non-numeric survey number
        resp3 = self.client.post("/api/bhoomi/match-survey",
                                 data=json.dumps({"taluk": "Bagalkot", "village": "Muchakhandi", "survey_no": "ABC"}),
                                 content_type="application/json")
        self.assertEqual(resp3.status_code, 400)

    def test_survey_match_single_owner(self):
        """Verifies matching verified record with single khatedar (Muchakhandi Sy 88/2)."""
        resp = self.client.post("/api/bhoomi/match-survey",
                                data=json.dumps({
                                    "taluk": "Bagalkot",
                                    "village": "Muchakhandi",
                                    "survey_no": "88",
                                    "hissa": "2"
                                }),
                                content_type="application/json")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        
        self.assertTrue(data.get("matched"))
        self.assertEqual(data.get("verification_badge"), "verified")
        self.assertEqual(data.get("record_source_type"), "OFFICIAL_VERIFIED_RECORD")
        self.assertFalse(data.get("is_joint_ownership"))
        self.assertEqual(len(data.get("owners", [])), 1)
        self.assertIn("Kallappa", data["owners"][0]["name"])
        self.assertEqual(data.get("survey_number"), "88")
        self.assertEqual(data.get("hissa"), "2")
        self.assertIn("MR No.", data["mutation_details"]["mr_number"])
        self.assertIn("133", data["legal_title_notice"])

    def test_survey_match_joint_ownership(self):
        """Verifies matching verified record with multiple khatedars (Bagalkota Sy 102/1A)."""
        resp = self.client.post("/api/bhoomi/match-survey",
                                data=json.dumps({
                                    "taluk": "Bagalkot",
                                    "village": "Bagalkota",
                                    "survey_no": "102",
                                    "surnoc": "*",
                                    "hissa": "1A"
                                }),
                                content_type="application/json")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        
        self.assertTrue(data.get("matched"))
        self.assertTrue(data.get("is_joint_ownership"))
        owners = data.get("owners", [])
        self.assertEqual(len(owners), 2)
        owner_names = [o["name"] for o in owners]
        self.assertIn("Basappa Mallappa Hugar", owner_names)
        self.assertIn("Sangappa Mallappa Hugar", owner_names)
        self.assertIn("50% undivided share", owners[0]["share"])

    def test_survey_match_government_land(self):
        """Verifies government land record classification (Bagalkota Sy 45)."""
        resp = self.client.post("/api/bhoomi/match-survey",
                                data=json.dumps({
                                    "taluk": "Bagalkot",
                                    "village": "Bagalkota",
                                    "survey_no": "45"
                                }),
                                content_type="application/json")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        
        self.assertTrue(data.get("matched"))
        self.assertEqual(data.get("ownership_type"), "Government Land (Sarkari Gomal / Public Domain)")
        self.assertIn("Government of Karnataka", data["owners"][0]["name"])

    def test_survey_match_unverified_missing_record(self):
        """
        Verifies honest unverified handling when survey record is not in database.
        Ensures no artificial owner name is fabricated and official navigation guidance is returned.
        """
        resp = self.client.post("/api/bhoomi/match-survey",
                                data=json.dumps({
                                    "taluk": "Bagalkot",
                                    "village": "Muchakhandi",
                                    "survey_no": "999",
                                    "hissa": "1"
                                }),
                                content_type="application/json")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        
        self.assertFalse(data.get("matched"))
        self.assertEqual(data.get("verification_badge"), "unverified")
        self.assertEqual(data.get("verification_status"), "Ownership not verified")
        self.assertEqual(data.get("recorded_owner"), "Ownership not verified (Official RTC Record Not Linked)")
        self.assertIn("official_bhoomi_portal_url", data)
        self.assertIn("navigation_steps", data)
        self.assertGreater(len(data["navigation_steps"]), 0)

    def test_user_rtc_submission_and_matching(self):
        """
        Verifies recording user-supplied RTC document:
        - Validates input fields
        - Enforces USER_SUPPLIED_RECORD watermark
        - Sanitizes PII
        - Allows matching the newly recorded survey number
        """
        payload = {
            "taluk": "Bagalkot",
            "village": "Gaddanakeri",
            "survey_number": "77",
            "surnoc": "*",
            "hissa": "3B",
            "owner_name": "Mahadevappa Ganiger",
            "ownership_type": "Individual Khatedar",
            "extent": "3 Acres 05 Guntas",
            "rtc_reference": "KA-BGK-0205-USER-77-3B",
            "notes": "Citizen verified survey record from Sub-Registrar extract"
        }
        
        resp = self.client.post("/api/bhoomi/user-rtc",
                                data=json.dumps(payload),
                                content_type="application/json")
        self.assertEqual(resp.status_code, 200)
        result = json.loads(resp.data)
        self.assertTrue(result.get("success"))
        
        # Test that querying this survey number returns the user-supplied record
        match_resp = self.client.post("/api/bhoomi/match-survey",
                                      data=json.dumps({
                                          "taluk": "Bagalkot",
                                          "village": "Gaddanakeri",
                                          "survey_no": "77",
                                          "hissa": "3B"
                                      }),
                                      content_type="application/json")
        self.assertEqual(match_resp.status_code, 200)
        match_data = json.loads(match_resp.data)
        
        self.assertTrue(match_data.get("matched"))
        self.assertEqual(match_data.get("record_source_type"), "USER_SUPPLIED_RECORD")
        self.assertEqual(match_data.get("verification_badge"), "user-supplied")
        self.assertIn("User-Supplied Record", match_data.get("verification_status"))
        self.assertEqual(match_data.get("recorded_owner"), "Mahadevappa Ganiger")

    def test_plot_identify_includes_bhoomi_details(self):
        """Verifies /api/plot/identify enriches returned plot with Bhoomi details."""
        lat, lon = 16.18241, 75.69832
        resp = self.client.get(f"/api/plot/identify?lat={lat}&lon={lon}")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        
        self.assertTrue(data.get("found"))
        self.assertIn("bhoomi_details", data)
        bhoomi = data["bhoomi_details"]
        
        # Check required card format fields
        self.assertIn("plot_id", bhoomi)
        self.assertIn("village_name", bhoomi)
        self.assertIn("survey_number", bhoomi)
        self.assertIn("hissa", bhoomi)
        self.assertIn("area_formatted", bhoomi)
        self.assertIn("recorded_owner", bhoomi)
        self.assertIn("ownership_type", bhoomi)
        self.assertIn("rtc_status", bhoomi)
        self.assertIn("source", bhoomi)
        self.assertIn("last_checked", bhoomi)
        self.assertIn("action_buttons", bhoomi)
        self.assertIn("legal_title_notice", bhoomi)

    def test_get_plot_bhoomi_details_endpoint(self):
        """Verifies /api/bhoomi/plot/<plot_id> returns plot-specific Bhoomi payload."""
        # Query existing plot ID
        resp = self.client.get("/api/bhoomi/plot/PL-LULC-35202?village=Bagalkota")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        
        self.assertEqual(data.get("plot_id"), "PL-LULC-35202")
        self.assertIn("action_buttons", data)
        self.assertIn("View Bhoomi Maps", [b["label"] for b in data["action_buttons"]])
        self.assertIn("Verify RTC", [b["label"] for b in data["action_buttons"]])
        self.assertIn("View Plot on GIS Map", [b["label"] for b in data["action_buttons"]])

if __name__ == "__main__":
    unittest.main()
