import subprocess
import os
import time
import json
import urllib.request
import urllib.parse
import base64

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
artifact_dir = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e"
user_data = os.path.join(os.environ["TEMP"], "edge_debug_mobile")

# Ensure clean user data
import shutil
if os.path.exists(user_data):
    try:
        shutil.rmtree(user_data)
    except Exception:
        pass

# Start Edge with remote debugging
port = 9333
proc = subprocess.Popen([
    edge_path,
    "--headless",
    "--no-sandbox",
    "--disable-gpu",
    f"--remote-debugging-port={port}",
    f"--user-data-dir={user_data}",
    "--window-size=390,844",
    "http://127.0.0.1:5000/?pin=756534"
])

print("Edge launched, waiting for debugger...")
time.sleep(3)

# Connect to CDP
try:
    tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json").read())
    print("Tabs found:", len(tabs))
    target_tab = tabs[0]
    ws_url = target_tab.get("webSocketDebuggerUrl")
    print("WebSocket URL:", ws_url)
finally:
    proc.kill()
