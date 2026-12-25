import socket
import urllib.request
import json
import base64
import os
import time

def ws_connect(ws_url):
    # ws_url = ws://127.0.0.1:9444/devtools/page/XXXX
    parts = ws_url[5:].split('/', 1)
    host, port = parts[0].split(':')
    path = '/' + parts[1]
    
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((host, int(port)))
    
    key = base64.b64encode(os.urandom(16)).decode()
    handshake = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {host}:{port}\r\n"
        f"Upgrade: websocket\r\n"
        f"Connection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\n"
        f"Sec-WebSocket-Version: 13\r\n\r\n"
    )
    s.sendall(handshake.encode())
    resp = s.recv(4096).decode(errors='ignore')
    if " 101 " not in resp and "101 WebSocket" not in resp:
        raise RuntimeError(f"WebSocket handshake failed: {resp}")
    return s

def ws_send(s, msg_dict):
    data = json.dumps(msg_dict).encode('utf-8')
    length = len(data)
    frame = bytearray([0x81]) # text frame, FIN
    if length <= 125:
        frame.append(0x80 | length) # masked
    elif length <= 65535:
        frame.append(0x80 | 126)
        frame.extend(length.to_bytes(2, 'big'))
    else:
        frame.append(0x80 | 127)
        frame.extend(length.to_bytes(8, 'big'))
    
    mask = os.urandom(4)
    frame.extend(mask)
    masked_data = bytearray(b ^ mask[i % 4] for i, b in enumerate(data))
    frame.extend(masked_data)
    s.sendall(frame)

def ws_recv(s):
    # Read frame header safely
    header = bytearray()
    while len(header) < 2:
        chunk = s.recv(2 - len(header))
        if not chunk:
            return None
        header.extend(chunk)
    b1, b2 = header[0], header[1]
    length = b2 & 0x7F
    if length == 126:
        ext = bytearray()
        while len(ext) < 2:
            chunk = s.recv(2 - len(ext))
            if not chunk: break
            ext.extend(chunk)
        length = int.from_bytes(ext, 'big')
    elif length == 127:
        ext = bytearray()
        while len(ext) < 8:
            chunk = s.recv(8 - len(ext))
            if not chunk: break
            ext.extend(chunk)
        length = int.from_bytes(ext, 'big')
    
    payload = bytearray()
    while len(payload) < length:
        chunk = s.recv(min(65536, length - len(payload)))
        if not chunk:
            break
        payload.extend(chunk)
    try:
        return json.loads(payload.decode('utf-8', errors='ignore'))
    except Exception:
        return None

def call_cdp(s, method, params=None, msg_id=1):
    req = {"id": msg_id, "method": method, "params": params or {}}
    ws_send(s, req)
    while True:
        resp = ws_recv(s)
        if resp and resp.get("id") == msg_id:
            return resp.get("result", {})

if __name__ == "__main__":
    tabs = json.loads(urllib.request.urlopen('http://127.0.0.1:9444/json').read())
    ws_url = tabs[0]["webSocketDebuggerUrl"]
    s = ws_connect(ws_url)
    res = call_cdp(s, "Runtime.evaluate", {"expression": "document.title"})
    print("Title:", res)
    btn_info = call_cdp(s, "Runtime.evaluate", {
        "expression": """(() => {
            const btn = document.getElementById('btn-toggle-legend');
            if (!btn) return 'not found';
            const rect = btn.getBoundingClientRect();
            const cs = window.getComputedStyle(btn);
            return {
                display: cs.display,
                visibility: cs.visibility,
                opacity: cs.opacity,
                rect: { top: rect.top, left: rect.left, bottom: rect.bottom, right: rect.right, width: rect.width, height: rect.height }
            };
        })()""",
        "returnByValue": True
    })
    print("Legend btn info:", btn_info)
