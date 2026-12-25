import os, sys
sys.path.insert(0, os.getcwd())
from gis_service import GISService

g = GISService()
cat = g.get_catalog()
categories = {}
for l in cat.get("compatible_layers", []):
    c = l.get("category", "Uncategorized")
    categories.setdefault(c, []).append(l["id"])

print("Existing Layer Categories:")
for c, lids in categories.items():
    print(f"  {c} ({len(lids)}): {lids}")
