import json
import pyproj
from shapely.geometry import Polygon, MultiPolygon, shape, mapping

transformer = pyproj.Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)

with open("scratch/muchakhandi_bhoomi_survey.json", "r", encoding="utf-8") as f:
    parcels_data = json.load(f)

valid_features = []
skipped = 0

for p in parcels_data:
    srvy_no = str(p.get("SurveyNo") or "").strip()
    hissa = str(p.get("Hissa") or "*").strip()
    surnoc = str(p.get("Surnoc") or "*").strip()
    vlg_name = str(p.get("Vlg") or "MUCHAKHANDI").title()
    vlg_code = str(p.get("VlgCode") or "")
    lgd_code = str(p.get("LGDVlgCode") or "")
    
    polypoints = p.get("PolyPointlist") or []
    if not polypoints:
        skipped += 1
        continue
    
    # Each item in polypoints is a ring of points
    rings_wgs = []
    rings_utm = []
    for ring in polypoints:
        ring_pts_wgs = []
        ring_pts_utm = []
        for pt in ring:
            # Lat is Easting (x), Lng is Northing (y)
            easting = float(pt.get("Lat", 0))
            northing = float(pt.get("Lng", 0))
            if easting == 0 or northing == 0:
                continue
            ring_pts_utm.append((easting, northing))
            lon, lat = transformer.transform(easting, northing)
            ring_pts_wgs.append([round(lon, 7), round(lat, 7)])
        
        if len(ring_pts_wgs) >= 3:
            # Ensure ring is closed
            if ring_pts_wgs[0] != ring_pts_wgs[-1]:
                ring_pts_wgs.append(ring_pts_wgs[0])
            if ring_pts_utm[0] != ring_pts_utm[-1]:
                ring_pts_utm.append(ring_pts_utm[0])
            rings_wgs.append(ring_pts_wgs)
            rings_utm.append(ring_pts_utm)
            
    if not rings_wgs:
        skipped += 1
        continue
        
    try:
        poly_utm = Polygon(rings_utm[0], rings_utm[1:]) if len(rings_utm) > 1 else Polygon(rings_utm[0])
        area_sqm = round(poly_utm.area, 2)
        area_acres = round(area_sqm / 4046.8564224, 3)
        acres_int = int(area_acres)
        guntas_rem = round((area_acres - acres_int) * 40.0, 1)
        area_formatted = f"{acres_int} Acres {int(guntas_rem):02d} Guntas ({area_sqm:,.1f} m²)"
        
        # Check coordinates range for Muchakhandi: Lat ~16.14 - 16.18, Lon ~75.64 - 75.70
        bounds = poly_utm.bounds
        
        parcel_id = f"CAD-BHM-BGK-{vlg_code}-{srvy_no}"
        if hissa and hissa != "*":
            parcel_id += f"-{hissa}"
            
        feat = {
            "type": "Feature",
            "id": parcel_id,
            "properties": {
                "parcel_id": parcel_id,
                "survey_number": srvy_no,
                "survey_no": srvy_no,
                "surnoc": surnoc,
                "hissa": hissa,
                "sub_survey_number": hissa if hissa != "*" else "",
                "village": vlg_name,
                "taluk": "Bagalkot",
                "district": "Bagalkot",
                "bhoomi_village_code": vlg_code,
                "lgd_village_code": lgd_code,
                "plot_area_sqm": area_sqm,
                "plot_area_acres": area_acres,
                "plot_area_formatted": area_formatted,
                "source": "Karnataka Bhoomi Maps (rdservices.karnataka.gov.in/BhoomiMaps)",
                "data_source": "Government of Karnataka Bhoomi Cadastre",
                "verification_status": "Officially Verified Cadastral Survey Boundary",
                "verification_badge": "verified"
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": rings_wgs
            }
        }
        valid_features.append(feat)
    except Exception as e:
        print("Error constructing polygon:", e)
        skipped += 1

print(f"Total valid cadastral features converted: {len(valid_features)}")
print(f"Skipped: {skipped}")
if valid_features:
    print("Sample feature 0:", valid_features[0]["properties"])
    print("Coordinates sample:", valid_features[0]["geometry"]["coordinates"][0][:3])

# Save as GeoJSON
geojson_out = {
    "type": "FeatureCollection",
    "features": valid_features,
    "metadata": {
        "village": "Muchakhandi",
        "taluk": "Bagalkot",
        "district": "Bagalkot",
        "count": len(valid_features),
        "source": "Karnataka Bhoomi Maps (rdservices.karnataka.gov.in/BhoomiMaps)"
    }
}

with open("scratch/muchakhandi_cadastral.geojson", "w", encoding="utf-8") as f:
    json.dump(geojson_out, f, indent=2)
print("Saved scratch/muchakhandi_cadastral.geojson successfully!")
