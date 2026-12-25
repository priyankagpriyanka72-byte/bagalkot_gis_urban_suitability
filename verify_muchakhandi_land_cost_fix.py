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
os.makedirs(artifact_dir, exist_ok=True)
edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if not os.path.exists(edge_path):
    edge_path = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
temp_profile = tempfile.mkdtemp(prefix="edge_verify_blc_fix_")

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
        return res.get("result", {}).get("result", {}).get("value")

    def screenshot(self, filepath):
        res = self.call("Page.captureScreenshot", {"format": "png"})
        b64 = res.get("result", {}).get("data", "")
        if b64:
            with open(filepath, "wb") as f:
                f.write(base64.b64decode(b64))
            print(f"Saved screenshot: {filepath} ({len(b64)} chars)")
            return True
        print(f"[Warning] Empty screenshot data for {filepath}")
        return False

def main():
    print("=== MUCHAKHANDI 5.61 ACRES VALUATION E2E VERIFICATION ===")
    
    # 1. Generate Verified PDF Report
    from gis_service import GISService
    from pdf_report_service import FeaturePDFReportService
    
    gis = GISService()
    pdf_svc = FeaturePDFReportService()
    
    plot_data = gis.identify_plot(16.147569, 75.656947)
    print("Identified Plot:", plot_data.get("plot_id"))
    print("Village:", plot_data.get("village_name"))
    print("Area Acres:", plot_data.get("land_area", {}).get("acres"))
    
    blc = plot_data.get("bagalkot_land_cost", {})
    print("Total Land Cost:", blc.get("total_estimated_land_cost_formatted"))
    print("Rate per Acre:", blc.get("rate_per_acre_formatted"))
    
    pdf_bytes = pdf_svc.generate_pdf_report(plot_data)
    pdf_path = os.path.join(artifact_dir, "Bagalkot_GIS_Site_Report_Muchakhandi_5.61Acres_Corrected.pdf")
    with open(pdf_path, "wb") as f:
        f.write(pdf_bytes)
    print(f"Saved PDF Site Report: {pdf_path} ({len(pdf_bytes):,} bytes)")

    if not os.path.exists(edge_path):
        print("Microsoft Edge not found, skipping CDP browser capture.")
        return

    port = 9355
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
        
        # Navigate to portal with PIN 756534
        portal_url = "http://127.0.0.1:5000/?pin=756534"
        print(f"Navigating to live portal: {portal_url}")
        cdp.call("Page.navigate", {"url": portal_url})
        
        # Wait for portal and GIS engine
        print("Waiting for portal map initialization...")
        for i in range(25):
            time.sleep(1.0)
            ready = cdp.evaluate("return typeof map !== 'undefined' && map !== null && typeof identifyAndInspectPlot === 'function';")
            if ready:
                print(f"Portal initialized in {i+1}s!")
                break

        # Trigger plot identification at Muchakhandi coordinates (16.147569, 75.656947)
        print("Triggering identifyAndInspectPlot(16.147569, 75.656947)...")
        cdp.call("Runtime.evaluate", {
            "expression": "identifyAndInspectPlot(16.147569, 75.656947);"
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
            const row11 = rows.find(r => r.num === "11" || (r.prop && r.prop.includes("Cost per Acre")));
            return {
                rowCount: rows.length,
                row11: row11
            };
        """
        table_info = cdp.evaluate(table_inspect_expr)
        print("Row 11 Content:\n", json.dumps(table_info.get("row11"), indent=2))

        # Scroll to Row 11
        cdp.evaluate("""
            const r11 = document.querySelector(".gis-assessment-table tbody tr:nth-child(11)");
            if (r11) r11.scrollIntoView({ behavior: 'instant', block: 'center' });
        """)
        time.sleep(1.5)

        # Capture inspector screenshot
        shot1_path = os.path.join(artifact_dir, "muchakhandi_land_cost_corrected_inspector.png")
        cdp.screenshot(shot1_path)

        # Render PDF preview via Edge
        file_url = "file:///" + pdf_path.replace("\\", "/")
        print(f"Navigating to PDF for visual preview: {file_url}")
        cdp.call("Page.navigate", {"url": file_url})
        time.sleep(3.0)
        pdf_img_path = os.path.join(artifact_dir, "muchakhandi_land_cost_pdf_preview.png")
        cdp.screenshot(pdf_img_path)

        print("=== E2E VERIFICATION COMPLETED SUCCESSFULLY ===")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

if __name__ == "__main__":
    main()
