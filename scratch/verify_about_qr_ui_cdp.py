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
os.makedirs(artifact_dir, exist_ok=True)
edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if not os.path.exists(edge_path):
    edge_path = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
temp_profile = tempfile.mkdtemp(prefix="edge_verify_qr_")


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
        masked = bytearray(payload[i] ^ mask[i % 4] for i in range(length))
        self.sock.sendall(bytes(header) + bytes(masked))

        while True:
            frame = self._read_frame()
            if frame is None:
                return None
            msg = json.loads(frame)
            if msg.get("id") == self.msg_id:
                return msg.get("result")

    def _read_exact(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("WebSocket closed")
            buf += chunk
        return buf

    def _read_frame(self):
        b1, b2 = self._read_exact(2)
        opcode = b1 & 0x0F
        length = b2 & 0x7F
        if length == 126:
            length = int.from_bytes(self._read_exact(2), "big")
        elif length == 127:
            length = int.from_bytes(self._read_exact(8), "big")
        if b2 & 0x80:
            mask = self._read_exact(4)
            data = bytearray(self._read_exact(length))
            data = bytes(data[i] ^ mask[i % 4] for i in range(length))
        else:
            data = self._read_exact(length)
        if opcode == 0x8:
            return None
        if opcode == 0x9:
            return self._read_frame()
        return data.decode("utf-8", errors="ignore")

    def eval(self, expr):
        res = self.send("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
        return res.get("result", {}).get("value") if res else None

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


# Ensure clean unconfigured portal_config before UI check
req_del = urllib.request.Request("http://127.0.0.1:5000/api/portal-qr/configure", method="DELETE")
urllib.request.urlopen(req_del, timeout=10).read()

port = 9244
proc = subprocess.Popen(
    [
        edge_path,
        "--headless=new",
        "--disable-gpu",
        f"--remote-debugging-port={port}",
        f"--user-data-dir={temp_profile}",
        "http://127.0.0.1:5000/",
    ],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)

try:
    ws_url = None
    for _ in range(30):
        try:
            tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=2).read())
            for t in tabs:
                if t.get("type") == "page" and "webSocketDebuggerUrl" in t:
                    ws_url = t["webSocketDebuggerUrl"]
                    break
            if ws_url:
                break
        except Exception:
            time.sleep(0.5)

    cdp = SimpleCDP(ws_url)
    cdp.send("Emulation.setDeviceMetricsOverride", {"width": 1400, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    time.sleep(2.5)

    # Open About & QR modal
    cdp.eval("openModal('about-qr-modal');")
    time.sleep(1.5)

    status_text = cdp.eval("document.getElementById('qr-deploy-status-box').innerText")
    pill_text = cdp.eval("document.getElementById('qr-poster-url-pill').innerText")
    btn_disabled = cdp.eval("document.getElementById('btn-download-qr-png').disabled")
    print("UNCONFIGURED STATUS:", status_text.replace("\n", " | "))
    print("UNCONFIGURED PILL:", pill_text)
    print("DOWNLOAD BUTTON DISABLED:", btn_disabled)

    shot1 = cdp.send("Page.captureScreenshot", {"format": "png"})
    p1 = os.path.join(artifact_dir, "about_qr_modal_deployment_required.png")
    with open(p1, "wb") as f:
        f.write(base64.b64decode(shot1["data"]))
    print("Saved screenshot:", p1)

    # Test mobile viewport responsiveness (390x844)
    cdp.send("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 2, "mobile": True})
    time.sleep(0.8)
    overflow_x = cdp.eval("document.getElementById('about-qr-modal-body').scrollWidth > window.innerWidth")
    print("MOBILE HORIZONTAL OVERFLOW:", overflow_x)

    cdp.close()
finally:
    proc.terminate()
