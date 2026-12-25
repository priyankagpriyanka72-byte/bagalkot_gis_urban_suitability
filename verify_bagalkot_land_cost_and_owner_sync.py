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
temp_profile = tempfile.mkdtemp(prefix="edge_verify_blc_")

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
            
            msg = json.loads(data.decode("utf-8", errors="ignore"))
            if match_id is not None:
                if msg.get("id") == match_id:
                    return msg
            else:
                return msg
        raise TimeoutError("recv timeout")

    def call(self, method, params=None):
        mid = self.send(method, params)
        return self.recv(match_id=mid)

    def evaluate(self, expr):
        res = self.call("Runtime.evaluate", {
            "expression": f"(() => {{ {expr} }})()",
            "returnByValue": True
        })
        val = res.get("result", {}).get("result", {}).get("value")
        return val

    def screenshot(self, filepath):
        res = self.call("Page.captureScreenshot", {"format": "png"})
        b64 = res.get("result", {}).get("data", "")
        if b64:
            with open(filepath, "wb") as f:
                f.write(base64.b64decode(b64))
            print(f"Saved screenshot: {filepath}")

def main():
    print("=== STARTING END-TO-END VERIFICATION OF BAGALKOT LAND COST & OWNER SYNC ===")
    port = 9345
    cmd = [
        edge_path,
        "--headless=new",
        f"--remote-debugging-port={port}",
        f"--user-data-dir={temp_profile}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-gpu",
        "--window-size=1440,900",
        "about:blank"
    ]
    proc = subprocess.Popen(cmd)
    try:
        time.sleep(2.0)
        tabs_url = f"http://127.0.0.1:{port}/json"
        req = urllib.request.urlopen(tabs_url, timeout=10)
        tabs = json.loads(req.read().decode())
        
        target_tab = None
        for t in tabs:
            if t.get("type") == "page":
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
        # 1. TEST PLOT 1: CAD-BGK-0205-102-1A (BASAPPA & SANGAPPA HUGAR, ROW 11 & OWNER LIST)
        # =====================================================================
        print("\n=== 1. TESTING PLOT 1 IDENTIFICATION (CAD-BGK-0205-102-1A) ===")
        cdp.call("Runtime.evaluate", {
            "expression": "identifyAndInspectPlot(16.18241, 75.69832);"
        })

        for i in range(15):
            time.sleep(1.0)
            has_table = cdp.evaluate("return !!document.querySelector('.gis-assessment-table');")
            if has_table:
                print(f"Plot 1 identified and assessment table rendered in {i+1}s!")
                break

        table_inspect_expr = """
            const rows = Array.from(document.querySelectorAll(".gis-assessment-table tbody tr")).map(tr => {
                return {
                    num: tr.querySelector(".col-num")?.textContent.trim(),
                    prop: tr.querySelector(".col-prop .prop-name")?.textContent.trim(),
                    val: tr.querySelector(".col-val")?.innerText.trim()
                };
            });
            const row11 = rows.find(r => r.num === "11" || (r.prop && r.prop.includes("Cost per Acre")));
            const row3 = rows.find(r => r.num === "3" || (r.prop && r.prop.includes("Owner Name")));
            const ownerListEl = document.getElementById("portal-owner-list");
            const panel = document.getElementById("inspector-panel");

            return {
                rowCount: rows.length,
                row11: row11,
                row3: row3,
                ownerListText: ownerListEl ? ownerListEl.innerText.trim() : null,
                panelVisible: panel ? window.getComputedStyle(panel).display !== "none" : false
            };
        """
        data1 = cdp.evaluate(table_inspect_expr)
        print(f"Total rows in inspector: {data1.get('rowCount')}")
        print("Row 11 (Bagalkot Land Cost):\n", json.dumps(data1.get("row11"), indent=2))
        print("Row 3 (Owner Name):\n", json.dumps(data1.get("row3"), indent=2))
        print("Synchronized Owner List Component:\n", data1.get("ownerListText"))

        r11_val = data1.get("row11", {}).get("val", "")
        r3_val = data1.get("row3", {}).get("val", "")
        owner_text = data1.get("ownerListText", "")

        assert data1.get("panelVisible"), "Inspector panel must be visible!"
        assert "Estimated Market Rate per Acre" in r11_val or "Total Estimated Market Value" in r11_val, "Row 11 must display Bagalkot Land-Price model!"
        assert "Hugar" in r3_val, "Row 3 must display authenticated owner Hugar!"
        assert "Hugar" in owner_text, "Synchronized Owner List must display Hugar!"

        # Scroll inspector to row 11 and capture screenshot
        cdp.evaluate("""
            const r11 = document.querySelector(".gis-assessment-table tbody tr:nth-child(11)");
            if (r11) r11.scrollIntoView({ behavior: 'instant', block: 'center' });
        """)
        time.sleep(1.0)
        ss1 = os.path.join(artifact_dir, "bagalkot_land_cost_and_joint_owners_verified.png")
        cdp.screenshot(ss1)

        # =====================================================================
        # 2. TEST PLOT 2: CAD-BGK-0205-88-2 (MUCHAKHANDI ORCHARD / GARDEN LAND)
        # =====================================================================
        print("\n=== 2. TESTING PLOT 2 IDENTIFICATION (CAD-BGK-0205-88-2 - GARDEN LAND) ===")
        cdp.call("Runtime.evaluate", {
            "expression": "identifyAndInspectPlot(16.17225, 75.6570);"
        })

        time.sleep(4.0)
        data2 = cdp.evaluate(table_inspect_expr)
        print("Plot 2 Row 11:\n", json.dumps(data2.get("row11"), indent=2))
        print("Plot 2 Row 3:\n", json.dumps(data2.get("row3"), indent=2))
        print("Plot 2 Synchronized Owner List:\n", data2.get("ownerListText"))

        r11_val2 = data2.get("row11", {}).get("val", "")
        r3_val2 = data2.get("row3", {}).get("val", "")
        owner_text2 = data2.get("ownerListText", "")

        assert "Pattanashetti" in r3_val2, "Plot 2 must update to owner Kallappa Pattanashetti!"
        assert "Pattanashetti" in owner_text2, "Owner list must update to Kallappa Pattanashetti!"
        assert "40 Lakh" in r11_val2 or "40.00" in r11_val2 or "Garden" in r11_val2, "Plot 2 must reflect Orchard/Garden baseline rate (₹40L)!"

        # Scroll to top of inspector panel to capture full card update
        cdp.evaluate("""
            const p = document.getElementById("inspector-card-body");
            if (p) p.scrollTop = 0;
        """)
        time.sleep(1.0)
        ss2 = os.path.join(artifact_dir, "bagalkot_garden_land_owner_update_verified.png")
        cdp.screenshot(ss2)

        # =====================================================================
        # 3. TEST PDF REPORT DOWNLOAD INTEGRATION
        # =====================================================================
        print("\n=== 3. TESTING PDF REPORT EXPORT INTEGRATION ===")
        from pdf_report_service import FeaturePDFReportService
        from gis_service import GISService
        gis = GISService()
        pdf_svc = FeaturePDFReportService()
        plot1_data = gis.identify_plot(16.18241, 75.69832)
        pdf_bytes = pdf_svc.generate_pdf_report(plot1_data)
        
        pdf_path = os.path.join(artifact_dir, "Bagalkot_GIS_Site_Report_CAD_BGK_102.pdf")
        with open(pdf_path, "wb") as f:
            f.write(pdf_bytes)
        print(f"Saved verified PDF site report: {pdf_path} ({len(pdf_bytes):,} bytes)")

        # Render first page preview of PDF via Edge CDP
        file_url = "file:///" + pdf_path.replace("\\", "/")
        print(f"Navigating CDP to PDF for preview: {file_url}")
        cdp.call("Page.navigate", {"url": file_url})
        time.sleep(3.0)
        shot_pdf = cdp.call("Page.captureScreenshot", {"format": "png"})
        pdf_img_path = os.path.join(artifact_dir, "bagalkot_land_cost_pdf_preview.png")
        with open(pdf_img_path, "wb") as f:
            f.write(base64.b64decode(shot_pdf.get("result", {}).get("data", "")))
        print(f"Saved PDF Visual Preview: {pdf_img_path}")

        print("\n=== ALL E2E VERIFICATION CHECKS COMPLETED SUCCESSFULLY! ===")

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

if __name__ == "__main__":
    main()
