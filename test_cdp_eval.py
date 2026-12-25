import urllib.request
import json
import socket
import time
import base64
import os

artifact_dir = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e"

class WSClient:
    def __init__(self, ws_url):
        p = urllib.parse.urlparse(ws_url)
        self.sock = socket.create_connection((p.hostname, p.port), timeout=15)
        req = (
            f"GET {p.path} HTTP/1.1\r\n"
            f"Host: {p.hostname}:{p.port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        res = b""
        while b"\r\n\r\n" not in res:
            res += self.sock.recv(4096)
        self.msg_id = 0

    def _recv_n(self, n):
        b = bytearray()
        while len(b) < n:
            c = self.sock.recv(n - len(b))
            if not c:
                return None
            b.extend(c)
        return bytes(b)

    def call(self, method, params=None, timeout=20):
        self.msg_id += 1
        mid = self.msg_id
        payload = json.dumps({"id": mid, "method": method, "params": params or {}}).encode("utf-8")
        mask = b"\x12\x34\x56\x78"
        l = len(payload)
        hdr = bytearray([0x81])
        if l < 126:
            hdr.append(0x80 | l)
        elif l < 65536:
            hdr.append(0x80 | 126)
            hdr.extend(l.to_bytes(2, "big"))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(l.to_bytes(8, "big"))
        hdr.extend(mask)
        masked = bytearray(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(hdr + masked)

        start = time.time()
        self.sock.settimeout(timeout)
        while time.time() - start < timeout:
            raw2 = self._recv_n(2)
            if not raw2:
                break
            length = raw2[1] & 0x7F
            if length == 126:
                length = int.from_bytes(self._recv_n(2), "big")
            elif length == 127:
                length = int.from_bytes(self._recv_n(8), "big")
            data = self._recv_n(length)
            if not data:
                break
            try:
                msg = json.loads(data.decode("utf-8", errors="replace"))
                if msg.get("id") == mid:
                    return msg
            except:
                pass
        return None

# Check existing Edge tabs
try:
    resp = urllib.request.urlopen("http://127.0.0.1:9405/json")
    tabs = json.loads(resp.read().decode())
    print("Found tabs on 9405:", len(tabs))
except Exception as e:
    print("No tabs on 9405:", e)
