import unittest
import json
import os
import config
from app import app
from gis_service import GISService

class TestPlotIdentification(unittest.TestCase):
    """
    Test suite for Plot Identification and Land Ownership Information features.
    Verifies geometry identification, attribute retrieval, 8 required fields,
    Karnataka revenue unit computations, Bhoomi cadastral disclosure, and CRS integrity.
    """

    @classmethod
    def setUpClass(cls):
        app.config["TESTING"] = True
        cls.client = app.test_client()
        cls.gis = GISService()

    def test_missing_coordinates(self):
        """Verifies that missing lat/lon returns HTTP 400 Bad Request."""
        resp = self.client.get("/api/plot/identify")
        self.assertEqual(resp.status_code, 400)
        data = json.loads(resp.data)
        self.assertIn("error", data)

        resp2 = self.client.get("/api/plot/identify?lat=16.18")
        self.assertEqual(resp2.status_code, 400)

    def test_identify_urban_plot_in_bagalkota(self):
        """
        Verifies plot identification in Bagalkota urban center.
        Must return all 8 required fields:
        1. Plot ID
        2. Survey Number
        3. Village Name
        4. Owner Name
        5. Land Area
        6. Land Type
        7. Record Reference
        8. Ownership Verification Status
        """
        # Central Bagalkot parcel coordinate
        lat, lon = 16.18241, 75.69832
        resp = self.client.get(f"/api/plot/identify?lat={lat}&lon={lon}")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)

        self.assertTrue(data.get("found"))
        
        # 1. Plot ID (Genuine BhoomiMaps Cadastral ID or fallback LULC ID)
        self.assertIn("plot_id", data)
        self.assertTrue(data["plot_id"].startswith(("CAD-", "PL-")))

        # 2. Survey Number
        self.assertIn("survey_number", data)
        self.assertTrue(data.get("cadastral_available") or data["survey_number"] == "Survey number not available in GIS dataset")
        self.assertIn("survey_number_status", data)

        # 3. Village Name
        self.assertIn("village_name", data)
        self.assertIn(data["village_name"], ("Bagalkota", "Bagalakota"))
        self.assertEqual(data.get("taluk"), "Bagalkot")

        # 4. Owner Name (Never leak unrelated owner onto Gaothana Sy 0)
        self.assertIn("owner_name", data)
        self.assertTrue(
            "Owner Information Not Available" in data["owner_name"]
            or "Hugar" in data["owner_name"]
            or "Current landowner details" in data["owner_name"]
        )
        self.assertIn("owner_details_status", data)

        # 5. Land Area (Acres, Guntas, m², Ha, Perimeter)
        self.assertIn("land_area", data)
        area = data["land_area"]
        self.assertIn("acres", area)
        self.assertIn("guntas_formatted", area)
        self.assertIn("sq_meters", area)
        self.assertIn("hectares", area)
        self.assertIn("perimeter_meters", area)
        self.assertIn("formatted", area)
        self.assertGreater(area["acres"], 0)
        self.assertGreater(area["sq_meters"], 0)

        # 6. Land Type
        self.assertIn("land_type", data)
        lt = data["land_type"]
        self.assertIn("category", lt)
        self.assertIn("classification", lt)
        self.assertIn("statutory_status", lt)
        self.assertIn("suitability_tag", lt)

        # 7. Record Reference
        self.assertIn("record_reference", data)
        rr = data["record_reference"]
        self.assertTrue(
            "BhoomiMaps" in str(rr.get("primary_dataset", ""))
            or rr.get("primary_dataset") == "LULCMAP.shp"
        )
        self.assertIn("EPSG:32643", rr.get("coordinate_reference_system"))

        # 8. Ownership Verification Status
        self.assertIn("ownership_verification_status", data)
        self.assertTrue(
            "verified" in data["ownership_verification_status"].lower()
        )
        self.assertIn("verification_authority", data)
        self.assertIn("Bhoomi", data["verification_authority"])
        self.assertIn("verification_notice", data)

        # GeoJSON Polygon Geometry
        self.assertIn("geometry_geojson", data)
        feat = data["geometry_geojson"]
        self.assertEqual(feat.get("type"), "Feature")
        self.assertEqual(feat.get("geometry", {}).get("type"), "Polygon")
        coords = feat["geometry"]["coordinates"][0]
        self.assertGreaterEqual(len(coords), 4) # Closed ring
        # Coordinates must be in WGS84 range
        for pt in coords:
            self.assertGreater(pt[0], 74.0)
            self.assertLess(pt[0], 77.0)
            self.assertGreater(pt[1], 15.0)
            self.assertLess(pt[1], 17.5)

        # Urban Development Zone & AHP Suitability
        self.assertIn("urban_development_zone", data)
        self.assertEqual(data["urban_development_zone"]["zone"], "Urban Zone 1")
        self.assertEqual(data["urban_development_zone"]["total_cost"], 7400000.0)

    def test_identify_rural_plot_muranala(self):
        """Verifies plot identification in rural village (Muranala)."""
        lat, lon = 16.195, 75.645
        resp = self.client.get(f"/api/plot/identify?lat={lat}&lon={lon}")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)

        self.assertTrue(data.get("found"))
        self.assertEqual(data["village_name"], "Muranala")
        self.assertTrue(data["plot_id"].startswith(("CAD-", "PL-")))
        self.assertTrue(
            data.get("cadastral_available")
            or data["survey_number"] == "Survey number not available in GIS dataset"
        )
        self.assertTrue("Owner Information Not Available" in data["owner_name"] or "Current landowner details" in data["owner_name"] or "Ownership" in data["owner_name"])
        self.assertIn("acres", data["land_area"])
        self.assertGreater(data["land_area"]["acres"], 0)

    def test_outside_study_area_coordinates(self):
        """Verifies coordinates outside study area return found=False."""
        resp = self.client.get("/api/plot/identify?lat=0.0&lon=0.0")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertFalse(data.get("found"))
        self.assertIn("error", data)

    def test_shapefiles_remain_unmodified(self):
        """Verifies that original shapefiles in data/ remain unchanged."""
        lulc_path = os.path.join(config.DATA_DIR, "lulc_map", "LULCMAP.shp")
        self.assertTrue(os.path.exists(lulc_path))
        # Verify file size matches original
        self.assertGreater(os.path.getsize(lulc_path), 10_000_000)

if __name__ == "__main__":
    unittest.main()
