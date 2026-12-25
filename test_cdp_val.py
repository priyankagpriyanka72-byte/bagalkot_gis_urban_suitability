import subprocess
import time
import json
import urllib.request
from verify_table_and_popup_fix import SimpleCDP

proc = subprocess.Popen([
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "--headless", "--disable-gpu", "--no-sandbox",
    "--remote-debugging-port=9477", "about:blank"
])
time.sleep(2)
try:
    resp = urllib.request.urlopen("http://127.0.0.1:9477/json")
    tabs = json.loads(resp.read().decode())
    cdp = SimpleCDP(tabs[0]["webSocketDebuggerUrl"])
    cdp.call("Page.navigate", {"url": "http://127.0.0.1:5000/?pin=756534"})
    time.sleep(3)
    res = cdp.call("Runtime.evaluate", {
        "expression": "JSON.stringify({popupCount: document.querySelectorAll('.leaflet-popup').length, title: document.title})",
        "returnByValue": True
    })
    print("RES:", res)
    cdp.close()
finally:
    proc.terminate()
