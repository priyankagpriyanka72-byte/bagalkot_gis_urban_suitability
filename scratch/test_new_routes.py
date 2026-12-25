import os, sys
sys.path.insert(0, os.getcwd())
from app import app
import json

client = app.test_client()

routes = [
    "/api/bhuvan/tools/catalog",
    "/api/bhuvan/groundwater/metadata",
    "/api/bhuvan/settlements/geojson",
    "/api/bhuvan/watersheds/geojson",
    "/api/bhuvan/drainage/geojson"
]

for r in routes:
    resp = client.get(r)
    print(f"{r} -> status {resp.status_code}")
    assert resp.status_code == 200

# Test AOI intersect
poly = {
    "geometry": {
        "type": "Polygon",
        "coordinates": [[[75.69, 16.17], [75.71, 16.17], [75.71, 16.19], [75.69, 16.19], [75.69, 16.17]]]
    }
}
resp_aoi = client.post("/api/bhuvan/aoi/intersect", json=poly)
print(f"/api/bhuvan/aoi/intersect -> status {resp_aoi.status_code}")
assert resp_aoi.status_code == 200
print("AOI metric sqm:", resp_aoi.get_json()["area_metrics"]["square_metres"])
print("ALL NEW BHUVAN ROUTES VERIFIED SUCCESSFULLY!")
