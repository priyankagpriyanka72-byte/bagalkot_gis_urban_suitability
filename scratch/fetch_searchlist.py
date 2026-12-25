import urllib.request

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://rdservices.karnataka.gov.in/BhoomiMaps",
    "X-Requested-With": "XMLHttpRequest"
}

for ep in ["/BhoomiMaps/Default/FnGetVlgSearchlist", "/BhoomiMaps/Default/FnGetMapHeading"]:
    req = urllib.request.Request("https://rdservices.karnataka.gov.in" + ep, data=b"", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            txt = res.read().decode("utf-8", errors="ignore")
            print(f"=== {ep} len: {len(txt)} ===")
            print(txt[:600])
    except Exception as e:
        print(f"Error for {ep}:", e)
