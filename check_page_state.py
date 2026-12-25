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
    '--remote-debugging-port=9460',
    'about:blank'
])
time.sleep(2)

try:
    tabs = json.loads(urllib.request.urlopen('http://127.0.0.1:9460/json').read())
    ws = [t for t in tabs if t.get('type') == 'page'][0]['webSocketDebuggerUrl']
    cdp = SimpleCDP(ws)
    cdp.call('Page.navigate', {'url': 'http://127.0.0.1:5000/?pin=756534'})
    time.sleep(3)

    state = cdp.evaluate('''
        return {
            href: window.location.href,
            title: document.title,
            bodyPreview: document.body.innerText.substring(0, 300)
        };
    ''')
    print("Page State:", json.dumps(state, indent=2))

finally:
    proc.terminate()
