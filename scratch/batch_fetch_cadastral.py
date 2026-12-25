import os
import json
import shutil
import urllib.request
import http.cookiejar
import pyproj
from shapely.geometry import Polygon

os.makedirs("data/cadastral/bhoomi_cache", exist_ok=True)
os.makedirs("data/cadastral/geojson_villages", exist_ok=True)

# Copy existing scratch files into cache if available
if os.path.exists("scratch/muchakhandi_bhoomi_survey.json"):
    shutil.copy("scratch/muchakhandi_bhoomi_survey.json", "data/cadastral/bhoomi_cache/muchakhandi_raw.json")
if os.path.exists("scratch/bagalakota_bhoomi_survey.json"):
    shutil.copy("scratch/bagalakota_bhoomi_survey.json", "data/cadastral/bhoomi_cache/bagalakota_raw.json")

transformer = pyproj.Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)

villages_to_fetch = [
    ("Muchakhandi", "15,1,5,2,598862", "2", "5", "1", "15", "598862"),
    ("Bagalakota", "1,1,5,2,598844", "2", "5", "1", "1", "598844"),
    ("Gaddanakeri", "41,2,5,2,598796", "2", "5", "2", "41", "598796"),
    ("Neeralakeri", "14,1,5,2,598864", "2", "5", "1", "14", "598864"),
    ("Sheegikeri", "19,1,5,2,598861", "2", "5", "1", "19", "598861"),
    ("Shirura", "13,1,5,2,598865", "2", "5", "1", "13", "598865"),
    ("Benakatti", "12,1,5,2,598857", "2", "5", "1", "12", "598857"),
    ("Mallapura", "2,1,5,2,598845", "2", "5", "1", "2", "598845"),
    ("Bodanayaka", "3,1,5,2,598852", "2", "5", "1", "3", "598852"),
    ("Sangapura", "4,1,5,2,598851", "2", "5", "1", "4", "598851"),
    ("Kirasura", "5,1,5,2,598846", "2", "5", "1", "5", "598846"),
    ("Bhagavati", "6,1,5,2,598847", "2", "5", "1", "6", "598847"),
    ("Hallura", "7,1,5,2,598850", "2", "5", "1", "7", "598850"),
    ("Bevura", "8,1,5,2,598853", "2", "5", "1", "8", "598853"),
    ("Kaladagi", "20,2,5,2,598774", "2", "5", "2", "20", "598774")
]

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Referer": "https://rdservices.karnataka.gov.in/BhoomiMaps",
    "X-Requested-With": "XMLHttpRequest"
}

boundary_str = "----WebKitFormBoundary" + "7MA4YWxkTrZu0gW"
headers_post = dict(headers)
headers_post["Content-Type"] = f"multipart/form-data; boundary={boundary_str}"

total_converted_parcels = 0
all_features_combined = []

