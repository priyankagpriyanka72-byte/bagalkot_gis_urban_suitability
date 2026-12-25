# -*- coding: utf-8 -*-
"""
Unit tests for the Single Structured 24-Parameter GIS Land Assessment & Property Intelligence Report Interface.
Verifies compliance with prompt requirements:
1. One single structured table with exactly 3 columns: | No. | Property / Parameter | Value |
2. Complete inclusion of all 24 required land assessment parameters.
3. Authentic data handling (no invented records, clear 'Data Not Available' labels).
4. Professional styling rules and action controls.
"""
import unittest
import os
from gis_service import GISService

class TestGISAssessmentTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gis = GISService()
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(base_dir, "static", "js", "app.js"), "r", encoding="utf-8") as f:
            cls.js = f.read()
        with open(os.path.join(base_dir, "static", "css", "style.css"), "r", encoding="utf-8") as f:
            cls.css = f.read()

    def test_01_single_structured_table_architecture(self):
        """Verify the single structured table with exactly 3 columns."""
        self.assertIn("gis-assessment-container", self.js)
        self.assertIn("gis-assessment-table-wrapper", self.js)
        self.assertIn("gis-assessment-table", self.js)
        self.assertIn('<th class="col-num">No.</th>', self.js)
        self.assertIn('<th class="col-prop">Property / Parameter</th>', self.js)
        self.assertIn('<th class="col-val">Value</th>', self.js)

    def test_02_all_24_required_parameters_present(self):
        """Verify that all 24 parameters requested by the user are present in the table."""
        required_params = [
            "Plot ID / Feature ID",
            "Survey Number / Parcel ID",
            "Owner Name",
            "Ownership / RTC / Bhoomi Record",
            "Village / Taluk / District",
            "Latitude / Longitude",
            "Plot Area (m² / hectares / acres / guntas)",
            "Plot Perimeter (m)",
            "Land Cost",
            "Estimated Land Value",
            "Cost per Acre / Hectare",
            "RL / Ground Elevation (m)",
            "Groundwater Table Depth (GWT)",
            "Hard-Rock Strata Depth",
            "Soil Type",
            "Geological Formation",
            "Slope",
            "Rainfall",
            "Land Use",
            "Land Classification",
            "Urban Suitability Zone",
            "Road Proximity",
            "Nearby Infrastructure",
            "Environmental Constraints"
        ]
        for param in required_params:
            with self.subTest(param=param):
                self.assertIn(param, self.js)

    def test_03_key_value_highlight_classes(self):
        """Verify subtle highlight classes for key values: Area, RL, Cost, GWT."""
        self.assertIn("eng-key-highlight area", self.js)
        self.assertIn("eng-key-highlight rl", self.js)
        self.assertIn("eng-key-highlight cost", self.js)
        self.assertIn("eng-key-highlight gwt", self.js)
        self.assertIn(".eng-key-highlight", self.css)

    def test_04_missing_data_integrity_labels(self):
        """Verify data integrity: displays 'Data Not Available' without fabricating values."""
        self.assertIn("Data Not Available in GIS Dataset", self.js)
        self.assertIn("Data Not Available in Connected Datasets", self.js)
        self.assertIn("Data Not Available for Parcel", self.js)
        self.assertIn("eng-val-unavailable", self.js)

    def test_05_css_styling_and_responsive_rules(self):
        """Verify clean table styling, alternating rows, sticky header, and mobile overrides."""
        self.assertIn(".gis-assessment-container", self.css)
        self.assertIn(".gis-assessment-table", self.css)
        self.assertIn(".gis-assessment-table thead th", self.css)
        self.assertIn(".gis-assessment-table tbody tr:nth-child(even)", self.css)
        self.assertIn(".gis-assessment-disclaimer-box", self.css)
        self.assertIn("@media (max-width: 640px)", self.css)

    def test_06_backend_plot_identification_integrity(self):
        """Verify backend returns all necessary metadata for the 24 parameters."""
        plot = self.gis.identify_plot(16.18241, 75.69832)
        self.assertTrue(plot.get("found"))
        self.assertIn("plot_id", plot)
        self.assertIn("land_area", plot)
        self.assertIn("valuation_and_cost", plot)
        self.assertIn("environmental_properties", plot)
        env = plot.get("environmental_properties", {})
        self.assertIn("elevation", env)
        self.assertIn("soil", env)
        self.assertIn("geology", env)
        self.assertIn("slope", env)
        self.assertIn("rainfall", env)
        self.assertIn("road_accessibility", plot)
        self.assertIn("utilities_infrastructure", plot)
        self.assertIn("bhoomi_details", plot)

if __name__ == "__main__":
    unittest.main()
