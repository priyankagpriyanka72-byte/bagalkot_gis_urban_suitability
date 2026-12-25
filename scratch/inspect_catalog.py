import os, sys
sys.path.insert(0, os.getcwd())
from gis_service import GISService

g = GISService()
cat = g.get_catalog()
print("Total compatible layers:", len(cat.get("compatible_layers", [])))
for l in cat.get("compatible_layers", []):
    print(f"ID: {l.get('id')}, Name: {l.get('name')}, Type: {l.get('geometry_type')}, Path: {l.get('relative_path')}")
