import os, sys
sys.path.insert(0, os.getcwd())
from app import app

client = app.test_client()
for lid in ["flood_risk_map", "waterbody_proximity", "road_proximity_map", "geomorphology_map", "bagalkot_villages"]:
    resp = client.get(f"/api/layer/{lid}/geojson")
    print(f"{lid}: status {resp.status_code}")
