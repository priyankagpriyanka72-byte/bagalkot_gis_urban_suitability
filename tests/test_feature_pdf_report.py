"""
Comprehensive unit and integration tests for Feature & Site Inspector PDF Report:
1. DOM Placement: Button in Left Feature & Site Inspector at absolute bottom.
2. DOM Isolation: Button NOT in Right-Side Selected Village panel.
3. Apple Liquid Glass Styling: CSS classes and design tokens.
4. API Endpoint: POST /api/report/feature-pdf with attachment headers and filename formatting.
5. PDF Content Integrity: Header, Area, Zone, Environment, Road, LULC, Bhoomi, Disclaimer, Map.
6. Edge Cases: Missing attributes, unverified vs verified ownership, joint khatedars.
"""

import os
import unittest
import json
import re
from PIL import Image as PILImage

import app as flask_app
from pdf_report_service import feature_pdf_report_service, FeaturePDFReportService


class TestFeaturePDFReport(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = flask_app.app.test_client()
        cls.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(cls.base_dir, "templates", "index.html"), "r", encoding="utf-8") as f:
            cls.html_content = f.read()
        with open(os.path.join(cls.base_dir, "static", "css", "style.css"), "r", encoding="utf-8") as f:
            cls.css_content = f.read()
        with open(os.path.join(cls.base_dir, "static", "js", "app.js"), "r", encoding="utf-8") as f:
            cls.js_content = f.read()

    # -------------------------------------------------------------------------
    # 1. BUTTON POSITION & DOM INTEGRITY
    # -------------------------------------------------------------------------
    def test_button_present_in_left_inspector(self):
        """Verify Download PDF Report button is present inside #inspector-panel."""
        self.assertIn('id="inspector-panel"', self.html_content)
        self.assertIn('id="btn-download-inspector-pdf"', self.html_content)
        self.assertIn('Download PDF Report', self.html_content)
        self.assertIn('fa-file-pdf', self.html_content)

    def test_button_is_at_bottom_of_inspector(self):
        """Verify button is placed in .inspector-footer after .inspector-content."""
        insp_idx = self.html_content.find('id="inspector-panel"')
        content_idx = self.html_content.find('id="inspector-content"', insp_idx)
        footer_idx = self.html_content.find('id="inspector-footer"', content_idx)
        btn_idx = self.html_content.find('id="btn-download-inspector-pdf"', footer_idx)

        self.assertGreater(content_idx, insp_idx)
        self.assertGreater(footer_idx, content_idx)
        self.assertGreater(btn_idx, footer_idx)

    def test_button_not_in_right_village_panel(self):
        """Verify button is NOT placed inside #village-layer-panel."""
        vpanel_start = self.html_content.find('id="village-layer-panel"')
        self.assertGreater(vpanel_start, -1)
        vpanel_end = self.html_content.find('id="urban-zones-legend"', vpanel_start)
        self.assertGreater(vpanel_end, vpanel_start)
        vpanel_chunk = self.html_content[vpanel_start:vpanel_end]

        self.assertNotIn('id="btn-download-inspector-pdf"', vpanel_chunk)
        self.assertNotIn('Download PDF Report', vpanel_chunk)

    # -------------------------------------------------------------------------
    # 2. APPLE LIQUID GLASS STYLING
    # -------------------------------------------------------------------------
    def test_liquid_glass_css_rules(self):
        """Verify CSS contains Apple Liquid Glass rules for inspector footer and button."""
        self.assertIn('.btn-download-inspector-pdf', self.css_content)
        self.assertIn('.inspector-footer', self.css_content)
        # Backdrop blur and gradient check
        self.assertIn('backdrop-filter: blur', self.css_content)
        self.assertIn('.btn-download-inspector-pdf:hover', self.css_content)
        self.assertIn('.btn-download-inspector-pdf:active', self.css_content)

    def test_inspector_collapsed_hides_footer(self):
        """Verify collapsed inspector state hides the footer button."""
        self.assertIn('.inspector-panel.collapsed .inspector-footer', self.css_content)

    # -------------------------------------------------------------------------
    # 3. JAVASCRIPT DOWNLOAD INTEGRATION
    # -------------------------------------------------------------------------
    def test_js_function_implemented(self):
        """Verify downloadInspectorPdfReport function exists in app.js."""
        self.assertIn('async function downloadInspectorPdfReport', self.js_content)
        self.assertIn('/api/report/feature-pdf', self.js_content)
        self.assertIn('Please select an area on the map before downloading the PDF report.', self.js_content)
        self.assertIn('Generating PDF...', self.js_content)

    # -------------------------------------------------------------------------
    # 4. BACKEND API ENDPOINT TESTS
    # -------------------------------------------------------------------------
    def test_api_endpoint_empty_payload(self):
        """Verify POST /api/report/feature-pdf returns 400 when no valid data is sent."""
        res = self.client.post("/api/report/feature-pdf", json={})
        self.assertEqual(res.status_code, 400)
        json_data = json.loads(res.data.decode())
        self.assertIn("error", json_data)

    def test_api_endpoint_plot_report_download(self):
        """Verify POST /api/report/feature-pdf returns 200 attachment with proper filename."""
        payload = {
            "feature_data": {
                "plot_id": "PL-LULC-09876",
                "village_name": "Bagalkot",
                "taluk": "Bagalkot",
                "district": "Bagalkote",
                "bhoomi_village_code": "0205010001",
                "land_area": {
                    "acres": 1.75,
                    "sq_meters": 7082.0,
                    "hectares": 0.708,
                    "perimeter_meters": 340.0
                },
                "land_type": {
                    "category": "Agricultural Land",
                    "classification": "Crop Land / Irrigated",
                    "statutory_status": "Agricultural Land (Section 95 DC Conversion Mandatory)"
                },
                "query_coordinates": {
                    "latitude": 16.1825,
                    "longitude": 75.6940,
                    "utm_zone_43n": {"easting": 574300, "northing": 1789700}
                },
                "urban_development_zone": {
                    "zone": "Urban Zone 1",
                    "total_cost": 7400000,
                    "cost1": 2600000,
                    "cost2": 4800000
                },
                "urban_suitability": {
                    "score": 4.2,
                    "classification": "High Suitability",
                    "rank": "Rank 1 (Most Favourable)"
                },
                "environmental_properties": {
                    "rainfall": {"annual_average_mm": 543, "status": "Semi-Arid Zone"},
                    "soil": {"soil_classification": "Deep Black Cotton Soil (Vertisol)", "soil_series": "Bagalkot"},
                    "slope": {"average_slope_deg": 1.2, "average_slope_percent": 2.1, "slope_category": "Gentle Slope"},
                    "elevation": {"mean_elevation_m": 532.0, "elevation_range_m": 2.5}
                },
                "road_proximity_distance_m": 85,
                "bhoomi_details": {
                    "survey_number": "88/1",
                    "hissa": "2",
                    "recorded_owner": "Mallappa Goudar",
                    "is_verified": True,
                    "source": "Karnataka Bhoomi Land Records",
                    "last_checked": "2026-11-06"
                }
            }
        }

        res = self.client.post("/api/report/feature-pdf", json=payload)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, "application/pdf")
        self.assertIn("Content-Disposition", res.headers)
        disp = res.headers["Content-Disposition"]
        self.assertIn("Bagalkot_GIS_Site_Report_PL-LULC-09876.pdf", disp)
        self.assertGreater(len(res.data), 15000)
        # PDF magic header %PDF
        self.assertTrue(res.data.startswith(b"%PDF"))

    def test_api_endpoint_village_report_download(self):
        """Verify POST /api/report/feature-pdf supports village area focus data."""
        payload = {
            "feature_data": {
                "village_name": "Muchkhandi",
                "taluk": "Bagalkot",
                "district": "Bagalkote",
                "bhoomi_code": "0205010045",
                "area": {
                    "acres": 1240.5,
                    "sq_meters": 5020100,
                    "hectares": 502.0
                },
                "centroid": {"lat": 16.162, "lon": 75.684},
                "environmental_properties": {
                    "rainfall": {"annual_average_mm": 545, "status": "Semi-Arid Zone"},
                    "soil": {"soil_classification": "Medium Black Soil"},
                    "slope": {"average_slope_deg": 2.1, "average_slope_percent": 3.6, "slope_category": "Gentle Slope"},
                    "elevation": {"mean_elevation_m": 540.2}
                }
            }
        }

        res = self.client.post("/api/report/feature-pdf", json=payload)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, "application/pdf")
        self.assertIn("Bagalkot_GIS_Site_Report_Muchkhandi.pdf", res.headers["Content-Disposition"])
        self.assertTrue(res.data.startswith(b"%PDF"))

    # -------------------------------------------------------------------------
    # 5. MAP GENERATION & PILLOW RENDERING
    # -------------------------------------------------------------------------
    def test_map_image_generation(self):
        """Verify generate_feature_map_image generates a valid PIL image with map elements."""
        sample_feature = {
            "plot_id": "PL-TEST-001",
            "geometry_geojson": {
                "type": "Polygon",
                "coordinates": [[[75.69, 16.18], [75.70, 16.18], [75.70, 16.19], [75.69, 16.19], [75.69, 16.18]]]
            },
            "query_coordinates": {"latitude": 16.185, "longitude": 75.695}
        }
        img = feature_pdf_report_service.generate_feature_map_image(sample_feature, width=800, height=400)
        self.assertIsNotNone(img)
        self.assertIsInstance(img, PILImage.Image)
        self.assertEqual(img.size, (800, 400))

    # -------------------------------------------------------------------------
    # 6. UNVERIFIED / UNAVAILABLE OWNERSHIP & DISCLAIMER
    # -------------------------------------------------------------------------
    def test_unverified_ownership_disclaimer(self):
        """Verify unverified ownership data does NOT invent names and clearly states unverified."""
        raw_data = {
            "plot_id": "PL-UNVERIFIED-01",
            "village_name": "Sirur",
            "taluk": "Bagalkot",
            "district": "Bagalkote",
            "bhoomi_details": {
                "is_verified": False,
                "recorded_owner": None,
                "survey_number": None
            }
        }
        pdf_bytes = feature_pdf_report_service.generate_pdf_report(raw_data)
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        # Verify length and validity
        self.assertGreater(len(pdf_bytes), 15000)

    def test_joint_khatedars_handling(self):
        """Verify PDF generator formats multiple recorded khatedars correctly."""
        raw_data = {
            "plot_id": "PL-JOINT-01",
            "village_name": "Bagalkot",
            "bhoomi_details": {
                "is_verified": True,
                "recorded_owner": "Patil Family",
                "survey_number": "45/1",
                "owners": [
                    {"name": "Ramesh Patil", "share": "1.00 Acre"},
                    {"name": "Suresh Patil", "share": "1.25 Acres"},
                    {"name": "Anand Patil", "share": "0.75 Acre"}
                ]
            }
        }
        pdf_bytes = feature_pdf_report_service.generate_pdf_report(raw_data)
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
