import urllib.request
import json

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Referer": "https://rdservices.karnataka.gov.in/BhoomiMaps",
    "X-Requested-With": "XMLHttpRequest"
}
req = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/GetListofVillages", data=b"", headers=headers)
try:
    with urllib.request.urlopen(req, timeout=15) as res:
        txt = res.read().decode("utf-8", errors="ignore")
        print("GetListofVillages len:", len(txt))
        data = json.loads(txt)
        if isinstance(data, str):
            data = json.loads(data)
        print("Count:", len(data))
        for item in data[:5]:
            print("  sample:", item)
        # Search for Bagalkot / Muchakhandi
        bgk_items = [item for item in data if "bagalkot" in str(item).lower() or "muchakhandi" in str(item).lower()]
        print("Bagalkot / Muchakhandi matches:", len(bgk_items))
        for item in bgk_items[:10]:
            print("  match:", item)
except Exception as e:
    print("Error:", e)
