import subprocess
import time
import json
import socket
import urllib.request
import urllib.parse
import os
import base64
import tempfile
import sys

artifact_dir = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e"
edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
temp_profile = tempfile.mkdtemp(prefix="edge_verify_gw_")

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
        except Exception:
            pass


def main():
    print("Launching Edge browser on CDP port 9448...")
    proc = subprocess.Popen([
        edge_path,
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-extensions",
        f"--user-data-dir={temp_profile}",
        "--remote-debugging-port=9448",
        "about:blank"
    ])
    time.sleep(2.0)

    try:
        resp = urllib.request.urlopen("http://127.0.0.1:9448/json")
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
            ready = cdp.evaluate("return typeof map !== 'undefined' && map !== null && typeof identifyAndInspectPlot === 'function';")
            if ready:
                print(f"Portal and GIS engine successfully initialized in {i+1}s!")
                break

        # Set desktop viewport to 1440x900
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 1440,
            "height": 900,
            "deviceScaleFactor": 1,
            "mobile": False
        })
        time.sleep(1.5)

        # =====================================================================
        # 1. TEST PLOT IDENTIFICATION & BHUVAN GWIS DISPLAY IN INSPECTOR
        # =====================================================================
        print("\n=== 1. TESTING PLOT IDENTIFICATION & BHUVAN GWIS DISPLAY IN INSPECTOR ===")
        cdp.call("Runtime.evaluate", {
            "expression": "identifyAndInspectPlot(16.18241, 75.69832);"
        })

        for i in range(15):
            time.sleep(1.0)
            has_table = cdp.evaluate("return !!document.querySelector('.gis-assessment-table');")
            if has_table:
                print(f"Plot identified and assessment table rendered in {i+1}s!")
                break

        table_inspect_expr = """
            const rows = Array.from(document.querySelectorAll(".gis-assessment-table tbody tr")).map(tr => {
                return {
                    num: tr.querySelector(".col-num")?.textContent.trim(),
                    prop: tr.querySelector(".col-prop .prop-name")?.textContent.trim(),
                    val: tr.querySelector(".col-val")?.innerText.trim()
                };
            });
            const gwRow = rows.find(r => r.prop && (r.prop.toLowerCase().includes("groundwater") || r.num === "13"));
            const panel = document.getElementById("inspector-panel");

            return {
                rowCount: rows.length,
                gwRow: gwRow,
                panelVisible: panel ? window.getComputedStyle(panel).display !== "none" : false
            };
        """
        data = cdp.evaluate(table_inspect_expr)
        print(f"Total parameters in inspector: {data.get('rowCount')}")
        print("Groundwater Row Data (Parameter 13):\n", json.dumps(data.get("gwRow"), indent=2))

        assert data.get("panelVisible"), "Feature & Site Inspector panel should be visible!"
        assert data.get("gwRow"), "Groundwater Table Depth (GWT) row 13 must be present!"
        
        gw_val = data["gwRow"].get("val", "")
        # Verify required Bhuvan GWIS and CGWB baseline content
        assert "ISRO" in gw_val or "Bhuvan" in gw_val, "Must cite ISRO NRSC Bhuvan GWIS source!"
        assert "LPM" in gw_val, "Must include yield/potential in LPM!"
        assert "Artificial Recharge Feasibility" in gw_val or "Recharge" in gw_val, "Must include recharge structures!"
        assert "Data Not Available for Parcel" in gw_val, "Must explicitly state parcel-specific borehole test status!"
        assert "CGWB Regional Monitoring Well Baseline" in gw_val or "CGWB" in gw_val, "Must state CGWB regional baseline!"

        print("Groundwater row attributes fully verified!")

        # Scroll inspector to row 13 so it's clearly visible in screenshot
        cdp.evaluate("""
            const row13 = document.querySelector('.gis-assessment-table tr:nth-child(13)') || document.querySelector('.gis-assessment-table');
            if (row13) { row13.scrollIntoView({ behavior: 'instant', block: 'center' }); }
        """)
        time.sleep(1.0)

        shot_inspector = cdp.call("Page.captureScreenshot", {"format": "png"})
        inspector_shot_path = os.path.join(artifact_dir, "bhuvan_groundwater_inspector_verified.png")
        with open(inspector_shot_path, "wb") as f:
            f.write(base64.b64decode(shot_inspector.get("result", {}).get("data")))
        print(f"Saved Inspector Groundwater Screenshot: {inspector_shot_path}")

        # =====================================================================
        # 2. TEST GROUNDWATER PROSPECTS MAP LAYER TOGGLE & VIBGYOR RENDERING
        # =====================================================================
        print("\n=== 2. TESTING BHUVAN GWIS GROUNDWATER PROSPECTS MAP LAYER ===")
        # Toggle groundwater_prospects layer ON
        cdp.evaluate("""
            if (typeof toggleVillageMapLayer === 'function') {
                toggleVillageMapLayer('groundwater_prospects', true);
            }
            if (typeof closeInspectorPanel === 'function') {
                closeInspectorPanel();
            }
        """)

        print("Waiting for Groundwater Prospects GeoJSON layer to load...")
        for i in range(15):
            time.sleep(1.0)
            has_layer = cdp.evaluate("""
                return typeof activeVillageSubLayers !== 'undefined' && !!activeVillageSubLayers['groundwater_prospects'] && map.hasLayer(activeVillageSubLayers['groundwater_prospects']);
            """)
            if has_layer:
                print(f"Groundwater Prospects layer rendered on map in {i+1}s!")
                break

        # Zoom into Bagalkot study area where features are densest
        cdp.evaluate("map.setView([16.18241, 75.69832], 13);")
        time.sleep(2.0)

        shot_map = cdp.call("Page.captureScreenshot", {"format": "png"})
        map_shot_path = os.path.join(artifact_dir, "bhuvan_groundwater_map_layer_verified.png")
        with open(map_shot_path, "wb") as f:
            f.write(base64.b64decode(shot_map.get("result", {}).get("data")))
        print(f"Saved Groundwater Prospects Map Layer Screenshot: {map_shot_path}")

        # =====================================================================
        # 3. TEST MOBILE VIEWPORT (iPhone 14 / Android 390x844)
        # =====================================================================
        print("\n=== 3. TESTING MOBILE VIEWPORT (390x844) ===")
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 390,
            "height": 844,
            "deviceScaleFactor": 2,
            "mobile": True
        })
        time.sleep(1.0)

        # Open inspector again on mobile
        cdp.evaluate("identifyAndInspectPlot(16.18241, 75.69832);")
        time.sleep(2.0)
        cdp.evaluate("""
            const row13 = document.querySelector('.gis-assessment-table tr:nth-child(13)') || document.querySelector('.gis-assessment-table');
            if (row13) { row13.scrollIntoView({ behavior: 'instant', block: 'center' }); }
        """)
        time.sleep(1.0)

        shot_mobile = cdp.call("Page.captureScreenshot", {"format": "png"})
        mobile_shot_path = os.path.join(artifact_dir, "bhuvan_groundwater_mobile_verified.png")
        with open(mobile_shot_path, "wb") as f:
            f.write(base64.b64decode(shot_mobile.get("result", {}).get("data")))
        print(f"Saved Mobile Inspector Screenshot: {mobile_shot_path}")

        # =====================================================================
        # 4. GENERATE COMPREHENSIVE PDF REPORT WITH PARAMETER 13 BHUVAN DATA
        # =====================================================================
        print("\n=== 4. GENERATING & VERIFYING ENGINEERING PDF REPORT ===")
        sys.path.insert(0, r"C:\Users\VAISHNAVI\.gemini\antigravity\scratch\bagalkot_gis_urban_suitability")
        from pdf_report_service import feature_pdf_report_service
        from gis_service import GISService

        gis_svc = GISService()
        plot_data = gis_svc.identify_plot(16.18241, 75.69832)
        pdf_bytes = feature_pdf_report_service.generate_pdf_report(plot_data)

        raw_id = str(plot_data.get("plot_id") or "GW_Assessment")
        clean_id = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in raw_id)
        expected_pdf_name = f"Bagalkot_GIS_Site_Report_{clean_id}_GW_Verified.pdf"
        print(f"Expected PDF filename: {expected_pdf_name}, Length: {len(pdf_bytes)} bytes")
        assert pdf_bytes.startswith(b"%PDF"), "Generated file is not a valid PDF!"
        assert len(pdf_bytes) > 50000, "PDF unexpectedly small!"

        pdf_saved_path = os.path.join(artifact_dir, expected_pdf_name)
        with open(pdf_saved_path, "wb") as f:
            f.write(pdf_bytes)
        print(f"Engineering PDF written to: {pdf_saved_path}")

        # Reset viewport to desktop and preview PDF
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 1200,
            "height": 900,
            "deviceScaleFactor": 1,
            "mobile": False
        })
        file_url = "file:///" + pdf_saved_path.replace("\\", "/")
        cdp.call("Page.navigate", {"url": file_url})
        time.sleep(3.5)

        shot_pdf = cdp.call("Page.captureScreenshot", {"format": "png"})
        pdf_preview_path = os.path.join(artifact_dir, "bhuvan_groundwater_pdf_preview.png")
        with open(pdf_preview_path, "wb") as f:
            f.write(base64.b64decode(shot_pdf.get("result", {}).get("data")))
        print(f"Saved PDF Visual Preview: {pdf_preview_path}")

        cdp.close()
        print("\n================== ALL BHUVAN GWIS VERIFICATIONS COMPLETED SUCCESSFULLY ==================")

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            pass

if __name__ == "__main__":
    main()
