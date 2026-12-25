import urllib.request
import json

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://rdservices.karnataka.gov.in/BhoomiMaps",
    "X-Requested-With": "XMLHttpRequest"
}

req = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/GetDistrict", data=b"", headers=headers)
with urllib.request.urlopen(req, timeout=15) as res:
    txt = res.read().decode("utf-8", errors="ignore")
    print("Raw snippet:", txt[:300])
    parsed = json.loads(txt)
    if isinstance(parsed, str):
        parsed = json.loads(parsed)
    print("Parsed type:", type(parsed), "Length:", len(parsed))
    for item in parsed:
        if "bagalkot" in str(item).lower():
            print("Found:", item)
