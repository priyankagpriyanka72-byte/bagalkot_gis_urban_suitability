import subprocess, json, time, urllib.request, socket, struct, hashlib, base64, os, tempfile

# Launch headless Edge with remote debugging to decode the QR PNG using browser BarcodeDetector
edge_paths = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]
browser = next((p for p in edge_paths if os.path.exists(p)), None)
print("Browser:", browser)

img_path = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e\bagalkot_gis_portal_qr.png"
with open(img_path, "rb") as f:
    b64 = base64.b64encode(f.read()).decode("ascii")

html = f"""<!DOCTYPE html>
<html><body>
<img id="qr" src="data:image/png;base64,{b64}">
<pre id="out">running...</pre>
<script>
window.addEventListener('load', async () => {{
  const out = document.getElementById('out');
  try {{
    if (!('BarcodeDetector' in window)) {{
      out.textContent = 'NO_BARCODE_DETECTOR';
      return;
    }}
    const detector = new BarcodeDetector({{formats: ['qr_code']}});
    const img = document.getElementById('qr');
    await img.decode();
    const res = await detector.detect(img);
    out.textContent = JSON.stringify(res);
  }} catch (e) {{
    out.textContent = 'ERR:' + e.message;
  }}
}});
</script>
</body></html>"""

html_path = os.path.abspath("scratch/decode_qr_test.html")
with open(html_path, "w", encoding="utf-8") as f:
    f.write(html)

tmp_prof = tempfile.mkdtemp(prefix="qr_edge_")
proc = subprocess.Popen([browser, "--headless=new", "--disable-gpu", "--virtual-time-budget=3000", f"--user-data-dir={tmp_prof}", "--dump-dom", "file:///" + html_path.replace("\\", "/")], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
out, err = proc.communicate(timeout=15)
print("DOM OUT:", out)
