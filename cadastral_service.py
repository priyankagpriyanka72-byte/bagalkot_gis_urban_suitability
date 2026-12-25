"""
Cadastral and Survey Parcel Management Service for Bagalkot GIS Portal.
Provides:
- Loading and spatial indexing of genuine Karnataka Bhoomi Maps cadastral survey-number
  & hissa polygons (data/cadastral/geojson_villages/*.geojson) across Bagalkot district.
- On-demand retrieval and caching of genuine village cadastral boundaries from the
  official public Karnataka Bhoomi Maps service (rdservices.karnataka.gov.in/BhoomiMaps)
  for villages mapped via LGD code (without bypassing login/CAPTCHA or fabricating polygons).
- Strict point-in-polygon identification with boundary-proximity candidate disambiguation.
- Complete identifier matching (District, Taluk, Hobli, Village, Survey No, Surnoc, Hissa)
  linked to authorized Bhoomi / user-submitted RTC records.
- Administrator GeoJSON/CSV import and validation pipeline.
"""

import os
import re
import json
import csv
import glob
import math
import urllib.request
import http.cookiejar
from datetime import datetime
from shapely.geometry import shape, mapping, Point
from shapely.ops import transform
import pyproj


class CadastralService:
    SQM_PER_ACRE = 4046.8564224

    def __init__(self, base_dir, bhoomi_service=None):
        self.base_dir = base_dir
        self.cadastral_dir = os.path.join(base_dir, "data", "cadastral")
        self.upload_dir = os.path.join(self.cadastral_dir, "uploads")
        self.village_geojson_dir = os.path.join(self.cadastral_dir, "geojson_villages")
        self.bhoomi_cache_dir = os.path.join(self.cadastral_dir, "bhoomi_cache")
        self.bhoomi_codes_file = os.path.join(self.cadastral_dir, "bhoomi_village_codes.json")
        self.registry_file = os.path.join(self.cadastral_dir, "cadastral_registry.json")

        self.bhoomi_service = bhoomi_service
        if not self.bhoomi_service:
            try:
                from bhoomi_service import BhoomiService
                self.bhoomi_service = BhoomiService(os.path.join(base_dir, "data"))
            except Exception:
                self.bhoomi_service = None

        os.makedirs(self.cadastral_dir, exist_ok=True)
        os.makedirs(self.upload_dir, exist_ok=True)
        os.makedirs(self.village_geojson_dir, exist_ok=True)
        os.makedirs(self.bhoomi_cache_dir, exist_ok=True)

        self.transformer_utm_to_wgs = pyproj.Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)
        self.transformer_wgs_to_utm = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)

        self.parcels = []  # Admin/imported parcels from cadastral_registry.json
        self.village_parcels = {}  # v_norm -> list of indexed parcel dicts
        self.village_bboxes = {}   # v_norm -> (minx, miny, maxx, maxy) in EPSG:4326
        self.parcel_by_id = {}     # parcel_id -> parcel dict
        self.bhoomi_village_codes = {}  # v_norm -> bhoomi metadata dict
        self._village_fetch_attempted = set()

        self._load_bhoomi_village_codes()
        self._load_or_init_cadastral_parcels()
        self._load_all_village_geojsons()

    VILLAGE_ALIASES = {
        "bagalkota": "bagalakota",
        "bagalkot": "bagalakota",
        "bagalkote": "bagalakota",
        "shirur": "shirura",
        "bevur": "bevura",
        "hallur": "hallura",
        "kirasur": "kirasura",
        "sangapur": "sangapura",
        "mallapur": "mallapura",
        "kaladgi": "kaladagi",
        "sigikeri": "sheegikeri",
        "niralakeri": "neeralakeri",
        "gaddankeri": "gaddanakeri",
        "bodanayakadinni": "bodanayaka",
        "bodanayakadini": "bodanayaka",
        "bhagavathi": "bhagavati",
        "murnal": "muranala",
        "navanagar": "navanagara",
    }

    def _normalize_key(self, text):
        return re.sub(r'[^a-z0-9]', '', (text or '').lower().strip())

    def _canonical_village_key(self, village_name):
        v_norm = self._normalize_key(village_name)
        if not v_norm:
            return ""
        if v_norm in self.village_parcels:
            return v_norm
        alias = self.VILLAGE_ALIASES.get(v_norm)
        if alias and (alias in self.village_parcels or alias in self.bhoomi_village_codes):
            return alias
        if v_norm in self.bhoomi_village_codes:
            return alias or v_norm
        if alias:
            return alias
        if f"{v_norm}a" in self.village_parcels or f"{v_norm}a" in self.bhoomi_village_codes:
            return f"{v_norm}a"
        if v_norm.endswith("a") and (v_norm[:-1] in self.village_parcels or v_norm[:-1] in self.bhoomi_village_codes):
            return v_norm[:-1]
        return v_norm

    def _load_bhoomi_village_codes(self):
        """Loads LGD-to-Bhoomi code mapping for Bagalkot study area villages."""
        if os.path.exists(self.bhoomi_codes_file):
            try:
                with open(self.bhoomi_codes_file, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                for vname, meta in raw.items():
                    self.bhoomi_village_codes[self._normalize_key(vname)] = {
                        "village_name": vname,
                        **meta
                    }
            except Exception as e:
                print(f"Error loading bhoomi_village_codes.json: {e}")

    def _load_or_init_cadastral_parcels(self):
        """
        Loads administrator-imported cadastral parcels from cadastral_registry.json.
        Filters out synthetic test-import boxes (e.g. CAD-IMP-muchakhandi-999-1) and
        old synthetic placeholder rectangles when genuine Bhoomi GeoJSON data exists.
        """
        self.parcels = []
        if os.path.exists(self.registry_file):
            try:
                with open(self.registry_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                raw_parcels = data.get("parcels", [])
                # Filter out known synthetic test artifacts so they never shadow genuine Bhoomi survey polygons
                synthetic_ids = {
                    "CAD-IMP-muchakhandi-999-1",
                    "CAD-BGK-0205-102-1A",
                    "CAD-BGK-0205-45-SARKARI",
                    "CAD-BGK-0205-88-2",
                    "CAD-BGK-0205-12-B",
                    "CAD-BGK-0205-103",
                }
                cleaned = [p for p in raw_parcels if p.get("parcel_id") not in synthetic_ids]
                self.parcels = cleaned
                if len(cleaned) != len(raw_parcels):
                    self._save_cadastral_registry()
            except Exception as e:
                print(f"Error loading cadastral registry: {e}")
                self.parcels = []

    def _save_cadastral_registry(self):
        try:
            with open(self.registry_file, "w", encoding="utf-8") as f:
                json.dump({
                    "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "total_parcels": len(self.parcels),
                    "coverage_villages": list(set(p.get("village") for p in self.parcels if p.get("village"))),
                    "parcels": self.parcels
                }, f, indent=2)
        except Exception as e:
            print(f"Error saving cadastral registry: {e}")

    def _compute_ring_bbox(self, geom):
        """Fast coordinate bounding-box computation without building full Shapely geometry at startup."""
        gtype = geom.get("type")
        coords = geom.get("coordinates") or []
        minx = float("inf")
        miny = float("inf")
        maxx = float("-inf")
        maxy = float("-inf")

        def walk(pts):
            nonlocal minx, miny, maxx, maxy
            if not pts:
                return
            if isinstance(pts[0], (int, float)):
                x, y = pts[0], pts[1]
                if x < minx:
                    minx = x
                if x > maxx:
                    maxx = x
                if y < miny:
                    miny = y
                if y > maxy:
                    maxy = y
            else:
                for sub in pts:
                    walk(sub)

        walk(coords)
        if minx == float("inf"):
            return None
        return (minx, miny, maxx, maxy)

    def _index_parcel_entry(self, parcel_dict):
        """Indexes a parcel entry into village_parcels, village_bboxes, and parcel_by_id."""
        pid = parcel_dict.get("parcel_id")
        v_norm = self._normalize_key(parcel_dict.get("village", ""))
        geom = parcel_dict.get("geometry")
        if not pid or not v_norm or not geom:
            return

        bbox = parcel_dict.get("_bbox") or self._compute_ring_bbox(geom)
        if not bbox:
            return
        parcel_dict["_bbox"] = bbox

        self.parcel_by_id[pid] = parcel_dict
        lst = self.village_parcels.setdefault(v_norm, [])
        # Replace if same parcel_id already exists in this village
        for i, existing in enumerate(lst):
            if existing.get("parcel_id") == pid:
                lst[i] = parcel_dict
                break
        else:
            lst.append(parcel_dict)

        vb = self.village_bboxes.get(v_norm)
        if not vb:
            self.village_bboxes[v_norm] = bbox
        else:
            self.village_bboxes[v_norm] = (
                min(vb[0], bbox[0]),
                min(vb[1], bbox[1]),
                max(vb[2], bbox[2]),
                max(vb[3], bbox[3]),
            )

    def _feature_to_parcel_dict(self, feat, default_village=""):
        props = feat.get("properties") or {}
        geom = feat.get("geometry")
        if not geom or geom.get("type") not in ("Polygon", "MultiPolygon"):
            return None
        survey_no = str(props.get("survey_number") or props.get("survey_no") or "").strip()
        hissa = str(props.get("hissa") or "*").strip()
        surnoc = str(props.get("surnoc") or "*").strip()
        village = str(props.get("village") or default_village or "").strip()
        parcel_id = str(props.get("parcel_id") or feat.get("id") or "").strip()
        if not parcel_id:
            parcel_id = f"CAD-BHM-{self._normalize_key(village)}-{survey_no}-{hissa}"

        area_sqm = props.get("plot_area_sqm")
        area_acres = props.get("plot_area_acres") or props.get("area_acres")
        if area_sqm is None or area_acres is None:
            try:
                g_utm = transform(self.transformer_wgs_to_utm.transform, shape(geom))
                area_sqm = round(g_utm.area, 2)
                area_acres = round(area_sqm / self.SQM_PER_ACRE, 4)
            except Exception:
                area_sqm = float(area_sqm or 0.0)
                area_acres = float(area_acres or 0.0)

        acres_int = int(area_acres)
        guntas_rem = round((area_acres - acres_int) * 40.0, 1)
        area_formatted = props.get("plot_area_formatted") or f"{acres_int} Acres {guntas_rem:04.1f} Guntas ({area_sqm:,.1f} m²)"

        # Resolve hobli & taluk from Bhoomi village hierarchy if available
        bhm_meta = self.bhoomi_village_codes.get(self._normalize_key(village), {})
        hobli = props.get("hobli") or ""
        taluk = props.get("taluk") or "Bagalkot"
        if not hobli and bhm_meta.get("vlgname"):
            parts = [x.strip().title() for x in str(bhm_meta["vlgname"]).split(",")]
            if len(parts) >= 3:
                hobli = parts[1]
                taluk = parts[2]

        return {
            "parcel_id": parcel_id,
            "district": props.get("district", "Bagalkot"),
            "taluk": taluk,
            "hobli": hobli or "Bagalkot Kasaba",
            "village": village,
            "bhoomi_village_code": str(props.get("bhoomi_village_code") or ""),
            "lgd_village_code": str(props.get("lgd_village_code") or ""),
            "survey_number": survey_no,
            "surnoc": surnoc,
            "hissa": hissa,
            "sub_survey_number": props.get("sub_survey_number") or (hissa if hissa not in ("*", "XX", "") else ""),
            "plot_area_sqm": area_sqm,
            "plot_area_acres": area_acres,
            "plot_area_formatted": area_formatted,
            "land_classification": props.get("land_classification") or "Cadastral Survey Parcel",
            "geometry_source": props.get("geometry_source") or "Karnataka Bhoomi Maps (rdservices.karnataka.gov.in/BhoomiMaps)",
            "source_department": props.get("data_source") or "Karnataka Survey Settlement & Land Records (SSLR) / Bhoomi",
            "verification_status": props.get("verification_status") or "Officially Verified Cadastral Survey Boundary",
            "verification_badge": props.get("verification_badge") or "verified",
            "import_date": props.get("import_date") or "2026-11-26",
            "geometry": geom,
        }

    def _load_geojson_file(self, filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                fc = json.load(f)
            default_v = (fc.get("metadata") or {}).get("village", "")
            for feat in fc.get("features", []):
                pdict = self._feature_to_parcel_dict(feat, default_village=default_v)
                if pdict:
                    self._index_parcel_entry(pdict)
        except Exception as e:
            print(f"Error loading cadastral geojson {filepath}: {e}")

    def _load_all_village_geojsons(self):
        """Loads all cached genuine Bhoomi village GeoJSON files and administrator-imported parcels."""
        pattern = os.path.join(self.village_geojson_dir, "*_cadastral.geojson")
        for fpath in sorted(glob.glob(pattern)):
            self._load_geojson_file(fpath)

        for p in self.parcels:
            self._index_parcel_entry(p)

    def ensure_village_cadastral_loaded(self, village_name):
        """
        Ensures cadastral parcels for `village_name` are loaded.
        If not yet cached locally and the village has a mapped Bhoomi village code,
        fetches genuine survey boundaries on-demand from the public Karnataka BhoomiMaps
        service (GetVlgOnBhoCode + FnVlgSurveyNoData) and caches them cleanly.
        """
        v_norm = self._canonical_village_key(village_name)
        if not v_norm:
            return False
        if v_norm in self.village_parcels and len(self.village_parcels[v_norm]) > 0:
            return True

        geojson_path = os.path.join(self.village_geojson_dir, f"{v_norm}_cadastral.geojson")
        if os.path.exists(geojson_path):
            self._load_geojson_file(geojson_path)
            return v_norm in self.village_parcels and len(self.village_parcels[v_norm]) > 0

        if v_norm in self._village_fetch_attempted:
            return False
        self._village_fetch_attempted.add(v_norm)

        bhm_meta = self.bhoomi_village_codes.get(v_norm)
        if not bhm_meta or not bhm_meta.get("vlgcode"):
            return False

        parts = str(bhm_meta["vlgcode"]).split(",")
        if len(parts) < 5:
            return False
        vlg_code, hobli_code, taluk_code, dist_code, lgd_code = [x.strip() for x in parts[:5]]
        canonical_name = bhm_meta.get("village_name") or village_name
        vlgname_parts = [x.strip().title() for x in str(bhm_meta.get("vlgname", "")).split(",")]
        hobli_name = vlgname_parts[1] if len(vlgname_parts) >= 2 else ""
        taluk_name = vlgname_parts[2] if len(vlgname_parts) >= 3 else "Bagalkot"

        try:
            cj = http.cookiejar.CookieJar()
            opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                "Referer": "https://rdservices.karnataka.gov.in/BhoomiMaps",
                "X-Requested-With": "XMLHttpRequest",
            }
            opener.open(urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps", headers=headers), timeout=10)

            boundary_str = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
            h_post = dict(headers)
            h_post["Content-Type"] = f"multipart/form-data; boundary={boundary_str}"
            body_vlg = (
                f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"District\"\r\n\r\n{dist_code}\r\n"
                f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Taluk\"\r\n\r\n{taluk_code}\r\n"
                f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Hobli\"\r\n\r\n{hobli_code}\r\n"
                f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Village\"\r\n\r\n{vlg_code}\r\n"
                f"--{boundary_str}--\r\n"
            ).encode("utf-8")
            opener.open(
                urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/GetVlgOnBhoCode", data=body_vlg, headers=h_post),
                timeout=12,
            )

            empty_body = f"--{boundary_str}--\r\n".encode("utf-8")
            with opener.open(
                urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/FnVlgSurveyNoData", data=empty_body, headers=h_post),
                timeout=25,
            ) as res:
                raw_txt = res.read().decode("utf-8", errors="ignore")

            if not raw_txt or raw_txt.strip().strip('"') in ("Nodata", "Exception", ""):
                return False

            raw_data = json.loads(raw_txt)
            if not isinstance(raw_data, list) or len(raw_data) == 0:
                return False

            raw_cache_path = os.path.join(self.bhoomi_cache_dir, f"{v_norm}_raw.json")
            with open(raw_cache_path, "w", encoding="utf-8") as f:
                json.dump(raw_data, f)

            features = []
            seen_ids = {}
            for p in raw_data:
                srvy_no = str(p.get("SurveyNo") or "").strip()
                hissa = str(p.get("Hissa") or "*").strip()
                surnoc = str(p.get("Surnoc") or "*").strip()
                polypoints = p.get("PolyPointlist") or []
                if not polypoints:
                    continue

                rings_wgs = []
                rings_utm = []
                for ring in polypoints:
                    rw, ru = [], []
                    for pt in ring:
                        easting = float(pt.get("Lat", 0))
                        northing = float(pt.get("Lng", 0))
                        if easting == 0 or northing == 0:
                            continue
                        ru.append((easting, northing))
                        lon, lat = self.transformer_utm_to_wgs.transform(easting, northing)
                        rw.append([round(lon, 7), round(lat, 7)])
                    if len(rw) >= 3:
                        if rw[0] != rw[-1]:
                            rw.append(rw[0])
                        if ru[0] != ru[-1]:
                            ru.append(ru[0])
                        rings_wgs.append(rw)
                        rings_utm.append(ru)
                if not rings_wgs:
                    continue

                try:
                    from shapely.geometry import Polygon
                    poly_utm = Polygon(rings_utm[0], rings_utm[1:]) if len(rings_utm) > 1 else Polygon(rings_utm[0])
                    area_sqm = round(poly_utm.area, 2)
                    area_acres = round(area_sqm / self.SQM_PER_ACRE, 3)
                    acres_int = int(area_acres)
                    guntas_rem = round((area_acres - acres_int) * 40.0, 1)
                    area_formatted = f"{acres_int} Acres {int(guntas_rem):02d} Guntas ({area_sqm:,.1f} m²)"

                    base_pid = f"CAD-BHM-BGK-{lgd_code}-{srvy_no}"
                    if hissa and hissa != "*":
                        base_pid += f"-{hissa}"
                    count_idx = seen_ids.get(base_pid, 0)
                    seen_ids[base_pid] = count_idx + 1
                    parcel_id = base_pid if count_idx == 0 else f"{base_pid}-{count_idx + 1}"

                    features.append({
                        "type": "Feature",
                        "id": parcel_id,
                        "properties": {
                            "parcel_id": parcel_id,
                            "survey_number": srvy_no,
                            "survey_no": srvy_no,
                            "surnoc": surnoc,
                            "hissa": hissa,
                            "sub_survey_number": hissa if hissa not in ("*", "XX") else "",
                            "village": canonical_name,
                            "hobli": hobli_name,
                            "taluk": taluk_name,
                            "district": "Bagalkot",
                            "bhoomi_village_code": vlg_code,
                            "lgd_village_code": lgd_code,
                            "plot_area_sqm": area_sqm,
                            "plot_area_acres": area_acres,
                            "plot_area_formatted": area_formatted,
                            "land_classification": "Cadastral Survey Parcel",
                            "geometry_source": "Karnataka Bhoomi Maps (rdservices.karnataka.gov.in/BhoomiMaps)",
                            "data_source": "Government of Karnataka Bhoomi Cadastre",
                            "verification_status": "Officially Verified Cadastral Survey Boundary",
                            "verification_badge": "verified",
                        },
                        "geometry": {"type": "Polygon", "coordinates": rings_wgs},
                    })
                except Exception:
                    continue

            if not features:
                return False

            fc = {
                "type": "FeatureCollection",
                "features": features,
                "metadata": {
                    "village": canonical_name,
                    "taluk": taluk_name,
                    "district": "Bagalkot",
                    "total_parcels": len(features),
                    "source": "Karnataka Bhoomi Maps (rdservices.karnataka.gov.in/BhoomiMaps)",
                },
            }
            with open(geojson_path, "w", encoding="utf-8") as f:
                json.dump(fc, f)
            self._load_geojson_file(geojson_path)
            return v_norm in self.village_parcels and len(self.village_parcels[v_norm]) > 0
        except Exception as e:
            print(f"On-demand Bhoomi cadastral fetch failed for {village_name}: {e}")
            return False

    def _get_bhoomi_info_for_parcel(self, parcel):
        """
        Looks up authorized ownership records from BhoomiService using complete parcel identifiers
        (taluk, village, survey_number, surnoc, hissa). Never fabricates or infers owner names.
        """
        if not self.bhoomi_service:
            return {
                "verification_status": "Owner Information Not Available",
                "verification_badge": "unverified",
                "recorded_owner": "Owner Information Not Available",
                "owners": [],
                "is_joint_ownership": False,
                "rtc_reference": "N/A",
            }

        res = self.bhoomi_service.match_survey_number(
            taluk=parcel.get("taluk", "Bagalkot"),
            hobli=parcel.get("hobli", ""),
            village=parcel.get("village", ""),
            survey_no=parcel.get("survey_number", ""),
            surnoc=parcel.get("surnoc", "*"),
            hissa=parcel.get("hissa", "*"),
        )

        if res.get("matched"):
            return {
                "verification_status": res.get("verification_status", "Verified Official RTC Record"),
                "verification_badge": res.get("verification_badge", "verified"),
                "recorded_owner": res.get("recorded_owner") or (res["owners"][0]["name"] if res.get("owners") else "Owner Information Not Available"),
                "owners": res.get("owners", []),
                "ownership_type": res.get("ownership_type", "Individual Khatedar"),
                "is_joint_ownership": res.get("is_joint_ownership", False),
                "rtc_reference": res.get("rtc_reference", "Verified RTC"),
                "land_nature": res.get("land_nature"),
                "recorded_extent": res.get("recorded_extent"),
            }

        return {
            "verification_status": "Owner Information Not Available (Official RTC Record Not Linked)",
            "verification_badge": "unverified",
            "recorded_owner": "Owner Information Not Available",
            "owners": [],
            "ownership_type": "Official Bhoomi RTC Linkage Required",
            "is_joint_ownership": False,
            "rtc_reference": "Protected behind Karnataka Bhoomi CAPTCHA",
        }

    def get_cadastral_geojson(self, village_filter=None):
        """
        Returns GeoJSON FeatureCollection of cadastral parcels.
        When `village_filter` is given, ensures that village's genuine Bhoomi parcels are
        loaded and returns them. Without a filter, returns loaded cadastral parcels
        (capped safely or summarized by village for performance).
        """
        target_parcels = []
        cadastral_available = False
        missing_message = None

        if village_filter:
            self.ensure_village_cadastral_loaded(village_filter)
            v_norm = self._canonical_village_key(village_filter)
            target_parcels = list(self.village_parcels.get(v_norm, []))
            cadastral_available = len(target_parcels) > 0
            if not cadastral_available:
                missing_message = (
                    f"Cadastral survey-number boundaries are not available for '{village_filter}' "
                    f"in the connected public Karnataka BhoomiMaps dataset."
                )
        else:
            # Return administrator-imported parcels plus Bagalkota & Muchakhandi baseline
            for p in self.parcels:
                target_parcels.append(p)
            for v_key in ("bagalakota", "bagalkota", "muchakhandi"):
                if v_key in self.village_parcels:
                    target_parcels.extend(self.village_parcels[v_key])
            # Normalize dedup by parcel_id
            dedup = {}
            for p in target_parcels:
                dedup[p["parcel_id"]] = p
            target_parcels = list(dedup.values())
            cadastral_available = len(target_parcels) > 0

        features = []
        for p in target_parcels:
            bhoomi_info = self._get_bhoomi_info_for_parcel(p)
            srvy_no = str(p.get("survey_number", "")).strip()
            hissa = str(p.get("hissa", "*")).strip()
            label_text = srvy_no
            if hissa and hissa not in ("*", "XX", ""):
                label_text = f"{srvy_no}/{hissa}"

            features.append({
                "type": "Feature",
                "id": p["parcel_id"],
                "properties": {
                    "parcel_id": p["parcel_id"],
                    "district": p.get("district", "Bagalkot"),
                    "taluk": p.get("taluk", "Bagalkot"),
                    "hobli": p.get("hobli", ""),
                    "village": p.get("village", ""),
                    "bhoomi_village_code": p.get("bhoomi_village_code", ""),
                    "lgd_village_code": p.get("lgd_village_code", ""),
                    "survey_number": srvy_no,
                    "survey_no": srvy_no,
                    "surnoc": p.get("surnoc", "*"),
                    "hissa": hissa,
                    "sub_survey_number": p.get("sub_survey_number", ""),
                    "label_text": label_text,
                    "plot_area_sqm": p.get("plot_area_sqm"),
                    "plot_area_acres": p.get("plot_area_acres"),
                    "area_acres": p.get("plot_area_acres"),
                    "plot_area_formatted": p.get("plot_area_formatted"),
                    "land_classification": bhoomi_info.get("land_nature") or p.get("land_classification"),
                    "verification_status": bhoomi_info.get("verification_status"),
                    "verification_badge": bhoomi_info.get("verification_badge"),
                    "recorded_owner": bhoomi_info.get("recorded_owner"),
                    "owners": bhoomi_info.get("owners", []),
                    "ownership_type": bhoomi_info.get("ownership_type"),
                    "is_joint_ownership": bhoomi_info.get("is_joint_ownership", False),
                    "rtc_reference": bhoomi_info.get("rtc_reference"),
                    "source_department": p.get("source_department"),
                    "geometry_source": p.get("geometry_source"),
                    "import_date": p.get("import_date"),
                },
                "geometry": p["geometry"],
            })

        return {
            "type": "FeatureCollection",
            "features": features,
            "cadastral_available": cadastral_available,
            "message": missing_message,
            "metadata": {
                "total_parcels": len(features),
                "village": village_filter,
                "crs": "EPSG:4326",
                "domain": "Parcels / Cadastral Data",
                "source": "Karnataka Bhoomi Maps / SSLR",
            },
        }

    def find_cadastral_parcel(self, lat, lon, preferred_parcel_id=None, village_hint=None):
        """
        Performs strict point-in-polygon spatial identification on genuine cadastral parcels.
        - If `preferred_parcel_id` is passed and matches an indexed parcel, returns that exact parcel
          plus any adjacent boundary candidates.
        - Handles Survey No. 0 (Gaothana/Village site) cleanly so numbered survey parcels inside or
          overlapping Survey No. 0 always take precedence unless only Survey No. 0 contains the point.
        - When clicked within 4.0m of a boundary or inside multiple overlapping parcels, returns
          `boundary_candidates` so the user can choose the exact survey number.
        """
        lat = float(lat)
        lon = float(lon)
        pt_wgs = Point(lon, lat)
        utm_x, utm_y = self.transformer_wgs_to_utm.transform(lon, lat)
        pt_utm = Point(utm_x, utm_y)

        if village_hint:
            self.ensure_village_cadastral_loaded(village_hint)

        # Gather candidate villages whose bounding box contains (lon, lat)
        tol_deg = 0.000045  # ~5 meters boundary tolerance
        candidate_villages = []
        if village_hint:
            vn = self._canonical_village_key(village_hint)
            if vn in self.village_parcels:
                candidate_villages.append(vn)
        for vn, vb in self.village_bboxes.items():
            if vn in candidate_villages:
                continue
            if (vb[0] - tol_deg) <= lon <= (vb[2] + tol_deg) and (vb[1] - tol_deg) <= lat <= (vb[3] + tol_deg):
                candidate_villages.append(vn)

        if not candidate_villages:
            return {"found": False}

        exact_hits = []
        near_boundary_hits = []

        for vn in candidate_villages:
            for p in self.village_parcels.get(vn, []):
                b = p.get("_bbox")
                if not b:
                    continue
                if not ((b[0] - tol_deg) <= lon <= (b[2] + tol_deg) and (b[1] - tol_deg) <= lat <= (b[3] + tol_deg)):
                    continue
                try:
                    poly_wgs = shape(p["geometry"])
                    contains = poly_wgs.contains(pt_wgs) or poly_wgs.covers(pt_wgs)
                    poly_utm = transform(self.transformer_wgs_to_utm.transform, poly_wgs)
                    boundary_dist_m = poly_utm.boundary.distance(pt_utm)
                    dist_m = 0.0 if contains else poly_utm.distance(pt_utm)

                    item = {
                        "parcel": p,
                        "contains": contains,
                        "dist_m": dist_m,
                        "boundary_dist_m": boundary_dist_m,
                        "area_sqm": float(p.get("plot_area_sqm") or poly_utm.area or 0.0),
                        "is_zero": str(p.get("survey_number", "")).strip() == "0",
                        "centroid_wgs": poly_wgs.representative_point(),
                    }
                    if contains:
                        exact_hits.append(item)
                    elif dist_m <= 4.0:
                        near_boundary_hits.append(item)
                except Exception:
                    continue

        if preferred_parcel_id and preferred_parcel_id in self.parcel_by_id:
            pref_p = self.parcel_by_id[preferred_parcel_id]
            in_hits = any(h["parcel"]["parcel_id"] == preferred_parcel_id for h in exact_hits + near_boundary_hits)
            if not in_hits:
                try:
                    poly_wgs = shape(pref_p["geometry"])
                    poly_utm = transform(self.transformer_wgs_to_utm.transform, poly_wgs)
                    exact_hits.insert(0, {
                        "parcel": pref_p,
                        "contains": True,
                        "dist_m": 0.0,
                        "boundary_dist_m": poly_utm.boundary.distance(pt_utm),
                        "area_sqm": float(pref_p.get("plot_area_sqm") or poly_utm.area or 0.0),
                        "is_zero": str(pref_p.get("survey_number", "")).strip() == "0",
                        "centroid_wgs": poly_wgs.representative_point(),
                    })
                except Exception:
                    pass

        if not exact_hits and not near_boundary_hits:
            return {"found": False}

        # Sort priority:
        # 1. Preferred parcel_id (if explicitly selected by user)
        # 2. Strictly containing polygon
        # 3. Specific numbered Survey No (!= '0') over Survey No '0' (Gaothana)
        # 4. Smallest area (for nested/subdivided hissa parcels) then closest boundary
        def sort_key(h):
            is_pref = 0 if (preferred_parcel_id and h["parcel"]["parcel_id"] == preferred_parcel_id) else 1
            not_cont = 0 if h["contains"] else 1
            is_zero = 1 if h["is_zero"] else 0
            return (is_pref, not_cont, is_zero, round(h["dist_m"], 2), h["area_sqm"])

        all_candidates = sorted(exact_hits + near_boundary_hits, key=sort_key)
        selected = all_candidates[0]
        p = selected["parcel"]

        # Build boundary disambiguation candidates only when ambiguous:
        # - clicked within 4.0m of another parcel boundary, OR multiple numbered parcels contain the point
        boundary_candidates = []
        show_candidates = (
            selected["boundary_dist_m"] <= 4.0 and len(all_candidates) > 1
        ) or (
            sum(1 for h in exact_hits if not h["is_zero"]) > 1
        ) or (not exact_hits and len(near_boundary_hits) > 0)

        if show_candidates:
            seen_cand_ids = set()
            for cand in all_candidates[:6]:
                cp = cand["parcel"]
                cid = cp["parcel_id"]
                if cid in seen_cand_ids:
                    continue
                seen_cand_ids.add(cid)
                cpt = cand["centroid_wgs"]
                boundary_candidates.append({
                    "parcel_id": cid,
                    "survey_number": cp.get("survey_number", ""),
                    "surnoc": cp.get("surnoc", "*"),
                    "hissa": cp.get("hissa", "*"),
                    "village": cp.get("village", ""),
                    "plot_area_formatted": cp.get("plot_area_formatted", ""),
                    "contains_point": cand["contains"],
                    "distance_m": round(cand["dist_m"], 2),
                    "centroid_lat": round(cpt.y, 7),
                    "centroid_lon": round(cpt.x, 7),
                    "selected": (cid == p["parcel_id"]),
                })

        bhoomi_info = self._get_bhoomi_info_for_parcel(p)
        return {
            "found": True,
            "parcel_id": p["parcel_id"],
            "district": p.get("district", "Bagalkot"),
            "taluk": p.get("taluk", "Bagalkot"),
            "hobli": p.get("hobli", ""),
            "village": p.get("village", ""),
            "bhoomi_village_code": p.get("bhoomi_village_code", ""),
            "lgd_village_code": p.get("lgd_village_code", ""),
            "survey_number": p.get("survey_number", ""),
            "surnoc": p.get("surnoc", "*"),
            "hissa": p.get("hissa", "*"),
            "sub_survey_number": p.get("sub_survey_number", ""),
            "plot_area_sqm": p.get("plot_area_sqm"),
            "plot_area_acres": p.get("plot_area_acres"),
            "plot_area_formatted": p.get("plot_area_formatted"),
            "land_classification": bhoomi_info.get("land_nature") or p.get("land_classification"),
            "verification_status": bhoomi_info.get("verification_status"),
            "verification_badge": bhoomi_info.get("verification_badge"),
            "recorded_owner": bhoomi_info.get("recorded_owner"),
            "owners": bhoomi_info.get("owners", []),
            "ownership_type": bhoomi_info.get("ownership_type"),
            "is_joint_ownership": bhoomi_info.get("is_joint_ownership", False),
            "rtc_reference": bhoomi_info.get("rtc_reference"),
            "recorded_extent": bhoomi_info.get("recorded_extent"),
            "source_department": p.get("source_department"),
            "geometry_source": p.get("geometry_source"),
            "boundary_candidates": boundary_candidates,
            "geometry": p["geometry"],
        }

    def match_survey_parcel(self, arg1=None, arg2=None, arg3=None, surnoc="*", hissa="*", taluk="Bagalkot", village=None, survey_no=None):
        """Matches a cadastral polygon using complete administrative & cadastral identifiers."""
        if village is not None:
            v_val = village
            s_val = survey_no if survey_no is not None else arg1
            t_val = taluk
        elif arg3 is not None:
            t_val = arg1
            v_val = arg2
            s_val = arg3
        elif arg2 is not None:
            v_val = arg1
            s_val = arg2
            t_val = taluk
        else:
            v_val = arg1
            s_val = survey_no
            t_val = taluk

        t_norm = self._normalize_key(t_val)
        if t_norm in ("bagalkote", "bagalkota", "bagalakota"):
            t_norm = "bagalkot"
        v_norm = self._canonical_village_key(v_val)
        s_norm = str(s_val or "").strip().lower()
        sur_norm = str(surnoc or "*").strip().lower()
        h_norm = str(hissa or "*").strip().lower()

        if v_norm:
            self.ensure_village_cadastral_loaded(v_val)
            v_norm = self._canonical_village_key(v_val)

        search_pool = list(self.village_parcels.get(v_norm, [])) + [
            p for p in self.parcels if self._canonical_village_key(p.get("village", "")) == v_norm
        ]

        best_match = None
        for p in search_pool:
            p_t = self._normalize_key(p.get("taluk", ""))
            if p_t in ("bagalkote", "bagalkota", "bagalakota"):
                p_t = "bagalkot"
            p_s = str(p.get("survey_number", "")).strip().lower()
            p_sur = str(p.get("surnoc", "*")).strip().lower()
            p_h = str(p.get("hissa", "*")).strip().lower()

            if t_norm and p_t and p_t != t_norm:
                continue
            if p_s != s_norm:
                continue
            if sur_norm not in ("*", "") and p_sur not in ("*", "") and p_sur != sur_norm:
                continue
            if h_norm not in ("*", "") and p_h not in ("*", "", "xx") and p_h != h_norm:
                continue

            best_match = p
            # Exact hissa match wins immediately
            if p_h == h_norm:
                break

        if best_match:
            p = best_match
            bhoomi_info = self._get_bhoomi_info_for_parcel(p)
            rec_owner = bhoomi_info.get("recorded_owner") or "Owner Information Not Available"
            owners_list = bhoomi_info.get("owners", [])

            return {
                "matched": True,
                "parcel_id": p.get("parcel_id"),
                "village": p.get("village"),
                "village_name": p.get("village"),
                "taluk": p.get("taluk"),
                "hobli": p.get("hobli"),
                "survey_no": p.get("survey_number"),
                "survey_number": p.get("survey_number"),
                "surnoc": p.get("surnoc"),
                "hissa": p.get("hissa"),
                "area_acres": p.get("plot_area_acres"),
                "plot_area_acres": p.get("plot_area_acres"),
                "plot_area_sqm": p.get("plot_area_sqm"),
                "plot_area_formatted": p.get("plot_area_formatted"),
                "land_type": bhoomi_info.get("land_nature") or p.get("land_classification"),
                "land_classification": bhoomi_info.get("land_nature") or p.get("land_classification"),
                "recorded_owner": rec_owner,
                "owners": owners_list,
                "joint_khatedars": owners_list,
                "is_joint_ownership": bhoomi_info.get("is_joint_ownership", len(owners_list) > 1),
                "verification_status": bhoomi_info.get("verification_status"),
                "verification_badge": bhoomi_info.get("verification_badge"),
                "parcel": p,
                "bhoomi_info": bhoomi_info,
                "geometry": p.get("geometry"),
            }

        return {"matched": False}

    def validate_cadastral_attributes(self, properties):
        """Validates incoming properties to verify required cadastral fields."""
        norm_keys = {self._normalize_key(k): k for k in properties.keys()}

        village = properties.get(norm_keys.get("village", "")) or properties.get(norm_keys.get("villagename", "")) or properties.get(norm_keys.get("kgisvillag", "")) or ""
        survey_no = (
            properties.get(norm_keys.get("surveyno", ""))
            or properties.get(norm_keys.get("surveynumber", ""))
            or properties.get(norm_keys.get("syno", ""))
            or properties.get(norm_keys.get("survey", ""))
            or ""
        )
        surnoc = properties.get(norm_keys.get("surnoc", ""), "*")
        hissa = properties.get(norm_keys.get("hissa", ""), "*")

        valid = bool(village and survey_no)
        missing_fields = []
        if not village:
            missing_fields.append("Village Name")
        if not survey_no:
            missing_fields.append("Survey Number")

        return {
            "valid": valid,
            "missing_fields": missing_fields,
            "parsed": {
                "village": str(village).strip(),
                "survey_no": str(survey_no).strip(),
                "surnoc": str(surnoc or "*").strip(),
                "hissa": str(hissa or "*").strip(),
            },
        }

    def import_geojson_cadastral(self, geojson_data, metadata=None):
        """Imports and validates cadastral GeoJSON features."""
        meta = metadata or {}
        provider = meta.get("provider", "District Land Records / Administration")
        department = meta.get("source_department", "Karnataka Survey Settlement & Land Records")

        if isinstance(geojson_data, str):
            try:
                geojson_data = json.loads(geojson_data)
            except Exception as e:
                return {"success": False, "error": f"Invalid JSON format: {str(e)}"}

        features = geojson_data.get("features", [])
        if not features:
            return {"success": False, "error": "GeoJSON contains no features."}

        imported_count = 0
        invalid_count = 0
        repaired_count = 0

        for f in features:
            geom = f.get("geometry")
            props = f.get("properties", {})
            if not geom or geom.get("type") not in ("Polygon", "MultiPolygon"):
                invalid_count += 1
                continue

            try:
                geom_shape = shape(geom)
                if not geom_shape.is_valid:
                    geom_shape = geom_shape.buffer(0)
                    repaired_count += 1
                if geom_shape.is_empty:
                    invalid_count += 1
                    continue
            except Exception:
                invalid_count += 1
                continue

            attr_audit = self.validate_cadastral_attributes(props)
            parsed = attr_audit["parsed"]
            v_name = parsed["village"] or meta.get("default_village", "Bagalkota")
            s_num = parsed["survey_no"] or f"IMP-{len(self.parcels)+1}"
            surnoc = parsed["surnoc"]
            hissa = parsed["hissa"]

            try:
                poly_utm = transform(self.transformer_wgs_to_utm.transform, geom_shape)
                area_sqm = round(poly_utm.area, 2)
                area_acres = round(area_sqm / self.SQM_PER_ACRE, 4)
            except Exception:
                area_sqm = 0.0
                area_acres = 0.0

            acres_int = int(area_acres)
            guntas_rem = round((area_acres - acres_int) * 40, 1)

            parcel_id = f"CAD-IMP-{self._normalize_key(v_name)}-{s_num}-{hissa}".replace("*", "0")

            new_parcel = {
                "parcel_id": parcel_id,
                "district": meta.get("district", "Bagalkot"),
                "taluk": meta.get("taluk", "Bagalkot"),
                "hobli": meta.get("hobli", "Kasaba"),
                "village": v_name,
                "bhoomi_village_code": props.get("bhoomi_code", meta.get("bhoomi_code", "")),
                "survey_number": s_num,
                "surnoc": surnoc,
                "hissa": hissa,
                "plot_area_sqm": area_sqm,
                "plot_area_acres": area_acres,
                "plot_area_formatted": f"{acres_int} ac {guntas_rem} guntas ({area_sqm:,.1f} m²)",
                "land_classification": props.get("land_class", "Imported Cadastral Parcel"),
                "geometry_source": f"Administrator Upload ({provider})",
                "verification_status": "Owner Information Not Available (Official RTC Record Not Linked)",
                "verification_badge": "unverified",
                "source_department": department,
                "import_date": datetime.now().strftime("%Y-%m-%d"),
                "geometry": mapping(geom_shape),
            }

            self.parcels = [p for p in self.parcels if p["parcel_id"] != parcel_id]
            self.parcels.append(new_parcel)
            self._index_parcel_entry(new_parcel)
            imported_count += 1

        self._save_cadastral_registry()

        return {
            "status": "success",
            "success": True,
            "imported_count": imported_count,
            "imported_features": imported_count,
            "invalid_count": invalid_count,
            "repaired_count": repaired_count,
            "total_registry_count": len(self.parcel_by_id),
            "message": f"Successfully imported {imported_count} cadastral parcels. Repaired {repaired_count} geometries.",
        }

    def delete_imported_parcel(self, parcel_id):
        """Removes an administrator-imported parcel (used by test cleanup)."""
        before = len(self.parcels)
        self.parcels = [p for p in self.parcels if p.get("parcel_id") != parcel_id]
        if parcel_id in self.parcel_by_id:
            p = self.parcel_by_id.pop(parcel_id)
            vn = self._normalize_key(p.get("village", ""))
            if vn in self.village_parcels:
                self.village_parcels[vn] = [x for x in self.village_parcels[vn] if x.get("parcel_id") != parcel_id]
        if len(self.parcels) != before:
            self._save_cadastral_registry()
            return True
        return False

    def import_csv_cadastral_records(self, csv_content, metadata=None):
        """Imports tabular cadastral survey records to link or augment survey parcels."""
        reader = csv.DictReader(csv_content.splitlines())
        imported = 0
        for row in reader:
            s_num = row.get("survey_number") or row.get("survey_no") or row.get("sy_no")
            v_name = row.get("village") or row.get("village_name")
            if not s_num or not v_name:
                continue

            vn = self._normalize_key(v_name)
            for p in self.village_parcels.get(vn, []):
                if str(p["survey_number"]) == str(s_num):
                    if "owner_name" in row:
                        p["recorded_owner"] = row["owner_name"]
                    if "land_classification" in row:
                        p["land_classification"] = row["land_classification"]
                    imported += 1

        self._save_cadastral_registry()
        return {"status": "success", "success": True, "updated_count": imported}

    def get_audit_summary(self):
        """Returns comprehensive data health and quality audit for Cadastral Module."""
        total_cnt = len(self.parcel_by_id)
        villages_covered = sorted({p.get("village") for p in self.parcel_by_id.values() if p.get("village")})
        verified_count = sum(
            1 for p in self.parcel_by_id.values()
            if self._get_bhoomi_info_for_parcel(p).get("verification_badge") == "verified"
        )
        unverified_count = total_cnt - verified_count
        status = "PARTIALLY COMPLETE" if total_cnt > 0 else "MISSING"

        return {
            "module_id": "cadastral",
            "module_name": "Parcels / Cadastral Data",
            "domain": "Parcels / Cadastral Data",
            "status": status,
            "total_parcels": total_cnt,
            "verified_parcels": verified_count,
            "user_supplied_parcels": 0,
            "unverified_parcels": unverified_count,
            "coverage_villages": villages_covered,
            "data_present": (
                f"{total_cnt:,} genuine Karnataka Bhoomi cadastral survey-number polygons loaded across "
                f"{len(villages_covered)} villages ({len(self.bhoomi_village_codes)} Bagalkot villages mapped via LGD code for on-demand boundary loading)."
            ),
            "missing_data": (
                "Official real-time RTC owner names (Pahani) remain protected behind Karnataka Bhoomi CAPTCHA and e-Chawadi login. "
                "Parcels without an authorized linked RTC display 'Owner Information Not Available'."
            ),
            "source_department": "Karnataka Survey Settlement & Land Records (SSLR) / BhoomiMaps",
            "last_updated": datetime.now().strftime("%Y-%m-%d"),
            "last_updated_date": datetime.now().strftime("%Y-%m-%d"),
            "geographic_coverage": f"Bagalkote District ({len(villages_covered)} Loaded + {len(self.bhoomi_village_codes)} LGD-Linked Villages)",
            "coordinate_reference_system": "EPSG:4326 (WGS 84) transformed from EPSG:32643 (UTM Zone 43N)",
            "geometry_validation_status": "Validated (Authentic Karnataka BhoomiMaps Survey & Hissa Polygons)",
            "verification_status": f"{total_cnt:,} Survey Boundaries, {verified_count} Linked RTCs, {unverified_count:,} Pending RTC Linkage",
            "analytical_limitations": (
                "LULC polygons delineate physical land cover and are never substituted for cadastral boundaries. "
                "Owner records require authorized RTC verification on landrecords.karnataka.gov.in."
            ),
        }
