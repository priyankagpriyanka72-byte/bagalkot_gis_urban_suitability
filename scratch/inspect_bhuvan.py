import urllib.request
import re
import json

url = 'https://bhuvan-app1.nrsc.gov.in/gwis/gwis.php'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        html = resp.read().decode('utf-8', errors='ignore')
        print(f"HTML Length: {len(html)}")
        
        # Save HTML for analysis
        with open("scratch/bhuvan_gwis.html", "w", encoding="utf-8") as f:
            f.write(html)
            
        wms = re.findall(r'https?://[^\s\'\"<>]+(?:wms|ows|geoserver)[^\s\'\"<>]*', html, re.I)
        print("WMS matches:", set(wms))
        
        scripts = re.findall(r'<script[^>]*src=[\'\"]([^\'\"]+)[\'\"]', html, re.I)
        print("Script tags:", scripts)
        
        # Search for layer keywords
        keywords = ["prospect", "bhujal", "gwis", "groundwater", "karnataka", "layer", "wms"]
        for kw in keywords:
            matches = [m.strip() for m in re.findall(rf'.{{0,40}}{kw}.{{0,40}}', html, re.I)]
            print(f"Keyword '{kw}' matches count: {len(matches)}")
            if matches:
                print(f"  Sample: {matches[:3]}")

except Exception as e:
    print(f"Error fetching {url}: {e}")
