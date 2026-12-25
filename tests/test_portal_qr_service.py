import os
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from io import BytesIO
from PIL import Image

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from qr_service import PortalQRService
from app import app


class TestPortalQRService(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="qr_test_")
        self.svc = PortalQRService(data_dir=self.tmp_dir)
        self.client = app.test_client()

    def test_rejects_localhost_and_temporary_urls(self):
        invalid_urls = [
            "http://localhost:5000",
            "http://127.0.0.1:5000/",
            "http://192.168.1.10:5000",
            "http://10.239.38.49:5000/",
            "https://rico-yorkshire-entry-children.trycloudflare.com",
            "https://e96790bafc5456.app.lhr.life",
            "https://demo.serveousercontent.com",
            "https://test.ngrok-free.app",
            "http://bagalkot-portal",
        ]
        for u in invalid_urls:
            ok, norm, reason = self.svc.validate_public_url(u)
            self.assertFalse(ok, f"Expected rejection for {u}, got ok={ok}, norm={norm}")

    def test_accepts_permanent_public_urls(self):
        valid_urls = [
            ("https://bagalkot-gis-portal.onrender.com", "https://bagalkot-gis-portal.onrender.com/"),
            ("https://becbagalkot.ac.in/gis-portal", "https://becbagalkot.ac.in/gis-portal"),
            ("https://bagalkot-gis.hf.space/", "https://bagalkot-gis.hf.space/"),
        ]
        for raw, expected in valid_urls:
            ok, norm, _ = self.svc.validate_public_url(raw)
            self.assertTrue(ok, f"Expected valid for {raw}")
            self.assertEqual(norm, expected)

    def test_unconfigured_state_requires_deployment(self):
        res = self.svc.resolve_public_url("http://127.0.0.1:5000/")
        self.assertFalse(res["deployed"])
        self.assertIsNone(res["public_url"])
        self.assertEqual(res["status"], "deployment_required")
        self.assertIn("Deployment required", res["message"])

        # Flask API download endpoints must also reject when unconfigured / localhost
        resp_status = self.client.get("/api/portal-qr/status")
        self.assertEqual(resp_status.status_code, 200)
        data = resp_status.get_json()
        self.assertFalse(data["deployed"])

        resp_png = self.client.get("/api/portal-qr/download/png")
        self.assertEqual(resp_png.status_code, 400)

        resp_svg = self.client.get("/api/portal-qr/download/svg")
        self.assertEqual(resp_svg.status_code, 400)

    def test_generates_navy_poster_png_and_svg_with_center_logo(self):
        demo_public_url = "https://bagalkot-gis-portal.onrender.com"
        png_bytes = self.svc.generate_poster_png(demo_public_url)
        img = Image.open(BytesIO(png_bytes))
        self.assertEqual(img.size, (1200, 1540))
        self.assertEqual(img.format, "PNG")

        # Verify SVG parses cleanly and contains required exhibition text & navy-blue fill
        svg_text = self.svc.generate_poster_svg(demo_public_url)
        root = ET.fromstring(svg_text.encode("utf-8"))
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIn("SCAN TO EXPLORE OUR GIS WEBSITE", svg_text)
        self.assertIn("Bagalkot GIS Urban Suitability &amp; Land Availability Portal", svg_text)
        self.assertIn("Basaveshwar Engineering College, Bagalkote", svg_text)
        self.assertIn("Explore Interactive GIS Mapping, Land Suitability &amp; Site Analysis.", svg_text)
        self.assertIn(self.svc.NAVY_QR, svg_text)
        self.assertIn(demo_public_url + "/", svg_text)


if __name__ == "__main__":
    unittest.main()
