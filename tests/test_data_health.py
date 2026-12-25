import unittest
import json
from app import app
from data_health_service import DataHealthService
import config

class TestDataHealthModule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.service = DataHealthService(config.BASE_DIR)

    def test_data_health_endpoint(self):
        """Verifies /api/data-health returns all modules and status counts."""
        resp = self.client.get("/api/data-health")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)

        self.assertIn("modules", data)
        self.assertIn("status_counts", data)
        self.assertIn("audit_date", data)
        self.assertGreaterEqual(len(data["modules"]), 5)

    def test_all_nine_mandatory_fields_present_in_every_module(self):
        """Verifies that each module contains all 9 required transparency audit fields."""
        resp = self.client.get("/api/data-health")
        data = json.loads(resp.data)
        modules = data.get("modules", [])

        required_fields = [
            "data_present",
            "missing_data",
            "source_department",
            "last_updated",
            "geographic_coverage",
            "coordinate_reference_system",
            "geometry_validation_status",
            "verification_status",
            "analytical_limitations"
        ]

        valid_statuses = [
            "COMPLETE",
            "PARTIALLY COMPLETE",
            "MISSING",
            "PROXY ONLY",
            "PENDING VERIFICATION"
        ]

        for mod in modules:
            mname = mod.get("module_name", "Unknown")
            self.assertIn("status", mod, f"Module '{mname}' missing status field")
            self.assertIn(mod["status"], valid_statuses, f"Module '{mname}' has invalid status: {mod['status']}")

            for field in required_fields:
                self.assertIn(field, mod, f"Module '{mname}' missing required field: {field}")
                self.assertTrue(len(str(mod[field]).strip()) > 0, f"Module '{mname}' field '{field}' must not be empty")

    def test_honest_status_assignment_rule(self):
        """
        Verifies the strict transparency rule:
        Never mark a module COMPLETE merely because an API or UI exists.
        Cadastral, Utilities, Valuation, and Hydrodynamic Flood must be PARTIALLY COMPLETE.
        """
        resp = self.client.get("/api/data-health")
        data = json.loads(resp.data)
        mod_map = {m["module_id"]: m for m in data["modules"]}

        self.assertEqual(mod_map["cadastral"]["status"], "PARTIALLY COMPLETE")
        self.assertEqual(mod_map["utilities"]["status"], "PARTIALLY COMPLETE")
        self.assertEqual(mod_map["valuation"]["status"], "PARTIALLY COMPLETE")
        self.assertEqual(mod_map["flood"]["status"], "PARTIALLY COMPLETE")
        self.assertEqual(mod_map["physical_gis"]["status"], "COMPLETE")

    def test_status_counts_aggregation(self):
        """Verifies status counts arithmetic matches module array."""
        resp = self.client.get("/api/data-health")
        data = json.loads(resp.data)
        counts = data.get("status_counts", {})
        modules = data.get("modules", [])

        total_from_counts = sum(counts.values())
        self.assertEqual(total_from_counts, len(modules))
        self.assertEqual(counts.get("PARTIALLY COMPLETE"), 4)
        self.assertEqual(counts.get("COMPLETE"), 1)

if __name__ == "__main__":
    unittest.main()
