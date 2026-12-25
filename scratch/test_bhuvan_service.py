import os, sys
sys.path.insert(0, os.getcwd())
from bhuvan_service import bhuvan_service

gw = bhuvan_service.get_groundwater_metadata()
print("Groundwater layer_id:", gw["layer_id"], "status:", gw["status"])

settlements = bhuvan_service.get_settlements_geojson()
print("Settlement features count:", len(settlements["features"]))

ws = bhuvan_service.get_watersheds_geojson()
print("Watersheds features count:", len(ws["features"]))

drainage = bhuvan_service.get_drainage_geojson()
print("Drainage features count:", len(drainage["features"]))

# Test sample AOI polygon (small polygon around Bagalkot city 16.18, 75.70)
sample_poly = {
    "type": "Polygon",
    "coordinates": [[
        [75.69, 16.17],
        [75.71, 16.17],
        [75.71, 16.19],
        [75.69, 16.19],
        [75.69, 16.17]
    ]]
}
aoi = bhuvan_service.calculate_aoi_intersection(sample_poly)
print("AOI result:", aoi)
