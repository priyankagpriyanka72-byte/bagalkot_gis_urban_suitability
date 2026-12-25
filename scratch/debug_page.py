import subprocess
import time
import json
import urllib.request
import os

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
user_data = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e\scratch\edge_debug_profile"

cmd = [
    edge_path,
    "--headless=new",
    "--disable-gpu",
    f"--user-data-dir={user_data}",
    "--remote-debugging-port=9222",
    "http://127.0.0.1:5000/"
]

proc = subprocess.Popen(cmd)
try:
    time.sleep(3)
    # query CDP
    req = urllib.request.urlopen("http://127.0.0.1:9222/json")
    tabs = json.loads(req.read().decode())
    print("CDP tabs:", tabs)
finally:
    proc.terminate()
