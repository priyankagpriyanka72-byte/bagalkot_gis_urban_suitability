import subprocess
import tempfile
import time
import json
import urllib.request
import os
import base64
import sys
sys.path.insert(0, os.path.dirname(__file__))
import cdp_tool as cdp

user_dir = tempfile.mkdtemp()
edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
artifact_dir = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e"

proc = subprocess.Popen([
    edge_path,
    "--headless",
    "--no-sandbox",
    "--disable-gpu",
    "--remote-debugging-port=9445",
    f"--user-data-dir={user_dir}",
    "--window-size=600,1000",
    "http://127.0.0.1:5000/?pin=756534"
])

time.sleep(4)
try:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9445/json").read())
    target_tab = [t for t in tabs if t.get("url", "").startswith("http")][0]
    ws_url = target_tab["webSocketDebuggerUrl"]
    s = cdp.ws_connect(ws_url)

    # Disable cache to get latest CSS
    cdp.call_cdp(s, "Network.enable")
    cdp.call_cdp(s, "Network.setCacheDisabled", {"cacheDisabled": True})

    # Set Mobile Device Metrics Override to exact iPhone 14 (390x844)
    cdp.call_cdp(s, "Emulation.setDeviceMetricsOverride", {
        "width": 390,
        "height": 844,
        "deviceScaleFactor": 2,
        "mobile": True,
        "fitWindow": False
    })
    
    # Reload page to apply media queries cleanly
    cdp.call_cdp(s, "Page.reload")
    time.sleep(3)
    cdp.call_cdp(s, "Runtime.evaluate", {
        "expression": "if (typeof map !== 'undefined' && map) map.invalidateSize();"
    })
    time.sleep(1)

    # Check inner dimensions and element positions
    diag = cdp.call_cdp(s, "Runtime.evaluate", {
        "expression": """(() => {
            const legendBtn = document.getElementById('btn-toggle-legend');
            const legendRect = legendBtn ? legendBtn.getBoundingClientRect() : null;
            const bottomBar = document.getElementById('map-bottom-center-toolbar');
            const bottomRect = bottomBar ? bottomBar.getBoundingClientRect() : null;
            const searchBar = document.getElementById('map-search-container');
            const searchRect = searchBar ? searchBar.getBoundingClientRect() : null;
            return {
                windowInnerWidth: window.innerWidth,
                windowInnerHeight: window.innerHeight,
                legend: legendRect ? { left: legendRect.left, right: legendRect.right, top: legendRect.top, width: legendRect.width } : null,
                bottomBar: bottomRect ? { left: bottomRect.left, right: bottomRect.right, top: bottomRect.top, width: bottomRect.width } : null,
                search: searchRect ? { left: searchRect.left, right: searchRect.right, width: searchRect.width } : null
            };
        })()""",
        "returnByValue": True
    })
    print("Emulated 390x844 Diagnostic:", diag)

    # Capture accurate emulated screenshot via Page.captureScreenshot
    shot = cdp.call_cdp(s, "Page.captureScreenshot", {"format": "png"})
    if shot and "data" in shot:
        img_bytes = base64.b64decode(shot["data"])
        out_path = os.path.join(artifact_dir, "mobile_emulated_390x844.png")
        with open(out_path, "wb") as f:
            f.write(img_bytes)
        print("Saved emulated screenshot:", out_path)

finally:
    proc.kill()
