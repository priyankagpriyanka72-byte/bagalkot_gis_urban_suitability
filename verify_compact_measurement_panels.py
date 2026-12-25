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
temp_profile = tempfile.mkdtemp(prefix="edge_verify_hud_")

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

    def evaluate(self, expr):
        res = self.call("Runtime.evaluate", {
            "expression": expr,
            "returnByValue": True
        })
        if res and "result" in res and "result" in res["result"]:
            return res["result"]["result"].get("value")
        return None

    def capture_screenshot(self, filepath):
        res = self.call("Page.captureScreenshot", {"format": "png"})
        if res and "result" in res and "data" in res["result"]:
            img_bytes = base64.b64decode(res["result"]["data"])
            with open(filepath, "wb") as f:
                f.write(img_bytes)
            print(f"  Screenshot saved: {os.path.basename(filepath)} ({len(img_bytes)} bytes)")
            return True
        return False

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass

def main():
    print(f"Launching Edge with CDP debugging on port 9412...")
    proc = subprocess.Popen([
        edge_path,
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-extensions",
        f"--user-data-dir={temp_profile}",
        "--remote-debugging-port=9412",
        "about:blank"
    ])
    time.sleep(2.0)

    try:
        resp = urllib.request.urlopen("http://127.0.0.1:9412/json")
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

        # 1. Navigate to portal with PIN
        print("Navigating to http://127.0.0.1:5000/?pin=756534 ...")
        cdp.call("Page.navigate", {"url": "http://127.0.0.1:5000/?pin=756534"})
        
        # Wait for portal map & tools to initialize
        print("Waiting for portal map initialization...")
        for i in range(25):
            time.sleep(1.0)
            val = cdp.evaluate("JSON.stringify({ready: typeof map !== 'undefined' && map !== null && typeof toggleMeasureLengthTool === 'function'})")
            if val:
                obj = json.loads(val)
                if obj.get("ready"):
                    print(f"Portal and GIS engine successfully initialized in {i+1}s!")
                    break

        # =========================================================================
        # DESKTOP TESTS (1280 x 800)
        # =========================================================================
        print("\n=== DESKTOP VIEWPORT TESTS (1280x800) ===")
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 1280,
            "height": 800,
            "deviceScaleFactor": 1,
            "mobile": False
        })
        time.sleep(1.0)

        # Desktop 1: Measure Length Tool
        print("\n--- Testing Compact Measure Length Tool (Desktop) ---")
        cdp.evaluate("toggleMeasureLengthTool()")
        time.sleep(0.5)

        # Add 3 path points in Bagalkot
        cdp.evaluate("""
            onMeasureLengthMapClick({latlng: L.latLng(16.180, 75.690)});
            onMeasureLengthMapClick({latlng: L.latLng(16.183, 75.694)});
            onMeasureLengthMapClick({latlng: L.latLng(16.187, 75.698)});
            finishMeasureLength();
        """)
        time.sleep(0.5)

        len_info = json.loads(cdp.evaluate("""
            (function() {
                const el = document.getElementById('gis-measure-length-panel');
                const tb = document.querySelector('.map-bottom-center-toolbar');
                const rect = el.getBoundingClientRect();
                const tbRect = tb ? tb.getBoundingClientRect() : { top: 999 };
                return JSON.stringify({
                    visible: el.style.display !== 'none',
                    top: Math.round(rect.top),
                    left: Math.round(rect.left),
                    width: Math.round(rect.width),
                    height: Math.round(rect.height),
                    toolbarTop: Math.round(tbRect.top),
                    overlapWithToolbar: rect.bottom > tbRect.top,
                    kmText: document.getElementById('gis-len-total-km').textContent,
                    mText: document.getElementById('gis-len-total-m').textContent,
                    ptsText: document.getElementById('gis-len-points-count').textContent,
                    segsText: document.getElementById('gis-len-segments-count').textContent,
                    instruction: document.getElementById('gis-len-instruction').textContent.trim()
                });
            })()
        """))
        print(f"  Measure Length HUD: visible={len_info['visible']}, width={len_info['width']}px, height={len_info['height']}px, top={len_info['top']}px")
        print(f"  Distance: {len_info['kmText']} ({len_info['mText']}), {len_info['ptsText']} points, {len_info['segsText']}")
        print(f"  Instruction: '{len_info['instruction']}'")
        print(f"  Overlap with bottom toolbar: {len_info['overlapWithToolbar']} (panel bottom: {len_info['top']+len_info['height']}px vs toolbar top: {len_info['toolbarTop']}px)")

        assert len_info['visible'] == True, "Measure Length panel should be visible"
        assert len_info['width'] <= 340, f"Expected compact width <= 340px, got {len_info['width']}px"
        assert len_info['height'] <= 140, f"Expected compact height <= 140px, got {len_info['height']}px"
        assert len_info['overlapWithToolbar'] == False, "HUD must NOT overlap bottom toolbar!"

        cdp.capture_screenshot(os.path.join(artifact_dir, "compact_measure_length_desktop.png"))
        cdp.evaluate("deactivateMeasureTools()")
        time.sleep(0.5)

        # Desktop 2: Measure Area Tool
        print("\n--- Testing Compact Measure Area Tool (Desktop) ---")
        cdp.evaluate("toggleMeasureAreaTool()")
        time.sleep(0.5)

        cdp.evaluate("""
            onMeasureAreaMapClick({latlng: L.latLng(16.180, 75.690)});
            onMeasureAreaMapClick({latlng: L.latLng(16.185, 75.690)});
            onMeasureAreaMapClick({latlng: L.latLng(16.185, 75.695)});
            finishMeasureArea();
        """)
        time.sleep(0.5)

        area_info = json.loads(cdp.evaluate("""
            (function() {
                const el = document.getElementById('gis-measure-area-panel');
                const rect = el.getBoundingClientRect();
                return JSON.stringify({
                    visible: el.style.display !== 'none',
                    top: Math.round(rect.top),
                    width: Math.round(rect.width),
                    height: Math.round(rect.height),
                    acres: document.getElementById('gis-area-acres').textContent,
                    hectares: document.getElementById('gis-area-hectares').textContent,
                    sqm: document.getElementById('gis-area-sqm').textContent,
                    perimeter: document.getElementById('gis-area-perimeter').textContent,
                    instruction: document.getElementById('gis-area-instruction').textContent.trim()
                });
            })()
        """))
        print(f"  Measure Area HUD: visible={area_info['visible']}, width={area_info['width']}px, height={area_info['height']}px, top={area_info['top']}px")
        print(f"  Area: {area_info['acres']} / {area_info['hectares']} / {area_info['sqm']}, Perimeter: {area_info['perimeter']}")
        print(f"  Instruction: '{area_info['instruction']}'")

        assert area_info['visible'] == True, "Measure Area panel should be visible"
        assert area_info['width'] <= 340, f"Expected compact width <= 340px, got {area_info['width']}px"
        assert area_info['height'] <= 140, f"Expected compact height <= 140px, got {area_info['height']}px"

        cdp.capture_screenshot(os.path.join(artifact_dir, "compact_measure_area_desktop.png"))
        cdp.evaluate("deactivateMeasureTools()")
        time.sleep(0.5)

        # Desktop 3: Draw Polygon Tool
        print("\n--- Testing Compact Draw Polygon Tool (Desktop) ---")
        cdp.evaluate("toggleDrawPolygonTool()")
        time.sleep(0.5)

        cdp.evaluate("""
            onDrawPolyMapClick({latlng: L.latLng(16.180, 75.690)});
            onDrawPolyMapClick({latlng: L.latLng(16.184, 75.690)});
            onDrawPolyMapClick({latlng: L.latLng(16.184, 75.694)});
            finishDrawPolygon();
        """)
        time.sleep(0.5)

        draw_info = json.loads(cdp.evaluate("""
            (function() {
                const el = document.getElementById('gis-draw-poly-panel');
                const rect = el.getBoundingClientRect();
                return JSON.stringify({
                    visible: el.style.display !== 'none',
                    top: Math.round(rect.top),
                    width: Math.round(rect.width),
                    height: Math.round(rect.height),
                    acres: document.getElementById('gis-draw-acres').textContent,
                    sqm: document.getElementById('gis-draw-sqm').textContent,
                    perimeter: document.getElementById('gis-draw-perimeter').textContent,
                    vertices: document.getElementById('gis-draw-vertices').textContent,
                    status: document.getElementById('gis-draw-status').textContent,
                    instruction: document.getElementById('gis-draw-instruction').textContent.trim()
                });
            })()
        """))
        print(f"  Draw Polygon HUD: visible={draw_info['visible']}, width={draw_info['width']}px, height={draw_info['height']}px, top={draw_info['top']}px")
        print(f"  Polygon: {draw_info['acres']} ({draw_info['sqm']}), Perimeter: {draw_info['perimeter']}, Vertices: {draw_info['vertices']}, Status: {draw_info['status']}")
        print(f"  Instruction: '{draw_info['instruction']}'")

        assert draw_info['visible'] == True, "Draw Polygon panel should be visible"
        assert draw_info['width'] <= 340, f"Expected compact width <= 340px, got {draw_info['width']}px"
        assert draw_info['height'] <= 140, f"Expected compact height <= 140px, got {draw_info['height']}px"
        assert "m" in draw_info['perimeter'], "Draw Polygon must display perimeter"

        cdp.capture_screenshot(os.path.join(artifact_dir, "compact_draw_poly_desktop.png"))
        cdp.evaluate("deactivateMeasureTools()")
        time.sleep(0.5)

        # =========================================================================
        # MOBILE TESTS (390 x 844, iPhone 12/13/14/15/16)
        # =========================================================================
        print("\n=== MOBILE VIEWPORT TESTS (390x844, mobile=True) ===")
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 390,
            "height": 844,
            "deviceScaleFactor": 2,
            "mobile": True
        })
        time.sleep(1.0)

        # Mobile 1: Measure Length
        print("\n--- Testing Compact Measure Length Tool (Mobile) ---")
        cdp.evaluate("toggleMeasureLengthTool()")
        time.sleep(0.5)

        cdp.evaluate("""
            onMeasureLengthMapClick({latlng: L.latLng(16.180, 75.690)});
            onMeasureLengthMapClick({latlng: L.latLng(16.183, 75.694)});
            finishMeasureLength();
        """)
        time.sleep(0.5)

        mob_len = json.loads(cdp.evaluate("""
            (function() {
                const el = document.getElementById('gis-measure-length-panel');
                const tb = document.querySelector('.map-bottom-center-toolbar');
                const rect = el.getBoundingClientRect();
                const tbRect = tb ? tb.getBoundingClientRect() : { top: 999 };
                return JSON.stringify({
                    visible: el.style.display !== 'none',
                    top: Math.round(rect.top),
                    left: Math.round(rect.left),
                    width: Math.round(rect.width),
                    height: Math.round(rect.height),
                    toolbarTop: Math.round(tbRect.top),
                    overlapWithToolbar: rect.bottom > tbRect.top,
                    kmText: document.getElementById('gis-len-total-km').textContent
                });
            })()
        """))
        print(f"  Mobile Measure Length HUD: top={mob_len['top']}px, width={mob_len['width']}px, height={mob_len['height']}px, km={mob_len['kmText']}")
        print(f"  Mobile Toolbar Top: {mob_len['toolbarTop']}px, overlap: {mob_len['overlapWithToolbar']}")
        assert mob_len['width'] <= 340, "Mobile HUD must fit within mobile screen without overflow"
        assert mob_len['overlapWithToolbar'] == False, "Mobile HUD must NOT overlap bottom toolbar!"

        cdp.capture_screenshot(os.path.join(artifact_dir, "compact_measure_length_mobile.png"))
        cdp.evaluate("deactivateMeasureTools()")
        time.sleep(0.5)

        # Mobile 2: Measure Area
        print("\n--- Testing Compact Measure Area Tool (Mobile) ---")
        cdp.evaluate("toggleMeasureAreaTool()")
        time.sleep(0.5)

        cdp.evaluate("""
            onMeasureAreaMapClick({latlng: L.latLng(16.180, 75.690)});
            onMeasureAreaMapClick({latlng: L.latLng(16.185, 75.690)});
            onMeasureAreaMapClick({latlng: L.latLng(16.185, 75.695)});
            finishMeasureArea();
        """)
        time.sleep(0.5)

        mob_area = json.loads(cdp.evaluate("""
            (function() {
                const el = document.getElementById('gis-measure-area-panel');
                const rect = el.getBoundingClientRect();
                return JSON.stringify({
                    top: Math.round(rect.top),
                    width: Math.round(rect.width),
                    height: Math.round(rect.height),
                    acres: document.getElementById('gis-area-acres').textContent,
                    hectares: document.getElementById('gis-area-hectares').textContent,
                    sqm: document.getElementById('gis-area-sqm').textContent,
                    perimeter: document.getElementById('gis-area-perimeter').textContent
                });
            })()
        """))
        print(f"  Mobile Measure Area HUD: top={mob_area['top']}px, width={mob_area['width']}px, height={mob_area['height']}px")
        print(f"  Values: {mob_area['acres']}, {mob_area['hectares']}, {mob_area['sqm']}, {mob_area['perimeter']}")

        cdp.capture_screenshot(os.path.join(artifact_dir, "compact_measure_area_mobile.png"))
        cdp.evaluate("deactivateMeasureTools()")
        time.sleep(0.5)

        # Mobile 3: Draw Polygon
        print("\n--- Testing Compact Draw Polygon Tool (Mobile) ---")
        cdp.evaluate("toggleDrawPolygonTool()")
        time.sleep(0.5)

        cdp.evaluate("""
            onDrawPolyMapClick({latlng: L.latLng(16.180, 75.690)});
            onDrawPolyMapClick({latlng: L.latLng(16.184, 75.690)});
            onDrawPolyMapClick({latlng: L.latLng(16.184, 75.694)});
            finishDrawPolygon();
        """)
        time.sleep(0.5)

        mob_draw = json.loads(cdp.evaluate("""
            (function() {
                const el = document.getElementById('gis-draw-poly-panel');
                const rect = el.getBoundingClientRect();
                return JSON.stringify({
                    top: Math.round(rect.top),
                    width: Math.round(rect.width),
                    height: Math.round(rect.height),
                    acres: document.getElementById('gis-draw-acres').textContent,
                    sqm: document.getElementById('gis-draw-sqm').textContent,
                    perimeter: document.getElementById('gis-draw-perimeter').textContent,
                    vertices: document.getElementById('gis-draw-vertices').textContent,
                    status: document.getElementById('gis-draw-status').textContent
                });
            })()
        """))
        print(f"  Mobile Draw Polygon HUD: top={mob_draw['top']}px, width={mob_draw['width']}px, height={mob_draw['height']}px")
        print(f"  Values: {mob_draw['acres']}, {mob_draw['sqm']}, {mob_draw['perimeter']}, {mob_draw['status']}")

        cdp.capture_screenshot(os.path.join(artifact_dir, "compact_draw_poly_mobile.png"))
        cdp.evaluate("deactivateMeasureTools()")
        time.sleep(0.5)

        print("\nALL VERIFICATION TESTS COMPLETED SUCCESSFULLY!")

    finally:
        cdp.close()
        proc.kill()

if __name__ == "__main__":
    main()
