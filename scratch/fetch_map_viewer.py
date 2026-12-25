import urllib.request
import re

url = "https://rdservices.karnataka.gov.in/BhoomiMaps/Default/FnGetMapViewer"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Referer": "https://rdservices.karnataka.gov.in/BhoomiMaps",
    "X-Requested-With": "XMLHttpRequest"
}
req = urllib.request.Request(url, headers=headers)
try:
    with urllib.request.urlopen(req, timeout=15) as res:
        content = res.read().decode("utf-8", errors="ignore")
        print("FnGetMapViewer Length:", len(content))
        with open("scratch/bhoomi_map_viewer.html", "w", encoding="utf-8") as f:
            f.write(content)
        for line in content.splitlines():
            if any(w in line.lower() for w in ["leaflet", "openlayers", "map", "wms", "layer", "tile", "service", "geoserver", "arcgis", "bhoomi"]):
                print("  ", line.strip()[:140])
except Exception as e:
    print("Error:", e)
