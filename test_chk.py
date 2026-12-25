import subprocess
import time
import json
import urllib.request
import tempfile
from verify_table_and_popup_fix import SimpleCDP

tmp_dir = tempfile.mkdtemp()
proc = subprocess.Popen([
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "--headless", "--disable-gpu", "--no-sandbox",
    f"--user-data-dir={tmp_dir}",
    "--remote-debugging-port=9411", "about:blank"
])
time.sleep(2)
try:
    resp = urllib.request.urlopen("http://127.0.0.1:9411/json")
    tabs = json.loads(resp.read().decode())
    target_tab = [t for t in tabs if t.get("type") == "page" and not t.get("url", "").startswith("chrome-extension:")][0]
    cdp = SimpleCDP(target_tab["webSocketDebuggerUrl"])
    cdp.call("Page.navigate", {"url": "http://127.0.0.1:5000/?pin=756534"})
    time.sleep(5)
    chk = cdp.call("Runtime.evaluate", {
        "expression": "JSON.stringify({ready: typeof map !== 'undefined' && map !== null, title: document.title, url: document.location.href})"
    })
    print("CHK:", chk)
    cdp.close()
finally:
    proc.terminate()
