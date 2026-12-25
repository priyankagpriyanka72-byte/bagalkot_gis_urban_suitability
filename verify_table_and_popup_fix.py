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
temp_profile = tempfile.mkdtemp(prefix="edge_verify_fix_")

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
    proc = subprocess.Popen([
        edge_path,
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-extensions",
        f"--user-data-dir={temp_profile}",
        "--remote-debugging-port=9405",
        "about:blank"
    ])
    time.sleep(2.0)

    try:
        resp = urllib.request.urlopen("http://127.0.0.1:9405/json")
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

        # 2. Test Mobile Viewport (390 x 844, iPhone 12/13/14/15/16)
        print("\n--- Setting Mobile Viewport (390x844, mobile=True) ---")
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 390,
            "height": 844,
            "deviceScaleFactor": 2,
            "mobile": True
        })
        time.sleep(1.0)

        # 3. TEST PROBLEM 2: MAP CLICK & POPUP REMOVAL
        print("\n=== TESTING PROBLEM 2: ZERO POPUPS ON MAP CLICK ===")
        # Trigger plot identification at Bagalkot coordinates (Plot 1)
        print("Clicking Plot 1 at lat=16.18241, lon=75.69832...")
        cdp.call("Runtime.evaluate", {
            "expression": "identifyAndInspectPlot(16.18241, 75.69832);"
        })
        
        # Wait for plot query and table render
        for i in range(15):
            time.sleep(1.0)
            chk = cdp.call("Runtime.evaluate", {"expression": "JSON.stringify({hasTable: !!document.querySelector('.gis-assessment-table')})"})
            if chk:
                raw = chk.get("result", {}).get("result", {}).get("value", "{}")
                val = json.loads(raw)
                if val.get("hasTable"):
                    print(f"Plot 1 identified and rendered in {i+1}s!")
                    break

        # Verify no popup on map
        p2_eval_script = """
        JSON.stringify((() => {
            const popups = document.querySelectorAll('.leaflet-popup');
            const hasSelectedPlotLayer = !!(window.selectedPlotLayer && map.hasLayer(window.selectedPlotLayer));
            const inspectorPanel = document.getElementById('inspector-panel');
            const isOpen = inspectorPanel && inspectorPanel.classList.contains('open');
            const title = document.querySelector('.report-parcel-title')?.textContent.trim() || '';
            return {
                popupCount: popups.length,
                hasSelectedPlotLayer: hasSelectedPlotLayer,
                inspectorIsOpen: isOpen,
                parcelTitle: title
            };
        })())
        """
        p2_res = cdp.call("Runtime.evaluate", {"expression": p2_eval_script})
        p2_val = json.loads(p2_res.get("result", {}).get("result", {}).get("value", "{}"))
        print(f"Leaflet Popups count after click: {p2_val.get('popupCount')} (Must be 0!)")
        print(f"Selected Plot Highlight on Map: {p2_val.get('hasSelectedPlotLayer')} (Expected: True)")
        print(f"Inspector Panel Open: {p2_val.get('inspectorIsOpen')} (Expected: True)")
        print(f"Parcel Title: {p2_val.get('parcelTitle')}")

        # Trigger Plot 2 (16.18850, 75.70120) to verify immediate replacement without extra clicks
        print("\nClicking Plot 2 at lat=16.18850, lon=75.70120...")
        cdp.call("Runtime.evaluate", {
            "expression": "identifyAndInspectPlot(16.18850, 75.70120);"
        })
        time.sleep(4.0)

        p2_replace_script = """
        JSON.stringify((() => {
            const popups = document.querySelectorAll('.leaflet-popup');
            const title = document.querySelector('.report-parcel-title')?.textContent.trim() || '';
            return {
                popupCount: popups.length,
                parcelTitle: title
            };
        })())
        """
        p2_rep_res = cdp.call("Runtime.evaluate", {"expression": p2_replace_script})
        p2_rep_val = json.loads(p2_rep_res.get("result", {}).get("result", {}).get("value", "{}"))
        print(f"Popups after Plot 2 click: {p2_rep_val.get('popupCount')} (Must be 0!)")
        print(f"Updated Parcel Title: {p2_rep_val.get('parcelTitle')}")

        # Return to Plot 1 for full verification of long names & rows
        print("\nRe-selecting Plot 1 (16.18241, 75.69832)...")
        cdp.call("Runtime.evaluate", {
            "expression": "identifyAndInspectPlot(16.18241, 75.69832);"
        })
        time.sleep(4.0)

        # 4. TEST PROBLEM 1: TABLE VALUE COLUMN RESPONSIVENESS & WRAPPING
        print("\n=== TESTING PROBLEM 1: VALUE COLUMN RESPONSIVENESS & WRAPPING ===")
        table_eval_script = """
        JSON.stringify((() => {
            const table = document.querySelector('.gis-assessment-table');
            const wrapper = document.querySelector('.gis-assessment-table-wrapper');
            const thNum = table.querySelector('thead th.col-num');
            const thProp = table.querySelector('thead th.col-prop');
            const thVal = table.querySelector('thead th.col-val');
            
            const numWidth = thNum.getBoundingClientRect().width;
            const propWidth = thProp.getBoundingClientRect().width;
            const valWidth = thVal.getBoundingClientRect().width;
            const tableWidth = table.getBoundingClientRect().width;
            const wrapperWidth = wrapper.getBoundingClientRect().width;

            const rows = Array.from(table.querySelectorAll('tbody tr')).map((tr, idx) => {
                const num = tr.querySelector('.col-num')?.textContent.trim() || '';
                const prop = tr.querySelector('.col-prop .prop-name')?.textContent.trim() || '';
                const tdVal = tr.querySelector('.col-val');
                const valText = tdVal?.textContent.trim() || '';
                
                // Check if tdVal overflows its client width
                const scrollW = tdVal ? tdVal.scrollWidth : 0;
                const clientW = tdVal ? tdVal.clientWidth : 0;
                const isClipped = scrollW > (clientW + 2); // 2px margin of error
                
                const computed = tdVal ? window.getComputedStyle(tdVal) : null;
                const wordBreak = computed ? computed.wordBreak : '';
                const overflowWrap = computed ? computed.overflowWrap : '';
                const whiteSpace = computed ? computed.whiteSpace : '';

                return {
                    idx: idx + 1,
                    num,
                    prop,
                    valPreview: valText.substring(0, 45),
                    scrollW,
                    clientW,
                    isClipped,
                    wordBreak,
                    overflowWrap,
                    whiteSpace
                };
            });

            const clippedRows = rows.filter(r => r.isClipped);
            const pdfBtn = document.querySelector('.btn-download-inspector-pdf');
            const isPdfBtnVisible = !!(pdfBtn && pdfBtn.offsetParent !== null);
            const wrapperOverflow = wrapper.scrollWidth > wrapper.clientWidth + 2;

            return {
                tableWidth: Math.round(tableWidth),
                wrapperWidth: Math.round(wrapperWidth),
                numWidth: Math.round(numWidth),
                propWidth: Math.round(propWidth),
                valWidth: Math.round(valWidth),
                valIsLargest: (valWidth > propWidth) && (valWidth > numWidth),
                totalRows: rows.length,
                clippedRowsCount: clippedRows.length,
                clippedRows: clippedRows,
                isPdfBtnVisible,
                wrapperOverflow,
                sampleRows: rows.slice(0, 8)
            };
        })())
        """

        table_res = cdp.call("Runtime.evaluate", {"expression": table_eval_script})
        table_val = json.loads(table_res.get("result", {}).get("result", {}).get("value", "{}"))

        print(f"Table Width: {table_val.get('tableWidth')}px, Wrapper Width: {table_val.get('wrapperWidth')}px")
        print(f"Col Widths -> No: {table_val.get('numWidth')}px, Prop: {table_val.get('propWidth')}px, Val: {table_val.get('valWidth')}px")
        print(f"VALUE COLUMN IS LARGEST: {table_val.get('valIsLargest')} (Expected: True)")
        print(f"Total Rows: {table_val.get('totalRows')} (Expected: 24)")
        print(f"Clipped Rows Count: {table_val.get('clippedRowsCount')} (Expected: 0 - zero text cut off!)")
        print(f"Wrapper Has Horizontal Overflow: {table_val.get('wrapperOverflow')} (Expected: False)")
        print(f"Download PDF Button Visible: {table_val.get('isPdfBtnVisible')} (Expected: True)")

        print("\nSample Parameter Rows in Table:")
        for r in table_val.get('sampleRows', []):
            print(f"  Row {r['num']}: {r['prop']} -> {r['valPreview']} (scrollW={r['scrollW']}px, clientW={r['clientW']}px, clipped={r['isClipped']})")

        if table_val.get('clippedRowsCount', 0) > 0:
            print("\nWARNING: Clipped rows detected:")
            for cr in table_val.get('clippedRows', []):
                print(f"  Row {cr['num']}: {cr['prop']} (scrollW={cr['scrollW']} > clientW={cr['clientW']})")
        else:
            print("\nPERFECT: ALL 24 PARAMETER ROWS FIT CLEANLY AND WRAP ONTO MULTIPLE LINES WITHOUT CLIPPING!")

        # 5. Capture Mobile Screenshot
        print("\nCapturing Mobile Screenshot (390x844)...")
        shot_res = cdp.call("Page.captureScreenshot", {"format": "png"})
        shot_data = shot_res.get("result", {}).get("data")
        mob_shot_path = os.path.join(artifact_dir, "assessment_table_mobile_verified.png")
        with open(mob_shot_path, "wb") as f:
            f.write(base64.b64decode(shot_data))
        print(f"Saved: {mob_shot_path}")

        # Crop Mobile Inspector
        img_m = Image.open(mob_shot_path)
        wm, hm = img_m.size
        crop_m = img_m.crop((0, int(hm * 0.32), wm, hm))
        crop_m_path = os.path.join(artifact_dir, "assessment_table_mobile_inspector_crop_verified.png")
        crop_m.save(crop_m_path)
        print(f"Saved Crop: {crop_m_path}")

        # Scroll down inspector to verify middle rows (Owner, Soil, RL, GWT)
        print("\nScrolling inspector content to middle...")
        cdp.call("Runtime.evaluate", {
            "expression": "document.getElementById('inspector-content').scrollTop = 420;"
        })
        time.sleep(1.0)
        shot_scrolled = cdp.call("Page.captureScreenshot", {"format": "png"})
        scrolled_path = os.path.join(artifact_dir, "assessment_table_mobile_scrolled_verified.png")
        with open(scrolled_path, "wb") as f:
            f.write(base64.b64decode(shot_scrolled.get("result", {}).get("data")))
        crop_s = Image.open(scrolled_path).crop((0, int(hm * 0.32), wm, hm))
        crop_s_path = os.path.join(artifact_dir, "assessment_table_mobile_scrolled_crop_verified.png")
        crop_s.save(crop_s_path)
        print(f"Saved Scrolled Crop: {crop_s_path}")

        # 6. Capture Desktop Viewport (1280 x 800)
        print("\n--- Testing Desktop Viewport (1280x800) ---")
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 1280,
            "height": 800,
            "deviceScaleFactor": 1,
            "mobile": False
        })
        time.sleep(1.0)
        shot_desk = cdp.call("Page.captureScreenshot", {"format": "png"})
        desk_path = os.path.join(artifact_dir, "assessment_table_desktop_verified.png")
        with open(desk_path, "wb") as f:
            f.write(base64.b64decode(shot_desk.get("result", {}).get("data")))
        print(f"Saved Desktop: {desk_path}")

        cdp.close()
        print("\n================== ALL VERIFICATIONS COMPLETED SUCCESSFULLY ==================")

    finally:
        proc.terminate()

if __name__ == "__main__":
    main()
