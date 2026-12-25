import urllib.request

for conn_hdr in [None, 'close']:
    try:
        h = {'User-Agent': 'TestClient/1.0'}
        if conn_hdr:
            h['Connection'] = conn_hdr
        req = urllib.request.Request('http://127.0.0.1:5000/api/village/Bagalkota/layer/lulc_builtup/geojson', headers=h)
        with urllib.request.urlopen(req, timeout=10) as resp:
            chunks = []
            while True:
                c = resp.read(65536)
                if not c:
                    break
                chunks.append(c)
            total = len(b"".join(chunks))
            print(f"Header={conn_hdr}: SUCCESS ({total} bytes)")
    except Exception as e:
        print(f"Header={conn_hdr}: FAILED ({e})")
