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
temp_profile = tempfile.mkdtemp(prefix="edge_verify_popup_pin_")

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
    print(f"Launching Edge with CDP debugging on port 9415...")
    proc = subprocess.Popen([
        edge_path,
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-extensions",
        f"--user-data-dir={temp_profile}",
        "--remote-debugging-port=9415",
        "about:blank"
    ])
    time.sleep(2.0)

    try:
        resp = urllib.request.urlopen("http://127.0.0.1:9415/json")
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
            val = cdp.evaluate("JSON.stringify({ready: typeof map !== 'undefined' && map !== null && typeof updateSelectedLocationMarker === 'function'})")
            if val:
                obj = json.loads(val)
                if obj.get("ready"):
                    print(f"Portal and GIS engine successfully initialized in {i+1}s!")
                    break

        # =========================================================================
        # 1. DESKTOP VIEWPORT TESTS (1280 x 800): MEASUREMENT POPUP ABOVE TOOLBAR
        # =========================================================================
        print("\n=== 1. DESKTOP VIEWPORT: MEASUREMENT POPUP POSITION ABOVE TOOLBAR ===")
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 1280,
            "height": 800,
            "deviceScaleFactor": 1,
            "mobile": False
        })
        time.sleep(1.0)

        # Activate Measure Length
        cdp.evaluate("toggleMeasureLengthTool()")
        time.sleep(0.5)

        hud_info = json.loads(cdp.evaluate("""
            (function() {
                const hud = document.getElementById('gis-measure-length-panel');
                const tb = document.querySelector('.map-bottom-center-toolbar');
                const hudRect = hud.getBoundingClientRect();
                const tbRect = tb.getBoundingClientRect();
                const gap = tbRect.top - hudRect.bottom;
                return JSON.stringify({
                    hudTop: Math.round(hudRect.top),
                    hudBottom: Math.round(hudRect.bottom),
                    hudHeight: Math.round(hudRect.height),
                    tbTop: Math.round(tbRect.top),
                    tbBottom: Math.round(tbRect.bottom),
                    gap: Math.round(gap),
                    isDirectlyAbove: hudRect.bottom <= tbRect.top,
                    overlap: hudRect.bottom > tbRect.top
                });
            })()
        """))
        print(f"  Desktop HUD Bottom: {hud_info['hudBottom']}px, Toolbar Top: {hud_info['tbTop']}px")
        print(f"  Gap between HUD and Toolbar: {hud_info['gap']}px (isDirectlyAbove: {hud_info['isDirectlyAbove']}, overlap: {hud_info['overlap']})")
        assert hud_info['isDirectlyAbove'] == True, "Measurement HUD must be directly ABOVE the toolbar!"
        assert hud_info['overlap'] == False, "Measurement HUD must NOT overlap the toolbar buttons!"
        assert 5 <= hud_info['gap'] <= 20, f"Gap should be a small neat spacing (5-20px), got {hud_info['gap']}px"

        # Add points to show active measurement values
        cdp.evaluate("""
            onMeasureLengthMapClick({latlng: L.latLng(16.180, 75.690)});
            onMeasureLengthMapClick({latlng: L.latLng(16.184, 75.695)});
        """)
        time.sleep(0.5)

        cdp.capture_screenshot(os.path.join(artifact_dir, "hud_above_toolbar_desktop.png"))
        cdp.evaluate("deactivateMeasureTools()")
        time.sleep(0.5)

        # =========================================================================
        # 2. BLUE LOCATION PIN MARKER: MAP CLICK & MOVE
        # =========================================================================
        print("\n=== 2. BLUE LOCATION PIN MARKER TESTS ===")
        # Test 2.1: Map Click moves blue pin
        print("--- Testing Map Click Places Blue Location Pin ---")
        cdp.evaluate("""
            map.fire('click', {
                latlng: L.latLng(16.18241, 75.69832)
            });
        """)
        time.sleep(1.0)

        pin_info = json.loads(cdp.evaluate("""
            (function() {
                const pin = document.querySelector('.gis-selected-location-pin');
                const badge = document.querySelector('.gis-pin-coords-badge');
                const wrapper = document.querySelector('.gis-selected-location-pin-wrapper');
                const allPins = document.querySelectorAll('.gis-selected-location-pin');
                const pointerEvents = wrapper ? window.getComputedStyle(wrapper).pointerEvents : '';
                return JSON.stringify({
                    markerExists: typeof selectedLocationMarker !== 'undefined' && selectedLocationMarker !== null,
                    pinCount: allPins.length,
                    pinHtml: pin ? pin.innerHTML.substring(0, 100) : '',
                    badgeText: badge ? badge.textContent.trim() : '',
                    pointerEvents: pointerEvents,
                    markerLatLng: selectedLocationMarker ? selectedLocationMarker.getLatLng() : null
                });
            })()
        """))
        print(f"  Blue Pin Marker Exists: {pin_info['markerExists']}, Total Pins on Map: {pin_info['pinCount']}")
        print(f"  Coords Badge Text: '{pin_info['badgeText']}'")
        print(f"  Wrapper Pointer-Events: '{pin_info['pointerEvents']}' (non-interfering)")
        print(f"  Marker Coordinates: {pin_info['markerLatLng']}")

        assert pin_info['markerExists'] == True, "selectedLocationMarker must exist on map click"
        assert pin_info['pinCount'] == 1, "There must be exactly ONE active selected location pin marker"
        assert "16.18241" in pin_info['badgeText'] or "75.69832" in pin_info['badgeText'], "Badge must display correct latitude/longitude"
        assert pin_info['pointerEvents'] == "none", "Marker pointer-events must be 'none' to avoid blocking map/polygon clicks"

        cdp.capture_screenshot(os.path.join(artifact_dir, "blue_pin_map_click.png"))

        # Test 2.2: Second Map Click moves the SAME marker (no duplicate pins!)
        print("\n--- Testing Second Map Click Moves Blue Location Pin ---")
        cdp.evaluate("""
            map.fire('click', {
                latlng: L.latLng(16.19500, 75.71200)
            });
        """)
        time.sleep(1.0)

        pin_move_info = json.loads(cdp.evaluate("""
            (function() {
                const badge = document.querySelector('.gis-pin-coords-badge');
                const allPins = document.querySelectorAll('.gis-selected-location-pin');
                return JSON.stringify({
                    pinCount: allPins.length,
                    badgeText: badge ? badge.textContent.trim() : '',
                    markerLatLng: selectedLocationMarker ? selectedLocationMarker.getLatLng() : null
                });
            })()
        """))
        print(f"  Total Pins on Map after 2nd click: {pin_move_info['pinCount']}")
        print(f"  New Coords Badge: '{pin_move_info['badgeText']}'")
        assert pin_move_info['pinCount'] == 1, "Must NOT duplicate markers on second click"
        assert "16.19500" in pin_move_info['badgeText'] or "75.71200" in pin_move_info['badgeText'], "Marker must move to new coordinates"

        # Test 2.3: Village Search places Blue Pin at village location
        print("\n--- Testing Village Search Places Blue Location Pin ---")
        cdp.evaluate("""
            selectAndAnalyzeVillage('Bagalkota', 16.1816, 75.6958);
        """)
        time.sleep(2.0)

        v_pin_info = json.loads(cdp.evaluate("""
            (function() {
                const badge = document.querySelector('.gis-pin-coords-badge');
                const allPins = document.querySelectorAll('.gis-selected-location-pin');
                return JSON.stringify({
                    pinCount: allPins.length,
                    badgeText: badge ? badge.textContent.trim() : '',
                    markerLatLng: selectedLocationMarker ? selectedLocationMarker.getLatLng() : null
                });
            })()
        """))
        print(f"  Total Pins on Map after Village Search: {v_pin_info['pinCount']}")
        print(f"  Village Coords Badge: '{v_pin_info['badgeText']}'")
        print(f"  Village Pin Location: {v_pin_info['markerLatLng']}")
        assert v_pin_info['pinCount'] == 1, "Must maintain exactly ONE location pin on village search"
        assert "Bagalkota" in v_pin_info['badgeText'] or "16.18" in v_pin_info['badgeText'], "Badge should identify searched location"

        cdp.capture_screenshot(os.path.join(artifact_dir, "blue_pin_village_search.png"))

        # =========================================================================
        # 3. TABLET VIEWPORT (768 x 1024): POPUP ABOVE TOOLBAR
        # =========================================================================
        print("\n=== 3. TABLET VIEWPORT TESTS (768x1024) ===")
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 768,
            "height": 1024,
            "deviceScaleFactor": 2,
            "mobile": True
        })
        time.sleep(1.0)

        cdp.evaluate("toggleMeasureAreaTool()")
        time.sleep(0.5)

        tab_info = json.loads(cdp.evaluate("""
            (function() {
                const hud = document.getElementById('gis-measure-area-panel');
                const tb = document.querySelector('.map-bottom-center-toolbar');
                const hudRect = hud.getBoundingClientRect();
                const tbRect = tb.getBoundingClientRect();
                const gap = tbRect.top - hudRect.bottom;
                return JSON.stringify({
                    hudBottom: Math.round(hudRect.bottom),
                    tbTop: Math.round(tbRect.top),
                    gap: Math.round(gap),
                    isDirectlyAbove: hudRect.bottom <= tbRect.top,
                    overlap: hudRect.bottom > tbRect.top
                });
            })()
        """))
        print(f"  Tablet HUD Bottom: {tab_info['hudBottom']}px, Toolbar Top: {tab_info['tbTop']}px, Gap: {tab_info['gap']}px")
        assert tab_info['isDirectlyAbove'] == True, "Tablet HUD must be directly ABOVE toolbar"
        assert tab_info['overlap'] == False, "Tablet HUD must NOT overlap toolbar"

        cdp.capture_screenshot(os.path.join(artifact_dir, "hud_above_toolbar_tablet.png"))
        cdp.evaluate("deactivateMeasureTools()")
        time.sleep(0.5)

        # =========================================================================
        # 4. MOBILE VIEWPORT (390 x 844): POPUP ABOVE TOOLBAR
        # =========================================================================
        print("\n=== 4. MOBILE VIEWPORT TESTS (390x844, iPhone) ===")
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 390,
            "height": 844,
            "deviceScaleFactor": 2,
            "mobile": True
        })
        time.sleep(1.0)

        cdp.evaluate("toggleDrawPolygonTool()")
        time.sleep(0.5)

        mob_info = json.loads(cdp.evaluate("""
            (function() {
                const hud = document.getElementById('gis-draw-poly-panel');
                const tb = document.querySelector('.map-bottom-center-toolbar');
                const hudRect = hud.getBoundingClientRect();
                const tbRect = tb.getBoundingClientRect();
                const gap = tbRect.top - hudRect.bottom;
                return JSON.stringify({
                    hudBottom: Math.round(hudRect.bottom),
                    tbTop: Math.round(tbRect.top),
                    gap: Math.round(gap),
                    isDirectlyAbove: hudRect.bottom <= tbRect.top,
                    overlap: hudRect.bottom > tbRect.top
                });
            })()
        """))
        print(f"  Mobile HUD Bottom: {mob_info['hudBottom']}px, Toolbar Top: {mob_info['tbTop']}px, Gap: {mob_info['gap']}px")
        assert mob_info['isDirectlyAbove'] == True, "Mobile HUD must be directly ABOVE toolbar"
        assert mob_info['overlap'] == False, "Mobile HUD must NOT overlap toolbar"

        cdp.capture_screenshot(os.path.join(artifact_dir, "hud_above_toolbar_mobile.png"))
        cdp.evaluate("deactivateMeasureTools()")
        time.sleep(0.5)

        print("\nALL VERIFICATION TESTS COMPLETED SUCCESSFULLY!")

    finally:
        cdp.close()
        proc.kill()

if __name__ == "__main__":
    main()
