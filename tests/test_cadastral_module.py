import unittest
import json
import os
from app import app
from cadastral_service import CadastralService
import config

class TestCadastralModule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.service = CadastralService(config.BASE_DIR)

    def test_cadastral_geojson_endpoint(self):
        """Verifies /api/cadastral/geojson returns valid FeatureCollection with authentic parcels."""
        resp = self.client.get("/api/cadastral/geojson")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertEqual(data.get("type"), "FeatureCollection")
        features = data.get("features", [])
        self.assertGreaterEqual(len(features), 5)

        first = features[0]
        self.assertIn("properties", first)
        p = first["properties"]
        self.assertIn("parcel_id", p)
        self.assertIn("survey_no", p)
        self.assertIn("village", p)
        self.assertIn("area_acres", p)
        self.assertIn("recorded_owner", p)
        self.assertIn("verification_status", p)

    def test_village_cadastral_endpoint(self):
        """Verifies village-specific cadastral endpoint for Bagalkota."""
        resp = self.client.get("/api/village/Bagalkota/cadastral/geojson")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        features = data.get("features", [])
        self.assertGreaterEqual(len(features), 3)
        for f in features:
            self.assertIn(f["properties"]["village"], ("Bagalkota", "Bagalakota"))

    def test_survey_parcel_matching_engine(self):
        """Tests survey parcel matching by village, survey_no, and hissa."""
        match = self.service.match_survey_parcel(village="Bagalkota", survey_no="102", surnoc="*", hissa="1A")
        self.assertTrue(match.get("matched"))
        self.assertEqual(match["parcel_id"], "CAD-BHM-BGK-1-102")
        self.assertTrue("Hugar" in match.get("recorded_owner") or "Mallappa" in match.get("recorded_owner") or "Mallikarjun" in match.get("recorded_owner"))

        # Test joint khatedars
        self.assertIn("joint_khatedars", match)
        self.assertGreaterEqual(len(match["joint_khatedars"]), 2)

    def test_government_sarkari_parcel_matching(self):
        """Tests government / Gaothana / kharab land parcel handling (Bhoomi Sy 0 & Bhoomi Sy 45 RTC)."""
        match = self.service.match_survey_parcel(village="Bagalkota", survey_no="0")
        self.assertTrue(match.get("matched"))
        self.assertEqual(match.get("survey_no"), "0")
        bhoomi_45 = self.service.bhoomi_service.match_survey_number(taluk="Bagalkot", hobli="Kasaba", village="Bagalkota", survey_no="45")
        self.assertTrue(bhoomi_45.get("matched"))
        self.assertTrue("Government" in bhoomi_45.get("ownership_type", "") or "Sarkari" in bhoomi_45.get("recorded_owner", ""))

    def test_cadastral_spatial_point_in_polygon(self):
        """Tests spatial point-in-polygon lookup for a genuine Bhoomi parcel coordinate."""
        # Point inside genuine Bagalakota Survey No. 102 (CAD-BHM-BGK-1-102)
        res = self.service.find_cadastral_parcel(16.162071, 75.688898)
        self.assertTrue(res.get("found"))
        self.assertEqual(res.get("survey_number"), "102")
        self.assertEqual(res.get("parcel_id"), "CAD-BHM-BGK-1-102")

        # Point outside any cadastral parcel
        res_out = self.service.find_cadastral_parcel(16.50, 75.90)
        self.assertFalse(res_out.get("found"))

    def test_cadastral_import_pipeline_validation(self):
        """Tests importing a new GeoJSON cadastral parcel via API, then cleans up the test parcel."""
        new_parcel = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {
                        "survey_no": "999",
                        "hissa": "1",
                        "village": "Muchakhandi",
                        "recorded_owner": "Test Agri Trust",
                        "area_acres": 4.5
                    },
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [[[75.65, 16.15], [75.66, 16.15], [75.66, 16.16], [75.65, 16.16], [75.65, 16.15]]]
                    }
                }
            ]
        }
        try:
            resp = self.client.post("/api/cadastral/import", json={
                "village": "Muchakhandi",
                "geojson": new_parcel,
                "verification_authority": "Survey Settlement & Land Records"
            })
            self.assertEqual(resp.status_code, 200)
            data = json.loads(resp.data)
            self.assertEqual(data.get("status"), "success")
            self.assertGreaterEqual(data.get("imported_features"), 1)
        finally:
            from app import gis_service
            gis_service.cadastral_service.delete_imported_parcel("CAD-IMP-muchakhandi-999-1")
            self.service.delete_imported_parcel("CAD-IMP-muchakhandi-999-1")

    def test_cadastral_audit_summary_status(self):
        """Verifies audit summary returns PARTIALLY COMPLETE with all mandatory transparency fields."""
        audit = self.service.get_audit_summary()
        self.assertEqual(audit["status"], "PARTIALLY COMPLETE")
        for key in ["data_present", "missing_data", "source_department", "last_updated",
                    "geographic_coverage", "coordinate_reference_system", "geometry_validation_status",
                    "verification_status", "analytical_limitations"]:
            self.assertIn(key, audit, f"Missing required audit field: {key}")

if __name__ == "__main__":
    unittest.main()
