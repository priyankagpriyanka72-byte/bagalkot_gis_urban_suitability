import json

with open("scratch/bhoomi_bagalkot_villages.json", "r", encoding="utf-8") as f:
    items = json.load(f)

# Filter for TalukCode = 5 (Bagalkot taluk)
bgk_taluk_vlgs = []
for item in items:
    parts = item.get("vlgcode", "").split(",")
    if len(parts) >= 5 and parts[3] == "2" and parts[2] == "5":
        bgk_taluk_vlgs.append(item)

print(f"Total villages in Bagalkot taluk: {len(bgk_taluk_vlgs)}")
for b in bgk_taluk_vlgs[:25]:
    print(" ", b)
