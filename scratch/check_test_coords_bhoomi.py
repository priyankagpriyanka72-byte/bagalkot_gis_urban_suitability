import json
from shapely.geometry import shape, Point

pts = [
    ("Bagalkota 102 test pt", 16.18241, 75.69832, "data/cadastral/geojson_villages/bagalakota_cadastral.geojson"),
    ("Bagalkota 45 test pt", 16.18075, 75.6905, "data/cadastral/geojson_villages/bagalakota_cadastral.geojson"),
    ("Muchakhandi 88 test pt", 16.17225, 75.6570, "data/cadastral/geojson_villages/muchakhandi_cadastral.geojson"),
    ("Muchakhandi 5.61ac pt", 16.147569, 75.656947, "data/cadastral/geojson_villages/muchakhandi_cadastral.geojson"),
]

for label, lat, lon, path in pts:
    pt = Point(lon, lat)
    with open(path, "r", encoding="utf-8") as f:
        fc = json.load(f)
    hits = []
    for ft in fc["features"]:
        g = shape(ft["geometry"])
        if g.contains(pt) or g.touches(pt):
            hits.append(ft["properties"])
    print(f"{label} ({lat}, {lon}) -> hits={len(hits)}")
    for h in hits:
        print("  ", h.get("parcel_id"), "Sy:", h.get("survey_number"), "Hissa:", h.get("hissa"), "Area:", h.get("plot_area_acres"), "Ac")
