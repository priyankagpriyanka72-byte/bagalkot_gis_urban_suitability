import json

with open("scratch/bhoomi_bagalkot_villages.json", "r", encoding="utf-8") as f:
    items = json.load(f)

for term in ["muchakhandi", "bagalkot", "navanagar", "gaddanakeri"]:
    print(f"\n--- Matches for '{term}' ---")
    for item in items:
        if term in str(item.get("vlgname", "")).lower():
            print(" ", item)
