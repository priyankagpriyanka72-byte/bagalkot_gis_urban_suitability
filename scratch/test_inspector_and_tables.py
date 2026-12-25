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

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
artifact_dir = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e"

def run():
    user_dir = tempfile.mkdtemp()
    port = 9460
    proc = subprocess.Popen([
        edge_path,
        "--headless",
        "--no-sandbox",
        "--disable-gpu",
        f"--remote-debugging-port={port}",
        f"--user-data-dir={user_dir}",
        "--window-size=600,1000",
        "http://127.0.0.1:5000/?pin=756534"
    ])

    # Wait for Edge CDP port to be ready
    s = None
    for attempt in range(15):
        time.sleep(1)
        try:
            tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json").read())
            http_tabs = [t for t in tabs if t.get("url", "").startswith("http")]
            if http_tabs:
                s = cdp.ws_connect(http_tabs[0]["webSocketDebuggerUrl"])
                break
        except Exception:
            continue

    if not s:
        proc.kill()
        raise RuntimeError("Failed to connect to CDP")

    try:
        cdp.call_cdp(s, "Network.enable")
        cdp.call_cdp(s, "Network.setCacheDisabled", {"cacheDisabled": True})

        # Set iPhone 14 metrics (390x844)
        cdp.call_cdp(s, "Emulation.setDeviceMetricsOverride", {
            "width": 390,
            "height": 844,
            "deviceScaleFactor": 2,
            "mobile": True,
            "fitWindow": False
        })
        cdp.call_cdp(s, "Page.reload")
        time.sleep(4) # Allow map and catalog to load

        # Helper to take screenshot
        def save_shot(filename):
            shot = cdp.call_cdp(s, "Page.captureScreenshot", {"format": "png"})
            out = os.path.join(artifact_dir, filename)
            with open(out, "wb") as f:
                f.write(base64.b64decode(shot["data"]))
            print(f"Saved screenshot: {filename}")
            return out

        # 1. Capture Initial Clean Mobile View
        save_shot("mobile_initial_view_clean.png")

        # 2. Select Village Bagalkota
        cdp.call_cdp(s, "Runtime.evaluate", {
            "expression": "selectAndAnalyzeVillage('Bagalkota');",
            "awaitPromise": True
        })
        time.sleep(3)
        save_shot("mobile_village_bagalkota_active.png")

        # 3. Identify authentic plot parcel
        print("Identifying plot at (16.18241, 75.69832)...")
        eval_res = cdp.call_cdp(s, "Runtime.evaluate", {
            "expression": """(() => {
                closeVillageLayerPanel();
                return identifyAndInspectPlot(16.18241, 75.69832);
            })()""",
            "awaitPromise": True
        })
        print("identify eval result:", eval_res)
        time.sleep(4)
        save_shot("mobile_plot_inspector_bottom_sheet.png")

        # Check Inspector geometry & table widths
        insp_diag = cdp.call_cdp(s, "Runtime.evaluate", {
            "expression": """(() => {
                const insp = document.getElementById('inspector-panel');
                const r = insp ? insp.getBoundingClientRect() : null;
                const cs = insp ? window.getComputedStyle(insp) : null;
                
                // Check all tables inside inspector
                const tables = Array.from(document.querySelectorAll('.eng-table, .plot-master-table')).map(t => ({
                    className: t.className,
                    scrollWidth: t.scrollWidth,
                    clientWidth: t.clientWidth,
                    exceedsWindow: t.scrollWidth > window.innerWidth
                }));

                return {
                    windowWidth: window.innerWidth,
                    windowHeight: window.innerHeight,
                    inspector: r ? {
                        top: r.top,
                        bottom: r.bottom,
                        height: r.height,
                        width: r.width,
                        borderRadius: cs.borderRadius,
                        boxShadow: cs.boxShadow
                    } : null,
                    tables: tables,
                    pageScrollWidth: document.documentElement.scrollWidth,
                    pageHasHorizontalScroll: document.documentElement.scrollWidth > window.innerWidth
                };
            })()""",
            "returnByValue": True
        })
        print("\n=== INSPECTOR & TABLE METRICS ===")
        print(json.dumps(insp_diag.get("result", {}).get("value", {}), indent=2))

        # 4. Minimize / Peek Mode
        cdp.call_cdp(s, "Runtime.evaluate", {
            "expression": "toggleInspectorCollapse();"
        })
        time.sleep(1)
        save_shot("mobile_plot_inspector_peek_mode.png")

        # 5. Expand inspector and open accordion sections
        cdp.call_cdp(s, "Runtime.evaluate", {
            "expression": """(() => {
                toggleInspectorCollapse(); // un-collapse
                document.getElementById('inspector-panel').classList.add('expanded');
                // Expand first two accordions
                const sections = document.querySelectorAll('.inspector-accordion-section');
                sections.forEach(s => s.classList.add('expanded'));
            })()"""
        })
        time.sleep(1)
        save_shot("mobile_plot_inspector_accordions_expanded.png")

        # 6. Test Sidebar Drawer Open
        cdp.call_cdp(s, "Runtime.evaluate", {
            "expression": """(() => {
                closeInspector();
                toggleSidebar();
            })()"""
        })
        time.sleep(1)
        save_shot("mobile_sidebar_drawer_open.png")

        # 7. Desktop Verification (1280x800)
        cdp.call_cdp(s, "Emulation.setDeviceMetricsOverride", {
            "width": 1280,
            "height": 800,
            "deviceScaleFactor": 1,
            "mobile": False,
            "fitWindow": False
        })
        cdp.call_cdp(s, "Page.reload")
        time.sleep(4)
        save_shot("desktop_verification_1280x800.png")

    finally:
        proc.kill()

if __name__ == "__main__":
    run()
