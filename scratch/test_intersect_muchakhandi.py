import json
from shapely.geometry import shape, Point

lat = 16.147569
lon = 75.656947
pt = Point(lon, lat)

with open("data/cadastral/geojson_villages/muchakhandi_cadastral.geojson", "r", encoding="utf-8") as f:
    fc = json.load(f)

print(f"Total Muchakhandi parcels: {len(fc['features'])}")

found = None
min_dist = 999999
closest = None

for feat in fc["features"]:
    geom = shape(feat["geometry"])
    if geom.contains(pt) or geom.touches(pt):
        found = feat
        break
    d = geom.distance(pt)
    if d < min_dist:
        min_dist = d
        closest = feat

if found:
    print("Exact intersecting parcel found!")
    print("Properties:", found["properties"])
else:
    print(f"No exact match. Closest parcel distance: {min_dist:.6f} degrees")
    print("Closest properties:", closest["properties"])
