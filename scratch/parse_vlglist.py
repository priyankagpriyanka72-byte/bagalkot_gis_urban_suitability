import urllib.request
import json

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Referer": "https://rdservices.karnataka.gov.in/BhoomiMaps",
    "X-Requested-With": "XMLHttpRequest"
}
req = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/GetListofVillages", data=b"", headers=headers)
with urllib.request.urlopen(req, timeout=20) as res:
    txt = res.read().decode("utf-8", errors="ignore")
    parsed = json.loads(txt)
    if isinstance(parsed, str):
        parsed = json.loads(parsed)
    vlist = parsed.get("Vlglist", [])
    print("Vlglist count:", len(vlist))
    if vlist:
        print("Sample 0:", vlist[0])
    
    # Save the whole list or filter for Bagalkot District (District code 2)
    bgk_vlgs = [v for v in vlist if "bagalkot" in str(v).lower() or "muchakhandi" in str(v).lower()]
    print("Bagalkot matches in Vlglist:", len(bgk_vlgs))
    for b in bgk_vlgs[:10]:
        print("  match:", b)
    
    with open("scratch/bhoomi_bagalkot_villages.json", "w", encoding="utf-8") as f:
        json.dump(bgk_vlgs, f, indent=2)
