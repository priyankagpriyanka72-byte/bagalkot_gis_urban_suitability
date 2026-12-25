import urllib.request
import json
from verify_stylish_pin_and_pdf import SimpleCDP
import subprocess, time, tempfile

tp = tempfile.mkdtemp()
proc = subprocess.Popen([
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    '--headless',
    '--disable-gpu',
    '--no-sandbox',
    f'--user-data-dir={tp}',
    '--remote-debugging-port=9461',
    'about:blank'
])
time.sleep(2)

try:
    tabs = json.loads(urllib.request.urlopen('http://127.0.0.1:9461/json').read())
    ws = [t for t in tabs if t.get('type') == 'page'][0]['webSocketDebuggerUrl']
    cdp = SimpleCDP(ws)
    url = 'http://127.0.0.1:5000/?pin=756534&lat=16.18241&lon=75.69832'
    print(f"Navigating to {url} ...")
    cdp.call('Page.navigate', {'url': url})

    for i in range(15):
        time.sleep(1.0)
        st = cdp.evaluate('''
            const table = document.querySelector(".gis-assessment-table");
            const rows = Array.from(document.querySelectorAll(".gis-assessment-table tbody tr")).map(tr => {
                return {
                    num: tr.querySelector(".col-num")?.textContent.trim(),
                    prop: tr.querySelector(".col-prop .prop-name")?.textContent.trim(),
                    val: tr.querySelector(".col-val")?.innerText.trim()
                };
            });
            const gwRow = rows.find(r => r.prop && (r.prop.toLowerCase().includes("groundwater") || r.num === "13"));
            return {
                url: window.location.href,
                hasTable: !!table,
                rowCount: rows.length,
                gwRow: gwRow
            };
        ''')
        print(f"At {i+1}s:", "hasTable=", st.get("hasTable") if st else None, "rowCount=", st.get("rowCount") if st else None)
        if st and st.get("hasTable") and st.get("gwRow"):
            print("SUCCESS! Found table and gwRow:")
            print(json.dumps(st.get("gwRow"), indent=2))
            break

finally:
    proc.terminate()
