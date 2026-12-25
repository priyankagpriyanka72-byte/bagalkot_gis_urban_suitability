import sys
import os
import json

sys.path.insert(0, ".")
from village_service import VillageService
from config import DATA_DIR

vs = VillageService(DATA_DIR)
print(f"Total villages in study area: {len(vs.villages)}")

with open("scratch/bhoomi_bagalkot_villages.json", "r", encoding="utf-8") as f:
    bhoomi_vlgs = json.load(f)

# Normalize names to match
def norm(name):
    import re
    return re.sub(r'[^a-z0-9]', '', (name or '').lower())

bhoomi_map = {}
for b in bhoomi_vlgs:
    vname = b["vlgname"].split(",")[0].strip()
    bhoomi_map[norm(vname)] = b

matched = []
unmatched = []
for v_key, v_info in vs.villages.items():
    v_norm = norm(v_info["name"])
    if v_norm in bhoomi_map:
        matched.append((v_info["name"], bhoomi_map[v_norm]))
    else:
        unmatched.append(v_info["name"])

print(f"Matched with Bhoomi: {len(matched)}")
print(f"Unmatched: {len(unmatched)}")
print("Sample matched:", matched[:10])
if unmatched:
    print("Sample unmatched:", unmatched[:10])
