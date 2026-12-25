import subprocess
import time
import json
import urllib.request
from verify_table_and_popup_fix import SimpleCDP

proc = subprocess.Popen([
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "--headless", "--disable-gpu", "--no-sandbox",
    "--remote-debugging-port=9499", "about:blank"
])
time.sleep(2)
try:
    resp = urllib.request.urlopen("http://127.0.0.1:9499/json")
    tabs = json.loads(resp.read().decode())
    cdp = SimpleCDP(tabs[0]["webSocketDebuggerUrl"])
    cdp.call("Page.navigate", {"url": "http://127.0.0.1:5000/?pin=756534"})
    
    # Wait for map to initialize
    print("Waiting for portal map initialization...")
    for _ in range(20):
        time.sleep(1)
        chk = cdp.call("Runtime.evaluate", {"expression": "typeof map !== 'undefined' && map !== null && typeof identifyAndInspectPlot === 'function'"})
        is_ready = chk.get("result", {}).get("result", {}).get("value", False)
        if is_ready:
            print("Map and JS engine ready!")
            break
    
    cdp.call("Emulation.setDeviceMetricsOverride", {
        "width": 390,
        "height": 844,
        "deviceScaleFactor": 2,
        "mobile": True
    })
    time.sleep(1)

    # Click Plot 1
    print("Executing identifyAndInspectPlot(16.18241, 75.69832)...")
    cdp.call("Runtime.evaluate", {
        "expression": "identifyAndInspectPlot(16.18241, 75.69832);"
    })
    
    # Wait for plot identification to complete
    for _ in range(15):
        time.sleep(1)
        chk = cdp.call("Runtime.evaluate", {"expression": "!!document.querySelector('.gis-assessment-table')" })
        has_table = chk.get("result", {}).get("result", {}).get("value", False)
        if has_table:
            print("Assessment table rendered!")
            break

    # Verify popups and table stats
    script = """
    (() => {
        const popups = document.querySelectorAll('.leaflet-popup');
        const table = document.querySelector('.gis-assessment-table');
        const wrapper = document.querySelector('.gis-assessment-table-wrapper');
        const thNum = table ? table.querySelector('thead th.col-num') : null;
        const thProp = table ? table.querySelector('thead th.col-prop') : null;
        const thVal = table ? table.querySelector('thead th.col-val') : null;

        const rows = Array.from(table ? table.querySelectorAll('tbody tr') : []).map(tr => {
            const num = tr.querySelector('.col-num')?.textContent.trim() || '';
            const prop = tr.querySelector('.col-prop .prop-name')?.textContent.trim() || '';
            const tdVal = tr.querySelector('.col-val');
            const scrollW = tdVal ? tdVal.scrollWidth : 0;
            const clientW = tdVal ? tdVal.clientWidth : 0;
            const text = tdVal?.textContent.trim() || '';
            return {
                num,
                prop,
                scrollW,
                clientW,
                clipped: scrollW > (clientW + 2),
                val: text.substring(0, 60)
            };
        });

        const clippedRows = rows.filter(r => r.clipped);
        const panel = document.getElementById('inspector-panel');

        return {
            popupCount: popups.length,
            panelOpen: panel ? panel.classList.contains('open') : false,
            tablePresent: !!table,
            tableWidth: table ? Math.round(table.getBoundingClientRect().width) : 0,
            wrapperWidth: wrapper ? Math.round(wrapper.getBoundingClientRect().width) : 0,
            numWidth: thNum ? Math.round(thNum.getBoundingClientRect().width) : 0,
            propWidth: thProp ? Math.round(thProp.getBoundingClientRect().width) : 0,
            valWidth: thVal ? Math.round(thVal.getBoundingClientRect().width) : 0,
            totalRows: rows.length,
            clippedCount: clippedRows.length,
            clippedRows: clippedRows,
            sampleRows: rows.slice(0, 6)
        };
    })()
    """

    res = cdp.call("Runtime.evaluate", {
        "expression": f"JSON.stringify({script})"
    })
    raw_val = res.get("result", {}).get("result", {}).get("value", "{}")
    data = json.loads(raw_val)
    print("\n================== FULL VERIFICATION RESULTS ==================")
    print(f"Popups Count: {data['popupCount']} (Must be 0!)")
    print(f"Panel Open: {data['panelOpen']}")
    print(f"Table Present: {data['tablePresent']}")
    print(f"Table Width: {data['tableWidth']}px, Wrapper Width: {data['wrapperWidth']}px")
    print(f"Column Widths: No={data['numWidth']}px, Prop={data['propWidth']}px, Value={data['valWidth']}px")
    print(f"Value Column Largest: {data['valWidth'] > data['propWidth'] and data['valWidth'] > data['numWidth']}")
    print(f"Total Rows: {data['totalRows']}")
    print(f"Clipped Rows Count: {data['clippedCount']} (Must be 0!)")
    for r in data['sampleRows']:
        print(f"  Row {r['num']}: {r['prop']} -> {r['val']} (clipped={r['clipped']}, sW={r['scrollW']}, cW={r['clientW']})")
    
    cdp.close()
finally:
    proc.terminate()