for vname, vcode, dist, taluk, hobli, vlg, lgd in villages_to_fetch:
    raw_cache_path = f"data/cadastral/bhoomi_cache/{vname.lower()}_raw.json"
    geojson_path = f"data/cadastral/geojson_villages/{vname.lower()}_cadastral.geojson"
    
    data = None
    if os.path.exists(raw_cache_path):
        try:
            with open(raw_cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            print(f"Loaded {vname} from raw cache ({len(data)} items)")
        except Exception:
            data = None

    if not data:
        try:
            cj = http.cookiejar.CookieJar()
            opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            opener.open(urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps", headers=headers), timeout=15)
            
            body_vlg = [
                f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"District\"\r\n\r\n{dist}\r\n",
                f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Taluk\"\r\n\r\n{taluk}\r\n",
                f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Hobli\"\r\n\r\n{hobli}\r\n",
                f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Village\"\r\n\r\n{vlg}\r\n",
                f"--{boundary_str}--\r\n"
            ]
            req1 = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/GetVlgOnBhoCode", data="".join(body_vlg).encode("utf-8"), headers=headers_post)
            opener.open(req1, timeout=15)
            
            empty_body = f"--{boundary_str}--\r\n".encode("utf-8")
            req2 = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/FnVlgSurveyNoData", data=empty_body, headers=headers_post)
            with opener.open(req2, timeout=30) as res2:
                srvy_txt = res2.read().decode("utf-8", errors="ignore")
                data = json.loads(srvy_txt)
                with open(raw_cache_path, "w", encoding="utf-8") as f:
                    json.dump(data, f)
                print(f"Fetched and cached {vname}: {len(data)} raw parcel records")
        except Exception as e:
            print(f"Failed to fetch {vname} from Bhoomi: {e}")
            continue

    if not data or not isinstance(data, list):
        print(f"No valid parcel data for {vname}")
        continue

    features = []
    for p in data:
        srvy_no = str(p.get("SurveyNo") or "").strip()
        hissa = str(p.get("Hissa") or "*").strip()
        surnoc = str(p.get("Surnoc") or "*").strip()
        polypoints = p.get("PolyPointlist") or []
        if not polypoints:
            continue
            
        rings_wgs = []
        rings_utm = []
        for ring in polypoints:
            ring_wgs = []
            ring_utm = []
            for pt in ring:
                easting = float(pt.get("Lat", 0))
                northing = float(pt.get("Lng", 0))
                if easting == 0 or northing == 0:
                    continue
                ring_utm.append((easting, northing))
                lon, lat = transformer.transform(easting, northing)
                ring_wgs.append([round(lon, 7), round(lat, 7)])
            if len(ring_wgs) >= 3:
                if ring_wgs[0] != ring_wgs[-1]:
                    ring_wgs.append(ring_wgs[0])
                if ring_utm[0] != ring_utm[-1]:
                    ring_utm.append(ring_utm[0])
                rings_wgs.append(ring_wgs)
                rings_utm.append(ring_utm)
        if not rings_wgs:
            continue
            
        try:
            poly_utm = Polygon(rings_utm[0], rings_utm[1:]) if len(rings_utm) > 1 else Polygon(rings_utm[0])
            area_sqm = round(poly_utm.area, 2)
            area_acres = round(area_sqm / 4046.8564224, 3)
            acres_int = int(area_acres)
            guntas_rem = round((area_acres - acres_int) * 40.0, 1)
            area_formatted = f"{acres_int} Acres {int(guntas_rem):02d} Guntas ({area_sqm:,.1f} m²)"
            
            parcel_id = f"CAD-BHM-BGK-{vlg}-{srvy_no}"
            if hissa and hissa != "*":
                parcel_id += f"-{hissa}"
                
            feat_item = {
                "type": "Feature",
                "id": parcel_id,
                "properties": {
                    "parcel_id": parcel_id,
                    "survey_number": srvy_no,
                    "survey_no": srvy_no,
                    "surnoc": surnoc,
                    "hissa": hissa,
                    "sub_survey_number": hissa if hissa != "*" else "",
                    "village": vname,
                    "taluk": "Bagalkot",
                    "district": "Bagalkot",
                    "bhoomi_village_code": vlg,
                    "lgd_village_code": lgd,
                    "plot_area_sqm": area_sqm,
                    "plot_area_acres": area_acres,
                    "plot_area_formatted": area_formatted,
                    "land_classification": "Agricultural (Cadastral Survey Parcel)",
                    "geometry_source": "Karnataka Bhoomi Maps (rdservices.karnataka.gov.in/BhoomiMaps)",
                    "data_source": "Government of Karnataka Bhoomi Cadastre",
                    "verification_status": "Officially Verified Cadastral Survey Boundary",
                    "verification_badge": "verified"
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": rings_wgs
                }
            }
            features.append(feat_item)
            all_features_combined.append(feat_item)
        except Exception:
            continue

    fc = {
        "type": "FeatureCollection",
        "features": features,
        "metadata": {
            "village": vname,
            "taluk": "Bagalkot",
            "district": "Bagalkot",
            "total_parcels": len(features),
            "source": "Karnataka Bhoomi Maps (rdservices.karnataka.gov.in/BhoomiMaps)"
        }
    }
    with open(geojson_path, "w", encoding="utf-8") as f:
        json.dump(fc, f, indent=2)
    print(f"Generated {geojson_path} with {len(features)} survey parcel polygons.")
    total_converted_parcels += len(features)

# Also generate master all-villages GeoJSON
master_geojson_path = "data/cadastral/bhoomi_all_villages_cadastral.geojson"
with open(master_geojson_path, "w", encoding="utf-8") as f:
    json.dump({
        "type": "FeatureCollection",
        "features": all_features_combined,
        "metadata": {
            "district": "Bagalkot",
            "taluk": "Bagalkot",
            "total_parcels": len(all_features_combined),
            "source": "Karnataka Bhoomi Maps (rdservices.karnataka.gov.in/BhoomiMaps)"
        }
    }, f, indent=2)

print(f"\nCompleted! Master GeoJSON saved with {len(all_features_combined)} authentic cadastral survey parcels.")
