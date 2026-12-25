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
    '--remote-debugging-port=9459',
    'about:blank'
])
time.sleep(2)

try:
    tabs = json.loads(urllib.request.urlopen('http://127.0.0.1:9459/json').read())
    ws = [t for t in tabs if t.get('type') == 'page'][0]['webSocketDebuggerUrl']
    cdp = SimpleCDP(ws)
    cdp.call('Page.enable')
    cdp.call('Runtime.enable')
    cdp.call('Log.enable')
    cdp.call('Page.navigate', {'url': 'http://127.0.0.1:5000/?pin=756534'})

    # Read events for 5 seconds
    start = time.time()
    events = []
    while time.time() - start < 6.0:
        msg = cdp.recv(timeout=1.0)
        if msg:
            method = msg.get("method", "")
            if "exception" in method.lower() or "console" in method.lower() or "entryadded" in method.lower():
                events.append(msg)
    
    print(f"Captured {len(events)} console/exception events:")
    for ev in events:
        print(json.dumps(ev, indent=2))

finally:
    proc.terminate()
