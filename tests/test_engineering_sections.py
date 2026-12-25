# -*- coding: utf-8 -*-
"""
Unit tests for Structured Engineering Format & Expandable Sections in
the Feature & Site Inspector and LAND PARCEL & OWNERSHIP RECORD panels.
"""
import unittest
import os
from gis_service import GISService

class TestEngineeringSections(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gis = GISService()
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(base_dir, "static", "js", "app.js"), "r", encoding="utf-8") as f:
            cls.js = f.read()
        with open(os.path.join(base_dir, "static", "css", "style.css"), "r", encoding="utf-8") as f:
            cls.css = f.read()

    def test_01_road_accessibility_in_backend(self):
        """Verify identify_plot returns authenticated road_accessibility data."""
        # Query known plot in Bagalkot study area
        res = self.gis.identify_plot(16.17646, 75.65348)
        self.assertTrue(res.get("found"))
        road = res.get("road_accessibility")
        self.assertIsNotNone(road)
        self.assertTrue(road.get("found"))
        self.assertIn("nearest_road_type", road)
        self.assertIn("distance_meters", road)
        self.assertIn("formatted_distance", road)
        self.assertIn("accessibility_category", road)
        self.assertIn("source", road)
        self.assertIn("status", road)

    def test_02_single_structured_assessment_table_in_js(self):
        """Verify single structured GIS assessment table in app.js."""
        self.assertIn("gis-assessment-container", self.js)
        self.assertIn("gis-assessment-table", self.js)
        self.assertIn("Property / Parameter", self.js)
        self.assertIn("col-num", self.js)
        self.assertIn("col-prop", self.js)
        self.assertIn("col-val", self.js)

    def test_03_required_parameters_in_assessment_table(self):
        """Verify the 24 required parameters in Feature & Site Inspector table."""
        # Identification & Bhoomi
        self.assertIn("Plot ID / Feature ID", self.js)
        self.assertIn("Survey Number / Parcel ID", self.js)
        self.assertIn("Owner Name", self.js)
        self.assertIn("Ownership / RTC / Bhoomi Record", self.js)
        self.assertIn("Village / Taluk / District", self.js)
        self.assertIn("Latitude / Longitude", self.js)
        # Dimensions & Valuation
        self.assertIn("Plot Area", self.js)
        self.assertIn("Plot Perimeter", self.js)
        self.assertIn("Land Cost", self.js)
        self.assertIn("Estimated Land Value", self.js)
        self.assertIn("Cost per Acre / Hectare", self.js)
        # Physical & Geotechnical
        self.assertIn("RL / Ground Elevation", self.js)
        self.assertIn("Groundwater Table Depth (GWT)", self.js)
        self.assertIn("Hard-Rock Strata Depth", self.js)
        self.assertIn("Soil Type", self.js)
        self.assertIn("Geological Formation", self.js)
        self.assertIn("Slope", self.js)
        self.assertIn("Rainfall", self.js)
        # Planning & Infrastructure
        self.assertIn("Land Use", self.js)
        self.assertIn("Land Classification", self.js)
        self.assertIn("Urban Suitability Zone", self.js)
        self.assertIn("Road Proximity", self.js)
        self.assertIn("Nearby Infrastructure", self.js)
        self.assertIn("Environmental Constraints", self.js)

    def test_04_action_controls_in_assessment_table(self):
        """Verify action buttons: Zoom to Plot, Clear Selection, PDF Report, Bhoomi Link."""
        self.assertIn("zoomToSelectedPlot", self.js)
        self.assertIn("clearSelectedPlot", self.js)
        self.assertIn("downloadInspectorPdfReport", self.js)
        self.assertIn("https://landrecords.karnataka.gov.in/", self.js)

    def test_05_engineering_format_elements(self):
        """Verify that Units, Data Sources, and Data Status badges exist."""
        self.assertIn("eng-unit-badge", self.js)
        self.assertIn("eng-source-badge", self.js)
        self.assertIn("eng-status-badge", self.js)
        self.assertIn("eng-key-highlight", self.js)

    def test_06_css_styling_engineering_tables_and_subsections(self):
        """Verify CSS rules for .eng-table, .eng-table-wrapper, and expandable sub-sections."""
        self.assertIn(".eng-table-wrapper", self.css)
        self.assertIn(".eng-table", self.css)
        self.assertIn(".col-param", self.css)
        self.assertIn(".col-val", self.css)
        self.assertIn(".col-unit", self.css)
        self.assertIn(".col-source", self.css)
        self.assertIn(".col-status", self.css)
        self.assertIn(".bhoomi-sub-section.expandable-sub-section", self.css)
        self.assertIn(".bhoomi-sub-header", self.css)

if __name__ == "__main__":
    unittest.main()
