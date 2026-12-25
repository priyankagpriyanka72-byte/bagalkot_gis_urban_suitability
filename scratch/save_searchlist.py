import urllib.request
import re

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Referer": "https://rdservices.karnataka.gov.in/BhoomiMaps",
    "X-Requested-With": "XMLHttpRequest"
}
req = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/FnGetVlgSearchlist", data=b"", headers=headers)
with urllib.request.urlopen(req, timeout=15) as res:
    txt = res.read().decode("utf-8", errors="ignore")
    with open("scratch/searchlist.html", "w", encoding="utf-8") as f:
        f.write(txt)
    print("Saved searchlist.html, len:", len(txt))
    # look for onchange or calls
    for line in txt.splitlines():
        if any(w in line for w in ["ddl_Village_M", "FnOnVlgChange", "change", "select"]):
            print("  ", line.strip()[:140])
