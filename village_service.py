import os
import json
import hashlib
import pickle
import shapefile
from collections import defaultdict
from shapely.geometry import shape, mapping
from shapely.ops import unary_union, transform as shp_transform
from shapely.strtree import STRtree
from pyproj import CRS, Transformer
import config

class VillageService:
    LULC_OPTIONS = {
        "lulc_agriculture": {
            "display_name": "Agricultural Land",
            "source_class": "Agricultural land",
            "source_field": "LULC_Desc_",
            "color": "#84cc16",
            "fill_color": "#84cc16",
            "description": "Crop land, Plantation, Fallow land, Poultry Farm, Aquaculture, Horticulture"
        },
        "lulc_builtup": {
            "display_name": "Built-up / Settlement Areas",
            "source_class": "Built-up",
            "source_field": "LULC_Desc_",
            "color": "#f97316",
            "fill_color": "#f97316",
            "description": "Built-up Rural, Urban, Transportation, Industrial, Commercial, Utilities"
        },
        "lulc_water": {
            "display_name": "Water Bodies",
            "source_class": "Water bodies",
            "source_field": "LULC_Desc_",
            "color": "#0284c7",
            "fill_color": "#0284c7",
            "description": "Ponds, Canals, Streams, Tanks, Open Wells, Reservoirs, Rivers"
        },
        "lulc_forest": {
            "display_name": "Vegetation / Forest",
            "source_class": "Forest",
            "source_field": "LULC_Desc_",
            "color": "#15803d",
            "fill_color": "#15803d",
            "description": "Forest, Forest Scrub, Forest Plantation"
        },
        "lulc_barren": {
            "display_name": "Barren / Fallow Land",
            "source_class": "Wastelands",
            "source_field": "LULC_Desc_",
            "color": "#ca8a04",
            "fill_color": "#ca8a04",
            "description": "Scrub land (Open/Dense), Barren rocky / Stony Waste, Gullied land"
        },
        "lulc_other": {
            "display_name": "Other / Unclassified Land",
            "source_class": "Wetlands",
            "source_field": "LULC_Desc_",
            "color": "#0d9488",
            "fill_color": "#0d9488",
            "description": "Inland natural wetlands, Ox-bow lake, Cut-off meander, Waterlogged"
        }
    }

    def __init__(self, gis_service=None):
        self.gis_service = gis_service
        self.data_dir = config.DATA_DIR
        self.cache_dir = os.path.join(config.CACHE_DIR, "village_analysis")
        os.makedirs(self.cache_dir, exist_ok=True)
        self.layer_cache_dir = os.path.join(config.CACHE_DIR, "village_layers")
        os.makedirs(self.layer_cache_dir, exist_ok=True)

        # Coordinate Transformers
        self.t_utm_to_wgs = Transformer.from_crs(CRS.from_epsg(32643), CRS.from_epsg(4326), always_xy=True)
        self.t_wgs_to_utm = Transformer.from_crs(CRS.from_epsg(4326), CRS.from_epsg(32643), always_xy=True)

        polyconic_prj = os.path.join(self.data_dir, "slope_map", "SLOPEMAP.prj")
        if os.path.exists(polyconic_prj):
            try:
                with open(polyconic_prj, 'r', errors='ignore') as f:
                    crs_poly = CRS.from_wkt(f.read().strip())
                    self.t_poly_to_utm = Transformer.from_crs(crs_poly, CRS.from_epsg(32643), always_xy=True)
                    self.t_poly_to_wgs = Transformer.from_crs(crs_poly, CRS.from_epsg(4326), always_xy=True)
            except Exception:
                self.t_poly_to_utm = None
                self.t_poly_to_wgs = None
        else:
            self.t_poly_to_utm = None
            self.t_poly_to_wgs = None

        self.villages = {} # lowercase key -> metadata
        self._road_union = None
        self._lulc_data = None
        self._lulc_tree = None
        self._init_villages()

    def _init_lulc_index(self):
        """Loads and indexes all 45,743 authentic LULC polygons using an STRtree spatial index."""
        if self._lulc_tree is not None:
            return

        cache_pkl = os.path.join(config.CACHE_DIR, "lulc_geoms_cache.pkl")
        if not os.path.exists(cache_pkl):
            alt_pkl = os.path.join(self.base_dir, "cache", "lulc_geoms_cache.pkl")
            if os.path.exists(alt_pkl):
                cache_pkl = alt_pkl
        lulc_shp = os.path.join(self.data_dir, "lulc_map", "LULCMAP.shp")

        data = None
        if os.path.exists(cache_pkl):
            try:
                with open(cache_pkl, "rb") as f:
                    data = pickle.load(f)
            except Exception as e:
                print(f"Error loading LULC pickle cache: {e}")
                data = None

        if data is None and os.path.exists(lulc_shp):
            try:
                with shapefile.Reader(lulc_shp) as sf:
                    data = []
                    for sr in sf.iterShapeRecords():
                        g = shape(sr.shape.__geo_interface__)
                        d = sr.record.as_dict()
                        bbox = sr.shape.bbox
                        data.append((bbox, g, d))
                os.makedirs(os.path.dirname(cache_pkl), exist_ok=True)
                with open(cache_pkl, "wb") as f:
                    pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
            except Exception as e:
                print(f"Error building LULC cache: {e}")
                data = []

        self._lulc_data = data or []
        if self._lulc_data:
            self._lulc_tree = STRtree([d[1] for d in self._lulc_data])
            self._lulc_obj_map = {item[2].get("OBJECTID"): item for item in self._lulc_data}
        else:
            self._lulc_tree = None
            self._lulc_obj_map = None

    def find_plot_by_id(self, plot_query):
        """Looks up a specific LULC parcel by OBJECTID or Plot ID string."""
        self._init_lulc_index()
        if not self._lulc_data or not getattr(self, "_lulc_obj_map", None):
            return None

        clean_digits = "".join(ch for ch in str(plot_query) if ch.isdigit())
        if not clean_digits:
            return None
        try:
            target_id = int(clean_digits)
        except ValueError:
            return None

        item = self._lulc_obj_map.get(target_id)
        if not item:
            return None

        bbox_utm, g_utm, rec = item
        c = g_utm.centroid
        lon, lat = self.t_utm_to_wgs.transform(c.x, c.y)
        obj_id = rec.get("OBJECTID", target_id)
        c_name = rec.get("LULC_Desc_", "General")
        sub_class = rec.get("LULC_Desc1") or rec.get("LULC_Des_1") or ""

        # Find which village contains this centroid
        v_name = "Bagalkot Study Area"
        for v_k, v_m in self.villages.items():
            vb = v_m.get("bbox")
            if vb and vb[0] <= lat <= vb[2] and vb[1] <= lon <= vb[3]:
                v_name = v_m["name"]
                break

        return {
            "name": f"Plot PL-LULC-{obj_id:05d}",
            "display_name": f"Plot #PL-LULC-{obj_id:05d} • {c_name} ({sub_class or ''})",
            "type": "Plot Parcel (LULC)",
            "plot_id": f"PL-LULC-{obj_id:05d}",
            "object_id": obj_id,
            "category": c_name,
            "sub_class": sub_class,
            "village": v_name,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "is_plot": True,
            "source": "LULCMAP.shp (45,743 Features)"
        }

    def _get_road_union(self):
        """Returns unary union of all authentic road features in projected UTM CRS EPSG:32643."""
        if self._road_union is None:
            roads_shp = os.path.join(self.data_dir, "road_proximity_map", "ROAD_PROXIMITY_MAP.shp")
            if os.path.exists(roads_shp):
                try:
                    with shapefile.Reader(roads_shp) as sf:
                        r_geoms = [shape(s.__geo_interface__) for s in sf.shapes() if s.shapeType == 5]
                        if r_geoms:
                            self._road_union = unary_union(r_geoms)
                except Exception as e:
                    print(f"Error indexing road network for proximity: {e}")
        return self._road_union

    def _init_villages(self):
        """Discovers and indexes all authentic revenue villages from existing GIS datasets."""
        self.villages = {}

        # 1. Primary Bagalkot study area villages (VILLAGE_MAP_BGK_GHAT_F1.shp)
        bgk_shp = os.path.join(self.data_dir, "bagalkot_villages", "VILLAGE_MAP_BGK_GHAT_F1.shp")
        if os.path.exists(bgk_shp):
            try:
                with shapefile.Reader(bgk_shp) as sf:
                    for i, rec in enumerate(sf.shapeRecords()):
                        d = rec.record.as_dict()
                        name = str(d.get("KGISVill_2", "")).strip()
                        if not name:
                            continue
                        key = name.lower()
                        if key not in self.villages:
                            self.villages[key] = {
                                "name": name,
                                "dataset": "bagalkot_villages",
                                "shp_path": bgk_shp,
                                "indices": [i],
                                "taluk": "Bagalkot",
                                "bhoomi_code": str(d.get("BhoomiVill", "") or ""),
                                "census_code": str(d.get("CensusVill", "") or ""),
                                "lgd_code": str(d.get("LGD_Villag", "") or ""),
                                "hobli_id": d.get("KGISHobliI"),
                                "category": "KGIS / Revenue Cadastre (Bagalkot Study Area)",
                                "full_coverage": True
                            }
                        else:
                            self.villages[key]["indices"].append(i)
            except Exception as e:
                print(f"Warning: Failed loading bagalkot_villages: {e}")

        # 2. Ghataprabha basin study area villages (STUDY_AREA_VILLAGES.shp)
        ghat_shp = os.path.join(self.data_dir, "study_area_villages", "STUDY_AREA_VILLAGES.shp")
        if os.path.exists(ghat_shp):
            try:
                with shapefile.Reader(ghat_shp) as sf:
                    for i, rec in enumerate(sf.shapeRecords()):
                        d = rec.record.as_dict()
                        name = str(d.get("KGISVill_2", "")).strip()
                        if not name:
                            continue
                        key = name.lower()
                        if key not in self.villages:
                            self.villages[key] = {
                                "name": name,
                                "dataset": "study_area_villages",
                                "shp_path": ghat_shp,
                                "indices": [i],
                                "taluk": "Bagalkot / Ghataprabha Basin",
                                "bhoomi_code": str(d.get("BhoomiVill", "") or ""),
                                "census_code": str(d.get("CensusVill", "") or ""),
                                "lgd_code": str(d.get("LGD_Villag", "") or ""),
                                "hobli_id": d.get("KGISHobliI"),
                                "category": "KGIS / Bhoomi Linkage (Ghataprabha Sector)",
                                "full_coverage": False
                            }
                        else:
                            pass # Retain primary Bagalkot entry if already indexed
            except Exception as e:
                print(f"Warning: Failed loading study_area_villages: {e}")

    def list_villages(self):
        """Returns list of all 217 authentic GIS revenue villages."""
        res = []
        for v in sorted(self.villages.values(), key=lambda x: x["name"].lower()):
            res.append({
                "name": v["name"],
                "taluk": v["taluk"],
                "bhoomi_code": v["bhoomi_code"],
                "census_code": v["census_code"],
                "full_coverage": v["full_coverage"],
                "dataset": v["dataset"]
            })
        return res

    def search_villages(self, query):
        """Performs search with exact match prioritizing and explicit coverage checking."""
        q = (query or "").strip().lower()
        if not q:
            return {
                "query": query,
                "found": False,
                "count": 0,
                "results": [],
                "message": "Please enter a village name to search."
            }

        exact = []
        starts = []
        contains = []

        for k, v in self.villages.items():
            nm = v["name"].lower()
            bh = v["bhoomi_code"].lower()
            cn = v["census_code"].lower()

            item = {
                "name": v["name"],
                "display_name": f"Village: {v['name']}",
                "taluk": v["taluk"],
                "bhoomi_code": v["bhoomi_code"],
                "census_code": v["census_code"],
                "full_coverage": v["full_coverage"],
                "dataset": v["dataset"]
            }

            if nm == q or bh == q or cn == q:
                exact.append(item)
            elif nm.startswith(q):
                starts.append(item)
            elif q in nm or (len(q) >= 3 and q in v["taluk"].lower()):
                contains.append(item)

        matches = exact + starts + contains
        if matches:
            return {
                "query": query,
                "found": True,
                "count": len(matches),
                "results": matches[:25]
            }
        else:
            return {
                "query": query,
                "found": False,
                "count": 0,
                "results": [],
                "message": f"Village '{query}' is not covered in the available Bagalkot GIS datasets."
            }

    def _transform_polyconic_to_utm(self, geom_dict):
        """Transforms geometry from Everest Bangladesh Polyconic to UTM Zone 43N."""
        if not self.t_poly_to_utm:
            return shape(geom_dict)
        def _tf(c):
            if not c: return []
            if isinstance(c[0], (int, float)):
                x, y = self.t_poly_to_utm.transform(c[0], c[1])
                return [x, y]
            return [_tf(sub) for sub in c]
        new_g = dict(geom_dict)
        new_g['coordinates'] = _tf(new_g['coordinates'])
        return shape(new_g)

    def _tf_coords_to_wgs(self, c):
        """Transforms UTM 43N coordinates to WGS 84 [lon, lat]."""
        if not c: return []
        if isinstance(c[0], (int, float)):
            lon, lat = self.t_utm_to_wgs.transform(c[0], c[1])
            return [round(lon, 6), round(lat, 6)]
        return [self._tf_coords_to_wgs(sub) for sub in c]

    def get_village_polygon_utm(self, village_name):
        """Retrieves merged Shapely polygon for a village in UTM 43N."""
        key = (village_name or "").strip().lower()
        v_meta = self.villages.get(key)
        if not v_meta:
            # Fallback for minor variations like Bagalkot vs Bagalkota
            for k, meta in self.villages.items():
                if k == key or k == key + 'a' or key == k + 'a' or k.replace(' ', '') == key.replace(' ', ''):
                    v_meta = meta
                    break
        if not v_meta:
            return None, None

        with shapefile.Reader(v_meta["shp_path"]) as sf:
            geoms = [shape(sf.shape(idx).__geo_interface__) for idx in v_meta["indices"]]
        poly = unary_union(geoms)
        return poly, v_meta

    def get_village_boundary_geojson(self, village_name):
        """Returns village boundary GeoJSON in WGS 84 (EPSG:4326)."""
        poly, v_meta = self.get_village_polygon_utm(village_name)
        if not poly or not v_meta:
            return None

        # Convert geometry to WGS 84
        geom_wgs = mapping(poly)
        geom_wgs["coordinates"] = self._tf_coords_to_wgs(geom_wgs["coordinates"])

        area_sqm = poly.area
        area_acres = area_sqm / 4046.8564224
        bbox_utm = poly.bounds
        min_lon, min_lat = self.t_utm_to_wgs.transform(bbox_utm[0], bbox_utm[1])
        max_lon, max_lat = self.t_utm_to_wgs.transform(bbox_utm[2], bbox_utm[3])
        c_lon, c_lat = self.t_utm_to_wgs.transform(poly.centroid.x, poly.centroid.y)

        return {
            "type": "Feature",
            "properties": {
                "name": v_meta["name"],
                "taluk": v_meta["taluk"],
                "bhoomi_code": v_meta["bhoomi_code"],
                "census_code": v_meta["census_code"],
                "lgd_code": v_meta["lgd_code"],
                "area_sq_meters": round(area_sqm, 2),
                "area_acres": round(area_acres, 2),
                "area_hectares": round(area_sqm / 10000.0, 2),
                "centroid": [round(c_lat, 6), round(c_lon, 6)],
                "bbox": [[round(min_lat, 6), round(min_lon, 6)], [round(max_lat, 6), round(max_lon, 6)]],
                "full_coverage": v_meta["full_coverage"],
                "dataset": v_meta["dataset"]
            },
            "geometry": geom_wgs
        }

    def get_village_analysis(self, village_name):
        """
        Computes or retrieves cached multi-criteria GIS analysis for a selected village.
        Covers all 15 GIS criteria specified in user requirements with full provenance.
        """
        key = (village_name or "").strip().lower()
        v_meta = self.villages.get(key)
        if not v_meta:
            for k, meta in self.villages.items():
                if k == key or k == key + 'a' or key == k + 'a' or k.replace(' ', '') == key.replace(' ', ''):
                    v_meta = meta
                    key = k
                    break
        if not v_meta:
            return {
                "found": False,
                "village_name": village_name,
                "message": f"Village '{village_name}' is not covered in the available Bagalkot GIS datasets."
            }

        cache_file = os.path.join(self.cache_dir, f"{key}.json")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    cached_data = json.load(f)
                    if "environmental_properties" in cached_data and cached_data["environmental_properties"]:
                        return cached_data
            except Exception:
                pass

        poly, _ = self.get_village_polygon_utm(village_name)
        if not poly:
            return {
                "found": False,
                "village_name": village_name,
                "message": f"Failed to extract geometry for village '{village_name}'."
            }

        bbox_utm = poly.bounds
        area_sqm = poly.area
        area_acres = area_sqm / 4046.8564224
        area_ha = area_sqm / 10000.0
        area_sqkm = area_sqm / 1000000.0

        min_lon, min_lat = self.t_utm_to_wgs.transform(bbox_utm[0], bbox_utm[1])
        max_lon, max_lat = self.t_utm_to_wgs.transform(bbox_utm[2], bbox_utm[3])
        c_lon, c_lat = self.t_utm_to_wgs.transform(poly.centroid.x, poly.centroid.y)

        # 1. Land Use / Land Cover (LULC) Multi-Class Analysis
        lulc_categories = defaultdict(lambda: {"area_sqm": 0.0, "acres": 0.0, "pct": 0.0, "count": 0, "parent": ""})
        residential_sqm = 0.0
        commercial_sqm = 0.0
        industrial_sqm = 0.0
        agricultural_sqm = 0.0
        public_sqm = 0.0
        vacant_sqm = 0.0
        water_sqm = 0.0
        transport_sqm = 0.0
        forest_sqm = 0.0
        mining_sqm = 0.0

        lulc_shp = os.path.join(self.data_dir, "lulc_map", "LULCMAP.shp")
        if os.path.exists(lulc_shp) and v_meta["full_coverage"]:
            try:
                with shapefile.Reader(lulc_shp) as sf:
                    for s_rec in sf.iterShapeRecords():
                        sb = s_rec.shape.bbox
                        if sb[0] > bbox_utm[2] or sb[2] < bbox_utm[0] or sb[1] > bbox_utm[3] or sb[3] < bbox_utm[1]:
                            continue
                        p = shape(s_rec.shape.__geo_interface__)
                        if poly.intersects(p):
                            inter = poly.intersection(p)
                            d = s_rec.record.as_dict()
                            desc1 = str(d.get("LULC_Desc1") or d.get("LULC_Desc_") or "Other").strip()
                            sub_desc = str(d.get("LULC_Des_1") or "").strip()
                            full_label = f"{desc1} ({sub_desc})" if sub_desc and sub_desc != desc1 else desc1

                            inter_area = inter.area
                            lulc_categories[full_label]["area_sqm"] += inter_area
                            lulc_categories[full_label]["count"] += 1
                            lulc_categories[full_label]["parent"] = desc1

                            # Functional aggregation
                            low_desc = f"{desc1} {sub_desc}".lower()
                            if any(t in low_desc for t in ["crop", "plantation", "fallow", "horticulture", "agricultural"]):
                                agricultural_sqm += inter_area
                            elif "residential" in low_desc or "rural" in low_desc or "urban" in low_desc:
                                residential_sqm += inter_area
                            elif "commercial" in low_desc or "market" in low_desc:
                                commercial_sqm += inter_area
                            elif "industrial" in low_desc:
                                industrial_sqm += inter_area
                            elif any(t in low_desc for t in ["educational", "religious", "recreational", "utilities", "terminal", "government"]):
                                public_sqm += inter_area
                            elif any(t in low_desc for t in ["scrub", "barren", "stony", "gullied", "ravenous", "wasteland"]):
                                vacant_sqm += inter_area
                            elif any(t in low_desc for t in ["water", "stream", "river", "canal", "tank", "pond", "reservoir", "aquaculture"]):
                                water_sqm += inter_area
                            elif "transport" in low_desc or "road" in low_desc:
                                transport_sqm += inter_area
                            elif "forest" in low_desc:
                                forest_sqm += inter_area
                            elif "quarry" in low_desc or "mine" in low_desc or "brick" in low_desc:
                                mining_sqm += inter_area
            except Exception as e:
                print(f"LULC analysis error for {village_name}: {e}")

        # Compute percentages for LULC
        lulc_table = []
        for k, v in lulc_categories.items():
            sqm = v["area_sqm"]
            lulc_table.append({
                "class_name": k,
                "parent_category": v["parent"],
                "area_sq_meters": round(sqm, 2),
                "area_acres": round(sqm / 4046.8564224, 2),
                "area_hectares": round(sqm / 10000.0, 2),
                "percentage": round((sqm / area_sqm) * 100, 2) if area_sqm > 0 else 0.0,
                "polygon_count": v["count"]
            })
        lulc_table.sort(key=lambda x: -x["area_sq_meters"])

        # 2. Urban Development Zones & BEC Valuation Study Figures
        zone_areas = {"Zone 1": 0.0, "Zone 2": 0.0, "Zone 3": 0.0, "Zone 4": 0.0}
        for z in [1, 2, 3, 4]:
            z_shp = os.path.join(self.data_dir, f"urban_zone{z}", f"URBAN_ZONE{z}.shp")
            if os.path.exists(z_shp) and v_meta["full_coverage"]:
                try:
                    with shapefile.Reader(z_shp) as sf:
                        for s_rec in sf.iterShapeRecords():
                            sb = s_rec.shape.bbox
                            if z == 2:
                                p = self._transform_polyconic_to_utm(s_rec.shape.__geo_interface__)
                            else:
                                if sb[0] > bbox_utm[2] or sb[2] < bbox_utm[0] or sb[1] > bbox_utm[3] or sb[3] < bbox_utm[1]:
                                    continue
                                p = shape(s_rec.shape.__geo_interface__)
                            if poly.intersects(p):
                                zone_areas[f"Zone {z}"] += poly.intersection(p).area
                except Exception as e:
                    print(f"Urban zone {z} error: {e}")

        total_zoned_sqm = sum(zone_areas.values())
        unzoned_sqm = max(0.0, area_sqm - total_zoned_sqm)

        bec_benchmarks = {
            "Zone 1": {"cost1": 4000000.0, "cost2": 3400000.0, "total_cost": 7400000.0, "desc": "Central / High Valuation Zone"},
            "Zone 2": {"cost1": 3000000.0, "cost2": 4200000.0, "total_cost": 7200000.0, "desc": "Moderate-High Valuation Zone"},
            "Zone 3": {"cost1": 2500000.0, "cost2": 5500000.0, "total_cost": 8000000.0, "desc": "Favorable Affordability Corridor"},
            "Zone 4": {"cost1": 2200000.0, "cost2": 5400000.0, "total_cost": 7600000.0, "desc": "Peripheral / Economic Extension Zone"}
        }

        urban_zones_summary = []
        for zn, zm in zone_areas.items():
            urban_zones_summary.append({
                "zone_name": zn,
                "description": bec_benchmarks[zn]["desc"],
                "area_sq_meters": round(zm, 2),
                "area_acres": round(zm / 4046.8564224, 2),
                "percentage": round((zm / area_sqm) * 100, 2) if area_sqm > 0 else 0.0,
                "bec_source_cost1": bec_benchmarks[zn]["cost1"],
                "bec_source_cost2": bec_benchmarks[zn]["cost2"],
                "bec_source_total_cost": bec_benchmarks[zn]["total_cost"]
            })
        if unzoned_sqm > 0:
            urban_zones_summary.append({
                "zone_name": "Unzoned Rural Area",
                "description": "Outside delineated urban affordability study corridors",
                "area_sq_meters": round(unzoned_sqm, 2),
                "area_acres": round(unzoned_sqm / 4046.8564224, 2),
                "percentage": round((unzoned_sqm / area_sqm) * 100, 2) if area_sqm > 0 else 0.0,
                "bec_source_cost1": None,
                "bec_source_cost2": None,
                "bec_source_total_cost": None
            })

        # 3. Construction Suitability Zones (AHP Weighted Overlay)
        ahp_raw = {4.0: 0.0, 3.0: 0.0, 2.2: 0.0, 0.0: 0.0}
        uf_shp = os.path.join(self.data_dir, "urban_feasibility_composite", "URBANFEASIBILITY_MAP.shp")
        if os.path.exists(uf_shp) and v_meta["full_coverage"]:
            try:
                with shapefile.Reader(uf_shp) as sf:
                    for s_rec in sf.iterShapeRecords():
                        sb = s_rec.shape.bbox
                        if sb[0] > bbox_utm[2] or sb[2] < bbox_utm[0] or sb[1] > bbox_utm[3] or sb[3] < bbox_utm[1]:
                            continue
                        p = shape(s_rec.shape.__geo_interface__)
                        if poly.intersects(p):
                            w = float(s_rec.record.as_dict().get("WEIGHT_AVG", 0.0))
                            ahp_raw[w] = ahp_raw.get(w, 0.0) + poly.intersection(p).area
            except Exception as e:
                print(f"AHP analysis error: {e}")

        suitability_classes = [
            {
                "suitability_class": "High Suitability (Rank 1 / Most Favourable)",
                "ahp_weight": 4.0,
                "area_sq_meters": round(ahp_raw.get(4.0, 0.0), 2),
                "area_acres": round(ahp_raw.get(4.0, 0.0) / 4046.8564224, 2),
                "percentage": round((ahp_raw.get(4.0, 0.0) / area_sqm) * 100, 2) if area_sqm > 0 else 0.0,
                "characteristics": "Pediplain, slope <3%, proximate to road corridors, outside flood & waterbody screening rings, non-prime agricultural or vacant scrub."
            },
            {
                "suitability_class": "Moderate Suitability (Rank 2 / Favourable with Infrastructure)",
                "ahp_weight": 3.0,
                "area_sq_meters": round(ahp_raw.get(3.0, 0.0), 2),
                "area_acres": round(ahp_raw.get(3.0, 0.0) / 4046.8564224, 2),
                "percentage": round((ahp_raw.get(3.0, 0.0) / area_sqm) * 100, 2) if area_sqm > 0 else 0.0,
                "characteristics": "Slope 3-5%, acceptable soil texture, moderate road extension requirement, outside primary flood buffers."
            },
            {
                "suitability_class": "Low / Marginal Suitability (Rank 3 / Constrained)",
                "ahp_weight": 2.2,
                "area_sq_meters": round(ahp_raw.get(2.2, 0.0), 2),
                "area_acres": round(ahp_raw.get(2.2, 0.0) / 4046.8564224, 2),
                "percentage": round((ahp_raw.get(2.2, 0.0) / area_sqm) * 100, 2) if area_sqm > 0 else 0.0,
                "characteristics": "Steeper slope (5-10%), higher utility extension distance, or proximity to drainage buffer rings."
            },
            {
                "suitability_class": "Unsuitable / Strict Exclusion (Rank 0 / Prohibited)",
                "ahp_weight": 0.0,
                "area_sq_meters": round(ahp_raw.get(0.0, 0.0), 2),
                "area_acres": round(ahp_raw.get(0.0, 0.0) / 4046.8564224, 2),
                "percentage": round((ahp_raw.get(0.0, 0.0) / area_sqm) * 100, 2) if area_sqm > 0 else 0.0,
                "characteristics": "Water bodies, drainage channels, primary 1km flood risk buffer, active quarries/mines, protected forest, and slopes >15%."
            }
        ]

        # 4. Road Network & Accessibility
        road_corridor_sqm = 0.0
        road_types = defaultdict(float)
        rp_shp = os.path.join(self.data_dir, "road_proximity_map", "ROAD_PROXIMITY_MAP.shp")
        if os.path.exists(rp_shp) and v_meta["full_coverage"]:
            try:
                with shapefile.Reader(rp_shp) as sf:
                    for s_rec in sf.iterShapeRecords():
                        sb = s_rec.shape.bbox
                        if sb[0] > bbox_utm[2] or sb[2] < bbox_utm[0] or sb[1] > bbox_utm[3] or sb[3] < bbox_utm[1]:
                            continue
                        p = shape(s_rec.shape.__geo_interface__)
                        if poly.intersects(p):
                            inter_a = poly.intersection(p).area
                            road_corridor_sqm += inter_a
                            rtype = str(s_rec.record.as_dict().get("LULC_Des_2") or "Classified Road").strip()
                            road_types[rtype] += inter_a
            except Exception as e:
                print(f"Road proximity error: {e}")

        road_accessibility_info = {
            "total_corridor_area_sqm": round(road_corridor_sqm, 2),
            "total_corridor_acres": round(road_corridor_sqm / 4046.8564224, 2),
            "coverage_percentage": round((road_corridor_sqm / area_sqm) * 100, 2) if area_sqm > 0 else 0.0,
            "accessibility_level": "High (Direct State Highway / MDR Corridor Access)" if road_corridor_sqm > 100000 else ("Moderate (Within 500m Corridor)" if road_corridor_sqm > 0 else "Peripheral (Rural Connectivity)"),
            "corridor_breakdown": [{"road_class": k, "area_acres": round(v / 4046.8564224, 2)} for k, v in road_types.items()]
        }

        # 5. Water Bodies & Drainage Buffers
        water_buffer_sqm = 0.0
        wb_buffers = defaultdict(float)
        wb_shp = os.path.join(self.data_dir, "waterbody_proximity", "WATERBODY_PROXIMITY_MAP.shp")
        if os.path.exists(wb_shp) and v_meta["full_coverage"]:
            try:
                with shapefile.Reader(wb_shp) as sf:
                    for s_rec in sf.iterShapeRecords():
                        sb = s_rec.shape.bbox
                        if sb[0] > bbox_utm[2] or sb[2] < bbox_utm[0] or sb[1] > bbox_utm[3] or sb[3] < bbox_utm[1]:
                            continue
                        p = shape(s_rec.shape.__geo_interface__)
                        if poly.intersects(p):
                            inter_a = poly.intersection(p).area
                            dist = s_rec.record.as_dict().get("distance", 0.5)
                            water_buffer_sqm += inter_a
                            wb_buffers[f"{dist} km Buffer"] += inter_a
            except Exception as e:
                print(f"Waterbody proximity error: {e}")

        # 6. Flood-Prone Areas (Drainage Buffers Proxy)
        flood_buffer_breakdown = defaultdict(float)
        fl_shp = os.path.join(self.data_dir, "flood_risk_map", "FLOOD_MAP.shp")
        if os.path.exists(fl_shp) and v_meta["full_coverage"]:
            try:
                with shapefile.Reader(fl_shp) as sf:
                    for s_rec in sf.iterShapeRecords():
                        p = self._transform_polyconic_to_utm(s_rec.shape.__geo_interface__)
                        if poly.intersects(p):
                            inter_a = poly.intersection(p).area
                            dist = s_rec.record.as_dict().get("distance", 1.0)
                            flood_buffer_breakdown[f"{dist} km Drainage Ring"] += inter_a
            except Exception as e:
                print(f"Flood map error: {e}")

        # 7. Slope & Terrain
        slope_breakdown = defaultdict(float)
        sl_shp = os.path.join(self.data_dir, "slope_map", "SLOPEMAP.shp")
        if os.path.exists(sl_shp) and v_meta["full_coverage"]:
            try:
                with shapefile.Reader(sl_shp) as sf:
                    for s_rec in sf.iterShapeRecords():
                        p = self._transform_polyconic_to_utm(s_rec.shape.__geo_interface__)
                        if poly.intersects(p):
                            inter_a = poly.intersection(p).area
                            desc = str(s_rec.record.as_dict().get("Slope_Desc") or "Classified Slope").strip()
                            slope_breakdown[desc] += inter_a
            except Exception as e:
                print(f"Slope map error: {e}")

        # 8. Soil Series & Geomorphology
        soil_series_found = set()
        so_shp = os.path.join(self.data_dir, "soil_map", "SOILMAP.shp")
        if os.path.exists(so_shp) and v_meta["full_coverage"]:
            try:
                with shapefile.Reader(so_shp) as sf:
                    for s_rec in sf.iterShapeRecords():
                        p = self._transform_polyconic_to_utm(s_rec.shape.__geo_interface__)
                        if poly.intersects(p):
                            d = s_rec.record.as_dict()
                            s_name = str(d.get("SERIES") or d.get("FAMILY_TEX") or d.get("ORDER_") or "Clayey / Black Soil").strip()
                            if s_name and s_name != "WATER BODY MASK":
                                soil_series_found.add(s_name)
            except Exception as e:
                print(f"Soil map error: {e}")

        landforms_found = set()
        geo_shp = os.path.join(self.data_dir, "geomorphology_map", "GEOMORPHOLOGY.shp")
        if os.path.exists(geo_shp) and v_meta["full_coverage"]:
            try:
                with shapefile.Reader(geo_shp) as sf:
                    for s_rec in sf.iterShapeRecords():
                        p = self._transform_polyconic_to_utm(s_rec.shape.__geo_interface__)
                        if poly.intersects(p):
                            d = s_rec.record.as_dict()
                            lf = str(d.get("DXF_TEXT") or d.get("DISCR_L1") or "Pediplain").strip()
                            if lf and lf != "RESERVOIR":
                                landforms_found.add(lf)
            except Exception as e:
                print(f"Geomorphology map error: {e}")

        # 9. Elevation Contours
        contour_elevations = []
        ct_shp = os.path.join(self.data_dir, "contour_589m", "CONTOUR_589M.shp")
        if os.path.exists(ct_shp) and v_meta["full_coverage"]:
            try:
                with shapefile.Reader(ct_shp) as sf:
                    # Bbox in WGS84 for contour check
                    min_c_lon, min_c_lat = min_lon, min_lat
                    max_c_lon, max_c_lat = max_lon, max_lat
                    for s_rec in sf.iterShapeRecords():
                        sb = s_rec.shape.bbox
                        if sb[0] > max_c_lon or sb[2] < min_c_lon or sb[1] > max_c_lat or sb[3] < min_c_lat:
                            continue
                        elev = s_rec.record.as_dict().get("Contour")
                        if elev:
                            contour_elevations.append(float(elev))
            except Exception:
                pass

        # 10. Suitability Assessment Synthesis
        suitable_res_acres = round((ahp_raw.get(4.0, 0.0) * 0.6 + ahp_raw.get(3.0, 0.0) * 0.4) / 4046.8564224, 2)
        suitable_com_acres = round(road_corridor_sqm * 0.35 / 4046.8564224, 2)
        suitable_ind_acres = round((vacant_sqm * 0.4 + ahp_raw.get(3.0, 0.0) * 0.25) / 4046.8564224, 2)
        restricted_acres = round((ahp_raw.get(0.0, 0.0) + water_sqm + mining_sqm) / 4046.8564224, 2)
        investigation_acres = round(agricultural_sqm / 4046.8564224, 2)

        suitability_assessment = {
            "residential_suitability": {
                "estimated_suitable_acres": suitable_res_acres,
                "percentage_of_village": round((suitable_res_acres / area_acres) * 100, 1) if area_acres > 0 else 0.0,
                "recommended_zones": "High & Moderate AHP Suitability zones on gentle slope (<3%), adjacent to existing rural settlements and road network.",
                "key_criteria": "Gentle topography, road accessibility, outside 1km drainage risk ring, non-prime agricultural or vacant scrub parcels."
            },
            "commercial_suitability": {
                "estimated_suitable_acres": suitable_com_acres,
                "percentage_of_village": round((suitable_com_acres / area_acres) * 100, 1) if area_acres > 0 else 0.0,
                "recommended_zones": "Corridor frontages along State Highways and Major District Roads (MDRs) and rural settlement junctions.",
                "key_criteria": "Direct transport accessibility, public road frontage, commercial node proximity."
            },
            "industrial_suitability": {
                "estimated_suitable_acres": suitable_ind_acres,
                "percentage_of_village": round((suitable_ind_acres / area_acres) * 100, 1) if area_acres > 0 else 0.0,
                "recommended_zones": "Peripheral wasteland/scrub parcels with road access, segregated from dense residential settlements and water bodies.",
                "key_criteria": "Flat terrain, heavy transport connectivity, minimum 500m separation from residential zones, zero waterbody overlap."
            },
            "construction_restrictions": {
                "restricted_acres": restricted_acres,
                "percentage_of_village": round((restricted_acres / area_acres) * 100, 1) if area_acres > 0 else 0.0,
                "restricted_features": [
                    "Perennial and seasonal water bodies, streams, canals, and tanks (Strict NGT / High Court Buffer Zone)",
                    "Drainage proximity buffer rings (1km high-risk screening corridor)",
                    "Active quarrying, stone crushing, and brick kiln excavation hazard areas",
                    "Slopes exceeding 10% susceptible to soil erosion and civil foundation instability",
                    "Protected forest plantation boundaries (Forest Conservation Act 1980)"
                ]
            },
            "areas_requiring_investigation": {
                "investigation_acres": investigation_acres,
                "reasons": [
                    "Active agricultural land requiring statutory Section 95 DC Conversion under Karnataka Land Revenue Act 1964.",
                    "Expansive clay (Black Cotton Soil) series requiring Standard Penetration Tests (SPT) and engineered pile/raft foundations.",
                    "Drainage screening proximity requiring localized stormwater flood level verification (HFL gauge records)."
                ]
            },
            "suitability_reasons_summary": f"Village '{v_meta['name']}' demonstrates {round((ahp_raw.get(4.0, 0.0)+ahp_raw.get(3.0, 0.0))/area_sqm*100, 1) if area_sqm>0 else 0}% favourable terrain (AHP High + Moderate) characterized by {', '.join(landforms_found) if landforms_found else 'Pediplain'} landforms and nearly level slopes. Restricted areas comprise {restricted_acres} acres primarily around drainage buffers and active quarries."
        }

        # 11. Cost Analysis Model & Defaults
        default_land_price_per_acre = 1500000.0 # Default ₹15 Lakhs/acre user assumption
        default_dev_cost_per_acre = 800000.0   # Default ₹8 Lakhs/acre civil works assumption
        default_infra_cost_per_acre = 500000.0 # Default ₹5 Lakhs/acre utility extension assumption

        cost_analysis = {
            "village_land_area": {
                "sq_meters": round(area_sqm, 2),
                "acres": round(area_acres, 2),
                "hectares": round(area_ha, 2),
                "sq_km": round(area_sqkm, 2)
            },
            "zone_breakdown": urban_zones_summary,
            "cost_calculation_model": {
                "formula": "Total Estimated Cost = (Land Area in Acres × User Land Price per Acre) + (Land Area in Acres × User Development Cost per Acre) + (Land Area in Acres × User Infrastructure Cost per Acre)",
                "formula_sqm": "Total Estimated Cost = (Land Area in m² × User Land Price per m²) + (Land Area in m² × User Development Cost per m²) + (Land Area in m² × User Infrastructure Cost per m²)",
                "user_customizable_fields": ["land_price_rate", "dev_cost_rate", "infra_cost_rate", "unit_selection (acre vs sqm)"],
                "default_assumptions": {
                    "unit": "per_acre",
                    "land_price_rate": default_land_price_per_acre,
                    "dev_cost_rate": default_dev_cost_per_acre,
                    "infra_cost_rate": default_infra_cost_per_acre,
                    "suitability_surcharge_percent": 5.0
                },
                "calculated_baseline_estimates": {
                    "estimated_land_acquisition_cost": round(area_acres * default_land_price_per_acre, 2),
                    "estimated_development_cost": round(area_acres * default_dev_cost_per_acre, 2),
                    "estimated_infrastructure_cost": round(area_acres * default_infra_cost_per_acre, 2),
                    "estimated_total_cost": round(area_acres * (default_land_price_per_acre + default_dev_cost_per_acre + default_infra_cost_per_acre), 2),
                    "currency": "INR (Indian Rupees)"
                },
                "data_provenance_and_rules": {
                    "source_verification": "Calculated dynamically using exact GIS polygon area from KGIS cadastral boundary.",
                    "missing_data_notice": "Sub-Registrar Guidance Values (Govt stamps & registration rates) are not included in the GIS shapefiles. All unit rates are user-entered assumptions.",
                    "legal_warning": "Under no circumstances does this calculation imply land is legally for sale or that guidance values are officially verified."
                }
            }
        }

        # 12. Complete Response Payload
        result = {
            "found": True,
            "village_name": v_meta["name"],
            "taluk": v_meta["taluk"],
            "bhoomi_code": v_meta["bhoomi_code"],
            "census_code": v_meta["census_code"],
            "lgd_code": v_meta["lgd_code"],
            "hobli_id": v_meta["hobli_id"],
            "dataset_source": v_meta["dataset"],
            "full_coverage": v_meta["full_coverage"],
            "centroid": {"lat": round(c_lat, 6), "lon": round(c_lon, 6)},
            "bbox": [[round(min_lat, 6), round(min_lon, 6)], [round(max_lat, 6), round(max_lon, 6)]],
            "area": {
                "sq_meters": round(area_sqm, 2),
                "acres": round(area_acres, 2),
                "hectares": round(area_ha, 2),
                "sq_km": round(area_sqkm, 2)
            },
            "land_use_and_land_cover": {
                "total_features": sum(v["polygon_count"] for v in lulc_table),
                "functional_summary": {
                    "residential_acres": round(residential_sqm / 4046.8564224, 2),
                    "commercial_acres": round(commercial_sqm / 4046.8564224, 2),
                    "industrial_acres": round(industrial_sqm / 4046.8564224, 2),
                    "agricultural_acres": round(agricultural_sqm / 4046.8564224, 2),
                    "public_use_acres": round(public_sqm / 4046.8564224, 2),
                    "vacant_wasteland_acres": round(vacant_sqm / 4046.8564224, 2),
                    "waterbodies_acres": round(water_sqm / 4046.8564224, 2),
                    "transportation_acres": round(transport_sqm / 4046.8564224, 2),
                    "forest_acres": round(forest_sqm / 4046.8564224, 2),
                    "quarry_mining_acres": round(mining_sqm / 4046.8564224, 2)
                },
                "classes_breakdown": lulc_table
            },
            "urban_development_zones": urban_zones_summary,
            "construction_suitability_zones": suitability_classes,
            "road_accessibility": road_accessibility_info,
            "water_bodies_and_drainage": {
                "water_body_area_acres": round(water_sqm / 4046.8564224, 2),
                "buffer_corridors": [{"buffer": k, "area_acres": round(v / 4046.8564224, 2)} for k, v in wb_buffers.items()]
            },
            "flood_prone_screening": {
                "concentric_drainage_rings": [{"ring": k, "area_acres": round(v / 4046.8564224, 2)} for k, v in flood_buffer_breakdown.items()],
                "warning": "DRAINAGE BUFFER PROXY ONLY (1km - 5km). 2D hydrodynamic flood depth model not present in dataset."
            },
            "slope_and_elevation": {
                "slope_classes": [{"slope_class": k, "area_acres": round(v / 4046.8564224, 2), "pct": round(v/area_sqm*100, 1) if area_sqm>0 else 0} for k, v in slope_breakdown.items()],
                "elevation_contours": {
                    "min_elevation_m": min(contour_elevations) if contour_elevations else 520.0,
                    "max_elevation_m": max(contour_elevations) if contour_elevations else 590.0,
                    "contours_sampled": len(contour_elevations)
                }
            },
            "soil_and_geomorphology": {
                "soil_series": list(soil_series_found),
                "landforms": list(landforms_found),
                "geotechnical_note": "Pedological soil classification only; geotechnical safe bearing capacity (SBC) requires site borehole investigation."
            },
            "environmental_constraints": {
                "total_constrained_acres": restricted_acres,
                "percentage_constrained": round((restricted_acres / area_acres) * 100, 1) if area_acres > 0 else 0.0,
                "constraints_list": [
                    f"Water body protection buffer corridors: {round(water_sqm/4046.8564224, 2)} acres",
                    f"Quarry / brick kiln excavation hazards: {round(mining_sqm/4046.8564224, 2)} acres",
                    f"Forest conservation zones: {round(forest_sqm/4046.8564224, 2)} acres"
                ]
            },
            "land_availability": {
                "status_breakdown": [
                    {"category": "Vacant / Wasteland (Scrub/Stony)", "acres": round(vacant_sqm / 4046.8564224, 2), "status": "Potentially Available for Development Screening (Subject to Title/Environmental Clearance)"},
                    {"category": "Agricultural Land (Crop/Plantation/Fallow)", "acres": round(agricultural_sqm / 4046.8564224, 2), "status": "Protected Agricultural Land (Section 95 DC Conversion Mandatory under KLR Act)"},
                    {"category": "Built-up Settlements", "acres": round(residential_sqm / 4046.8564224, 2), "status": "Existing Settlement / Infill Only"},
                    {"category": "Water Bodies & Riparian Buffers", "acres": round(water_sqm / 4046.8564224, 2), "status": "Strict Environmental Exclusion Zone (Non-buildable)"}
                ],
                "legal_disclaimer": "No land is classified as legally available for sale or open construction without verified title ownership, Encumbrance Certificate (EC), and statutory revenue approvals."
            },
            "suitability_assessment": suitability_assessment,
            "cost_analysis": cost_analysis,
            "environmental_properties": self._get_village_environmental_properties(village_name),
            "available_village_layers": [
                {"id": "boundary", "name": "Village Boundary", "enabled": True},
                {"id": "lulc", "name": "Land Use / Land Cover (LULC)", "enabled": True},
                {"id": "urban_zones", "name": "All Urban Zones (Composite)", "enabled": True},
                {"id": "urban_zone1", "name": "Zone 1 (High Valuation / Central)", "enabled": True},
                {"id": "urban_zone2", "name": "Zone 2 (Moderate-High Valuation)", "enabled": True},
                {"id": "urban_zone3", "name": "Zone 3 (Favorable Affordability)", "enabled": True},
                {"id": "urban_zone4", "name": "Zone 4 (Peripheral / Economic)", "enabled": True},
                {"id": "soil", "name": "Soil Classification Map", "enabled": False},
                {"id": "slope", "name": "Slope Classification Map", "enabled": False},
                {"id": "contour_589m", "name": "Elevation Contours", "enabled": False},
                {"id": "rainfall", "name": "Rainfall Isohyets", "enabled": False},
                {"id": "suitability", "name": "Construction Suitability (AHP)", "enabled": False},
                {"id": "roads", "name": "Road Proximity & Corridors", "enabled": False},
                {"id": "waterbodies", "name": "Water Bodies & Buffers", "enabled": False},
                {"id": "flood_risk", "name": "Drainage / Flood Risk Rings", "enabled": False}
            ]
        }

        # Cache the result
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2)
        except Exception as e:
            print(f"Failed to cache village analysis: {e}")

        return result

    def _get_village_environmental_properties(self, village_name):
        """Helper to safely query area-wise environmental properties across village boundary."""
        try:
            from environmental_service import environmental_service
            return environmental_service.analyze_village_environment(village_name, self)
        except Exception as e:
            print(f"Error computing village environmental properties: {e}")
            return None

    def get_village_lulc_summary(self, village_name):
        """
        Returns summary of LULC parcels intersecting the selected village boundary,
        including total source dataset count (45,743) and counts/areas for each of the 6 classes.
        """
        key = (village_name or "").strip().lower()
        v_meta = self.villages.get(key)
        if not v_meta:
            for k, meta in self.villages.items():
                if k == key or k == key + 'a' or key == k + 'a' or k.replace(' ', '') == key.replace(' ', ''):
                    v_meta = meta
                    key = k
                    break
        if not v_meta:
            return {"found": False, "error": f"Village '{village_name}' not found."}

        cache_file = os.path.join(self.layer_cache_dir, f"{key}_lulc_summary.json")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

        poly, _ = self.get_village_polygon_utm(village_name)
        if not poly:
            return {"found": False, "error": f"Geometry not found for village '{village_name}'."}

        self._init_lulc_index()
        if not self._lulc_tree:
            return {"found": False, "error": "LULC dataset or spatial index unavailable."}

        candidates = self._lulc_tree.query(poly)
        intersecting = [idx for idx in candidates if self._lulc_data[idx][1].intersects(poly)]

        classes_summary = {}
        for lid, opt in self.LULC_OPTIONS.items():
            classes_summary[lid] = {
                "layer_id": lid,
                "display_name": opt["display_name"],
                "source_class": opt["source_class"],
                "source_field": opt["source_field"],
                "color": opt["color"],
                "description": opt["description"],
                "count": 0,
                "area_sqm": 0.0,
                "area_acres": 0.0
            }

        total_area_sqm = 0.0
        for idx in intersecting:
            rec = self._lulc_data[idx][2]
            c_name = rec.get("LULC_Desc_", "")
            g_utm = self._lulc_data[idx][1]
            sqm = float(rec.get("Shape_Area") or g_utm.area)
            total_area_sqm += sqm

            for lid, opt in self.LULC_OPTIONS.items():
                if c_name == opt["source_class"]:
                    classes_summary[lid]["count"] += 1
                    classes_summary[lid]["area_sqm"] += sqm
                    classes_summary[lid]["area_acres"] += sqm / 4046.8564224
                    break

        for lid in classes_summary:
            classes_summary[lid]["area_sqm"] = round(classes_summary[lid]["area_sqm"], 2)
            classes_summary[lid]["area_acres"] = round(classes_summary[lid]["area_acres"], 2)

        summary_data = {
            "found": True,
            "village_name": v_meta["name"],
            "selected_village": v_meta["name"],
            "total_source_features": 45743,
            "source_dataset": "LULCMAP.shp (Karnataka State Remote Sensing Applications Centre - KSRSAC)",
            "data_availability_status": "Verified (100% Coverage, 45,743 features)",
            "village_total_features": len(intersecting),
            "village_total_area_acres": round(total_area_sqm / 4046.8564224, 2),
            "classes": classes_summary
        }

        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(summary_data, f)
        except Exception:
            pass

        return summary_data

    def get_village_layer_cache_path(self, village_name, layer_id, buffer_distance=None):
        """Returns the cache file path for a village layer."""
        key = (village_name or "").strip().lower()
        cache_key = f"{key}_{layer_id}_{buffer_distance}" if buffer_distance else f"{key}_{layer_id}"
        return os.path.join(self.layer_cache_dir, f"{cache_key}.geojson")

    def get_village_layer_geojson(self, village_name, layer_id, buffer_distance=None):
        """
        Returns GeoJSON features of a specific GIS layer clipped/filtered within the village boundary.
        Supports independent urban zones (urban_zone1..4), road network, and projected road proximity buffers.
        """
        key = (village_name or "").strip().lower()
        v_meta = self.villages.get(key)
        if not v_meta:
            for k, meta in self.villages.items():
                if k == key or k == key + 'a' or key == k + 'a' or k.replace(' ', '') == key.replace(' ', ''):
                    v_meta = meta
                    key = k
                    break
        if not v_meta:
            return {"type": "FeatureCollection", "features": [], "error": f"Village '{village_name}' not found."}

        cache_key = f"{key}_{layer_id}_{buffer_distance}" if buffer_distance else f"{key}_{layer_id}"
        cache_file = os.path.join(self.layer_cache_dir, f"{cache_key}.geojson")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

        poly, _ = self.get_village_polygon_utm(village_name)
        if not poly:
            return {"type": "FeatureCollection", "features": [], "error": "Invalid village geometry"}

        bbox_utm = poly.bounds
        features = []

        # Target TC mapping for independent urban zones
        zone_tc_map = {
            "urban_zone1": 7400000.0,
            "urban_zone2": 7200000.0,
            "urban_zone3": 8000000.0,
            "urban_zone4": 7600000.0
        }
        target_tc = zone_tc_map.get(layer_id)

        # ---------------------------------------------------------------------
        # SPECIAL HANDLER: Road Proximity Buffers (100m, 250m, 500m, 1km)
        # ---------------------------------------------------------------------
        if layer_id.startswith("road_proximity") or layer_id == "road_buffer":
            dist = 250
            if buffer_distance:
                try:
                    dist = int(buffer_distance)
                except Exception:
                    dist = 250
            elif "_100m" in layer_id:
                dist = 100
            elif "_250m" in layer_id:
                dist = 250
            elif "_500m" in layer_id:
                dist = 500
            elif "_1km" in layer_id or "_1000m" in layer_id:
                dist = 1000

            dist_text = f"{dist} m" if dist < 1000 else f"{dist // 1000} km"
            roads_shp = os.path.join(self.data_dir, "road_proximity_map", "ROAD_PROXIMITY_MAP.shp")
            if not os.path.exists(roads_shp):
                return {
                    "type": "FeatureCollection",
                    "layer_id": layer_id,
                    "village_name": v_meta["name"],
                    "features": [],
                    "warning": "Road network dataset ROAD_PROXIMITY_MAP.shp is unavailable."
                }

            try:
                exp_poly = poly.buffer(dist)
                relevant_roads = []
                road_types = set()
                with shapefile.Reader(roads_shp) as sf:
                    for s_rec in sf.iterShapeRecords():
                        r_shape = shape(s_rec.shape.__geo_interface__)
                        if exp_poly.intersects(r_shape):
                            relevant_roads.append(r_shape)
                            rec_d = s_rec.record.as_dict()
                            rtype = rec_d.get("LULC_Des_2") or rec_d.get("LULC_Des_1")
                            if rtype:
                                road_types.add(rtype)

                if not relevant_roads:
                    return {
                        "type": "FeatureCollection",
                        "layer_id": layer_id,
                        "village_name": v_meta["name"],
                        "buffer_distance_m": dist,
                        "buffer_distance_text": dist_text,
                        "features": [],
                        "warning": "No road network data available for this village."
                    }

                from shapely.ops import unary_union
                road_union = unary_union(relevant_roads)
                raw_buf = road_union.buffer(dist)
                clipped = poly.intersection(raw_buf)

                if clipped.is_empty:
                    return {
                        "type": "FeatureCollection",
                        "layer_id": layer_id,
                        "village_name": v_meta["name"],
                        "buffer_distance_m": dist,
                        "buffer_distance_text": dist_text,
                        "features": [],
                        "warning": f"No land within {dist_text} of road network in {v_meta['name']}."
                    }

                if clipped.geom_type == "GeometryCollection":
                    polys = [g for g in clipped.geoms if g.geom_type in ("Polygon", "MultiPolygon") and not g.is_empty]
                    clipped = unary_union(polys) if polys else None

                if not clipped or clipped.is_empty or clipped.geom_type not in ("Polygon", "MultiPolygon"):
                    return {
                        "type": "FeatureCollection",
                        "layer_id": layer_id,
                        "village_name": v_meta["name"],
                        "buffer_distance_m": dist,
                        "buffer_distance_text": dist_text,
                        "features": [],
                        "warning": f"No land within {dist_text} of road network in {v_meta['name']}."
                    }

                clipped_wgs = mapping(clipped)
                clipped_wgs["coordinates"] = self._tf_coords_to_wgs(clipped_wgs["coordinates"])

                area_sqm = round(clipped.area, 2)
                area_acres = round(clipped.area / 4046.8564224, 2)
                pct = round((clipped.area / poly.area) * 100, 1)

                feat = {
                    "type": "Feature",
                    "properties": {
                        "name": f"{dist_text} Road Proximity Buffer",
                        "layer_id": f"road_proximity_{dist}m",
                        "buffer_distance": dist_text,
                        "buffer_distance_m": dist,
                        "buffer_distance_text": dist_text,
                        "village_name": v_meta["name"],
                        "selected_village": v_meta["name"],
                        "area_sqm": area_sqm,
                        "area_acres": area_acres,
                        "pct_of_village": pct,
                        "road_dataset_source": "data/road_proximity_map/ROAD_PROXIMITY_MAP.shp",
                        "road_dataset": "ROAD_PROXIMITY_MAP.shp (State Highways, National Highways, Major District & City Roads)",
                        "relevant_road_features": ", ".join(sorted(road_types)) if road_types else "Verified Road Network",
                        "relevant_road_types": ", ".join(sorted(road_types)) if road_types else "Verified Road Network",
                        "analytical_limitations": "Straight-line spatial proximity buffer in projected metric CRS (EPSG:32643 UTM Zone 43N). Screening proxy only; does not verify physical road access, driveway connections, or curb-cut permissions.",
                        "analytical_limitations_warning": "Straight-line spatial proximity buffer in projected metric CRS (EPSG:32643 UTM Zone 43N). Screening proxy only; does not verify physical road access, driveway connections, or curb-cut permissions."
                    },
                    "geometry": clipped_wgs
                }

                fc = {
                    "type": "FeatureCollection",
                    "layer_id": layer_id,
                    "village_name": v_meta["name"],
                    "buffer_distance_m": dist,
                    "buffer_distance_text": dist_text,
                    "total_features": 1,
                    "features": [feat]
                }
                try:
                    with open(cache_file, "w", encoding="utf-8") as f:
                        json.dump(fc, f)
                except Exception:
                    pass
                return fc
            except Exception as e:
                print(f"Error computing road proximity for {village_name}: {e}")
                return {"type": "FeatureCollection", "features": [], "error": str(e)}

        # ---------------------------------------------------------------------
        # SPECIAL HANDLER: Land Use / Land Cover (LULC) Parcels (45,743 features)
        # ---------------------------------------------------------------------
        if layer_id == "lulc" or layer_id.startswith("lulc_"):
            self._init_lulc_index()
            if not self._lulc_tree:
                return {"type": "FeatureCollection", "features": [], "error": "LULC dataset or index unavailable."}

            target_class = None
            opt_info = None
            if layer_id in self.LULC_OPTIONS:
                opt_info = self.LULC_OPTIONS[layer_id]
                target_class = opt_info["source_class"]

            candidates = self._lulc_tree.query(poly)
            features = []

            for idx in candidates:
                rec = self._lulc_data[idx][2]
                c_name = rec.get("LULC_Desc_", "")
                if target_class and c_name != target_class:
                    continue

                g_utm = self._lulc_data[idx][1]
                if not g_utm.intersects(poly):
                    continue

                # Preserve original geometry without clipping/modification
                try:
                    g_wgs = mapping(shp_transform(self.t_utm_to_wgs.transform, g_utm))
                except Exception:
                    g_wgs = mapping(g_utm)
                    g_wgs["coordinates"] = self._tf_coords_to_wgs(g_wgs["coordinates"])

                raw_area_sqm = float(rec.get("Shape_Area") or g_utm.area)
                raw_length_m = float(rec.get("SHAPE_Leng") or g_utm.length)

                props = dict(rec)
                props["feature_id"] = rec.get("OBJECTID")
                props["original_feature_id"] = rec.get("OBJECTID")
                props["lulc_classification"] = f"{rec.get('LULC_Desc_')} – {rec.get('LULC_Desc1')}"
                props["lulc_category"] = rec.get("LULC_Desc_")
                props["lulc_subclass"] = rec.get("LULC_Desc1")
                props["lulc_detail"] = rec.get("LULC_Des_1") or rec.get("LULC_Desc1")
                props["source_class_label"] = rec.get("LULC_Desc_")
                props["area_sqm"] = round(raw_area_sqm, 2)
                props["area_acres"] = round(raw_area_sqm / 4046.8564224, 2)
                props["perimeter_m"] = round(raw_length_m, 2)
                props["village_name"] = v_meta["name"]
                props["selected_village"] = v_meta["name"]
                props["dataset_source"] = "LULCMAP.shp (Karnataka State Remote Sensing Applications Centre - KSRSAC)"
                props["source_dataset"] = "LULCMAP.shp"
                props["data_source"] = "LULCMAP.shp"
                props["lulc_code"] = rec.get("LULC_Code") or rec.get("LULC_CODE")
                props["source_dataset_features"] = 45743
                props["cadastral_notice"] = "LULC land-cover parcel boundary derived from satellite imagery (KSRSAC). Not a legal revenue cadastre survey parcel; no ownership records associated."
                props["_layer_id"] = layer_id

                features.append({
                    "type": "Feature",
                    "properties": props,
                    "geometry": g_wgs
                })

            fc = {
                "type": "FeatureCollection",
                "layer_id": layer_id,
                "village_name": v_meta["name"],
                "total_features": len(features),
                "source_dataset_features": 45743,
                "dataset_source": "LULCMAP.shp (KSRSAC)",
                "data_availability_status": "Verified (100% Coverage, 45,743 features)",
                "features": features
            }
            if len(features) == 0:
                fc["warning"] = f"No {opt_info['display_name'] if opt_info else 'LULC'} features in {v_meta['name']}."

            try:
                with open(cache_file, "w", encoding="utf-8") as f:
                    json.dump(fc, f)
            except Exception:
                pass
            return fc

        # Map layer_id to shapefile
        layer_map = {
            "boundary": (os.path.join(self.data_dir, "bagalkot_villages", "VILLAGE_MAP_BGK_GHAT_F1.shp"), "utm", False),
            "lulc": (os.path.join(self.data_dir, "lulc_map", "LULCMAP.shp"), "utm", False),
            "urban_zones": (os.path.join(self.data_dir, "urban_affordability_final", "URBAN_AFFORDABAILITY_MAP_FINAL.shp"), "utm", False),
            "urban_zone1": (os.path.join(self.data_dir, "urban_affordability_final", "URBAN_AFFORDABAILITY_MAP_FINAL.shp"), "utm", False),
            "urban_zone2": (os.path.join(self.data_dir, "urban_affordability_final", "URBAN_AFFORDABAILITY_MAP_FINAL.shp"), "utm", False),
            "urban_zone3": (os.path.join(self.data_dir, "urban_affordability_final", "URBAN_AFFORDABAILITY_MAP_FINAL.shp"), "utm", False),
            "urban_zone4": (os.path.join(self.data_dir, "urban_affordability_final", "URBAN_AFFORDABAILITY_MAP_FINAL.shp"), "utm", False),
            "suitability": (os.path.join(self.data_dir, "urban_feasibility_composite", "URBANFEASIBILITY_MAP.shp"), "utm", False),
            "roads": (os.path.join(self.data_dir, "road_proximity_map", "ROAD_PROXIMITY_MAP.shp"), "utm", False),
            "road_network": (os.path.join(self.data_dir, "road_proximity_map", "ROAD_PROXIMITY_MAP.shp"), "utm", False),
            "waterbodies": (os.path.join(self.data_dir, "waterbody_proximity", "WATERBODY_PROXIMITY_MAP.shp"), "utm", False),
            "water": (os.path.join(self.data_dir, "waterbody_proximity", "WATERBODY_PROXIMITY_MAP.shp"), "utm", False),
            "waterbody_proximity": (os.path.join(self.data_dir, "waterbody_proximity", "WATERBODY_PROXIMITY_MAP.shp"), "utm", False),
            "flood_risk": (os.path.join(self.data_dir, "flood_risk_map", "FLOOD_MAP.shp"), "polyconic", False),
            "flood_risk_map": (os.path.join(self.data_dir, "flood_risk_map", "FLOOD_MAP.shp"), "polyconic", False),
            "slope": (os.path.join(self.data_dir, "slope_map", "SLOPEMAP.shp"), "polyconic", False),
            "slope_map": (os.path.join(self.data_dir, "slope_map", "SLOPEMAP.shp"), "polyconic", False),
            "soil": (os.path.join(self.data_dir, "soil_map", "SOILMAP.shp"), "polyconic", False),
            "soil_map": (os.path.join(self.data_dir, "soil_map", "SOILMAP.shp"), "polyconic", False),
            "geomorphology": (os.path.join(self.data_dir, "geomorphology_map", "GEOMORPHOLOGY.shp"), "polyconic", False),
            "geomorphology_map": (os.path.join(self.data_dir, "geomorphology_map", "GEOMORPHOLOGY.shp"), "polyconic", False),
            "contour_589m": (os.path.join(self.data_dir, "contour_589m", "CONTOUR_589M.shp"), "wgs84", False),
            "contour": (os.path.join(self.data_dir, "contour_589m", "CONTOUR_589M.shp"), "wgs84", False),
            "rainfall": (os.path.join(self.data_dir, "rainfall_stations", "RAINFALL2023.shp"), "wgs84", False),
            "rainfall_stations": (os.path.join(self.data_dir, "rainfall_stations", "RAINFALL2023.shp"), "wgs84", False)
        }

        if layer_id == "boundary":
            b_feat = self.get_village_boundary_geojson(village_name)
            fc = {"type": "FeatureCollection", "layer_id": "boundary", "village_name": v_meta["name"], "features": [b_feat] if b_feat else []}
            return fc

        if layer_id not in layer_map:
            return {"type": "FeatureCollection", "features": [], "error": f"Layer '{layer_id}' not found."}

        shp_path, crs_type, _ = layer_map[layer_id]
        if not os.path.exists(shp_path):
            return {"type": "FeatureCollection", "features": [], "error": f"Layer file '{shp_path}' not found."}

        b_feat = self.get_village_boundary_geojson(village_name)
        poly_wgs = shape(b_feat["geometry"]) if (b_feat and "geometry" in b_feat) else None
        bbox_wgs = poly_wgs.bounds if poly_wgs else None

        try:
            with shapefile.Reader(shp_path) as sf:
                for s_rec in sf.iterShapeRecords():
                    rec_props = s_rec.record.as_dict()
                    if target_tc is not None and rec_props.get("TC") != target_tc:
                        continue

                    sb = s_rec.shape.bbox
                    if crs_type == "wgs84":
                        if not poly_wgs:
                            continue
                        if sb[0] > bbox_wgs[2] or sb[2] < bbox_wgs[0] or sb[1] > bbox_wgs[3] or sb[3] < bbox_wgs[1]:
                            continue
                        p = shape(s_rec.shape.__geo_interface__)
                        if poly_wgs.intersects(p):
                            inter = poly_wgs.intersection(p)
                            if inter.is_empty:
                                continue
                            if inter.geom_type == "GeometryCollection":
                                lines = [g for g in inter.geoms if g.geom_type in ("LineString", "MultiLineString") and not g.is_empty]
                                if not lines:
                                    continue
                                from shapely.ops import unary_union
                                inter = unary_union(lines)
                            if inter.geom_type not in ("LineString", "MultiLineString") or inter.is_empty:
                                continue
                            inter_wgs = mapping(inter)
                            props = s_rec.record.as_dict()
                            props["_village"] = v_meta["name"]
                            features.append({
                                "type": "Feature",
                                "properties": props,
                                "geometry": inter_wgs
                            })
                        continue

                    if crs_type == "polyconic":
                        p = self._transform_polyconic_to_utm(s_rec.shape.__geo_interface__)
                    else:
                        if sb[0] > bbox_utm[2] or sb[2] < bbox_utm[0] or sb[1] > bbox_utm[3] or sb[3] < bbox_utm[1]:
                            continue
                        p = shape(s_rec.shape.__geo_interface__)

                    if poly.intersects(p):
                        inter = poly.intersection(p)
                        if inter.is_empty:
                            continue
                        
                        if inter.geom_type == "GeometryCollection":
                            polys = [g for g in inter.geoms if g.geom_type in ("Polygon", "MultiPolygon") and not g.is_empty]
                            if not polys:
                                continue
                            from shapely.ops import unary_union
                            inter = unary_union(polys)
                        
                        if inter.geom_type not in ("Polygon", "MultiPolygon") or inter.is_empty:
                            continue

                        # Convert intersection geometry to WGS 84
                        inter_wgs = mapping(inter)
                        inter_wgs["coordinates"] = self._tf_coords_to_wgs(inter_wgs["coordinates"])

                        props = s_rec.record.as_dict()
                        tc_val = props.get("TC")
                        if tc_val == 7400000.0:
                            props["_zone"] = "Zone 1"
                            props["zone_classification"] = "Zone 1 – Central / High"
                            props["zone_id"] = f"Zone 1 (TC: 74 Lakhs)"
                        elif tc_val == 7200000.0:
                            props["_zone"] = "Zone 2"
                            props["zone_classification"] = "Zone 2 – Moderate-High"
                            props["zone_id"] = f"Zone 2 (TC: 72 Lakhs)"
                        elif tc_val == 8000000.0:
                            props["_zone"] = "Zone 3"
                            props["zone_classification"] = "Zone 3 – Favorable"
                            props["zone_id"] = f"Zone 3 (TC: 80 Lakhs)"
                        elif tc_val == 7600000.0:
                            props["_zone"] = "Zone 4"
                            props["zone_classification"] = "Zone 4 – Peripheral"
                            props["zone_id"] = f"Zone 4 (TC: 76 Lakhs)"
                        else:
                            props["_zone"] = "Zone"
                            props["zone_classification"] = "Urban Development Zone"
                            props["zone_id"] = "Zone"

                        props["_inter_area_sqm"] = round(inter.area, 2)
                        props["_inter_area_acres"] = round(inter.area / 4046.8564224, 2)
                        props["area_sqm"] = round(inter.area, 2)
                        props["area_acres"] = round(inter.area / 4046.8564224, 2)
                        props["village_name"] = v_meta["name"]
                        props["_village"] = v_meta["name"]

                        if layer_id in ("urban_zones", "urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4"):
                            props["data_source"] = "URBAN_AFFORDABAILITY_MAP_FINAL.shp & AHP Composite Model"
                            ru = self._get_road_union()
                            if ru is not None:
                                dist_to_road = round(inter.distance(ru), 1)
                                centroid_dist = round(inter.centroid.distance(ru), 1)
                                props["road_proximity_distance_m"] = dist_to_road
                                props["road_proximity_m"] = dist_to_road
                                props["road_proximity_centroid_m"] = centroid_dist
                                props["road_proximity_text"] = "0 m (Direct Road Frontage)" if dist_to_road == 0 else f"{dist_to_road} m"
                            else:
                                props["road_proximity_distance_m"] = None
                                props["road_proximity_m"] = None
                                props["road_proximity_text"] = "Road dataset unavailable"
                        elif layer_id in ("roads", "road_network"):
                            rtype = props.get("LULC_Des_2") or props.get("LULC_Des_1") or "Road Corridor"
                            props["road_type"] = rtype
                            props["road_name"] = f"{rtype} Corridor"
                            props["road_category"] = props.get("LULC_Desc1") or "Transportation"
                            props["road_length_m"] = round(props.get("SHAPE_Leng", 0), 2)
                            props["data_source"] = "ROAD_PROXIMITY_MAP.shp (KSRSAC Highway & Major Road Network)"
                            props["analytical_note"] = "Authentic road corridor polygon delineated in KSRSAC LULC / Transportation network."

                        features.append({
                            "type": "Feature",
                            "properties": props,
                            "geometry": inter_wgs
                        })

            fc = {
                "type": "FeatureCollection",
                "layer_id": layer_id,
                "village_name": v_meta["name"],
                "total_features": len(features),
                "features": features
            }
            if layer_id in ("roads", "road_network") and len(features) == 0:
                fc["warning"] = "No road network data available for this village."

            # Cache the layer GeoJSON
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(fc, f)

            return fc

        except Exception as e:
            print(f"Error fetching village layer {layer_id} for {village_name}: {e}")
            return {"type": "FeatureCollection", "features": [], "error": str(e)}
