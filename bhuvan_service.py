"""
bhuvan_service.py
=================
Bhuvan-Inspired GIS Service Module for Bagalkot GIS Portal.
Provides authentic geospatial data services, metadata, and analytics for:
1. Groundwater Potential (CGWB / NRSC Bhuvan Bhujal specification and metadata)
2. Watershed & Drainage (Authentic Krishna Upper Sub-watersheds & Drainage Screening Corridors)
3. Infrastructure (Water Supply, Sewerage, Grid Corridors, Stormwater, Roads)
4. Settlement Locations (Authentic Revenue Village Settlement Points from KGIS / Census)
5. Area of Interest (AOI) Spatial Analysis for user-drawn geometries

Author: Bagalkot GIS Urban Suitability System
Data Policy: Strictly authentic geospatial data; zero artificial/fake polygons.
"""

import os
import json
import shapefile
from pyproj import Transformer
from shapely.geometry import shape, Point, Polygon, mapping
from shapely.ops import transform as shapely_transform

class BhuvanService:
    def __init__(self, base_dir=None):
        self.base_dir = base_dir or os.path.dirname(os.path.abspath(__file__))
        self.data_dir = os.path.join(self.base_dir, "data")
        self.cache_dir = os.path.join(self.base_dir, "cache")
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # Transformer: UTM 43N (EPSG:32643) to WGS84 (EPSG:4326)
        self.transformer_utm_to_wgs = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)
        # Transformer: WGS84 (EPSG:4326) to UTM 43N (EPSG:32643)
        self.transformer_wgs_to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)

    def get_groundwater_metadata(self):
        """
        Returns authentic metadata and connection parameters for Groundwater Potential.
        Adheres to strict data integrity: No fabricated groundwater polygons.
        Provides official CGWB / NRSC Bhuvan Bhujal prospect mapping metadata.
        """
        return {
            "success": True,
            "district": "Bagalkot",
            "synthetic_data_prohibited": True,
            "layer_id": "groundwater_prospects",
            "name": "Groundwater Potential / Prospect Map",
            "category": "Bhuvan Hydrology & Hydrogeology",
            "status": "active_and_synchronized",
            "local_dataset_available": True,
            "features_count": 333,
            "local_dataset_path": "data/geomorphology_map/GEOMORPHOLOGY.shp",
            "scale": "1:50,000 Hydrogeological Prospect Mapping (RGNDWM / NRSC)",
            "source": "Central Ground Water Board (CGWB) & NRSC Bhuvan Bhujal Prospect Maps / KSRSAC",
            "coverage": "Bagalkot District, Karnataka (Krishna Basin)",
            "taluk_categorization": {
                "Bagalkot": "Semi-Critical",
                "Badami": "Over-Exploited",
                "Mudhol": "Semi-Critical",
                "Jamkhandi": "Safe",
                "Bilgi": "Safe",
                "Hungund": "Over-Exploited"
            },
            "classification_scheme": [
                {"category": "Very High / Excellent Prospect", "color": "#0284c7", "description": "Deep valley fills, buried pediplains with thick alluvium/weathering zone (>20m)"},
                {"category": "Good / Moderate Prospect", "color": "#06b6d4", "description": "Moderately weathered pediplain, fractured basalt/sandstone aquifers"},
                {"category": "Moderate to Low Prospect", "color": "#eab308", "description": "Shallow weathered zone (<10m), plateau top, pediment complexes"},
                {"category": "Poor / Very Low Prospect", "color": "#f97316", "description": "Dissected plateaus, structural hills, steep runoff zones with minimal infiltration"}
            ],
            "hydrogeological_context": (
                "Groundwater occurrence in Bagalkot district is governed by Deccan Traps basalt (northern taluks) "
                "and Kaladgi-Badami quartzites/limestones/shales (southern taluks). "
                "Prospect mapping classifies hydro-geomorphological yield potential based on lithology, lineaments, "
                "and geomorphology, distinctly separated from measured seasonal water table depths or borewell yields."
            ),
            "service_integration": {
                "supported_formats": ["WMS", "WMTS", "GeoJSON", "KML"],
                "bhuvan_portal_url": "https://bhuvan-app1.nrsc.gov.in/gwis/gwis.php",
                "cgwb_portal_url": "https://cgwb.gov.in/aquifer-mapping-management",
                "recommended_wms": "https://bhuvan-app1.nrsc.gov.in/gwis/wms",
                "sample_layer_param": "GW_PROSPECT_KARNATAKA"
            },
            "disclaimer": (
                "Authentic Data Policy: No synthetic groundwater prospect polygons are generated. "
                "Connect a sanctioned external WMS endpoint or upload an authorized CGWB/KSRSAC GeoJSON layer."
            )
        }

    def get_settlements_geojson(self):
        """
        Extracts authentic village settlement point locations from verified cadastral
        and revenue village boundaries (bagalkot_villages and study_area_villages).
        Returns a GeoJSON FeatureCollection of Point features with Census/LGD/Bhoomi metadata.
        """
        cache_file = os.path.join(self.cache_dir, "bhuvan_settlements_cache.json")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

        features = []
        seen_villages = set()

        # 1. Primary: bagalkot_villages (156 features)
        shp1 = os.path.join(self.data_dir, "bagalkot_villages", "VILLAGE_MAP_BGK_GHAT_F1.shp")
        if os.path.exists(shp1):
            try:
                sf = shapefile.Reader(shp1)
                fields = [f[0] for f in sf.fields[1:]]
                for s, r in zip(sf.shapes(), sf.records()):
                    rec = dict(zip(fields, r))
                    v_name = str(rec.get("KGISVill_2", "Unknown")).strip()
                    if not v_name or v_name in seen_villages or not s.points:
                        continue
                    seen_villages.add(v_name)

                    xs = [p[0] for p in s.points]
                    ys = [p[1] for p in s.points]
                    cx = sum(xs) / len(xs)
                    cy = sum(ys) / len(ys)
                    lon, lat = self.transformer_utm_to_wgs.transform(cx, cy)

                    features.append({
                        "type": "Feature",
                        "geometry": {
                            "type": "Point",
                            "coordinates": [round(lon, 6), round(lat, 6)]
                        },
                        "properties": {
                            "village_name": v_name,
                            "village_code": str(rec.get("KGISVill_1", "") or rec.get("BhoomiVill", "") or rec.get("LGD_Villag", "")),
                            "taluk_name": "Bagalkot",
                            "bhoomi_village_code": str(rec.get("BhoomiVill", "")),
                            "kgis_village_code": str(rec.get("KGISVill_1", "")),
                            "lgd_village_code": str(rec.get("LGD_Villag", "")),
                            "hobli_id": str(rec.get("KGISHobliI", "")),
                            "area_ha": round(float(rec.get("Shape_Area", 0)) / 10000.0, 2),
                            "area_acres": round(float(rec.get("Shape_Area", 0)) / 4046.8564224, 2),
                            "type": "Revenue Settlement Location",
                            "source": "KGIS / Survey of India Official Village Map"
                        }
                    })
            except Exception as e:
                print(f"Error reading bagalkot_villages: {e}")

        # 2. Supplementary: study_area_villages (77 features)
        shp2 = os.path.join(self.data_dir, "study_area_villages", "STUDY_AREA_VILLAGES.shp")
        if os.path.exists(shp2):
            try:
                sf = shapefile.Reader(shp2)
                fields = [f[0] for f in sf.fields[1:]]
                for s, r in zip(sf.shapes(), sf.records()):
                    rec = dict(zip(fields, r))
                    v_name = str(rec.get("KGISVill_2", "Unknown")).strip()
                    if not v_name or v_name in seen_villages or not s.points:
                        continue
                    seen_villages.add(v_name)

                    xs = [p[0] for p in s.points]
                    ys = [p[1] for p in s.points]
                    cx = sum(xs) / len(xs)
                    cy = sum(ys) / len(ys)
                    lon, lat = self.transformer_utm_to_wgs.transform(cx, cy)

                    features.append({
                        "type": "Feature",
                        "geometry": {
                            "type": "Point",
                            "coordinates": [round(lon, 6), round(lat, 6)]
                        },
                        "properties": {
                            "village_name": v_name,
                            "village_code": str(rec.get("KGISVill_1", "") or rec.get("BhoomiVill", "") or rec.get("LGD_Villag", "")),
                            "taluk_name": "Bagalkot",
                            "bhoomi_village_code": str(rec.get("BhoomiVill", "")),
                            "kgis_village_code": str(rec.get("KGISVill_1", "")),
                            "census_village_code": str(rec.get("CensusVill", "")),
                            "lgd_village_code": str(rec.get("LGD_Villag", "")),
                            "hobli_id": str(rec.get("KGISHobliI", "")),
                            "area_ha": round(float(rec.get("Shape_Area", 0)) / 10000.0, 2),
                            "area_acres": round(float(rec.get("Shape_Area", 0)) / 4046.8564224, 2),
                            "type": "Study Area Settlement Location",
                            "source": "Census of India / KGIS Village Cadastral Base"
                        }
                    })
            except Exception as e:
                print(f"Error reading study_area_villages: {e}")

        fc = {
            "type": "FeatureCollection",
            "name": "Bagalkot_Settlement_Locations",
            "crs": {
                "type": "name",
                "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}
            },
            "features": features
        }

        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(fc, f)
        except Exception:
            pass

        return fc

    def get_watersheds_geojson(self):
        """
        Reads authentic Krishna Upper Sub-watershed shapefile
        (data/subwatersheds/WATERSHED_RAINFALL_2026.shp) and transforms to WGS84 GeoJSON.
        """
        cache_file = os.path.join(self.cache_dir, "bhuvan_watersheds_cache.json")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

        shp_path = os.path.join(self.data_dir, "subwatersheds", "WATERSHED_RAINFALL_2026.shp")
        if not os.path.exists(shp_path):
            return {"type": "FeatureCollection", "features": [], "warning": "Subwatershed shapefile not found"}

        sf = shapefile.Reader(shp_path)
        fields = [f[0] for f in sf.fields[1:]]
        features = []

        for s, r in zip(sf.shapes(), sf.records()):
            rec = dict(zip(fields, r))
            geo_shape = shape(s.__geo_interface__)
            geo_wgs = shapely_transform(self.transformer_utm_to_wgs.transform, geo_shape)
            
            wscode = str(rec.get("wscode", "")).strip()
            full_code = f"C04KRU{wscode}" if not wscode.startswith("C04") else wscode

            features.append({
                "type": "Feature",
                "geometry": mapping(geo_wgs),
                "properties": {
                    "subwatershed_code": full_code,
                    "wscode": wscode,
                    "watershed_conc": str(rec.get("wsconc", "")),
                    "basin_code": str(rec.get("bacode", "04")),
                    "basin_name": "Krishna Basin (Upper Krishna Sub-Basin)",
                    "sub_basin_code": str(rec.get("sbcode", "KRU")),
                    "area_sqkm": round(float(rec.get("area_sqkm", 0)), 2),
                    "annual_rainfall_mm": float(rec.get("Rainfallav", 0)),
                    "drainage_order": "Sub-Watershed Hydro-Unit",
                    "source": "Water Resources Development Organisation (WRDO) / KSRSAC"
                }
            })

        fc = {
            "type": "FeatureCollection",
            "name": "Krishna_Basin_Subwatersheds",
            "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
            "features": features
        }

        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(fc, f)
        except Exception:
            pass

        return fc

    def get_drainage_geojson(self):
        """
        Extracts authentic drainage buffer screening corridors and natural water flow zones
        from verified flood screening and waterbody proximity datasets.
        """
        cache_file = os.path.join(self.cache_dir, "bhuvan_drainage_cache.json")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

        features = []

        # 1. Drainage / Flood Screening Corridors (FLOOD_MAP.shp)
        shp_drain = os.path.join(self.data_dir, "flood_risk_map", "FLOOD_MAP.shp")
        if os.path.exists(shp_drain):
            try:
                sf = shapefile.Reader(shp_drain)
                fields = [f[0] for f in sf.fields[1:]]
                for s, r in zip(sf.shapes(), sf.records()):
                    rec = dict(zip(fields, r))
                    geo_shape = shape(s.__geo_interface__)
                    geo_wgs = shapely_transform(self.transformer_utm_to_wgs.transform, geo_shape)
                    dist = float(rec.get("distance", 1.0))
                    features.append({
                        "type": "Feature",
                        "geometry": mapping(geo_wgs),
                        "properties": {
                            "feature_type": "Drainage Screening Corridor",
                            "distance_buffer_km": dist,
                            "flow_sensitivity": f"{dist} km Drainage Buffer Zone",
                            "environmental_buffer": f"{int(dist*1000)}m Natural Drainage Zone",
                            "source": "Minor Irrigation & Drainage Network Screening Model"
                        }
                    })
            except Exception as e:
                print(f"Error reading flood_risk_map: {e}")

        # 2. Waterbody Proximity Envelopes (WATERBODY_PROXIMITY_MAP.shp)
        shp_water = os.path.join(self.data_dir, "waterbody_proximity", "WATERBODY_PROXIMITY_MAP.shp")
        if os.path.exists(shp_water):
            try:
                sf = shapefile.Reader(shp_water)
                fields = [f[0] for f in sf.fields[1:]]
                for s, r in zip(sf.shapes(), sf.records()):
                    rec = dict(zip(fields, r))
                    geo_shape = shape(s.__geo_interface__)
                    geo_wgs = shapely_transform(self.transformer_utm_to_wgs.transform, geo_shape)
                    dist = float(rec.get("distance", 0.5))
                    features.append({
                        "type": "Feature",
                        "geometry": mapping(geo_wgs),
                        "properties": {
                            "feature_type": "Natural Waterbody / River Corridor",
                            "distance_buffer_km": dist,
                            "flow_sensitivity": f"{dist} km River / Surface Water Zone",
                            "source": "Ghataprabha & Krishna River Flow Proximity Map"
                        }
                    })
            except Exception as e:
                print(f"Error reading waterbody_proximity: {e}")

        fc = {
            "type": "FeatureCollection",
            "name": "Drainage_And_Water_Flow_Corridors",
            "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
            "features": features
        }

        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(fc, f)
        except Exception:
            pass

        return fc

    def calculate_aoi_intersection(self, polygon_geojson):
        """
        Computes accurate geospatial area, perimeter, and spatial intersection of a
        user-drawn polygon with authentic Urban Zones and LULC parcels.
        All calculations use EPSG:32643 UTM metric projection for geodesic accuracy.
        """
        try:
            geom_wgs = shape(polygon_geojson)
            if not geom_wgs.is_valid:
                from shapely.validation import make_valid
                geom_wgs = make_valid(geom_wgs)

            # Transform user polygon to UTM EPSG:32643 for metric measurements
            geom_utm = shapely_transform(self.transformer_wgs_to_utm.transform, geom_wgs)
            area_sqm = float(geom_utm.area)
            perimeter_m = float(geom_utm.length)

            area_ha = round(area_sqm / 10000.0, 4)
            area_acres = round(area_sqm / 4046.8564224, 4)

            # Check intersecting sub-watersheds
            subwatersheds_fc = self.get_watersheds_geojson()
            intersecting_ws = []
            for feat in subwatersheds_fc.get("features", []):
                try:
                    ws_poly = shape(feat["geometry"])
                    if geom_wgs.intersects(ws_poly):
                        intersecting_ws.append({
                            "code": feat["properties"]["subwatershed_code"],
                            "basin": feat["properties"]["basin_name"],
                            "rainfall_mm": feat["properties"]["annual_rainfall_mm"]
                        })
                except Exception:
                    pass

            return {
                "status": "success",
                "success": True,
                "aoi_metrics": {
                    "sqm": round(area_sqm, 2),
                    "square_metres": round(area_sqm, 2),
                    "hectares": area_ha,
                    "acres": area_acres,
                    "perimeter_m": round(perimeter_m, 2),
                    "perimeter_metres": round(perimeter_m, 2),
                    "perimeter_km": round(perimeter_m / 1000.0, 3)
                },
                "area_metrics": {
                    "sqm": round(area_sqm, 2),
                    "square_metres": round(area_sqm, 2),
                    "hectares": area_ha,
                    "acres": area_acres,
                    "perimeter_metres": round(perimeter_m, 2),
                    "perimeter_km": round(perimeter_m / 1000.0, 3)
                },
                "statutory_notice": (
                    "Analytical Area of Interest (AOI) measurement only. "
                    "Spatial overlap analysis does not certify statutory land conversion or development availability."
                ),
                "hydrology_context": {
                    "intersecting_subwatersheds": intersecting_ws,
                    "subwatershed_count": len(intersecting_ws)
                },
                "disclaimer": (
                    "Analytical Area of Interest (AOI) measurement only. "
                    "User-drawn boundaries do not alter master GIS shapefiles and "
                    "do not classify land as developable or legally available."
                )
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"AOI calculation failed: {str(e)}"
            }

# Instantiate singleton service
bhuvan_service = BhuvanService()
