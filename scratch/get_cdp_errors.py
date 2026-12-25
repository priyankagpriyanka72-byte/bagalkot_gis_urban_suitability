import socket
import base64
import hashlib
import json
import os
import subprocess
import time
import urllib.request

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
user_data = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e\scratch\edge_debug_profile2"

cmd = [
    edge_path,
    "--headless=new",
    "--disable-gpu",
    f"--user-data-dir={user_data}",
    "--remote-debugging-port=9223",
    "http://127.0.0.1:5000/"
]

proc = subprocess.Popen(cmd)
try:
    time.sleep(3)
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9223/json").read().decode())
    target_tab = None
    for tab in tabs:
        if tab.get("type") == "page" and "5000" in tab.get("url", ""):
            target_tab = tab
            break
    if not target_tab:
        for tab in tabs:
            if tab.get("type") == "page":
                target_tab = tab
                break
    print("Target tab:", target_tab["id"], target_tab["url"])
    ws_url = target_tab["webSocketDebuggerUrl"]
    
    # Parse ws://127.0.0.1:9223/devtools/page/...
    path = ws_url.split("9223")[1]
    
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect(("127.0.0.1", 9223))
    
    key = base64.b64encode(os.urandom(16)).decode()
    handshake = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: 127.0.0.1:9223\r\n"
        f"Upgrade: websocket\r\n"
        f"Connection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\n"
        f"Sec-WebSocket-Version: 13\r\n\r\n"
    )
    s.sendall(handshake.encode())
    resp = s.recv(4096)
    assert b"101" in resp, "Handshake failed: " + resp.decode()
    print("WebSocket connected successfully!")
    
    def send_ws(msg_dict):
        payload = json.dumps(msg_dict).encode()
        length = len(payload)
        header = bytearray([0x81]) # FIN + opcode 1 (text)
        if length <= 125:
            header.append(0x80 | length)
        elif length <= 65535:
            header.append(0x80 | 126)
            header.extend(length.to_bytes(2, 'big'))
        else:
            header.append(0x80 | 127)
            header.extend(length.to_bytes(8, 'big'))
        mask = os.urandom(4)
        header.extend(mask)
        masked = bytearray(payload)
        for i in range(len(masked)):
            masked[i] ^= mask[i % 4]
        s.sendall(header + masked)
        
    def recv_frames():
        s.settimeout(2.0)
        buf = bytearray()
        messages = []
        try:
            while True:
                data = s.recv(4096)
                if not data:
                    break
                buf.extend(data)
                while len(buf) >= 2:
                    b1 = buf[0]
                    b2 = buf[1]
                    plen = b2 & 0x7F
                    idx = 2
                    if plen == 126:
                        if len(buf) < 4:
                            break
                        plen = int.from_bytes(buf[2:4], 'big')
                        idx = 4
                    elif plen == 127:
                        if len(buf) < 10:
                            break
                        plen = int.from_bytes(buf[2:10], 'big')
                        idx = 10
                    if len(buf) < idx + plen:
                        break
                    frame_data = buf[idx:idx+plen]
                    buf = buf[idx+plen:]
                    messages.append(frame_data.decode('utf-8', errors='ignore'))
        except socket.timeout:
            pass
        return messages

    # Enable domains
    send_ws({"id": 1, "method": "Runtime.enable"})
    send_ws({"id": 2, "method": "Log.enable"})
    send_ws({"id": 3, "method": "Page.enable"})
    send_ws({"id": 4, "method": "Page.reload"})
    
    time.sleep(2)
    frames = recv_frames()
    print(f"Received {len(frames)} frames:")
    for f in frames:
        try:
            d = json.loads(f)
            method = d.get("method", "")
            if "exception" in method.lower() or "error" in f.lower() or method in ("Runtime.consoleAPICalled", "Log.entryAdded", "Runtime.exceptionThrown"):
                print(">>> EVENT:", d)
        except Exception:
            pass

finally:
    proc.terminate()
