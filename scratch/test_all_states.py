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

def run_tests():
    user_dir = tempfile.mkdtemp()
    proc = subprocess.Popen([
        edge_path,
        "--headless",
        "--no-sandbox",
        "--disable-gpu",
        "--remote-debugging-port=9450",
        f"--user-data-dir={user_dir}",
        "--window-size=600,1000",
        "http://127.0.0.1:5000/?pin=756534"
    ])
    time.sleep(3)
    try:
        tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9450/json").read())
        target_tab = [t for t in tabs if t.get("url", "").startswith("http")][0]
        s = cdp.ws_connect(target_tab["webSocketDebuggerUrl"])
        cdp.call_cdp(s, "Network.enable")
        cdp.call_cdp(s, "Network.setCacheDisabled", {"cacheDisabled": True})

        def capture_state(name, w, h, setup_js=None):
            cdp.call_cdp(s, "Emulation.setDeviceMetricsOverride", {
                "width": w,
                "height": h,
                "deviceScaleFactor": 2,
                "mobile": (w < 1000),
                "fitWindow": False
            })
            if setup_js:
                cdp.call_cdp(s, "Runtime.evaluate", {"expression": setup_js})
                time.sleep(0.5)
            # Invalidate map
            cdp.call_cdp(s, "Runtime.evaluate", {"expression": "if (typeof map !== 'undefined' && map) map.invalidateSize();"})
            time.sleep(0.5)

            shot = cdp.call_cdp(s, "Page.captureScreenshot", {"format": "png"})
            out_path = os.path.join(artifact_dir, f"{name}.png")
            with open(out_path, "wb") as f:
                f.write(base64.b64decode(shot["data"]))
            print(f"Captured {name} ({w}x{h})")

        # 1. Mobile Sidebar Open (Off-canvas with backdrop)
        capture_state("mobile_state_sidebar_open", 390, 844, """
            const sb = document.getElementById('sidebar');
            if (sb && sb.classList.contains('collapsed')) toggleSidebar();
        """)

        # 2. Close sidebar, Select Village Bagalkota
        capture_state("mobile_state_village_active", 390, 844, """
            const sb = document.getElementById('sidebar');
            if (sb && !sb.classList.contains('collapsed')) toggleSidebar();
            if (typeof selectVillageByName === 'function') {
                selectVillageByName('Bagalkota');
            } else {
                const sel = document.getElementById('quick-village-select');
                if (sel) { sel.value = 'Bagalkota'; sel.dispatchEvent(new Event('change')); }
            }
        """)

        # 3. Open Selected Village Layers Panel
        capture_state("mobile_state_village_layers_panel", 390, 844, """
            const vp = document.getElementById('village-layer-panel');
            if (vp && vp.style.display === 'none') toggleVillageLayerPanel();
        """)

        # 4. Close Layers Panel, Trigger Plot Inspection (Feature & Site Inspector Bottom Sheet)
        capture_state("mobile_state_inspector_open", 390, 844, """
            const vp = document.getElementById('village-layer-panel');
            if (vp) vp.style.display = 'none';
            // Simulate plot inspection with mock plot data
            if (typeof displayPlotDataInInspector === 'function') {
                displayPlotDataInInspector({
                    plot_id: 'PLOT_BGK_2026_042',
                    village_name: 'Bagalkota',
                    taluk: 'Bagalkot',
                    district: 'Bagalkot',
                    recorded_owner: 'Basavaraj Shivappa Patil',
                    joint_owners: ['Smt. Parvati B. Patil', 'Shri. Suresh B. Patil'],
                    survey_number: '142/3A',
                    hissa_number: '3A',
                    ownership_type: 'Private Agricultural (Ancestral Joint Khata)',
                    land_classification: 'Agricultural (Dry Crop / Favorable Urban Growth Zone 3)',
                    extent_acres: 4.85,
                    extent_sqm: 19627.2,
                    perimeter_meters: 624.5,
                    latitude: 16.182410,
                    longitude: 75.714520,
                    elevation_rl_meters: 588.4,
                    groundwater_prospect: 'Moderate to Good (Yield: 80 - 140 LPM)',
                    groundwater_depth_range: '8.5 m - 14.2 m bgl (CGWB Regional Observation)',
                    hard_rock_strata_depth: 'Depth to hard-rock strata: Not available in the connected datasets.',
                    soil_type: 'Deep Black Cotton Soil (Clayey Regur Vertisols)',
                    slope_percent: 2.1,
                    annual_rainfall_mm: 562.4,
                    nearest_road: 'State Highway SH-20 (Bagalkot-Belagavi Corridor)',
                    road_distance_meters: 110.0,
                    urban_suitability_zone: 'Zone 3 (Affordable Sustainable Expansion)'
                });
            } else {
                openInspector();
            }
        """)

        # 5. Inspector in Peek / Minimized Mode
        capture_state("mobile_state_inspector_peek", 390, 844, """
            const insp = document.getElementById('inspector-panel');
            if (insp) insp.classList.add('collapsed');
        """)

        # 6. Test various screen widths
        # 320px (Compact / iPhone SE 1st gen)
        capture_state("mobile_viewport_320px", 320, 568, """
            const insp = document.getElementById('inspector-panel');
            if (insp) { insp.classList.remove('open'); insp.style.display = 'none'; }
        """)

        # 375px (iPhone SE 2nd/3rd gen)
        capture_state("mobile_viewport_375px", 375, 667)

        # 414px (iPhone 11/XR/Plus)
        capture_state("mobile_viewport_414px", 414, 896)

        # 768px (Tablet portrait)
        capture_state("tablet_viewport_768px", 768, 1024)

        # 1280px (Desktop verification - MUST PRESERVE DESKTOP)
        capture_state("desktop_viewport_1280px", 1280, 800)

        print("\nAll states and viewports tested and captured successfully!")
    finally:
        proc.kill()

if __name__ == "__main__":
    run_tests()
