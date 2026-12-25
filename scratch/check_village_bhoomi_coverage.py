import json, re, os

# Check how many villages in village_service.py match bhoomi_bagalkot_villages.json
import sys
sys.path.insert(0, ".")
from village_service import VillageService
import config

vs = VillageService(config.DATA_DIR)
with open("scratch/bhoomi_bagalkot_villages.json", "r", encoding="utf-8") as f:
    bhm = json.load(f)

def norm(s):
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())

bhm_by_name = {}
for item in bhm:
    vname = item["vlgname"].split(",")[0].strip()
    bhm_by_name.setdefault(norm(vname), []).append(item)

# Check fuzzy vowel-stripped matching too (e.g., Bagalakota vs Bagalkota, Muchakhandi vs Muchkhandi)
def stem(s):
    n = norm(s)
    # collapse double vowels/consonants and drop trailing 'a'
    n = re.sub(r'(.)\1+', r'\1', n)
    n = re.sub(r'[aeiou]', '', n)
    return n

bhm_by_stem = {}
for item in bhm:
    vname = item["vlgname"].split(",")[0].strip()
    bhm_by_stem.setdefault(stem(vname), []).append(item)

exact_cnt = 0
stem_cnt = 0
unmatched_names = []
for vkey, vmeta in vs.villages.items():
    vname = vmeta["name"]
    if norm(vname) in bhm_by_name:
        exact_cnt += 1
    elif stem(vname) in bhm_by_stem:
        stem_cnt += 1
    else:
        unmatched_names.append(vname)

print(f"Total study area villages: {len(vs.villages)}")
print(f"Exact name matches in Bhoomi: {exact_cnt}")
print(f"Additional stem matches in Bhoomi: {stem_cnt}")
print(f"Remaining unmatched: {len(unmatched_names)} -> sample: {unmatched_names[:15]}")
