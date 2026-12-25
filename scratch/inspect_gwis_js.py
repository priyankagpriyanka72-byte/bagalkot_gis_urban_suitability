import urllib.request
import re

url = 'https://bhuvan-app1.nrsc.gov.in/gwis/lib/gwis.js'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        content = resp.read().decode('utf-8', errors='ignore')
        print(f"gwis.js Length: {len(content)}")
        with open("scratch/bhuvan_gwis.js", "w", encoding="utf-8") as f:
            f.write(content)
            
        wms = re.findall(r'https?://[^\s\'\"<>]+', content)
        print("WMS in gwis.js:", set(w for w in wms if 'wms' in w.lower() or 'geoserver' in w.lower() or 'bhuvan' in w.lower()))
        
        # Check layers defined in gwis.js
        layer_defs = re.findall(r'(?:LAYERS|layers)\s*:\s*[\'\"]([^\'\"]+)[\'\"]', content)
        print("Layer names:", set(layer_defs))
        
        # Check Karnataka references
        ka = re.findall(r'.{0,40}(?:KARNATAKA|KA_).{0,40}', content, re.I)
        print("Karnataka references in gwis.js count:", len(ka))
        if ka:
            print("Sample KA references:", ka[:5])
except Exception as e:
    print(f"Error: {e}")
