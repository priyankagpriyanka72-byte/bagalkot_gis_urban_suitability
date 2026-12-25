import os
import re
from reportlab.graphics.barcode import qr as qr_mod
from PIL import Image, ImageDraw

artifact_dir = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e"
os.makedirs(artifact_dir, exist_ok=True)

url_1tap = ""
if os.path.exists("mobile_access_url.txt"):
    with open("mobile_access_url.txt", "r", encoding="utf-8") as f:
        m = re.search(r"1-TAP UNLOCK URL:\s*(\S+)", f.read())
        if m:
            url_1tap = m.group(1).strip()

if not url_1tap:
    raise RuntimeError("Missing 1-TAP UNLOCK URL in mobile_access_url.txt")

# Pure black-on-white QR code (Level M, clean 6-module quiet zone, no clutter)
w = qr_mod.QrCodeWidget(url_1tap, barLevel="M")
if not getattr(w.qr, "modules", None):
    w.qr.make()

assert len(w.qr.dataList) == 1
assert w.qr.dataList[0].data == url_1tap.encode("utf-8")

matrix = w.qr.modules
n = len(matrix)
scale = 16
quiet_modules = 6
img_size = (n + 2 * quiet_modules) * scale

img = Image.new("RGB", (img_size, img_size), "#FFFFFF")
draw = ImageDraw.Draw(img)

for r_idx, row in enumerate(matrix):
    for c_idx, val in enumerate(row):
        if val:
            x0 = (c_idx + quiet_modules) * scale
            y0 = (r_idx + quiet_modules) * scale
            draw.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], fill="#000000")

out_public = os.path.join(artifact_dir, "bagalkot_gis_portal_qr.png")
img.save(out_public, "PNG")
print(f"Verified payload: {url_1tap}")
print(f"Saved clean B&W QR: {out_public} ({img_size}x{img_size}, matrix {n}x{n}, QR version {w.qr.version})")
