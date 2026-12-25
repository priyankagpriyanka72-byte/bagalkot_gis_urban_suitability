import urllib.request
import json

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Referer": "https://rdservices.karnataka.gov.in/BhoomiMaps",
    "X-Requested-With": "XMLHttpRequest"
}
req = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/GetListofVillages", data=b"", headers=headers)
with urllib.request.urlopen(req, timeout=15) as res:
    txt = res.read().decode("utf-8", errors="ignore")
    parsed = json.loads(txt)
    if isinstance(parsed, str):
        parsed = json.loads(parsed)
    print("Parsed type:", type(parsed))
    if isinstance(parsed, list):
        print("List length:", len(parsed))
        print("First 3 items:", parsed[:3])
        # Find Bagalkote items
        bgk = [p for p in parsed if "bagalkot" in str(p).lower()]
        print("Bagalkote items count:", len(bgk))
        for b in bgk[:10]:
            print("  bgk item:", b)
    elif isinstance(parsed, dict):
        print("Dict keys:", list(parsed.keys()))
