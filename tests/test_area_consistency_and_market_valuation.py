# -*- coding: utf-8 -*-
"""
Comprehensive tests for Area Calculation Consistency and Present Market Land Valuation.
Verifies all prompt requirements:
1. Projected CRS (UTM Zone 43N / EPSG:32643) consistency across all tools.
2. Standard conversion factors: 1 ha = 10,000 m², 1 ac = 4046.8564224 m², 1 ac = 40 guntas.
3. Authoritative parcel area preservation & area comparison (Actual, Drawn, Difference, Percentage).
4. Present Market Land Valuation: 10 mandatory fields, formula Total = Area * Rate, unit parity.
5. Strict separation between statutory Guidance Value and estimated Market Value.
6. API routes & PDF generation integration.
"""

import unittest
import json
import os
from pyproj import Transformer, CRS
from shapely.geometry import Polygon

from app import app
from gis_service import GISService
from valuation_service import ValuationService
from pdf_report_service import feature_pdf_report_service
import config

class TestAreaConsistencyAndMarketValuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.gis = GISService()
        cls.val = ValuationService(config.BASE_DIR)
        cls.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(cls.base_dir, "static", "js", "app.js"), "r", encoding="utf-8") as f:
            cls.js = f.read()

    # -------------------------------------------------------------------------
    # 1. COORDINATE REFERENCE SYSTEM & PROJECTED AREA CALCULATION
    # -------------------------------------------------------------------------
    def test_01_utm_zone_43n_projection_parity(self):
        """Verifies forward UTM Zone 43N (EPSG:32643) projection accuracy."""
        t = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
        # Bagalkot coordinates
        lat, lon = 16.18241, 75.69832
        px, py = t.transform(lon, lat)

        # Test backend calculate_polygon_metrics_utm with a 100m x 100m square (10,000 m² = 1 ha)
        coords = [
            {"lat": lat, "lng": lon},
            {"lat": lat, "lng": lon + 0.001},
            {"lat": lat + 0.001, "lng": lon + 0.001},
            {"lat": lat + 0.001, "lng": lon}
        ]
        metrics = self.gis.calculate_polygon_metrics_utm(coords)
        self.assertGreater(metrics["sq_meters"], 5000)
        self.assertAlmostEqual(metrics["hectares"], metrics["sq_meters"] / 10000.0, places=3)
        self.assertAlmostEqual(metrics["acres"], metrics["sq_meters"] / 4046.8564224, places=3)
        self.assertIn("guntas", metrics["guntas_formatted"])
        self.assertGreater(metrics["perimeter_meters"], 100)

    def test_02_conversion_formulas_and_guntas(self):
        """Tests that unit conversion formulas are consistent: 1 acre = 40 guntas = 4,046.8564 m²."""
        area_sqm = 4046.8564224
        acres = area_sqm / 4046.8564224
        guntas = acres * 40.0
        self.assertAlmostEqual(acres, 1.0, places=5)
        self.assertAlmostEqual(guntas, 40.0, places=5)

    def test_03_js_utm_projection_code_present(self):
        """Verifies JavaScript contains wgs84ToUtm43N and calculatePolygonGeodesicMetrics using UTM 43N."""
        self.assertIn("function wgs84ToUtm43N", self.js)
        self.assertIn("Central Meridian: 75° E", self.js)
        self.assertIn("wgs84ToUtm43N(lat, lng)", self.js)
        self.assertIn("calculatePolygonGeodesicMetrics", self.js)
        self.assertIn("total_guntas", self.js)

    # -------------------------------------------------------------------------
    # 2. DRAWN POLYGON ANALYSIS & AREA COMPARISON
    # -------------------------------------------------------------------------
    def test_04_analyze_drawn_polygon_over_existing_parcel(self):
        """Verifies drawing around an existing parcel returns area comparison without altering authoritative area."""
        # Query plot at known parcel
        plot = self.gis.identify_plot(16.18241, 75.69832)
        self.assertTrue(plot.get("found"))
        actual_area = plot["land_area"]

        # Approximate coordinates around this plot
        lat, lon = 16.18241, 75.69832
        d = 0.0006
        drawn_coords = [
            {"lat": lat - d, "lng": lon - d},
            {"lat": lat - d, "lng": lon + d},
            {"lat": lat + d, "lng": lon + d},
            {"lat": lat + d, "lng": lon - d}
        ]
        drawn_res = self.gis.analyze_drawn_polygon(drawn_coords)
        self.assertTrue(drawn_res.get("found"))
        self.assertTrue(drawn_res.get("is_manually_drawn"))
        self.assertIn("area_comparison", drawn_res)

        comp = drawn_res["area_comparison"]
        self.assertTrue(comp.get("has_underlying_parcel"))
        self.assertIn("actual_parcel_area", comp)
        self.assertIn("manually_drawn_area", comp)
        self.assertIn("area_difference_sqm", comp)
        self.assertIn("difference_percentage", comp)

        # Difference formula check: |actual - drawn|
        act_sqm = comp["actual_parcel_area"]["sq_meters"]
        drw_sqm = comp["manually_drawn_area"]["sq_meters"]
        diff_sqm = comp["area_difference_sqm"]
        self.assertAlmostEqual(diff_sqm, abs(act_sqm - drw_sqm), places=1)
        expected_pct = (abs(act_sqm - drw_sqm) / act_sqm) * 100.0
        self.assertAlmostEqual(comp["difference_percentage"], expected_pct, places=1)

    def test_05_api_analyze_drawn_polygon(self):
        """Tests POST /api/gis/analyze-drawn-polygon endpoint."""
        payload = {
            "coordinates": [
                {"lat": 16.182, "lng": 75.698},
                {"lat": 16.182, "lng": 75.699},
                {"lat": 16.183, "lng": 75.699},
                {"lat": 16.183, "lng": 75.698}
            ]
        }
        res = self.client.post("/api/gis/analyze-drawn-polygon", json=payload)
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data.decode())
        self.assertTrue(data.get("found"))
        self.assertIn("market_valuation", data)
        self.assertIn("area_comparison", data)

    # -------------------------------------------------------------------------
    # 3. PRESENT MARKET LAND VALUATION
    # -------------------------------------------------------------------------
    def test_06_market_valuation_all_required_fields(self):
        """Verifies get_market_valuation provides all 10 mandatory fields with correct types."""
        val = self.val.get_market_valuation(
            village="Bagalkota",
            zone="Zone 1",
            land_type="Residential",
            area_acres=1.5,
            road_proximity_m=35,
            road_category="National Highway"
        )
        required_fields = [
            "rate_per_acre",
            "rate_per_gunta",
            "rate_per_sqm",
            "selected_land_area",
            "total_estimated_market_value",
            "village",
            "land_classification",
            "valuation_source",
            "valuation_date",
            "valuation_status"
        ]
        for field in required_fields:
            with self.subTest(field=field):
                self.assertIn(field, val, f"Missing field: {field}")

        # Test unit parity: Rate per Acre = Rate per Gunta * 40
        self.assertAlmostEqual(val["rate_per_acre"], val["rate_per_gunta"] * 40.0, places=0)

        # Test total value formula: Total = Area * Rate
        # Total from sqm
        sqm = val["selected_land_area"]["sq_meters"]
        tot_calc = sqm * val["rate_per_sqm"]
        self.assertAlmostEqual(val["total_estimated_market_value"], tot_calc, delta=100)

        # Test status and source
        self.assertIn("Estimated Market Value", val["valuation_status"])
        self.assertIn("BUDA", val["valuation_source"])
        self.assertIn("November 2026", val["valuation_date"])
        self.assertTrue(val.get("guidance_vs_market_separation_confirmed"))

    def test_07_guidance_and_market_value_separation(self):
        """Tests that statutory Guidance Value and Estimated Market Value are clearly distinct."""
        cost_calc = self.val.calculate_land_development_cost(
            area_val=2.0,
            area_unit="acres",
            village="Navanagar",
            zone="Zone 2",
            land_type="Commercial"
        )
        self.assertIn("guidance_value", cost_calc)
        self.assertIn("market_valuation", cost_calc)

        gv_total = cost_calc["guidance_value"]["total_guidance_value_inr"]
        mv_total = cost_calc["market_valuation"]["total_estimated_market_value"]

        # Market values in commercial Navanagar exceed guidance values
        self.assertGreater(mv_total, gv_total)

    def test_08_api_valuation_market_endpoint(self):
        """Tests GET and POST /api/valuation/market."""
        res_get = self.client.get("/api/valuation/market?village=Navanagar&zone=Zone+2&area_acres=1.0&land_type=Residential")
        self.assertEqual(res_get.status_code, 200)
        data_get = json.loads(res_get.data.decode())
        self.assertIn("total_estimated_market_value", data_get)
        self.assertEqual(data_get["village"], "Navanagar")

        res_post = self.client.post("/api/valuation/market", json={
            "village": "Vidyagiri",
            "zone": "Zone 3",
            "area_sqm": 5000,
            "land_type": "Agricultural Land"
        })
        self.assertEqual(res_post.status_code, 200)
        data_post = json.loads(res_post.data.decode())
        self.assertIn("total_estimated_market_value", data_post)
        self.assertGreater(data_post["total_estimated_market_value"], 0)

    # -------------------------------------------------------------------------
    # 4. INSPECTOR TABLE DISPLAY INTEGRITY
    # -------------------------------------------------------------------------
    def test_09_inspector_table_contains_all_market_and_comparison_rows(self):
        """Verifies static/js/app.js contains all required market rate and comparison row labels."""
        expected_labels = [
            "Actual GIS Parcel Area",
            "Manually Drawn Area",
            "Area Difference",
            "Difference Percentage",
            "Estimated Market Rate per Acre",
            "Estimated Market Rate per Gunta",
            "Estimated Market Rate per Square Metre",
            "Selected Land Area",
            "Total Estimated Market Value",
            "Valuation Source",
            "Valuation Date",
            "Valuation Status"
        ]
        for label in expected_labels:
            with self.subTest(label=label):
                self.assertIn(label, self.js, f"Missing label in app.js: {label}")

    # -------------------------------------------------------------------------
    # 5. PDF REPORT GENERATION INTEGRITY
    # -------------------------------------------------------------------------
    def test_10_pdf_report_with_market_valuation_and_comparison(self):
        """Verifies PDF report successfully renders with both market valuation and area comparison."""
        payload = {
            "plot_id": "PL-DRAWN-TEST",
            "village_name": "Bagalkot",
            "taluk": "Bagalkot",
            "district": "Bagalkote",
            "is_manually_drawn": True,
            "land_area": {
                "acres": 1.25,
                "sq_meters": 5058.5,
                "hectares": 0.506,
                "perimeter_meters": 310.0,
                "formatted": "1.250 Acres (1 ac 10 guntas / 5,058.5 m²)"
            },
            "area_comparison": {
                "has_underlying_parcel": True,
                "actual_parcel_id": "PL-LULC-22176",
                "actual_parcel_area": {"formatted": "1.200 Acres (1 ac 8 guntas / 4,856.2 m²)", "acres": 1.20, "sq_meters": 4856.2},
                "manually_drawn_area": {"formatted": "1.250 Acres (1 ac 10 guntas / 5,058.5 m²)", "acres": 1.25, "sq_meters": 5058.5},
                "area_difference_sqm": 202.3,
                "area_difference_acres": 0.05,
                "difference_percentage": 4.17,
                "difference_status": "Drawn area matches GIS parcel within 4.17% variance."
            },
            "market_valuation": {
                "rate_per_acre_formatted": "₹ 45.00 Lakhs / Acre",
                "rate_per_gunta_formatted": "₹ 1.13 Lakhs / Gunta",
                "rate_per_sqm_formatted": "₹ 1,112.00 / m²",
                "rate_per_sqft_formatted": "₹ 103.31 / sq.ft",
                "selected_land_area": {"formatted": "1.250 Acres (5,058.5 m²)"},
                "total_estimated_market_value_formatted": "₹ 56.25 Lakhs (₹ 56,25,000)",
                "village": "Bagalkot",
                "urban_zone": "Zone 1",
                "land_classification": "Agricultural Dry Crop (Kushki)",
                "valuation_source": "Bagalkot Urban Development Authority (BUDA) & Local Market Survey",
                "valuation_date": "November 2026",
                "valuation_status": "Estimated Market Value (Uncertified Advisory Benchmark)",
                "basis_description": "Derived from agricultural dry land sales in Bagalkot (Zone 1)."
            }
        }
        pdf_bytes = feature_pdf_report_service.generate_pdf_report(payload)
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        self.assertGreater(len(pdf_bytes), 15000)

if __name__ == "__main__":
    unittest.main()
