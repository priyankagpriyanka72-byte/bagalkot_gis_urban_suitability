import unittest
from app import app
import config

class TestAccessProtection(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_health_endpoint_publicly_accessible(self):
        """Verify health check is accessible without authentication."""
        resp = self.client.get("/api/health", headers={"Host": "abc.trycloudflare.com"})
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data.get("status"), "healthy")

    def test_remote_unauthenticated_page_shows_login(self):
        """Verify remote request to root page serves the secure PIN login screen."""
        resp = self.client.get("/", headers={"Host": "bagalkot-gis.trycloudflare.com"})
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"pinInput", resp.data)
        self.assertIn(b"Unlock Portal", resp.data)

    def test_remote_unauthenticated_api_blocked_with_401(self):
        """Verify remote unauthenticated API calls to sensitive property data are blocked."""
        resp = self.client.get("/api/inventory", headers={"Host": "bagalkot-gis.trycloudflare.com"})
        self.assertEqual(resp.status_code, 401)
        data = resp.get_json()
        self.assertEqual(data.get("status"), "unauthorized")

    def test_verify_pin_invalid(self):
        """Verify submitting incorrect PIN is rejected with 401."""
        resp = self.client.post(
            "/api/auth/verify-pin",
            json={"pin": "wrong_pin_123"},
            headers={"Host": "bagalkot-gis.trycloudflare.com"}
        )
        self.assertEqual(resp.status_code, 401)
        data = resp.get_json()
        self.assertEqual(data.get("status"), "error")

    def test_verify_pin_valid_and_session_access(self):
        """Verify correct PIN authorizes session and grants full access to portal."""
        # Submit correct PIN
        resp = self.client.post(
            "/api/auth/verify-pin",
            json={"pin": config.ACCESS_PIN, "remember": True},
            headers={"Host": "bagalkot-gis.trycloudflare.com"}
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data.get("status"), "success")

        # Now check root page - should serve main index.html
        resp_page = self.client.get("/", headers={"Host": "bagalkot-gis.trycloudflare.com"})
        self.assertEqual(resp_page.status_code, 200)
        self.assertIn(b"Bagalkot GIS Urban Suitability & Land Availability Portal", resp_page.data)
        self.assertIn(b"layer-accordion", resp_page.data)

        # Check API endpoint - should succeed
        resp_api = self.client.get("/api/inventory", headers={"Host": "bagalkot-gis.trycloudflare.com"})
        self.assertEqual(resp_api.status_code, 200)

    def test_quick_unlock_via_pin_query_param(self):
        """Verify 1-tap mobile link with ?pin=... unlocks and redirects cleanly."""
        resp = self.client.get(
            f"/?pin={config.ACCESS_PIN}",
            headers={"Host": "bagalkot-gis.trycloudflare.com"},
            follow_redirects=False
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.headers.get("Location"), "/")

        # Followed page should now be authenticated
        resp_page = self.client.get("/", headers={"Host": "bagalkot-gis.trycloudflare.com"})
        self.assertEqual(resp_page.status_code, 200)
        self.assertIn(b"layer-accordion", resp_page.data)

    def test_logout(self):
        """Verify logout clears session and redirects to /login."""
        # First authenticate
        self.client.post(
            "/api/auth/verify-pin",
            json={"pin": config.ACCESS_PIN},
            headers={"Host": "bagalkot-gis.trycloudflare.com"}
        )
        # Call logout
        resp_logout = self.client.get("/logout", headers={"Host": "bagalkot-gis.trycloudflare.com"}, follow_redirects=False)
        self.assertEqual(resp_logout.status_code, 302)
        self.assertEqual(resp_logout.headers.get("Location"), "/login")

        # Next request to / should show login again
        resp_after = self.client.get("/", headers={"Host": "bagalkot-gis.trycloudflare.com"})
        self.assertIn(b"pinInput", resp_after.data)

if __name__ == "__main__":
    unittest.main()
