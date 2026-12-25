import subprocess
import time
import json
import socket
import urllib.request
import urllib.parse
import os
import base64
import tempfile
from PIL import Image

artifact_dir = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e"
edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
temp_profile = tempfile.mkdtemp(prefix="edge_verify_pin_pdf_")

class SimpleCDP:
    def __init__(self, ws_url):
        parsed = urllib.parse.urlparse(ws_url)
        self.host = parsed.hostname
        self.port = parsed.port
        self.path = parsed.path
        self.sock = socket.create_connection((self.host, self.port), timeout=30)
        self._handshake()
        self.msg_id = 0

    def _handshake(self):
        req = (
            f"GET {self.path} HTTP/1.1\r\n"
            f"Host: {self.host}:{self.port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        res = b""
        while b"\r\n\r\n" not in res:
            chunk = self.sock.recv(4096)
            if not chunk:
                break
            res += chunk
        if b"101" not in res:
            raise RuntimeError(f"WebSocket upgrade failed: {res[:100]}")

    def send(self, method, params=None):
        self.msg_id += 1
        payload = json.dumps({"id": self.msg_id, "method": method, "params": params or {}}).encode("utf-8")
        mask = b"\x12\x34\x56\x78"
        length = len(payload)
        
        header = bytearray([0x81])
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(length.to_bytes(2, "big"))
        else:
            header.append(0x80 | 127)
            header.extend(length.to_bytes(8, "big"))
        
        header.extend(mask)
        masked_payload = bytearray(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(header + masked_payload)
        return self.msg_id

    def recv(self, match_id=None, timeout=30):
        self.sock.settimeout(timeout)
        start_time = time.time()
        while time.time() - start_time < timeout:
            b1, b2 = self.sock.recv(2)
            length = b2 & 0x7F
            if length == 126:
                length = int.from_bytes(self.sock.recv(2), "big")
            elif length == 127:
                length = int.from_bytes(self.sock.recv(8), "big")
            
            data = b""
            while len(data) < length:
                chunk = self.sock.recv(length - len(data))
                if not chunk:
                    break
                data += chunk
            
            try:
                msg = json.loads(data.decode("utf-8", errors="replace"))
                if match_id is not None:
                    if msg.get("id") == match_id:
                        return msg
                    continue
                else:
                    return msg
            except Exception:
                pass
        return None

    def call(self, method, params=None, timeout=30):
        mid = self.send(method, params)
        return self.recv(match_id=mid, timeout=timeout)

    def evaluate(self, expr):
        chk = self.call("Runtime.evaluate", {
            "expression": f"JSON.stringify((() => {{ {expr} }})())"
        })
        if chk:
            raw = chk.get("result", {}).get("result", {}).get("value")
            if raw:
                try:
                    return json.loads(raw)
                except Exception:
                    return raw
        return None

    def close(self):
        try:
            self.sock.close()
        except:
            pass


def main():
    proc = subprocess.Popen([
        edge_path,
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-extensions",
        f"--user-data-dir={temp_profile}",
        "--remote-debugging-port=9425",
        "about:blank"
    ])
    time.sleep(2.0)

    try:
        resp = urllib.request.urlopen("http://127.0.0.1:9425/json")
        tabs = json.loads(resp.read().decode())
        target_tab = None
        for t in tabs:
            if t.get("type") == "page" and not t.get("url", "").startswith("chrome-extension:"):
                target_tab = t
                break
        if not target_tab:
            target_tab = tabs[0]
        
        ws_url = target_tab["webSocketDebuggerUrl"]
        print(f"Connecting to Edge CDP: {ws_url}")
        cdp = SimpleCDP(ws_url)

        # 1. Navigate to portal with PIN unlock
        print("Navigating to http://127.0.0.1:5000/?pin=756534 ...")
        cdp.call("Page.navigate", {"url": "http://127.0.0.1:5000/?pin=756534"})

        # Wait for map and app.js to initialize
        print("Waiting for portal map initialization...")
        for i in range(25):
            time.sleep(1.0)
            ready = cdp.evaluate("return typeof map !== 'undefined' && map !== null && typeof updateSelectedLocationMarker === 'function';")
            if ready:
                print(f"Portal map initialized after {i+1}s.")
                break

        time.sleep(2.0)

        # 2. Test Stylish Blue Location Pin placement
        print("\n=== 1. TESTING STYLISH BLUE LOCATION PIN ===")
        pin_info = cdp.evaluate("""
            updateSelectedLocationMarker(16.184, 75.698, "Bagalkota Central");
            const pin = document.querySelector(".gis-selected-location-pin");
            const pulse = document.querySelector(".gis-pin-pulse-wave");
            const badge = document.querySelector(".gis-pin-coords-badge");
            const svg = pin ? pin.querySelector("svg") : null;

            return {
                pinExists: !!pin,
                pulseExists: !!pulse,
                badgeExists: !!badge,
                badgeText: badge ? badge.textContent.trim() : "",
                hasSvg: !!svg,
                svgWidth: svg ? svg.getAttribute("width") : "",
                svgHeight: svg ? svg.getAttribute("height") : "",
                hasGradient: !!svg?.querySelector("#gis-pin-gradient"),
                hasShadow: !!svg?.querySelector("#gis-pin-drop-shadow")
            };
        """)
        print("Pin details:", json.dumps(pin_info, indent=2))
        assert pin_info and pin_info.get("pinExists"), "Pin DOM element missing!"
        assert pin_info.get("pulseExists"), "Pin pulse wave ring missing!"
        assert pin_info.get("badgeExists"), "Pin coordinate badge missing!"

        # Capture screenshot of stylish blue pin on map
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 1280,
            "height": 800,
            "deviceScaleFactor": 1,
            "mobile": False
        })
        time.sleep(1.0)
        shot_pin = cdp.call("Page.captureScreenshot", {"format": "png"})
        pin_path = os.path.join(artifact_dir, "stylish_blue_pin_verified.png")
        with open(pin_path, "wb") as f:
            f.write(base64.b64decode(shot_pin.get("result", {}).get("data")))
        print(f"Saved Pin Screenshot: {pin_path}")

        # 3. Test Clicking Blue Location Pin to open popup
        print("\n=== 2. TESTING PIN CLICK POPUP ===")
        popup_info = cdp.evaluate("""
            if (selectedLocationMarker) {
                selectedLocationMarker.openPopup();
            }
            const popup = document.querySelector(".gis-pin-popup");
            const title = popup ? popup.querySelector(".gis-pin-popup-header span")?.textContent.trim() : "";
            const rows = Array.from(document.querySelectorAll(".gis-pin-popup-row")).map(r => r.textContent.trim());

            return {
                popupExists: !!popup,
                title: title,
                rows: rows
            };
        """)
        print("Popup details:", json.dumps(popup_info, indent=2))
        assert popup_info and popup_info.get("popupExists"), "Pin popup missing on click!"

        time.sleep(1.0)
        shot_popup = cdp.call("Page.captureScreenshot", {"format": "png"})
        popup_path = os.path.join(artifact_dir, "stylish_blue_pin_popup_verified.png")
        with open(popup_path, "wb") as f:
            f.write(base64.b64decode(shot_popup.get("result", {}).get("data")))
        print(f"Saved Pin Popup Screenshot: {popup_path}")

        # 4. Test Feature & Site Inspector table with all 24 parameters
        print("\n=== 3. TESTING 24-PARAMETER FEATURE & SITE INSPECTOR ===")
        # Identify and inspect plot
        cdp.call("Runtime.evaluate", {
            "expression": "identifyAndInspectPlot(16.184, 75.698);"
        })
        
        # Wait for table to render
        for i in range(15):
            time.sleep(1.0)
            has_table = cdp.evaluate("return !!document.querySelector('.gis-assessment-table');")
            if has_table:
                print(f"Plot identified and assessment table rendered in {i+1}s!")
                break

        inspector_info = cdp.evaluate("""
            const rows = Array.from(document.querySelectorAll(".gis-assessment-table tbody tr")).map(tr => {
                return {
                    num: tr.querySelector(".col-num")?.textContent.trim(),
                    prop: tr.querySelector(".col-prop .prop-name")?.textContent.trim()
                };
            });

            const pdfBtn = document.getElementById("btn-download-inspector-pdf");

            return {
                rowCount: rows.length,
                rows: rows,
                hasPdfBtn: !!pdfBtn,
                btnText: pdfBtn ? pdfBtn.textContent.trim() : ""
            };
        """)
        print(f"Inspector Table: {inspector_info.get('rowCount')} parameters rendered")
        print(f"Download Button: '{inspector_info.get('btnText')}'")
        assert inspector_info.get("rowCount") == 24, f"Expected 24 rows, got {inspector_info.get('rowCount')}"

        # 5. Generate and download PDF report from backend
        print("\n=== 4. TESTING PROFESSIONAL PDF REPORT GENERATION ===")
        from pdf_report_service import feature_pdf_report_service
        from gis_service import GISService

        gis_svc = GISService()
        sample_feature = gis_svc.identify_plot(16.184, 75.698)
        pdf_bytes = feature_pdf_report_service.generate_pdf_report(sample_feature)

        raw_id = str(sample_feature.get("plot_id") or "Feature")
        clean_id = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in raw_id)
        expected_filename = f"Bagalkot_GIS_Site_Report_{clean_id}.pdf"
        print(f"Expected PDF download filename: {expected_filename}")
        print(f"Generated PDF bytes length: {len(pdf_bytes)}")
        assert pdf_bytes.startswith(b"%PDF"), "Generated file is not a valid PDF!"
        assert len(pdf_bytes) > 50000, "PDF unexpectedly small!"

        pdf_saved_path = os.path.join(artifact_dir, expected_filename)
        with open(pdf_saved_path, "wb") as f:
            f.write(pdf_bytes)
        print(f"PDF successfully written to: {pdf_saved_path}")

        # 6. Verify client-side snapshot generation inside browser
        snapshot_result = cdp.evaluate("""
            if (typeof generateSatelliteMapSnapshot === 'function') {
                return {
                    available: true
                };
            }
            return { available: false };
        """)
        print(f"Client Satellite Map Snapshot function: {snapshot_result}")

        # 7. Render first page of PDF using Edge to create preview image
        print("\n=== 5. CAPTURING PDF REPORT VISUAL PREVIEW ===")
        file_url = "file:///" + pdf_saved_path.replace("\\", "/")
        cdp.call("Page.navigate", {"url": file_url})
        time.sleep(3.0)

        shot_pdf = cdp.call("Page.captureScreenshot", {"format": "png"})
        pdf_preview_path = os.path.join(artifact_dir, "site_report_pdf_preview.png")
        with open(pdf_preview_path, "wb") as f:
            f.write(base64.b64decode(shot_pdf.get("result", {}).get("data")))
        print(f"Saved PDF Visual Preview: {pdf_preview_path}")

        cdp.close()
        print("\n================== ALL VERIFICATIONS COMPLETED SUCCESSFULLY ==================")

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except:
            proc.kill()


if __name__ == "__main__":
    main()
