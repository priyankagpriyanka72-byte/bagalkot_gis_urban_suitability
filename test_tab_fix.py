import subprocess
import time
import json
import urllib.request
import tempfile
from verify_table_and_popup_fix import SimpleCDP

tmp_dir = tempfile.mkdtemp()
proc = subprocess.Popen([
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "--headless", "--disable-gpu", "--no-sandbox", "--disable-extensions",
    f"--user-data-dir={tmp_dir}",
    "--remote-debugging-port=9422", "about:blank"
])
time.sleep(2)
try:
    resp = urllib.request.urlopen("http://127.0.0.1:9422/json")
    tabs = json.loads(resp.read().decode())
    print("Found tabs:", len(tabs))
    target_tab = None
    for t in tabs:
        print("Tab:", t.get("type"), t.get("url"))
        if t.get("type") == "page" and not t.get("url", "").startswith("chrome-extension:"):
            target_tab = t
            break
    if not target_tab:
        target_tab = tabs[0]
    
    cdp = SimpleCDP(target_tab["webSocketDebuggerUrl"])
    cdp.call("Page.navigate", {"url": "http://127.0.0.1:5000/?pin=756534"})
    time.sleep(3)
    res = cdp.call("Runtime.evaluate", {
        "expression": "JSON.stringify({url: document.location.href, title: document.title, hasMap: typeof map !== 'undefined'})"
    })
    print("PAGE INFO:", res.get("result", {}).get("result", {}).get("value"))
    cdp.close()
finally:
    proc.terminate()
