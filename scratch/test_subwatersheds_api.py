import os, sys
sys.path.insert(0, os.getcwd())
from app import app

client = app.test_client()
resp = client.get("/api/layer/subwatersheds/geojson")
print("subwatersheds status:", resp.status_code)
if resp.status_code == 200:
    import json
    data = json.loads(resp.data)
    print("Features count:", len(data.get("features", [])))
    if data.get("features"):
        print("First feature properties:", data["features"][0].get("properties"))
