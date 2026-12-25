import json, re, sys, urllib.request, http.cookiejar
sys.path.insert(0, ".")
from village_service import VillageService
import config

vs = VillageService(config.DATA_DIR)
with open("scratch/bhoomi_bagalkot_villages.json", "r", encoding="utf-8") as f:
    bhm = json.load(f)

by_lgd = {}
for item in bhm:
    parts = item["vlgcode"].split(",")
    if len(parts) >= 5:
        by_lgd[parts[4].strip()] = item

sample_v = list(vs.villages.items())[:5]
print("Sample village_service meta:", sample_v[0][1])

lgd_matches = 0
for k, v in vs.villages.items():
    c1 = str(v.get("census_code") or "").strip()
    c2 = str(v.get("bhoomi_code") or "").strip()
    if c1 in by_lgd or c2 in by_lgd:
        lgd_matches += 1

print(f"LGD/Census code matches in bhoomi_bagalkot_villages.json: {lgd_matches} / {len(vs.villages)}")

# Check what BhoomiMaps returns for FnloadSelectedSurveyNoDataMap or GetHissa for Muchakhandi Survey 31
with open("scratch/bhoomi_map_viewer.html", "r", encoding="utf-8") as f:
    html = f.read()

for ep in set(re.findall(r'/BhoomiMaps/[A-Za-z0-9_/\-]+', html)):
    print("BhoomiMaps endpoint:", ep)
