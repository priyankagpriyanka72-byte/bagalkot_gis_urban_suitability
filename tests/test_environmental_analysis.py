import unittest
import json
import os
from app import app
from environmental_service import environmental_service

class TestEnvironmentalAnalysis(unittest.TestCase):
    """
    Test suite for Area-Wise Environmental and Land Property Analysis.
    Verifies authentic NASA SRTM 30m DEM elevation and slope zonal calculations,
    NBSS&LUP soil classification, IMD 30-year normal vs KSNDMC monitored rainfall,
    K-GIS LULC land information, CGWB groundwater potential, and flood/waterbody proximity.
    """

    @classmethod
    def setUpClass(cls):
        app.config["TESTING"] = True
        cls.client = app.test_client()
        cls.env = environmental_service

    def test_datasets_integrity(self):
        """Verify that authentic GIS datasets and DEM are properly initialized."""
        self.assertIsNotNone(self.env._dem, "NASA SRTM 30m DEM tile N16E075.hgt must be loaded in memory")
        self.assertEqual(self.env._dem.shape, (3601, 3601), "SRTM 1 arc-second tile dimensions must be 3601x3601")
        self.assertTrue(len(self.env._soil_records) > 0, "NBSS&LUP soil shapefile must be indexed")
        self.assertTrue(len(self.env._rainfall_shapes) > 0, "KSNDMC rainfall isohyet shapefile must be indexed")
        self.assertTrue(len(self.env._geom_records) > 0, "Geomorphology shapefile must be indexed")

    def test_plot_environment_missing_coordinates(self):
        """Verify HTTP 400 Bad Request when latitude or longitude is missing."""
        resp = self.client.get("/api/plot/environment")
        self.assertEqual(resp.status_code, 400)
        data = json.loads(resp.data)
        self.assertIn("error", data)

        resp2 = self.client.get("/api/plot/environment?lat=16.18")
        self.assertEqual(resp2.status_code, 400)

    def test_plot_environment_urban_center(self):
        """
        Verify complete environmental and land properties for a plot in Bagalkot urban center.
        Coordinates: 16.18241°N, 75.69832°E
        """
        resp = self.client.get("/api/plot/environment?lat=16.18241&lon=75.69832")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)

        self.assertTrue(data.get("found"))
        self.assertEqual(data.get("target_type"), "plot")
        self.assertIn("plot_id", data)

        # 1. Average Annual Rainfall
        rf = data.get("rainfall", {})
        self.assertEqual(rf.get("status"), "Available")
        self.assertAlmostEqual(rf.get("long_term_annual_average_rainfall_mm"), 543.4, delta=1.0)
        self.assertIn("1991–2020", rf.get("long_term_rainfall_period"))
        self.assertIn("IMD", rf.get("long_term_source"))
        self.assertIsNotNone(rf.get("monitored_annual_rainfall_mm"))
        self.assertIn("2023", rf.get("monitored_period"))
        self.assertIn("climatological_distinction_note", rf)
        self.assertIn("Northern Dry Zone", rf.get("rainfall_zone"))

        # 2. Soil Type
        so = data.get("soil", {})
        self.assertEqual(so.get("status"), "Available")
        self.assertTrue("Urban Built-up" in so.get("soil_type") or "Black" in so.get("soil_type"))
        self.assertIn("NBSS&LUP", so.get("source"))

        # 3. Slope
        sl = data.get("slope", {})
        self.assertEqual(sl.get("status"), "Available")
        self.assertIsNotNone(sl.get("average_slope_degrees"))
        self.assertIsNotNone(sl.get("average_slope_percent"))
        self.assertIn("Slope", sl.get("slope_category"))
        self.assertIn("SRTM", sl.get("source"))

        # 4. Elevation
        el = data.get("elevation", {})
        self.assertEqual(el.get("status"), "Available")
        self.assertIsNotNone(el.get("min_elevation_m"))
        self.assertIsNotNone(el.get("max_elevation_m"))
        self.assertIsNotNone(el.get("mean_elevation_m"))
        # Bagalkot town elevation is ~530-550m MSL
        self.assertTrue(510 <= el["mean_elevation_m"] <= 580, f"Unexpected elevation: {el['mean_elevation_m']}")
        self.assertIn("SRTM", el.get("source"))

        # 5. Land Information
        li = data.get("land_information", {})
        self.assertIsNotNone(li.get("area_acres"))
        self.assertIsNotNone(li.get("area_sq_meters"))
        self.assertIsNotNone(li.get("area_hectares"))
        self.assertIn("ac", li.get("area_guntas_formatted"))
        self.assertIn("vegetation_coverage", li)
        self.assertIn("LULCMAP", li.get("source"))

        # 6. Additional Environmental Properties
        add = data.get("additional_environmental_properties", {})
        gw = add.get("groundwater_potential", {})
        self.assertIn("CGWB", gw.get("source"))
        dr = add.get("drainage_and_waterbody_proximity", {})
        self.assertIn("flood_risk_level", dr)
        db = add.get("drainage_basin", {})
        self.assertIn("Ghataprabha", db.get("sub_basin"))
        self.assertIn("Krishna", db.get("major_river_basin"))

    def test_plot_environment_rural_area(self):
        """Verify environmental analysis in agricultural Vertisols plot (16.16773°N, 75.69345°E)."""
        resp = self.client.get("/api/plot/environment?lat=16.16773&lon=75.69345")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertTrue(data.get("found"))
        self.assertEqual(data["elevation"]["status"], "Available")
        self.assertTrue(data["elevation"]["mean_elevation_m"] > 500)
        self.assertEqual(data["rainfall"]["status"], "Available")
        self.assertEqual(data["soil"]["status"], "Available")
        self.assertIn("Deep Black", data["soil"]["soil_type"])
        self.assertEqual(data["soil"]["soil_order"], "Vertisols")
        self.assertEqual(data["soil"]["soil_series"], "MATAKATTI")

    def test_village_environment_valid(self):
        """Verify village-wide zonal environmental statistics for Jangawada."""
        resp = self.client.get("/api/village/Jangawada/environment")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertTrue(data.get("found"))
        self.assertEqual(data.get("target_type"), "village")
        self.assertEqual(data.get("village_name"), "Jangawada")

        # Check village elevation range
        el = data.get("elevation", {})
        self.assertEqual(el.get("status"), "Available")
        self.assertTrue(el["min_elevation_m"] <= el["mean_elevation_m"] <= el["max_elevation_m"])
        self.assertIn("relief spans", el.get("explanation"))

        # Check village rainfall
        rf = data.get("rainfall", {})
        self.assertEqual(rf.get("status"), "Available")
        self.assertIn("long_term_annual_average_rainfall_mm", rf)

        # Check village soil
        so = data.get("soil", {})
        self.assertEqual(so.get("status"), "Available")
        self.assertIn("soil_type", so)

    def test_village_environment_invalid(self):
        """Verify HTTP 404 when querying an unknown village."""
        resp = self.client.get("/api/village/NonExistentVillageXYZ/environment")
        self.assertEqual(resp.status_code, 404)

    def test_plot_identify_contains_environmental_properties(self):
        """Verify that /api/plot/identify automatically embeds environmental_properties."""
        lat, lon = 16.18241, 75.69832
        resp = self.client.get(f"/api/plot/identify?lat={lat}&lon={lon}")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)

        self.assertIn("environmental_properties", data)
        env = data["environmental_properties"]
        self.assertIn("rainfall", env)
        self.assertIn("soil", env)
        self.assertIn("slope", env)
        self.assertIn("elevation", env)
        self.assertIn("land_information", env)
        self.assertIn("additional_environmental_properties", env)

    def test_village_analysis_contains_environmental_properties(self):
        """Verify that /api/village/<name>/analysis returns environmental_properties."""
        resp = self.client.get("/api/village/Jangawada/analysis")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)

        self.assertIn("environmental_properties", data)
        env = data["environmental_properties"]
        self.assertIsNotNone(env)
        self.assertIn("elevation", env)
        self.assertIn("rainfall", env)
        self.assertIn("soil", env)

    def test_out_of_bounds_no_fabrication(self):
        """
        Verify zero-fabrication integrity: coordinates far outside Bagalkot
        (e.g., Lat 28.6139, Lon 77.2090 in New Delhi) must return 'Data unavailable'
        instead of generating simulated values.
        """
        resp = self.client.get("/api/plot/environment?lat=28.6139&lon=77.2090")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)

        self.assertEqual(data["elevation"]["status"], "Data unavailable")
        self.assertIsNone(data["elevation"]["mean_elevation_m"])
        self.assertEqual(data["soil"]["status"], "Data unavailable")
        self.assertEqual(data["rainfall"]["status"], "Data unavailable")

if __name__ == "__main__":
    unittest.main()
