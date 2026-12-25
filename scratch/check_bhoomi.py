import urllib.request
import re

url = "https://rdservices.karnataka.gov.in/BhoomiMaps"
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
req = urllib.request.Request(url, headers=headers)
try:
    with urllib.request.urlopen(req, timeout=15) as res:
        html = res.read().decode("utf-8", errors="ignore")
        print("HTML Length:", len(html))
        with open("scratch/bhoomi_maps_raw.html", "w", encoding="utf-8") as f:
            f.write(html)
        
        # Look for scripts and URLs
        scripts = re.findall(r'<script[^>]*src=[\'"]([^\'"]+)[\'"]', html, re.I)
        print("Scripts found:", len(scripts))
        for s in scripts:
            print("  script:", s)
            
        links = re.findall(r'href=[\'"]([^\'"]+)[\'"]', html, re.I)
        print("Links found:", len(links))
        for l in links[:10]:
            print("  link:", l)
            
        # Search for any GIS layer keywords
        gis_hits = re.findall(r'[^"\';\n\r]*(?:wms|wfs|arcgis|geoserver|bhoomi|cadastre|survey|leaflet|openlayers|mapbox|esri)[^"\';\n\r]*', html, re.I)
        print("\nGIS mentions in HTML:", len(gis_hits))
        for g in gis_hits[:15]:
            print("  hit:", g.strip())
except Exception as e:
    print("Error fetching Bhoomi Maps:", e)
