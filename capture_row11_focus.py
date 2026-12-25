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
if not os.path.exists(edge_path):
    edge_path = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
temp_profile = tempfile.mkdtemp(prefix="edge_verify_r11_")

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
        return False

def main():
    port = 9366
    cmd = [
        edge_path,
        "--headless=new",
        f"--remote-debugging-port={port}",
        f"--user-data-dir={temp_profile}",
        "--no-first-run",
        "--disable-gpu",
        "--window-size=1500,1050",
        "about:blank"
    ]
    proc = subprocess.Popen(cmd)
    try:
        time.sleep(2.0)
        tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json").read().decode())
        target_tab = next((t for t in tabs if t.get("type") == "page"), tabs[0])
        cdp = SimpleCDP(target_tab["webSocketDebuggerUrl"])
        
        cdp.call("Page.navigate", {"url": "http://127.0.0.1:5000/?pin=756534"})
        for i in range(25):
            time.sleep(1.0)
            if cdp.evaluate("return typeof map !== 'undefined' && map !== null && typeof identifyAndInspectPlot === 'function';"):
                break

        # Click Muchakhandi plot
        cdp.call("Runtime.evaluate", {
            "expression": "identifyAndInspectPlot(16.147569, 75.656947);"
        })

        for i in range(15):
            time.sleep(1.0)
            if cdp.evaluate("return !!document.querySelector('.gis-assessment-table');"):
                break

        # Scroll inspector so Row 11 is at the very top of view
        cdp.evaluate("""
            const r11 = document.querySelector('.gis-assessment-table tbody tr:nth-child(11)');
            if (r11) {
                r11.scrollIntoView({ behavior: 'instant', block: 'start' });
            }
        """)
        time.sleep(1.5)

        shot_path = os.path.join(artifact_dir, "muchakhandi_land_cost_corrected_inspector.png")
        cdp.screenshot(shot_path)
        print("Captured centered Row 11 screenshot.")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

if __name__ == "__main__":
    main()
