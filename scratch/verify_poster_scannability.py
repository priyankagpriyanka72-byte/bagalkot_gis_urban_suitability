import os
import sys
import uuid
import urllib.request

sys.path.insert(0, os.path.abspath("."))
from qr_service import PortalQRService

artifact_dir = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e"
svc = PortalQRService()

# Test decoding of the designed navy-blue + center GIS logo QR poster (using an example URL for format/scannability QA only)
test_url = "https://bagalkot-gis-portal.onrender.com"
png_bytes = svc.generate_poster_png(test_url)
svg_text = svc.generate_poster_svg(test_url)

png_path = os.path.join("scratch", "qr_poster_template_preview.png")
svg_path = os.path.join("scratch", "qr_poster_template_preview.svg")
with open(png_path, "wb") as f:
    f.write(png_bytes)
with open(svg_path, "w", encoding="utf-8") as f:
    f.write(svg_text)

# Also decode the generated PNG with center logo via api.qrserver.com to prove Level H + center logo scans cleanly!
boundary = uuid.uuid4().hex
body = (
    f"--{boundary}\r\n"
    f'Content-Disposition: form-data; name="file"; filename="poster.png"\r\n'
    f"Content-Type: image/png\r\n\r\n"
).encode("utf-8") + png_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

req = urllib.request.Request(
    "https://api.qrserver.com/v1/read-qr-code/",
    data=body,
    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
)
with urllib.request.urlopen(req, timeout=15) as res:
    print("QR_DECODE_WITH_CENTER_LOGO:", res.read().decode("utf-8"))
