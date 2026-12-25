import subprocess
import time
import json
import socket
import urllib.request
import urllib.parse
import os
import base64
import tempfile

artifact_dir = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e"
edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
temp_profile = tempfile.mkdtemp(prefix="edge_verify_area_mkt_")

class SimpleCDP:
    def __init__(self, ws_url):
        parsed = urllib.parse.urlparse(ws_url)
        self.host = parsed.hostname
        self.port = parsed.port
        self.path = parsed.path
        self.sock = socket.create_connection((self.host, self.port), timeout=25)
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

    def recv(self, match_id=None, timeout=25):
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

    def call(self, method, params=None, timeout=25):
        mid = self.send(method, params)
        return self.recv(match_id=mid, timeout=timeout)

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


def main():
    print("Launching Edge browser on CDP port 9446...")
    proc = subprocess.Popen([
        edge_path,
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-extensions",
        f"--user-data-dir={temp_profile}",
        "--remote-debugging-port=9446",
        "about:blank"
    ])
    time.sleep(2.0)

    try:
        resp = urllib.request.urlopen("http://127.0.0.1:9446/json")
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
            chk = cdp.call("Runtime.evaluate", {
                "expression": "JSON.stringify({ready: typeof map !== 'undefined' && map !== null && typeof identifyAndInspectPlot === 'function'})"
            })
            if chk:
                raw = chk.get("result", {}).get("result", {}).get("value", "{}")
                val = json.loads(raw)
                if val.get("ready"):
                    print(f"Portal and GIS engine successfully initialized in {i+1}s!")
                    break

        # Set desktop viewport to 1366x850
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 1366,
            "height": 850,
            "deviceScaleFactor": 1,
            "mobile": False
        })
        time.sleep(1.5)

        # =====================================================================
        # 1. TEST PLOT CLICK & PRESENT MARKET LAND VALUATION IN INSPECTOR
        # =====================================================================
        print("\n=== 1. TESTING PLOT IDENTIFICATION & MARKET VALUATION IN INSPECTOR ===")
        cdp.call("Runtime.evaluate", {
            "expression": "identifyAndInspectPlot(16.18241, 75.69832);"
        })

        for i in range(15):
            time.sleep(1.0)
            chk_tab = cdp.call("Runtime.evaluate", {
                "expression": "JSON.stringify({hasTable: !!document.querySelector('.gis-assessment-table')})"
            })
            if chk_tab:
                val = json.loads(chk_tab.get("result", {}).get("result", {}).get("value", "{}"))
                if val.get("hasTable"):
                    print(f"Assessment table rendered in {i+1}s!")
                    break

        table_inspect_js = """
        JSON.stringify((() => {
            const rows = Array.from(document.querySelectorAll(".gis-assessment-table tbody tr")).map(tr => {
                return {
                    num: tr.querySelector(".col-num")?.textContent.trim(),
                    prop: tr.querySelector(".col-prop .prop-name")?.textContent.trim(),
                    val: tr.querySelector(".col-val")?.innerText.trim()
                };
            });
            const pdfBtn = document.getElementById("btn-download-inspector-pdf");

            return {
                rowCount: rows.length,
                rows: rows,
                hasPdfBtn: !!pdfBtn,
                btnText: pdfBtn ? pdfBtn.textContent.trim() : ""
            };
        })())
        """
        chk_res = cdp.call("Runtime.evaluate", {"expression": table_inspect_js})
        insp_data = json.loads(chk_res.get("result", {}).get("result", {}).get("value", "{}"))
        print(f"Total rows rendered in inspector table: {insp_data.get('rowCount')}")
        row_props = [r.get("prop") for r in insp_data.get("rows", [])]

        # Verify Market Land Valuation rows are present in the table
        expected_mkt_props = [
            "Estimated Market Rate per Acre",
            "Estimated Market Rate per Gunta",
            "Estimated Market Rate per Square Metre",
            "Selected Land Area",
            "Total Estimated Market Value",
            "Valuation Source",
            "Valuation Date",
            "Valuation Status"
        ]
        for ep in expected_mkt_props:
            found = any(ep.lower() in p.lower() for p in row_props)
            print(f"Checking '{ep}': {'FOUND' if found else 'MISSING'}")
            assert found, f"Expected market valuation parameter '{ep}' not found in table!"

        # Capture screenshot of inspector with Market Land Valuation rows
        time.sleep(1.0)
        shot_desk = cdp.call("Page.captureScreenshot", {"format": "png"})
        desk_shot_path = os.path.join(artifact_dir, "market_valuation_inspector_desktop_verified.png")
        with open(desk_shot_path, "wb") as f:
            f.write(base64.b64decode(shot_desk.get("result", {}).get("data")))
        print(f"Saved Desktop Inspector Screenshot: {desk_shot_path}")

        # =====================================================================
        # 2. TEST DRAW POLYGON AREA CONSISTENCY & PARCEL COMPARISON
        # =====================================================================
        print("\n=== 2. TESTING DRAW POLYGON AREA CONSISTENCY & COMPARISON HUD ===")
        # Simulate drawing 4 vertices over parcel at [16.18241, 75.69832]
        cdp.call("Runtime.evaluate", {
            "expression": """
                toggleDrawPolygonTool();
                onDrawPolyMapClick({ latlng: L.latLng(16.1820, 75.6978) });
                onDrawPolyMapClick({ latlng: L.latLng(16.1828, 75.6978) });
                onDrawPolyMapClick({ latlng: L.latLng(16.1828, 75.6988) });
                onDrawPolyMapClick({ latlng: L.latLng(16.1820, 75.6988) });
                finishDrawPolygon();
            """
        })

        draw_data = {}
        for i in range(15):
            time.sleep(1.0)
            chk_pill = cdp.call("Runtime.evaluate", {
                "expression": """JSON.stringify((() => {
                    const pill = document.getElementById("gis-draw-comparison-pill");
                    const compText = document.getElementById("gis-draw-comp-text")?.textContent;
                    const mktText = document.getElementById("gis-draw-mkt-text")?.textContent;
                    const inspBtn = document.getElementById("btn-inspect-draw");
                    return {
                        pillVisible: pill && pill.style.display !== "none",
                        compText: compText,
                        mktText: mktText,
                        inspBtnVisible: inspBtn && inspBtn.style.display !== "none"
                    };
                })())"""
            })
            if chk_pill:
                val = json.loads(chk_pill.get("result", {}).get("result", {}).get("value", "{}"))
                if val.get("pillVisible"):
                    print(f"Comparison pill displayed in {i+1}s!")
                    draw_data = val
                    break

        print("Draw Polygon HUD & Comparison Data:", json.dumps(draw_data, indent=2))
        assert draw_data.get("pillVisible"), "Comparison pill in Draw Polygon HUD should be visible!"

        time.sleep(1.0)
        shot_draw = cdp.call("Page.captureScreenshot", {"format": "png"})
        draw_shot_path = os.path.join(artifact_dir, "draw_polygon_comparison_hud_verified.png")
        with open(draw_shot_path, "wb") as f:
            f.write(base64.b64decode(shot_draw.get("result", {}).get("data")))
        print(f"Saved Draw Polygon Comparison HUD Screenshot: {draw_shot_path}")

        # Open Inspector for drawn polygon
        print("\n=== 3. OPENING INSPECTOR FOR DRAWN POLYGON COMPARISON TABLE ===")
        cdp.call("Runtime.evaluate", {
            "expression": "openInspectorForDrawnPolygon();"
        })
        time.sleep(1.5)

        chk_comp_rows = cdp.call("Runtime.evaluate", {"expression": table_inspect_js})
        comp_insp_data = json.loads(chk_comp_rows.get("result", {}).get("result", {}).get("value", "{}"))
        comp_row_props = [r.get("prop") for r in comp_insp_data.get("rows", [])]
        print(f"Total rows in drawn polygon inspector: {comp_insp_data.get('rowCount')}")
        print("Rendered row properties:", comp_row_props)

        # Verify area comparison rows:
        expected_comp_props = [
            "Actual GIS Parcel Area",
            "Manually Drawn Area",
            "Area Difference",
            "Difference Percentage"
        ]
        for cp in expected_comp_props:
            found = any(cp.lower() in p.lower() for p in comp_row_props)
            print(f"Checking comparison row '{cp}': {'FOUND' if found else 'MISSING'}")
            assert found, f"Expected comparison row '{cp}' not found in drawn polygon table!"

        shot_comp_tab = cdp.call("Page.captureScreenshot", {"format": "png"})
        comp_tab_shot_path = os.path.join(artifact_dir, "area_comparison_inspector_table_verified.png")
        with open(comp_tab_shot_path, "wb") as f:
            f.write(base64.b64decode(shot_comp_tab.get("result", {}).get("data")))
        print(f"Saved Comparison Inspector Table Screenshot: {comp_tab_shot_path}")

        # =====================================================================
        # 3. TEST MOBILE VIEWPORT LAYOUT & INSPECTOR
        # =====================================================================
        print("\n=== 4. TESTING MOBILE VIEWPORT (iPhone 14 / Android 390x844) ===")
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 390,
            "height": 844,
            "deviceScaleFactor": 2,
            "mobile": True
        })
        time.sleep(1.5)

        shot_mobile = cdp.call("Page.captureScreenshot", {"format": "png"})
        mobile_shot_path = os.path.join(artifact_dir, "mobile_market_valuation_verified.png")
        with open(mobile_shot_path, "wb") as f:
            f.write(base64.b64decode(shot_mobile.get("result", {}).get("data")))
        print(f"Saved Mobile Screenshot: {mobile_shot_path}")

        # =====================================================================
        # 4. GENERATE COMPLETE PDF REPORT WITH BOTH SECTIONS
        # =====================================================================
        print("\n=== 5. GENERATING & VERIFYING COMPREHENSIVE PDF REPORT ===")
        from pdf_report_service import feature_pdf_report_service
        from gis_service import GISService

        gis_svc = GISService()
        drawn_coords = [
            [16.1820, 75.6978],
            [16.1828, 75.6978],
            [16.1828, 75.6988],
            [16.1820, 75.6988]
        ]
        analyzed_drawn = gis_svc.analyze_drawn_polygon(drawn_coords)
        pdf_bytes = feature_pdf_report_service.generate_pdf_report(analyzed_drawn)

        raw_id = str(analyzed_drawn.get("plot_id") or "Drawn_Assessment")
        clean_id = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in raw_id)
        expected_pdf_name = f"Bagalkot_GIS_Site_Report_{clean_id}.pdf"
        print(f"Expected PDF filename: {expected_pdf_name}, Length: {len(pdf_bytes)} bytes")
        assert pdf_bytes.startswith(b"%PDF"), "Generated file is not a valid PDF!"
        assert len(pdf_bytes) > 50000, "PDF unexpectedly small!"

        pdf_saved_path = os.path.join(artifact_dir, expected_pdf_name)
        with open(pdf_saved_path, "wb") as f:
            f.write(pdf_bytes)
        print(f"Comprehensive PDF written to: {pdf_saved_path}")

        # Load PDF in Edge for visual preview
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
        pdf_preview_path = os.path.join(artifact_dir, "market_and_comparison_pdf_preview.png")
        with open(pdf_preview_path, "wb") as f:
            f.write(base64.b64decode(shot_pdf.get("result", {}).get("data")))
        print(f"Saved PDF Visual Preview: {pdf_preview_path}")

        cdp.close()
        print("\n================== ALL END-TO-END VERIFICATIONS COMPLETED SUCCESSFULLY ==================")

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except:
            proc.kill()


if __name__ == "__main__":
    main()
