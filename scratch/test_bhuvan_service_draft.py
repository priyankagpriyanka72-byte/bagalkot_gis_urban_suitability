import os, sys, json
sys.path.insert(0, os.getcwd())
import shapefile
from pyproj import Transformer
from shapely.geometry import shape, Point, mapping

# Let's check CRS of bagalkot_villages
prj_path = "data/bagalkot_villages/VILLAGE_MAP_BGK_GHAT_F1.prj"
with open(prj_path, "r") as f:
    prj_text = f.read()
print("bagalkot_villages PRJ:", prj_text[:80])

# Coordinate transformer UTM 43N (EPSG:32643) to WGS84 (EPSG:4326)
transformer = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)

sf = shapefile.Reader("data/bagalkot_villages/VILLAGE_MAP_BGK_GHAT_F1.shp")
fields = [f[0] for f in sf.fields[1:]]
print("Found shapes:", len(sf.shapes()))

features = []
for s, r in zip(sf.shapes(), sf.records()):
    rec = dict(zip(fields, r))
    v_name = rec.get("KGISVill_2", "Unknown")
    
    # Transform coordinates
    pts = s.points
    if not pts:
        continue
    
    # Calculate approximate centroid from UTM points
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    cx = sum(xs) / len(xs)
    cy = sum(ys) / len(ys)
    
    lon, lat = transformer.transform(cx, cy)
    features.append({
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [round(lon, 6), round(lat, 6)]
        },
        "properties": {
            "village_name": v_name,
            "bhoomi_village_code": str(rec.get("BhoomiVill", "")),
            "kgis_village_code": str(rec.get("KGISVill_1", "")),
            "lgd_village_code": str(rec.get("LGD_Villag", "")),
            "hobli_id": str(rec.get("KGISHobliI", "")),
            "area_sqm": float(rec.get("Shape_Area", 0)),
            "area_ha": round(float(rec.get("Shape_Area", 0)) / 10000.0, 2),
            "type": "Revenue Settlement Location",
            "source": "KGIS / Survey of India Official Village Map"
        }
    })

print(f"Generated {len(features)} settlement point features successfully!")
print("Sample feature:", json.dumps(features[0], indent=2))
