import unittest
import json
import os
from app import app
from valuation_service import ValuationService
import config

class TestValuationModule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.service = ValuationService(config.BASE_DIR)

    def test_original_zonal_benchmarks_preserved(self):
        """Verifies that original BEC Bagalkot TC benchmarks (₹ 74L, 72L, 80L, 76L) are preserved."""
        benchmarks = self.service.get_original_zonal_benchmarks()
        self.assertEqual(benchmarks["Zone 1"]["total_cost"], 7400000.0)
        self.assertEqual(benchmarks["Zone 2"]["total_cost"], 7200000.0)
        self.assertEqual(benchmarks["Zone 3"]["total_cost"], 8000000.0)
        self.assertEqual(benchmarks["Zone 4"]["total_cost"], 7600000.0)

    def test_category_a_guidance_values(self):
        """Verifies Department of Stamps & Registration Guidance Value lookups."""
        resp = self.client.get("/api/valuation/guidance?village=Bagalkota&zone=Zone+1")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertIn("unit_rate_sqm", data)
        self.assertIn("unit_rate_sqft", data)
        self.assertEqual(data.get("village"), "Bagalkota")
        self.assertGreater(data["unit_rate_sqm"], 0)
        self.assertGreater(data["unit_rate_sqft"], 0)

    def test_category_b_pwd_engineering_rates(self):
        """Verifies Karnataka PWD Schedule of Rates (SR 2024-25) civil works items."""
        rates = self.service.get_engineering_rates()
        items = rates.get("items", {})
        self.assertIn("earthwork_excavation", items)
        self.assertIn("wmm_base_course", items)
        self.assertIn("asphalt_surfacing", items)
        self.assertIn("concrete_stormwater_drain", items)
        self.assertIn("water_pipe_laying", items)
        self.assertIn("underground_sewer_pipe", items)
        self.assertIn("electrical_distribution", items)
        self.assertIn("KPWD Schedule of Rates 2024-25", rates.get("gazette_reference"))

    def test_category_c_cost_calculator_accuracy(self):
        """Tests multi-component interactive land development calculator formula and unit conversions."""
        calc = self.service.calculate_land_development_cost(
            area_val=2.5,
            area_unit="acres",
            village="Bagalkota",
            zone="Zone 1",
            land_type="Agricultural Land"
        )
        self.assertIn("guidance_value", calc)
        self.assertIn("engineering_development", calc)
        self.assertIn("total_estimated_development_cost_inr", calc)
        self.assertIn("cost_per_sqm", calc)
        self.assertIn("cost_per_acre", calc)

        # Check mathematical consistency: Total = Land Guidance + Civil Dev
        gv = calc["guidance_value"]["total_guidance_value_inr"]
        civ = calc["engineering_development"]["total_civil_cost_inr"]
        tot = calc["total_estimated_development_cost_inr"]
        self.assertEqual(tot, gv + civ)

        # Test unit conversions (2.5 acres = 10,117.14 m²)
        self.assertAlmostEqual(calc["area_sqm"], 2.5 * 4046.8564224, places=1)

    def test_valuation_rates_endpoint(self):
        """Verifies /api/valuation/rates returns all categories."""
        resp = self.client.get("/api/valuation/rates")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertIn("guidance_values_kaveri", data)
        self.assertIn("pwd_engineering_sr_2024_25", data)
        self.assertIn("original_bec_zonal_benchmarks", data)

    def test_valuation_audit_summary_status(self):
        """Verifies audit summary returns PARTIALLY COMPLETE with all 9 mandatory fields."""
        audit = self.service.get_audit_summary()
        self.assertEqual(audit["status"], "PARTIALLY COMPLETE")
        for key in ["data_present", "missing_data", "source_department", "last_updated",
                    "geographic_coverage", "coordinate_reference_system", "geometry_validation_status",
                    "verification_status", "analytical_limitations"]:
            self.assertIn(key, audit, f"Missing required audit field: {key}")

if __name__ == "__main__":
    unittest.main()
