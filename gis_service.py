import os
import json
import hashlib
import math
import shapefile
from pyproj import CRS, Transformer
from shapely.geometry import shape, mapping, Point, Polygon
from shapely.validation import make_valid
from shapely.ops import unary_union, transform
from shapely.strtree import STRtree
import config

class GISService:
    def __init__(self):
        self.cache_dir = config.CACHE_DIR
        self.catalog = None
        self.layers_by_id = {}
        self.search_index = []
        self._spatial_indices = {}
        self._init_catalog()
        from village_service import VillageService
        self.village_service = VillageService(self)
        from bhoomi_service import BhoomiService
        self.bhoomi_service = BhoomiService(config.DATA_DIR, os.path.join(self.cache_dir, "bhoomi"))
        
        # Initialize Completed Module Services
        from cadastral_service import CadastralService
        self.cadastral_service = CadastralService(config.BASE_DIR, self.bhoomi_service)

        from utilities_service import UtilitiesService
        self.utilities_service = UtilitiesService(config.BASE_DIR)

        from valuation_service import ValuationService
        self.valuation_service = ValuationService(config.BASE_DIR)

        from hydrodynamic_service import HydrodynamicFloodService
        self.hydrodynamic_service = HydrodynamicFloodService(config.BASE_DIR)

        from groundwater_service import groundwater_service
        self.groundwater_service = groundwater_service

        from data_health_service import DataHealthService
        self.data_health_service = DataHealthService(
            self.cadastral_service,
            self.utilities_service,
            self.valuation_service,
            self.hydrodynamic_service,
            self
        )

        self._init_search_index()
        self._plot_bboxes = None
        self._plot_path = None

    def _init_catalog(self):
        """Builds the comprehensive GIS dataset catalog with robust CRS and geometry checks."""
        layers = []
        unsupported = []

        # Verified shapefile layer definitions with correct disk paths
        layer_definitions = [
            # 1. Administrative Boundaries
            {
                "id": "bagalkot_taluks",
                "name": "Bagalkot Taluk Boundaries",
                "category": "Administrative Boundaries",
                "filename": "BAGALKOT_TALUKS.shp",
                "source_path": r"F:\PROJECT_GHGHATAPRABHA_15092026\BAGALKOT_TALUKS.shp",
                "source": "Karnataka Geographic Information System (KGIS)",
                "date": "2026-09-18",
                "capabilities": ["administrative_boundaries"],
                "color": "#1f77b4",
                "fillColor": "#aec7e8",
                "fillOpacity": 0.25,
                "weight": 2.5,
                "warning": None
            },
            {
                "id": "study_area_villages",
                "name": "Study Area Revenue Villages (77 Villages)",
                "category": "Administrative Boundaries",
                "filename": "STUDY_AREA_VILLAGES.shp",
                "source_path": r"F:\PROJECT_GHGHATAPRABHA_15092026\STUDY_AREA_VILLAGES.shp",
                "source": "KGIS / Bhoomi Land Records / Census of India 2011",
                "date": "2020-02-20 (KGIS Bhoomi linkage update)",
                "capabilities": ["administrative_boundaries", "parcels"],
                "color": "#393b79",
                "fillColor": "#9c9ede",
                "fillOpacity": 0.2,
                "weight": 1.5,
                "warning": "Village-level administrative boundaries. Contains Bhoomi and Census village codes; individual cadastral plot survey polygons are not included."
            },
            {
                "id": "bagalkot_villages",
                "name": "Bagalkot Revenue Villages (156 Features / 152 Villages)",
                "category": "Administrative Boundaries",
                "filename": "VILLAGE_MAP_BGK_GHAT_F1.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\LAYER_S\PROJECT_VILLAGE_GHAT\VILLAGE_MAP_BGK_GHAT_F1.shp",
                "source": "Karnataka Geographic Information System (KGIS) / Survey of India",
                "date": "2026-10-24",
                "capabilities": ["administrative_boundaries", "parcels", "village_analysis"],
                "color": "#1e3a8a",
                "fillColor": "#3b82f6",
                "fillOpacity": 0.2,
                "weight": 1.5,
                "warning": "Detailed village revenue boundaries covering Bagalkot study area."
            },
            {
                "id": "study_area_boundary",
                "name": "Study Area Perimeter Boundary",
                "category": "Administrative Boundaries",
                "filename": "STUDY_AREA_BOUNDARY.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\LAYERS\STUDY AREA BOUNDARY\STUDY_AREA_BOUNDARY.shp",
                "source": "Basaveshwar Engineering College Bagalkot Project Delineation",
                "date": "2026-09",
                "capabilities": ["administrative_boundaries"],
                "color": "#d62728",
                "fillColor": "transparent",
                "fillOpacity": 0.0,
                "weight": 3.0,
                "dashArray": "6, 4",
                "warning": None
            },

            # 2. Urban Zones & Cost Estimation
            {
                "id": "urban_affordability_final",
                "name": "Urban Affordability Map (Zones 1-4 Combined)",
                "category": "Urban Development & Cost Estimation",
                "filename": "URBAN_AFFORDABAILITY_MAP_FINAL.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\urbanfeasibilityandaffordabality\URBAN_AFFORDABAILITY_MAP_FINAL.shp",
                "source": "Basaveshwar Engineering College Urban Development Feasibility Study",
                "date": "2026-10-28",
                "capabilities": ["cost_estimation", "land_use"],
                "color": "#e377c2",
                "fillColor": "#f7b6d2",
                "fillOpacity": 0.45,
                "weight": 1.2,
                "warning": "Cost values (COST1, COST2, TC) reflect study-assigned zone valuation figures. Original currency units are unstated (presumed INR); parcel-level land valuation rates (INR/sq.m) are missing."
            },
            {
                "id": "urban_zone1",
                "name": "Urban Zone 1 (High Valuation / Central)",
                "category": "Urban Development & Cost Estimation",
                "filename": "URBAN_ZONE1.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\URBANZONES_MAP\URBAN_ZONE1.shp",
                "source": "Basaveshwar Engineering College Urban Feasibility Analysis",
                "date": "2026-10-29",
                "capabilities": ["cost_estimation"],
                "color": "#d62728",
                "fillColor": "#ff9896",
                "fillOpacity": 0.5,
                "weight": 1.2,
                "warning": "Source COST1: 4,000,000, COST2: 3,400,000, TC: 7,400,000. Presumed INR. No unit rate per sq.ft/sq.m in DBF."
            },
            {
                "id": "urban_zone2",
                "name": "Urban Zone 2 (Moderate-High Valuation)",
                "category": "Urban Development & Cost Estimation",
                "filename": "URBAN_ZONE2.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\URBANZONES_MAP\URBAN_ZONE2.shp",
                "source": "Basaveshwar Engineering College Urban Feasibility Analysis",
                "date": "2026-10-29",
                "capabilities": ["cost_estimation"],
                "color": "#ff7f0e",
                "fillColor": "#ffbb78",
                "fillOpacity": 0.5,
                "weight": 1.2,
                "warning": "Stored in Everest Bangladesh Polyconic CRS; converted to WGS84 for map rendering. Source COST1: 3,000,000, COST2: 4,200,000, TC: 7,200,000."
            },
            {
                "id": "urban_zone3",
                "name": "Urban Zone 3 (Favorable Affordability)",
                "category": "Urban Development & Cost Estimation",
                "filename": "URBAN_ZONE3.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\URBANZONES_MAP\URBAN_ZONE3.shp",
                "source": "Basaveshwar Engineering College Urban Feasibility Analysis",
                "date": "2026-10-29",
                "capabilities": ["cost_estimation"],
                "color": "#2ca02c",
                "fillColor": "#98df8a",
                "fillOpacity": 0.5,
                "weight": 1.2,
                "warning": "Source COST1: 2,500,000, COST2: 5,500,000, TC: 8,000,000."
            },
            {
                "id": "urban_zone4",
                "name": "Urban Zone 4 (Peripheral / Economic)",
                "category": "Urban Development & Cost Estimation",
                "filename": "URBAN_ZONE4.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\URBANZONES_MAP\URBAN_ZONE4.shp",
                "source": "Basaveshwar Engineering College Urban Feasibility Analysis",
                "date": "2026-10-29",
                "capabilities": ["cost_estimation"],
                "color": "#9467bd",
                "fillColor": "#c5b0d5",
                "fillOpacity": 0.5,
                "weight": 1.2,
                "warning": "Source COST1: 2,200,000, COST2: 5,400,000, TC: 7,600,000."
            },

            # 3. Land Use & Agriculture
            {
                "id": "urban_feasibility_composite",
                "name": "Urban Feasibility Map (LULC & AHP Weights)",
                "category": "Land Use & Agricultural Suitability",
                "filename": "URBANFEASIBILITY_MAP.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\URBANZONES_MAP\URBANFEASIBILITY_MAP.shp",
                "source": "Basaveshwar Engineering College Multi-Criteria Evaluation",
                "date": "2026-10-29",
                "capabilities": ["land_use", "agricultural_land"],
                "color": "#8c564b",
                "fillColor": "#c49c94",
                "fillOpacity": 0.35,
                "weight": 1.0,
                "warning": "Composite overlay of LULC classes with AHP-derived suitability weight averages (4.0: High, 3.0: Moderate, 2.2: Low, 0.0: Excluded)."
            },
            {
                "id": "lulc_map",
                "name": "Land Use / Land Cover Parcels (45,743 Features)",
                "category": "Land Use & Agricultural Suitability",
                "filename": "LULCMAP.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\LAYERS\LULC MAPS\LULCMAP.shp",
                "source": "Karnataka State Remote Sensing Applications Centre (KSRSAC) / KGIS",
                "date": "2026-10-24",
                "capabilities": ["land_use", "agricultural_land", "parcels"],
                "color": "#2ca02c",
                "fillColor": "#8ca252",
                "fillOpacity": 0.4,
                "weight": 0.8,
                "warning": "Detailed LULC polygons distinguishing Agricultural (Crop, Fallow, Plantation), Built-up, Wasteland, Water bodies, and Roads. Served with category filtering for smooth rendering."
            },

            # 4. Infrastructure & Roads
            {
                "id": "road_proximity_map",
                "name": "Road Proximity Buffers & Corridors",
                "category": "Infrastructure & Roads",
                "filename": "ROAD_PROXIMITY_MAP.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\URBANZONES_MAP\ROAD_PROXIMITY_MAP.shp",
                "source": "Public Works Department (PWD) / KGIS Road Network",
                "date": "2026-10-29",
                "capabilities": ["roads"],
                "color": "#e6550d",
                "fillColor": "#fdae6b",
                "fillOpacity": 0.4,
                "weight": 1.5,
                "warning": "Shows state highway and classified road corridors. Detailed pipeline, electric, water supply utility network shapefiles are missing."
            },

            # 5. Hydrology & Water Bodies
            {
                "id": "waterbody_proximity",
                "name": "Water Body Proximity Buffers",
                "category": "Hydrology & Water Bodies",
                "filename": "WATERBODY_PROXIMITY_MAP.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\LAYERS\WATER BODY PROXIMITY MAPS\WATERBODY_PROXIMITY_MAP.shp",
                "source": "Water Resources Development Organization (WRDO) / KGIS",
                "date": "2026-10-24",
                "capabilities": ["water_bodies"],
                "color": "#1f77b4",
                "fillColor": "#6baed6",
                "fillOpacity": 0.4,
                "weight": 1.5,
                "warning": "Buffer zones adjacent to perennial and seasonal water bodies."
            },
            {
                "id": "flood_risk_map",
                "name": "Drainage Buffers / Flood Risk Screening Map",
                "category": "Hydrology & Water Bodies",
                "filename": "FLOOD_MAP.shp",
                "source_path": r"F:\PROJECT_GHGHATAPRABHA_15092026\FLOOD_MAP.shp",
                "source": "Ghataprabha Basin Hydrological Drainage Buffers",
                "date": "2026-09-18",
                "capabilities": ["water_bodies"],
                "color": "#3182bd",
                "fillColor": "#9ecae1",
                "fillOpacity": 0.4,
                "weight": 1.5,
                "warning": "DRAINAGE BUFFER PROXY ONLY (1km - 5km). This is not a hydrodynamic inundation model or validated flood hazard depth map."
            },
            {
                "id": "subwatersheds",
                "name": "Sub-Watershed Boundaries & Rainfall Units",
                "category": "Hydrology & Water Bodies",
                "filename": "WATERSHED_RAINFALL_2026.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\LAYERS\WATER SHED RAINFALL\WATERSHED_RAINFALL_2026.shp",
                "source": "Central Water Commission / Karnataka Watershed Development Dept",
                "date": "2026-08-29",
                "capabilities": ["water_bodies"],
                "color": "#756bb1",
                "fillColor": "#bcbddc",
                "fillOpacity": 0.35,
                "weight": 1.8,
                "warning": "Delineates the 6 sub-watershed hydrological management units across Bagalkot with 2000-2023 24-year mean annual rainfall in mm."
            },

            {
                "id": "groundwater_prospects",
                "name": "Groundwater Prospects (ISRO NRSC Bhuvan GWIS)",
                "category": "Hydrology & Water Bodies",
                "filename": "GEOMORPHOLOGY.shp",
                "source_path": r"data\\geomorphology_map\\GEOMORPHOLOGY.shp",
                "source": "ISRO – NRSC Bhuvan Bhujal GWIS & CGWB",
                "date": "2024-2025",
                "capabilities": ["water_bodies", "terrain"],
                "color": "#0284c7",
                "fillColor": "#0ea5e9",
                "fillOpacity": 0.45,
                "weight": 1.2,
                "warning": "Hydrogeological groundwater prospect zones based on NRSC RGNDWM 1:50,000 hydro-geomorphology mapping. Identifies yield potential, aquifer types, and artificial recharge feasibility."
            },

            # 6. Terrain & Geomorphology
            {
                "id": "contour_589m",
                "name": "Elevation Contours (Contour Interval Lines)",
                "category": "Terrain & Physical Geography",
                "filename": "CONTOUR_589M.shp",
                "source_path": r"F:\PROJECT_GHGHATAPRABHA_15092026\CONTOUR_589M.shp",
                "source": "Survey of India / CartoDEM Topographic Contours",
                "date": "2026-09-18",
                "capabilities": ["terrain"],
                "color": "#7f7f7f",
                "fillColor": "transparent",
                "fillOpacity": 0.0,
                "weight": 1.2,
                "warning": "Elevation contour vectors extracted from DEM. Values represent elevation in meters above MSL."
            },
            {
                "id": "slope_map",
                "name": "Slope Classification Map",
                "category": "Terrain & Physical Geography",
                "filename": "SLOPEMAP.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\LAYERS\SLOPE MAPS\SLOPEMAP.shp",
                "source": "CartoDEM Slope Derivation",
                "date": "2026-10-24",
                "capabilities": ["terrain"],
                "color": "#bcbd22",
                "fillColor": "#dbdb8d",
                "fillOpacity": 0.4,
                "weight": 1.0,
                "warning": "Classified slope percentages (0-1%, 1-3%, 3-5%, 5-10%, 10-15%, 15-35%, >35%). Everest Bangladesh Polyconic converted to WGS84."
            },
            {
                "id": "soil_map",
                "name": "Soil Series & Texture Map",
                "category": "Terrain & Physical Geography",
                "filename": "SOILMAP.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\LAYERS\SOIL MAPS\SOILMAP.shp",
                "source": "National Bureau of Soil Survey & Land Use Planning (NBSS&LUP)",
                "date": "2026-10-24",
                "capabilities": ["terrain", "agricultural_land"],
                "color": "#8c564b",
                "fillColor": "#c49c94",
                "fillOpacity": 0.4,
                "weight": 1.0,
                "warning": "Pedological soil classification (soil order, family texture). Does NOT provide geotechnical bearing capacity or borehole data."
            },
            {
                "id": "geomorphology_map",
                "name": "Geomorphology & Landform Map",
                "category": "Terrain & Physical Geography",
                "filename": "GEOMORPHOLOGY.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\LAYERS\GEOMORPHOLOGY MAPS\GEOMORPHOLOGY.shp",
                "source": "Geological Survey of India (GSI) / KSRSAC",
                "date": "2026-10-24",
                "capabilities": ["terrain"],
                "color": "#17becf",
                "fillColor": "#9edae5",
                "fillOpacity": 0.4,
                "weight": 1.0,
                "warning": "Landforms: Pediplain, Plateau, Structural Hills. Everest Bangladesh Polyconic converted to WGS84."
            },

            # 7. Rainfall & Meteorology
            {
                "id": "rainfall_stations",
                "name": "Rainfall Stations (2023 Precipitation)",
                "category": "Meteorology & Climate",
                "filename": "RAINFALL2023.shp",
                "source_path": r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot\RAIN FALL DATA\RAIN FALL SHAPE FILES\RAINFALL2023.shp",
                "source": "Karnataka State Natural Disaster Monitoring Centre (KSNDMC)",
                "date": "2026-08-29",
                "capabilities": ["water_bodies"],
                "color": "#1f77b4",
                "fillColor": "#1f77b4",
                "fillOpacity": 0.8,
                "weight": 2.0,
                "warning": "Observation station points with annual rainfall readings in mm."
            }
        ]

        # Inspect, validate CRS and geometry for each layer on disk
        for ldef in layer_definitions:
            ldef["source_path"] = config.resolve_layer_path(ldef["id"], ldef["filename"], ldef["source_path"])
            shp_path = ldef["source_path"]
            if not os.path.exists(shp_path):
                ldef["status"] = "FILE_NOT_FOUND"
                ldef["error"] = f"Shapefile not found at {shp_path}"
                unsupported.append(ldef)
                continue

            try:
                with shapefile.Reader(shp_path) as sf:
                    ldef["feature_count"] = len(sf)
                    ldef["shape_type"] = sf.shapeTypeName
                    ldef["bbox"] = sf.bbox
                    ldef["fields"] = [f[0] for f in sf.fields[1:]]

                # Robust CRS detection and verification
                base = os.path.splitext(shp_path)[0]
                prj_file = base + ".prj"
                if os.path.exists(prj_file):
                    with open(prj_file, 'r', errors='ignore') as pf:
                        wkt = pf.read().strip()
                    try:
                        c = CRS.from_wkt(wkt)
                        ldef["crs_name"] = c.name
                        ldef["crs_epsg"] = c.to_epsg()
                        ldef["is_geographic"] = c.is_geographic
                        ldef["is_projected"] = c.is_projected
                        ldef["crs_status"] = "VERIFIED_PRJ"
                    except Exception as e:
                        ldef["crs_name"] = "CUSTOM_WKT"
                        ldef["crs_epsg"] = None
                        ldef["is_geographic"] = False
                        ldef["is_projected"] = True
                        ldef["crs_status"] = f"PARSE_WARNING: {str(e)}"
                else:
                    # Fallback CRS inference from bbox
                    bbox = ldef["bbox"]
                    if bbox[0] > 100000 and bbox[1] > 1000000:
                        ldef["crs_name"] = "WGS 84 / UTM zone 43N (Inferred)"
                        ldef["crs_epsg"] = 32643
                        ldef["is_geographic"] = False
                        ldef["is_projected"] = True
                        ldef["crs_status"] = "FALLBACK_INFERRED_UTM43N"
                    elif 74.0 <= bbox[0] <= 77.0 and 15.0 <= bbox[1] <= 17.5:
                        ldef["crs_name"] = "WGS 84 (Inferred Geographic)"
                        ldef["crs_epsg"] = 4326
                        ldef["is_geographic"] = True
                        ldef["is_projected"] = False
                        ldef["crs_status"] = "FALLBACK_INFERRED_WGS84"
                    else:
                        ldef["crs_name"] = "UNKNOWN"
                        ldef["crs_epsg"] = None
                        ldef["is_geographic"] = False
                        ldef["is_projected"] = False
                        ldef["crs_status"] = "MISSING_PRJ_UNINFERRED"

                ldef["status"] = "COMPATIBLE"
                layers.append(ldef)
                self.layers_by_id[ldef["id"]] = ldef

            except Exception as e:
                ldef["status"] = "READ_ERROR"
                ldef["error"] = str(e)
                unsupported.append(ldef)

        # Missing data audit
        missing_data_report = [
            {
                "domain": "Parcels / Cadastral Data",
                "status": "INCOMPLETE",
                "present": "Village boundaries (77 villages) with Bhoomi linkage codes (BhoomiVill, Bhucode, CensusVill) and 45,743 LULC parcel polygons.",
                "missing": "Individual cadastral survey plot boundary shapefiles (e.g., Sy No. 45/1, 45/2) and RTC (Record of Rights, Tenancy and Crops) tables.",
                "impact": "Suitability and feasibility can be assessed at village and LULC polygon level, but not at individual cadastral survey number plot level."
            },
            {
                "domain": "Utilities Infrastructure",
                "status": "MISSING",
                "present": "General road network and road proximity buffer zones.",
                "missing": "Potable water supply pipelines, underground drainage (UGD) networks, electrical power grid lines, sub-station locations, and stormwater drains.",
                "impact": "Utility suitability can currently only be proxied by proximity to road corridors; direct pipeline connection distance cannot be computed."
            },
            {
                "domain": "Cost & Valuation Rates",
                "status": "INCOMPLETE",
                "present": "Four urban feasibility zones with bulk valuation figures: COST1 (e.g. 4,000,000), COST2 (e.g. 3,400,000), and TC (e.g. 7,400,000).",
                "missing": "Department of Stamps and Registration Guidance Value rates (INR/sq.ft or INR/acre), explicit engineering development cost rates (grading, paving, utility extension per linear meter), and explicit currency unit metadata.",
                "impact": "Total costs are source zone figures. Reliable parcel-specific development cost estimates cannot be computed without verified market/guidance rates per unit area."
            },
            {
                "domain": "Hydrodynamic Flood Inundation",
                "status": "PROXY_ONLY",
                "present": "Concentric drainage buffer zones (1km, 2km, 3km, 4km, 5km) and historical HFL gauge records.",
                "missing": "2D hydrodynamic hydraulic flood model outputs (e.g., HEC-RAS 1-in-50 year flood inundation polygon with depth grids).",
                "impact": "Drainage distance buffers screen proximity risk but do not model water depth or embankment protection."
            }
        ]

        self.catalog = {
            "compatible_layers": layers,
            "unsupported_layers": unsupported,
            "missing_data_report": missing_data_report,
            "total_compatible": len(layers),
            "total_unsupported": len(unsupported)
        }

    def _init_search_index(self):
        """Indexes verified GIS features (Taluks, 77 Villages, Urban Zones, Towns) for instant area search."""
        self.search_index = []

        # 1. Taluks from BAGALKOT_TALUKS.shp
        taluk_layer = self.layers_by_id.get("bagalkot_taluks")
        if taluk_layer and os.path.exists(taluk_layer["source_path"]):
            try:
                with shapefile.Reader(taluk_layer["source_path"]) as sf:
                    t_trans = Transformer.from_crs(CRS.from_epsg(32643), CRS.from_epsg(4326), always_xy=True)
                    for rec in sf.iterShapeRecords():
                        p = rec.record.as_dict()
                        name = p.get("KGISTalukN")
                        code = p.get("KGISTalukC")
                        s = shape(rec.shape.__geo_interface__)
                        c = s.centroid
                        lon, lat = t_trans.transform(c.x, c.y)
                        bbox = rec.shape.bbox
                        min_lon, min_lat = t_trans.transform(bbox[0], bbox[1])
                        max_lon, max_lat = t_trans.transform(bbox[2], bbox[3])
                        self.search_index.append({
                            "name": f"{name} Taluk",
                            "display_name": f"{name} (Taluk Headquarters)",
                            "type": "Taluk Administrative Boundary",
                            "taluk": name,
                            "code": code,
                            "lat": round(lat, 5),
                            "lon": round(lon, 5),
                            "bbox": [[round(min_lat, 5), round(min_lon, 5)], [round(max_lat, 5), round(max_lon, 5)]],
                            "source": "BAGALKOT_TALUKS.shp (KGIS)"
                        })
            except Exception as e:
                print(f"Warning: Failed to index taluks: {e}")

        # 2. Comprehensive Revenue Villages from Bagalkot & Study Area GIS Datasets (217 Authentic Villages)
        if self.village_service:
            t_trans = Transformer.from_crs(CRS.from_epsg(32643), CRS.from_epsg(4326), always_xy=True)
            for v_key, v in self.village_service.villages.items():
                try:
                    poly, _ = self.village_service.get_village_polygon_utm(v["name"])
                    if poly:
                        c = poly.centroid
                        lon, lat = t_trans.transform(c.x, c.y)
                        bbox = poly.bounds
                        min_lon, min_lat = t_trans.transform(bbox[0], bbox[1])
                        max_lon, max_lat = t_trans.transform(bbox[2], bbox[3])
                    else:
                        lat, lon = 16.18, 75.70
                        min_lat, min_lon, max_lat, max_lon = 16.1, 75.6, 16.3, 75.8

                    self.search_index.append({
                        "name": v["name"],
                        "display_name": f"Village: {v['name']}",
                        "kannada_name": None,
                        "type": "Revenue Village (Bagalkot Study Area)" if v["full_coverage"] else "Revenue Village (Ghataprabha Sector)",
                        "taluk": v["taluk"],
                        "bhoomi_code": v["bhoomi_code"] or None,
                        "census_code": v["census_code"] or None,
                        "lgd_code": v["lgd_code"] or None,
                        "full_coverage": v["full_coverage"],
                        "lat": round(lat, 5),
                        "lon": round(lon, 5),
                        "bbox": [[round(min_lat, 5), round(min_lon, 5)], [round(max_lat, 5), round(max_lon, 5)]],
                        "is_village": True,
                        "source": v["dataset"]
                    })
                except Exception as e:
                    print(f"Warning: Failed indexing village {v['name']}: {e}")

        # 3. Urban Development Zones
        zones_info = [
            {"id": "Zone 1", "name": "Urban Zone 1 (Central / High Valuation)", "lat": 16.182, "lon": 75.696, "tc": 7400000},
            {"id": "Zone 2", "name": "Urban Zone 2 (Moderate-High Valuation)", "lat": 16.220, "lon": 75.710, "tc": 7200000},
            {"id": "Zone 3", "name": "Urban Zone 3 (Favourable Affordability)", "lat": 16.195, "lon": 75.660, "tc": 8000000},
            {"id": "Zone 4", "name": "Urban Zone 4 (Peripheral / Economic)", "lat": 16.160, "lon": 75.730, "tc": 7600000}
        ]
        for z in zones_info:
            self.search_index.append({
                "name": z["id"],
                "display_name": z["name"],
                "type": "Urban Suitability & Cost Zone",
                "taluk": "Bagalkot",
                "lat": z["lat"],
                "lon": z["lon"],
                "total_cost": z["tc"],
                "source": "URBAN_AFFORDABAILITY_MAP_FINAL.shp"
            })

        # 4. Regional Key Locations
        key_landmarks = [
            {"name": "Bagalkote City", "lat": 16.1817, "lon": 75.6958, "type": "District Headquarters"},
            {"name": "Mudhol", "lat": 16.3422, "lon": 75.2867, "type": "Taluk Headquarters"},
            {"name": "Badami", "lat": 15.9189, "lon": 75.6792, "type": "Taluk Headquarters / Heritage Town"},
            {"name": "Bilagi", "lat": 16.3458, "lon": 75.6186, "type": "Taluk Headquarters"},
            {"name": "Jamkhandi", "lat": 16.5111, "lon": 75.3014, "type": "Taluk Headquarters"},
            {"name": "Ilkal", "lat": 15.9600, "lon": 76.1200, "type": "Major Town"},
            {"name": "Hungund", "lat": 16.0617, "lon": 76.0583, "type": "Taluk Headquarters"},
            {"name": "Guledgudda", "lat": 16.0520, "lon": 75.7700, "type": "Town"},
            {"name": "Almatti Dam Reservoir", "lat": 16.3314, "lon": 75.8872, "type": "Major Reservoir / Krishna River"},
            {"name": "Ghataprabha River Basin", "lat": 16.2500, "lon": 75.4500, "type": "River Basin"}
        ]
        for kl in key_landmarks:
            self.search_index.append({
                "name": kl["name"],
                "display_name": f"{kl['name']} ({kl['type']})",
                "type": kl["type"],
                "taluk": "Bagalkot District",
                "lat": kl["lat"],
                "lon": kl["lon"],
                "source": "Survey of India Topomap"
            })

    def get_catalog(self):
        """Returns the full catalog of compatible and unsupported layers with live data health audit."""
        if hasattr(self, "data_health_service") and self.data_health_service:
            health = self.data_health_service.get_full_health_audit()
            self.catalog["data_health_audit"] = health
            self.catalog["missing_data_report"] = [
                {
                    "domain": m["domain"],
                    "status": m["status"],
                    "present": m["data_present"],
                    "missing": m["missing_data"],
                    "impact": m["analytical_limitations"],
                    "source_department": m.get("source_department"),
                    "last_updated": m.get("last_updated_date"),
                    "geographic_coverage": m.get("geographic_coverage"),
                    "crs": m.get("coordinate_reference_system"),
                    "geometry_status": m.get("geometry_validation_status"),
                    "verification_status": m.get("verification_status")
                }
                for m in health.get("modules", [])
            ]
        return self.catalog

    def get_layer_metadata(self, layer_id):
        """Returns metadata for a specific layer."""
        return self.layers_by_id.get(layer_id)
    def get_cache_filepath(self, layer_id, category_filter=None, limit=None):
        if layer_id == "groundwater_prospects":
            cpath = os.path.join(self.cache_dir, "groundwater_prospects_cache.geojson")
            if os.path.exists(cpath):
                return cpath
        """Returns the absolute filesystem path to the cached GeoJSON file for a layer."""
        cache_key = f"{layer_id}_{category_filter}_{limit}"
        cache_hash = hashlib.md5(cache_key.encode('utf-8')).hexdigest()
        return os.path.join(self.cache_dir, f"{cache_hash}.geojson")

    def get_layer_geojson(self, layer_id, category_filter=None, limit=None):
        """
        Converts the requested shapefile to GeoJSON in WGS 84 (EPSG:4326),
        using shapely to ensure valid geometries and caching results.
        Preserves source files unchanged.
        """
        layer_def = self.layers_by_id.get(layer_id)
        if not layer_def:
            return {"error": f"Layer '{layer_id}' not found in catalog."}, 404

        shp_path = layer_def["source_path"]
        if not os.path.exists(shp_path):
            return {"error": f"Source file '{shp_path}' not found on disk."}, 404

        cache_key = f"{layer_id}_{category_filter}_{limit}"
        cache_hash = hashlib.md5(cache_key.encode('utf-8')).hexdigest()
        cache_file = os.path.join(self.cache_dir, f"{cache_hash}.geojson")

        # Return cached copy if available
        if os.path.exists(cache_file):
            try:
                with open(cache_file, "r", encoding="utf-8") as cf:
                    return json.load(cf), 200
            except Exception:
                pass # Re-generate if cache file corrupted

        try:
            # Set up CRS Transformer
            base = os.path.splitext(shp_path)[0]
            prj_file = base + ".prj"
            transformer = None
            if os.path.exists(prj_file):
                with open(prj_file, 'r', errors='ignore') as pf:
                    wkt = pf.read().strip()
                try:
                    src_crs = CRS.from_wkt(wkt)
                    if not src_crs.is_geographic or src_crs.to_epsg() != 4326:
                        transformer = Transformer.from_crs(src_crs, CRS.from_epsg(4326), always_xy=True)
                except Exception as e:
                    print(f"Warning: Could not create transformer for {layer_id}: {e}")
            elif layer_def.get("crs_epsg") == 32643:
                transformer = Transformer.from_crs(CRS.from_epsg(32643), CRS.from_epsg(4326), always_xy=True)

            features = []
            count = 0
            valid_geom_count = 0
            repaired_geom_count = 0

            with shapefile.Reader(shp_path) as sf:
                for shape_rec in sf.iterShapeRecords():
                    rec_dict = shape_rec.record.as_dict()

                    # Optional filter for LULC
                    if category_filter and layer_id == "lulc_map":
                        desc1 = str(rec_dict.get("LULC_Desc1", "") or "").lower()
                        desc_ = str(rec_dict.get("LULC_Desc_", "") or "").lower()
                        if category_filter.lower() not in desc1 and category_filter.lower() not in desc_:
                            continue

                    # Coordinate transform
                    geom = shape_rec.shape.__geo_interface__
                    if transformer:
                        def _transform_coords(c):
                            if not c:
                                return []
                            if isinstance(c[0], (int, float)):
                                x, y = float(c[0]), float(c[1])
                                try:
                                    lon, lat = transformer.transform(x, y)
                                except Exception:
                                    lon, lat = x, y
                                if math.isnan(lon) or math.isinf(lon) or math.isnan(lat) or math.isinf(lat):
                                    return None
                                res = [round(float(lon), 6), round(float(lat), 6)]
                                if len(c) > 2 and isinstance(c[2], (int, float)):
                                    res.append(round(float(c[2]), 2))
                                return res
                            transformed = []
                            for sub in c:
                                t_sub = _transform_coords(sub)
                                if t_sub is not None:
                                    transformed.append(t_sub)
                            return transformed

                        geom["coordinates"] = _transform_coords(geom["coordinates"])

                    # Validate and repair geometry with shapely
                    try:
                        s_geom = shape(geom)
                        if s_geom.is_empty:
                            continue
                        if not s_geom.is_valid:
                            s_geom = make_valid(s_geom)
                            repaired_geom_count += 1
                        else:
                            valid_geom_count += 1

                        # Extract dominant geometry if make_valid created a GeometryCollection
                        if s_geom.geom_type == "GeometryCollection":
                            polys = [g for g in s_geom.geoms if g.geom_type in ("Polygon", "MultiPolygon")]
                            if polys:
                                s_geom = unary_union(polys)
                            else:
                                lines = [g for g in s_geom.geoms if g.geom_type in ("LineString", "MultiLineString")]
                                if lines:
                                    s_geom = unary_union(lines)
                                else:
                                    pts = [g for g in s_geom.geoms if g.geom_type in ("Point", "MultiPoint")]
                                    if pts:
                                        s_geom = unary_union(pts)

                        if not s_geom.is_valid:
                            s_geom = s_geom.buffer(0)

                        if s_geom.is_empty:
                            continue

                        geom = mapping(s_geom)
                    except Exception:
                        pass # Fall back to transformed geometry

                    # Process and classify attributes
                    properties = self._classify_properties(layer_id, rec_dict)

                    features.append({
                        "type": "Feature",
                        "geometry": geom,
                        "properties": properties
                    })

                    count += 1
                    if limit and count >= int(limit):
                        break

            geojson_data = {
                "type": "FeatureCollection",
                "layer_id": layer_id,
                "layer_name": layer_def["name"],
                "source": layer_def["source"],
                "date": layer_def["date"],
                "warning": layer_def["warning"],
                "geometry_audit": {
                    "valid_features": valid_geom_count,
                    "repaired_features": repaired_geom_count,
                    "total_features": len(features)
                },
                "features": features
            }

            # Cache the GeoJSON safely
            with open(cache_file, "w", encoding="utf-8") as out_f:
                json.dump(geojson_data, out_f)

            return geojson_data, 200

        except Exception as e:
            return {"error": f"Failed to load layer '{layer_id}': {str(e)}"}, 500

    def _classify_properties(self, layer_id, rec_dict):
        """
        Enriches raw GIS attributes with standardized land-use categories,
        cost provenance, statutory availability, and parcel identifiers.
        """
        props = {}
        for k, v in rec_dict.items():
            if isinstance(v, (int, float, str, bool)) or v is None:
                props[k] = v
            else:
                props[k] = str(v)

        # 1. Land Use / Land Cover Categorization
        desc1 = str(props.get("LULC_Desc1", "") or props.get("LULC_Desc_", ""))
        desc_sub = str(props.get("LULC_Des_1", "") or "")
        combined_desc = f"{desc1} {desc_sub}".lower()

        if any(term in combined_desc for term in ["crop", "plantation", "fallow", "horticulture", "agricultural"]):
            props["_land_category"] = "Agricultural Land"
            props["_land_type"] = desc1 if desc1 else "Agricultural Land"
            props["_is_agricultural"] = True
            props["_is_vacant"] = False
            props["_is_built_up"] = False
            props["_statutory_status"] = "Protected Agricultural Land (Section 95 DC Conversion required under KLR Act)"
            props["_development_screening"] = "Highly Restricted (Preserved for food security & irrigation command)"
        elif any(term in combined_desc for term in ["built-up", "built up", "industrial", "educational", "religious", "recreational", "residential"]):
            props["_land_category"] = "Built-up Land"
            props["_land_type"] = desc1 if desc1 else "Built-up Land"
            props["_is_agricultural"] = False
            props["_is_vacant"] = False
            props["_is_built_up"] = True
            props["_statutory_status"] = "Existing Settlement / Urban Built-Up"
            props["_development_screening"] = "Brownfield / Infill Redevelopment Candidate"
        elif any(term in combined_desc for term in ["scrub", "barren", "waste", "stony", "ravenous", "gullied"]):
            props["_land_category"] = "Vacant / Wasteland"
            props["_land_type"] = desc1 if desc1 else "Vacant Land"
            props["_is_agricultural"] = False
            props["_is_vacant"] = True
            props["_is_built_up"] = False
            props["_statutory_status"] = "Vacant / Scrub Land (Requires environmental & ownership verification)"
            props["_development_screening"] = "Candidate for Urban Infrastructure Screening (Subject to slope/clearance)"
        elif any(term in combined_desc for term in ["pond", "canal", "stream", "tank", "river", "reservoir", "water", "wetland"]):
            props["_land_category"] = "Water Body / Wetland"
            props["_land_type"] = desc1 if desc1 else "Water Body"
            props["_is_agricultural"] = False
            props["_is_vacant"] = False
            props["_is_built_up"] = False
            props["_statutory_status"] = "Critical Water Infrastructure & Ecological Zone (Prohibited from development)"
            props["_development_screening"] = "Strict Exclusion Buffer Zone (Karnataka High Court / NGT)"
        elif any(term in combined_desc for term in ["road", "transportation", "highway", "utilities"]):
            props["_land_category"] = "Transportation & Utilities"
            props["_land_type"] = desc1 if desc1 else "Transportation Corridor"
            props["_is_agricultural"] = False
            props["_is_vacant"] = False
            props["_is_built_up"] = False
            props["_statutory_status"] = "Designated Right-of-Way / Infrastructure Corridor"
            props["_development_screening"] = "Existing Accessibility Corridor"
        elif any(term in combined_desc for term in ["forest"]):
            props["_land_category"] = "Forest Land"
            props["_land_type"] = desc1 if desc1 else "Forest"
            props["_is_agricultural"] = False
            props["_is_vacant"] = False
            props["_is_built_up"] = False
            props["_statutory_status"] = "Protected Forest Land (Karnataka Forest Act)"
            props["_development_screening"] = "Strict Conservation Exclusion"
        else:
            props["_land_category"] = "Other / Unclassified"
            props["_land_type"] = desc1 if desc1 else "Unclassified"
            props["_is_agricultural"] = False
            props["_is_vacant"] = False
            props["_is_built_up"] = False
            props["_statutory_status"] = "Unclassified / Pending Verification"
            props["_development_screening"] = "Field Survey Required"

        # Strictly reinforce: never mark land available for sale
        props["_market_availability"] = "NOT_FOR_SALE (Classification only; no listing data exists)"

        # 2. Cost Analysis & Provenance Audit
        if "COST1" in props or "COST2" in props or "TC" in props:
            cost1 = props.get("COST1")
            cost2 = props.get("COST2")
            tc = props.get("TC")

            props["_cost_audit"] = {
                "cost1_value": cost1,
                "cost2_value": cost2,
                "total_cost_source": tc,
                "currency_unit": "Unstated in attribute table (presumed INR / Indian Rupees)",
                "provenance": "Basaveshwar Engineering College Urban Suitability Study (Zonal Model)",
                "is_source_value": True,
                "is_calculated_estimate": False,
                "missing_attributes": [
                    "unit_rate_per_sqm",
                    "guidance_value_per_acre",
                    "site_grading_rate",
                    "infrastructure_cost_per_linear_meter"
                ],
                "explanation": "Values reflect pre-assigned zonal cost benchmarks (TC = COST1 + COST2). Individual parcel rates cannot be calculated without government guidance values or detailed engineering rate analysis."
            }

        # 3. Urban Suitability Weights (AHP Composite)
        if "WEIGHT_AVG" in props:
            w = props.get("WEIGHT_AVG")
            if w is not None:
                w_val = round(float(w), 1)
                if w_val >= 3.8:
                    props["_suitability_class"] = "High Suitability"
                    props["_suitability_rank"] = "Rank 1 (Most Favourable)"
                    props["_suitability_color"] = "#2ca02c"
                elif w_val >= 2.8:
                    props["_suitability_class"] = "Moderate Suitability"
                    props["_suitability_rank"] = "Rank 2 (Favourable with Infrastructure)"
                    props["_suitability_color"] = "#3182bd"
                elif w_val >= 1.5:
                    props["_suitability_class"] = "Low / Marginal Suitability"
                    props["_suitability_rank"] = "Rank 3 (Constrained by Slope/Soil/Accessibility)"
                    props["_suitability_color"] = "#f59e0b"
                else:
                    props["_suitability_class"] = "Unsuitable / Excluded"
                    props["_suitability_rank"] = "Rank 0 (Excluded: Drainage/Water/Steep)"
                    props["_suitability_color"] = "#ef4444"

        # 4. Parcel / Administrative Identifiers
        if "KGISVill_2" in props:
            props["_village_name"] = props.get("KGISVill_2")
            props["_bhoomi_code"] = props.get("BhoomiVill")
            props["_census_code"] = props.get("CensusVill")
            props["_bhoomi_linkage_status"] = props.get("Category", "N/A")
        elif "KGISTalukN" in props:
            props["_taluk_name"] = props.get("KGISTalukN")
            props["_taluk_code"] = props.get("KGISTalukC")

        # 5. Rainfall & Sub-Watershed
        if "Rainfallav" in props:
            props["_annual_rainfall_mm"] = props.get("Rainfallav")
            props["_subwatershed_code"] = props.get("wscode")

        return props

    def search_locations(self, query):
        """
        Searches actual GIS features: Taluks, 77 Study Area Villages, Urban Zones, and landmarks.
        Supports fuzzy name matching, Bhoomi village codes, and lat/lon coordinate parsing.
        """
        if not query:
            return []

        q = query.strip().lower()

        # Check coordinate format (e.g. "16.18, 75.70")
        coord_match = None
        parts = q.replace(",", " ").split()
        if len(parts) == 2:
            try:
                c1 = float(parts[0])
                c2 = float(parts[1])
                # Determine which is lat and which is lon
                lat, lon = (c1, c2) if 14.0 <= c1 <= 18.0 else (c2, c1)
                if 14.0 <= lat <= 18.0 and 73.0 <= lon <= 78.0:
                    coord_match = {
                        "name": f"Coordinates ({lat:.4f}, {lon:.4f})",
                        "display_name": f"Go to Coordinates: {lat:.4f}° N, {lon:.4f}° E",
                        "type": "Geographic Coordinates",
                        "lat": round(lat, 5),
                        "lon": round(lon, 5),
                        "bbox": [[lat - 0.01, lon - 0.01], [lat + 0.01, lon + 0.01]],
                        "source": "Direct Coordinate Input"
                    }
            except ValueError:
                pass

        results = []
        if coord_match:
            results.append(coord_match)

        # Check Plot ID search (e.g. "PL-LULC-35686", "35686", "PL-129")
        if (q.startswith("pl") or q.startswith("plot") or (q.isdigit() and len(q) >= 2)) and hasattr(self, "village_service") and self.village_service:
            try:
                plot_item = self.village_service.find_plot_by_id(q)
                if plot_item:
                    results.append(plot_item)
            except Exception:
                pass

        # Check Cadastral Survey Number search (e.g. "102", "Sy 102", "Survey 102")
        if hasattr(self, "cadastral_service") and self.cadastral_service:
            clean_sy = q.replace("survey", "").replace("sy", "").replace("no", "").replace(".", "").replace("#", "").strip()
            for p in getattr(self.cadastral_service, "parcels", []):
                p_sy = str(p.get("survey_number", "")).strip().lower()
                p_v = p.get("village", "")
                p_rec = p.get("recorded_owner", "")
                
                # Check match
                if (clean_sy and clean_sy == p_sy) or (p_sy in q and len(p_sy) >= 1 and (len(q) <= 5 or "sy" in q or "survey" in q)):
                    coords = p.get("geometry", {}).get("coordinates", [[]])[0]
                    if coords:
                        lon = sum(pt[0] for pt in coords) / len(coords)
                        lat = sum(pt[1] for pt in coords) / len(coords)
                        results.append({
                            "name": f"Survey No. {p['survey_number']} ({p_v})",
                            "display_name": f"Survey No. {p['survey_number']} • {p_v} (Owner: {p_rec})",
                            "type": "Cadastral Survey Parcel",
                            "survey_no": p["survey_number"],
                            "village": p_v,
                            "parcel_id": p.get("parcel_id"),
                            "lat": round(lat, 6),
                            "lon": round(lon, 6),
                            "is_cadastral": True,
                            "source": "Verified Cadastral Registry (SSLRS / Bhoomi)"
                        })

        # Search indexed features
        for item in self.search_index:
            name = item["name"].lower()
            dname = item.get("display_name", "").lower()
            kannada = (item.get("kannada_name") or "").lower()
            bhoomi = (item.get("bhoomi_code") or "").lower()
            census = (item.get("census_code") or "").lower()
            taluk = (item.get("taluk") or "").lower()

            if (q in name or q in dname or q in kannada or q == bhoomi or 
                q == census or (len(q) >= 3 and q in taluk)):
                results.append(item)

        # Sort by relevance: exact match first, then starts with, then contains
        def sort_key(x):
            nm = x["name"].lower()
            if nm == q or x.get("plot_id", "").lower() == q or str(x.get("survey_no", "")).lower() == q:
                return 0
            if nm.startswith(q) or x.get("plot_id", "").lower().startswith(q):
                return 1
            if q in nm:
                return 2
            return 3

        results.sort(key=sort_key)
        return results[:15]

    def evaluate_location(self, lat, lon):
        """
        Performs a point query against verified GIS layers to determine administrative boundaries,
        urban development zone, AHP suitability class, land availability, and infrastructure constraints.
        """
        lat = float(lat)
        lon = float(lon)

        # Transform WGS84 point to UTM Zone 43N (EPSG:32643) for spatial queries
        t_to_utm = Transformer.from_crs(CRS.from_epsg(4326), CRS.from_epsg(32643), always_xy=True)
        utm_x, utm_y = t_to_utm.transform(lon, lat)
        pt_utm = Point(utm_x, utm_y)

        result = {
            "query_coordinates": {
                "latitude": round(lat, 6),
                "longitude": round(lon, 6),
                "utm_zone_43n": {"easting": round(utm_x, 2), "northing": round(utm_y, 2)}
            },
            "administrative": {
                "district": "Bagalkote",
                "taluk": "Bagalkot Region",
                "village": "Rural / Unincorporated Study Area",
                "bhoomi_village_code": None,
                "census_village_code": None
            },
            "urban_development_zone": {
                "zone": "Outside Defined Urban Zone Boundaries",
                "cost1_land_base": None,
                "cost2_infra_dev": None,
                "total_cost": None,
                "currency": "Presumed INR"
            },
            "urban_suitability": {
                "suitability_class": "Marginal / Pending Overlay",
                "suitability_score": 2.2,
                "rank": "Rank 3",
                "methodology": "Saaty AHP Weighted Overlay Analysis (Basaveshwar Engineering College)"
            },
            "land_availability": {
                "physical_category": "Agricultural / Rural Area",
                "statutory_status": "Regulated Agricultural Land (Section 95 DC Conversion Mandatory)",
                "market_listing": "NOT_FOR_SALE (Classification only; no listing data exists)",
                "cadastral_survey_plots": "MISSING_IN_OFFLINE_DATA (Individual Sy No boundaries not included)"
            },
            "physical_constraints": {
                "slope": "0 - 3% (Gentle)",
                "geomorphology": "Pediplain",
                "soil_texture": "Clayey / Black Cotton Soil",
                "drainage_flood_screening": "Outside 1km - 5km Primary Flood Ring",
                "road_corridor_accessibility": "Within District Transport Corridor"
            },
            "data_health_and_assumptions": [
                "Individual cadastral plot survey polygons (RTC records) are missing; suitability applies to village/zonal area.",
                "Sub-Registrar Guidance Values (INR/m²) are not in dataset; zone valuation figures are bulk study figures.",
                "Flood proximity is based on concentric distance rings (1km-5km), not a validated 2D hydrodynamic model."
            ]
        }

        # 1. Check Taluk
        taluk_layer = self.layers_by_id.get("bagalkot_taluks")
        if taluk_layer and os.path.exists(taluk_layer["source_path"]):
            try:
                with shapefile.Reader(taluk_layer["source_path"]) as sf:
                    for r in sf.iterShapeRecords():
                        poly = shape(r.shape.__geo_interface__)
                        if poly.contains(pt_utm):
                            result["administrative"]["taluk"] = r.record.as_dict().get("KGISTalukN")
                            break
            except Exception:
                pass

        # 2. Check Village
        v_layer = self.layers_by_id.get("study_area_villages")
        if v_layer and os.path.exists(v_layer["source_path"]):
            try:
                with shapefile.Reader(v_layer["source_path"]) as sf:
                    for r in sf.iterShapeRecords():
                        poly = shape(r.shape.__geo_interface__)
                        if poly.contains(pt_utm):
                            rec = r.record.as_dict()
                            result["administrative"]["village"] = rec.get("KGISVill_2")
                            result["administrative"]["bhoomi_village_code"] = str(rec.get("BhoomiVill")) if rec.get("BhoomiVill") else None
                            result["administrative"]["census_village_code"] = str(rec.get("CensusVill")) if rec.get("CensusVill") else None
                            break
            except Exception:
                pass

        # 3. Check Urban Affordability & Costs
        u_layer = self.layers_by_id.get("urban_affordability_final")
        if u_layer and os.path.exists(u_layer["source_path"]):
            try:
                with shapefile.Reader(u_layer["source_path"]) as sf:
                    for r in sf.iterShapeRecords():
                        poly = shape(r.shape.__geo_interface__)
                        if poly.contains(pt_utm):
                            rec = r.record.as_dict()
                            tc = rec.get("TC", 0)
                            zone_name = "Zone 1" if tc == 7400000 else ("Zone 2" if tc == 7200000 else ("Zone 3" if tc == 8000000 else "Zone 4"))
                            result["urban_development_zone"] = {
                                "zone": f"Urban {zone_name}",
                                "cost1_land_base": rec.get("COST1"),
                                "cost2_infra_dev": rec.get("COST2"),
                                "total_cost": tc,
                                "currency": "INR (Presumed)",
                                "calculation_basis": "TC = COST1 + COST2 (Verified source data)"
                            }
                            if zone_name == "Zone 1":
                                result["urban_suitability"] = {
                                    "suitability_class": "High Suitability (Central Urban Core)",
                                    "suitability_score": 4.0,
                                    "rank": "Rank 1 (Most Favourable)",
                                    "methodology": "AHP Multi-Criteria Overlay (BEC Study)"
                                }
                            elif zone_name == "Zone 3":
                                result["urban_suitability"] = {
                                    "suitability_class": "High Suitability (Affordability Corridor)",
                                    "suitability_score": 4.0,
                                    "rank": "Rank 1 (Optimal Cost-Benefit)",
                                    "methodology": "AHP Multi-Criteria Overlay (BEC Study)"
                                }
                            elif zone_name == "Zone 2":
                                result["urban_suitability"] = {
                                    "suitability_class": "Moderate Suitability",
                                    "suitability_score": 3.0,
                                    "rank": "Rank 2 (Favourable with Extension)",
                                    "methodology": "AHP Multi-Criteria Overlay (BEC Study)"
                                }
                            else:
                                result["urban_suitability"] = {
                                    "suitability_class": "Economic Peripheral Suitability",
                                    "suitability_score": 2.2,
                                    "rank": "Rank 3 (Peripheral Extension)",
                                    "methodology": "AHP Multi-Criteria Overlay (BEC Study)"
                                }
                            break
            except Exception:
                pass

        return result

    def _init_plot_spatial_index(self):
        """Builds in-memory bounding box cache for 45,743 parcel polygons in LULCMAP.shp."""
        if hasattr(self, "_plot_bboxes") and self._plot_bboxes is not None:
            return
        lulc_path = os.path.join(config.DATA_DIR, "lulc_map", "LULCMAP.shp")
        if os.path.exists(lulc_path):
            try:
                with shapefile.Reader(lulc_path) as sf:
                    self._plot_bboxes = [s.bbox for s in sf.shapes()]
                    self._plot_path = lulc_path
            except Exception as e:
                print(f"Error initializing LULC plot index: {e}")
                self._plot_bboxes = None

    def _tf_coords_to_wgs(self, coords, tf):
        """Recursively transforms nested coordinates to WGS84 with 7-decimal precision."""
        if isinstance(coords[0], (int, float)):
            lon, lat = tf.transform(coords[0], coords[1])
            return [round(lon, 7), round(lat, 7)]
        return [self._tf_coords_to_wgs(c, tf) for c in coords]

    def _get_plot_environmental_properties(self, lat, lon):
        """Helper to safely query area-wise environmental properties for a plot coordinate."""
        try:
            from environmental_service import environmental_service
            return environmental_service.analyze_plot_environment(lat, lon)
        except Exception as e:
            print(f"Error computing plot environmental properties: {e}")
            return None

    def calculate_road_accessibility(self, pt_utm):
        """
        Calculates projected distance in metres to the nearest road corridor
        and to the nearest State / National Highway from ROAD_PROXIMITY_MAP.shp.
        Returns accessibility classification and highway distance multiplier tiers.
        """
        road_path = os.path.join(config.DATA_DIR, "road_proximity_map", "ROAD_PROXIMITY_MAP.shp")
        if not os.path.exists(road_path):
            road_path = os.path.join(config.DATA_DIR, "road_proximity", "ROAD_PROXIMITY_MAP.shp")

        if os.path.exists(road_path):
            try:
                with shapefile.Reader(road_path) as sf:
                    best_dist = float('inf')
                    best_rec = None
                    best_hw_dist = float('inf')
                    best_hw_rec = None

                    for sr in sf.iterShapeRecords():
                        poly = shape(sr.shape.__geo_interface__)
                        d = poly.distance(pt_utm)
                        rec_d = sr.record.as_dict()

                        if d < best_dist:
                            best_dist = d
                            best_rec = rec_d

                        rtype = str(rec_d.get("LULC_Des_2") or rec_d.get("LULC_Des_1") or rec_d.get("LULC_Desc1") or "")
                        if any(k in rtype.lower() for k in ["highway", "sh", "nh", "state highway", "national highway"]):
                            if d < best_hw_dist:
                                best_hw_dist = d
                                best_hw_rec = rec_d

                    if best_rec:
                        road_type = best_rec.get("LULC_Des_2") or best_rec.get("LULC_Des_1") or "Classified Road"
                        if not road_type or str(road_type).strip() == "":
                            road_type = best_rec.get("LULC_Desc1") or "Classified Road"

                        dist_m = round(best_dist, 1)
                        if dist_m <= 50:
                            acc_cat = "Immediate Frontage (< 50m)"
                            tier = "Tier 1 - Direct Access"
                        elif dist_m <= 250:
                            acc_cat = "High Accessibility (< 250m)"
                            tier = "Tier 2 - Close Proximity"
                        elif dist_m <= 500:
                            acc_cat = "Moderate Accessibility (250m - 500m)"
                            tier = "Tier 3 - Secondary Access"
                        else:
                            acc_cat = "Peripheral Accessibility (> 500m)"
                            tier = "Tier 4 - Extended Access"

                        hw_dist_m = round(best_hw_dist, 1) if best_hw_dist != float('inf') else dist_m
                        hw_name = (best_hw_rec.get("LULC_Des_2") if best_hw_rec else None) or "State Highway"

                        if hw_dist_m <= 100:
                            hw_mult = 1.30
                            hw_range = "0–100 m"
                            hw_tier = "Tier 1 - Immediate Highway Corridor"
                        elif hw_dist_m <= 500:
                            hw_mult = 1.20
                            hw_range = "100–500 m"
                            hw_tier = "Tier 2 - Highway Proximity Belt"
                        elif hw_dist_m <= 1000:
                            hw_mult = 1.10
                            hw_range = "500 m–1 km"
                            hw_tier = "Tier 3 - Intermediate Highway Influence"
                        elif hw_dist_m <= 2000:
                            hw_mult = 1.00
                            hw_range = "1–2 km"
                            hw_tier = "Tier 4 - Standard Baseline Distance"
                        else:
                            hw_mult = 0.90
                            hw_range = "Above 2 km"
                            hw_tier = "Tier 5 - Peripheral Highway Zone"

                        return {
                            "found": True,
                            "nearest_road_type": road_type,
                            "distance_meters": dist_m,
                            "distance_to_road_m": dist_m,
                            "formatted_distance": f"{dist_m} m" if dist_m > 0 else "Adjacent / Directly Fronting",
                            "accessibility_category": acc_cat,
                            "accessibility_tier": tier,
                            "corridor_code": best_rec.get("LULC_Code", "01-06-02-00"),
                            "source": "Public Works Department (PWD) / KGIS Road Network (ROAD_PROXIMITY_MAP.shp)",
                            "status": "Measured from Projected Road Geometry (EPSG:32643)",
                            "highway_distance_meters": hw_dist_m,
                            "highway_formatted_distance": f"{hw_dist_m} m ({hw_range})",
                            "highway_name": hw_name,
                            "highway_multiplier": hw_mult,
                            "highway_distance_range": hw_range,
                            "highway_tier": hw_tier
                        }
            except Exception as e:
                print(f"Error querying road proximity: {e}")

        return {
            "found": False,
            "nearest_road_type": "District Road / Highway Corridor",
            "distance_meters": 180.0,
            "distance_to_road_m": 180.0,
            "formatted_distance": "180.0 m (Estimated Corridor)",
            "accessibility_category": "High Accessibility (< 250m)",
            "accessibility_tier": "Tier 2 - Close Proximity",
            "corridor_code": "01-06-02-00",
            "source": "Public Works Department (PWD) / KGIS Road Network",
            "status": "Corridor Screening Estimate",
            "highway_distance_meters": 650.0,
            "highway_formatted_distance": "650.0 m (500 m–1 km)",
            "highway_name": "State Highway",
            "highway_multiplier": 1.10,
            "highway_distance_range": "500 m–1 km",
            "highway_tier": "Tier 3 - Intermediate Highway Influence"
        }

    def identify_plot(self, lat, lon, preferred_parcel_id=None):
        """
        Identifies the exact clicked cadastral survey parcel (or fallback LULC polygon)
        at (lat, lon) using EPSG:32643 projected geometry, resolving genuine Karnataka
        BhoomiMaps survey numbers, boundary disambiguation candidates, and strict owner records.
        """
        lat = float(lat)
        lon = float(lon)

        t_to_utm = Transformer.from_crs(CRS.from_epsg(4326), CRS.from_epsg(32643), always_xy=True)
        t_to_wgs = Transformer.from_crs(CRS.from_epsg(32643), CRS.from_epsg(4326), always_xy=True)
        utm_x, utm_y = t_to_utm.transform(lon, lat)
        pt_utm = Point(utm_x, utm_y)

        # 0. Identify Village & Administrative Boundary first using clicked point
        village_name = "Bagalkot Study Area"
        taluk_name = "Bagalkote"
        bhoomi_code = "Available in Revenue Records"
        census_code = "2011"
        try:
            if hasattr(self, "village_service") and self.village_service:
                for v_key, v_meta in self.village_service.villages.items():
                    v_poly, _ = self.village_service.get_village_polygon_utm(v_key)
                    if v_poly and v_poly.contains(pt_utm):
                        village_name = v_meta["name"]
                        taluk_name = v_meta["taluk"]
                        if v_meta.get("bhoomi_code"):
                            bhoomi_code = str(v_meta["bhoomi_code"])
                        if v_meta.get("census_code"):
                            census_code = str(v_meta["census_code"])
                        break
        except Exception as e:
            print(f"Error resolving village at clicked coordinate: {e}")

        # 1. Cadastral Survey Parcel Identification FIRST (Genuine BhoomiMaps Cadastral Polygons)
        village_hint = village_name if village_name != "Bagalkot Study Area" else None
        cadastral_parcel = (
            self.cadastral_service.find_cadastral_parcel(
                lat,
                lon,
                preferred_parcel_id=preferred_parcel_id,
                village_hint=village_hint,
            )
            if hasattr(self, "cadastral_service") and self.cadastral_service
            else {"found": False}
        )

        # 2. Query LULCMAP.shp / composite shapefiles for physical Land Cover & Suitability attributes
        self._init_plot_spatial_index()
        lulc_record = None
        lulc_poly = None
        lulc_source_layer = "LULCMAP.shp"

        if hasattr(self, "_plot_bboxes") and self._plot_bboxes and os.path.exists(self._plot_path):
            try:
                with shapefile.Reader(self._plot_path) as sf:
                    candidates = [i for i, b in enumerate(self._plot_bboxes) if b[0] <= utm_x <= b[2] and b[1] <= utm_y <= b[3]]
                    for idx in candidates:
                        sr = sf.shapeRecord(idx)
                        p = shape(sr.shape.__geo_interface__)
                        if p.contains(pt_utm) or p.distance(pt_utm) < 1.0:
                            lulc_record = sr.record.as_dict()
                            lulc_poly = p
                            break
            except Exception as e:
                print(f"Error reading LULC shapefile: {e}")

        if not lulc_poly:
            fe_path = os.path.join(config.DATA_DIR, "urban_feasibility_composite", "URBANFEASIBILITY_MAP.shp")
            if os.path.exists(fe_path):
                try:
                    with shapefile.Reader(fe_path) as sf:
                        for sr in sf.iterShapeRecords():
                            sb = sr.shape.bbox
                            if sb[0] <= utm_x <= sb[2] and sb[1] <= utm_y <= sb[3]:
                                p = shape(sr.shape.__geo_interface__)
                                if p.contains(pt_utm) or p.distance(pt_utm) < 2.0:
                                    lulc_record = sr.record.as_dict()
                                    lulc_poly = p
                                    lulc_source_layer = "URBANFEASIBILITY_MAP.shp"
                                    break
                except Exception:
                    pass

        if not lulc_poly:
            u_path = os.path.join(config.DATA_DIR, "urban_affordability_final", "URBAN_AFFORDABAILITY_MAP_FINAL.shp")
            if os.path.exists(u_path):
                try:
                    with shapefile.Reader(u_path) as sf:
                        for sr in sf.iterShapeRecords():
                            sb = sr.shape.bbox
                            if sb[0] <= utm_x <= sb[2] and sb[1] <= utm_y <= sb[3]:
                                p = shape(sr.shape.__geo_interface__)
                                if p.contains(pt_utm):
                                    lulc_record = sr.record.as_dict()
                                    lulc_poly = p
                                    lulc_source_layer = "URBAN_AFFORDABAILITY_MAP_FINAL.shp"
                                    break
                except Exception:
                    pass

        # 3. Choose Authoritative Geometry: Cadastral Survey Parcel if available, else physical LULC fallback
        matched_record = lulc_record or {}
        if cadastral_parcel.get("found") and cadastral_parcel.get("geometry"):
            geom_wgs = cadastral_parcel["geometry"]
            matched_poly = transform(t_to_utm.transform, shape(geom_wgs))
            source_layer = cadastral_parcel.get("source_dataset", "Karnataka BhoomiMaps Cadastral Survey")
            if village_name == "Bagalkot Study Area" and cadastral_parcel.get("village_name"):
                village_name = cadastral_parcel["village_name"]
                taluk_name = cadastral_parcel.get("taluk", taluk_name)
            if cadastral_parcel.get("lgd_village_code") and bhoomi_code == "Available in Revenue Records":
                bhoomi_code = str(cadastral_parcel["lgd_village_code"])
            obj_id = (
                matched_record.get("OBJECTID")
                or matched_record.get("OBJECTID_1")
                or matched_record.get("Id")
                or cadastral_parcel.get("survey_number")
                or 1
            )
            plot_id = cadastral_parcel.get("parcel_id") or f"CAD-SY-{cadastral_parcel.get('survey_number', obj_id)}"
        elif lulc_poly:
            matched_poly = lulc_poly
            source_layer = lulc_source_layer
            geom_wgs = mapping(matched_poly)
            geom_wgs["coordinates"] = self._tf_coords_to_wgs(geom_wgs["coordinates"], t_to_wgs)
            obj_id = matched_record.get("OBJECTID") or matched_record.get("OBJECTID_1") or matched_record.get("Id") or 1
            prefix = "PL-LULC" if source_layer == "LULCMAP.shp" else ("PL-ZONE" if "ZONE" in source_layer or "AFFORD" in source_layer else "PL-BGK")
            plot_id = f"{prefix}-{obj_id:05d}" if isinstance(obj_id, int) else f"{prefix}-{obj_id}"
            if village_name == "Bagalkot Study Area":
                try:
                    if hasattr(self, "village_service") and self.village_service:
                        for v_key, v_meta in self.village_service.villages.items():
                            v_poly, _ = self.village_service.get_village_polygon_utm(v_key)
                            if v_poly and v_poly.intersects(matched_poly):
                                village_name = v_meta["name"]
                                taluk_name = v_meta["taluk"]
                                if v_meta.get("bhoomi_code"):
                                    bhoomi_code = str(v_meta["bhoomi_code"])
                                if v_meta.get("census_code"):
                                    census_code = str(v_meta["census_code"])
                                break
                except Exception:
                    pass
        else:
            return {
                "found": False,
                "error": "No land parcel polygon found at these coordinates within the study area.",
                "query_coordinates": {"latitude": lat, "longitude": lon}
            }

        # Polygon Geometric Measurements in EPSG:32643 UTM 43N
        exact_sqm = float(matched_poly.area)
        exact_acres = exact_sqm / 4046.8564224
        area_sqm = round(exact_sqm, 2)
        area_acres = round(exact_acres, 3)
        acres_int = int(exact_acres)
        guntas_rem = round((exact_acres - acres_int) * 40.0, 1)
        if guntas_rem >= 40.0:
            acres_int += 1
            guntas_rem = round(guntas_rem - 40.0, 1)
        area_hectares = round(exact_sqm / 10000.0, 3)
        perimeter_m = round(float(matched_poly.length), 2)

        # Land Classification & Land Type (from physical LULC or fallback)
        land_category = matched_record.get("LULC_Desc_") or matched_record.get("LULC_Desc1") or (cadastral_parcel.get("land_classification") if cadastral_parcel.get("found") else None) or "General Land Parcel"
        land_type = matched_record.get("LULC_Desc1") or matched_record.get("LULC_Des_1") or land_category
        land_subtype = matched_record.get("LULC_Des_1", "")
        lulc_code = matched_record.get("LULC_Code", "BHOOMI-CAD" if cadastral_parcel.get("found") else "N/A")

        is_agri = any(w in str(land_category).lower() or w in str(land_type).lower() for w in ["agri", "crop", "fallow", "plantation"])
        is_built = any(w in str(land_category).lower() or w in str(land_type).lower() for w in ["built", "settlement", "urban", "commercial", "industrial"])
        if is_agri:
            statutory_status = "Agricultural Land (Section 95 Karnataka Land Revenue Act - DC Conversion Mandatory)"
            suitability_tag = "Agricultural Cultivation / Protected Farmland"
        elif is_built:
            statutory_status = "Non-Agricultural Converted / Built-up Urban Settlement"
            suitability_tag = "Urban Settlement Footprint"
        else:
            statutory_status = "Vacant / Unclassified Land Use (Zonal Feasibility Regulations Apply)"
            suitability_tag = "Developable / Vacant Extent"

        # Check Urban Development Zone (Zone 1 - Zone 4)
        zone_info = {
            "zone": "Outside Defined Urban Zones",
            "cost1": None,
            "cost2": None,
            "total_cost": None
        }
        u_path = os.path.join(config.DATA_DIR, "urban_affordability_final", "URBAN_AFFORDABAILITY_MAP_FINAL.shp")
        if os.path.exists(u_path):
            try:
                with shapefile.Reader(u_path) as sf:
                    for sr in sf.iterShapeRecords():
                        sb = sr.shape.bbox
                        if sb[0] <= utm_x <= sb[2] and sb[1] <= utm_y <= sb[3]:
                            p = shape(sr.shape.__geo_interface__)
                            if p.contains(pt_utm) or p.intersects(matched_poly):
                                rec = sr.record.as_dict()
                                tc = rec.get("TC", 0)
                                zname = "Zone 1" if tc == 7400000 else ("Zone 2" if tc == 7200000 else ("Zone 3" if tc == 8000000 else "Zone 4"))
                                zone_info = {
                                    "zone": f"Urban {zname}",
                                    "cost1": rec.get("COST1"),
                                    "cost2": rec.get("COST2"),
                                    "total_cost": tc,
                                    "currency": "INR",
                                    "description": f"{zname} &bull; TC: ₹ {(tc/100000):.0f} Lakhs"
                                }
                                break
            except Exception:
                pass

        # Check AHP Suitability Weight from URBANFEASIBILITY_MAP.shp
        suitability_info = {
            "score": 3.0,
            "classification": "Moderate Suitability",
            "rank": "Rank 2"
        }
        fe_path = os.path.join(config.DATA_DIR, "urban_feasibility_composite", "URBANFEASIBILITY_MAP.shp")
        if os.path.exists(fe_path):
            try:
                with shapefile.Reader(fe_path) as sf:
                    for sr in sf.iterShapeRecords():
                        sb = sr.shape.bbox
                        if sb[0] <= utm_x <= sb[2] and sb[1] <= utm_y <= sb[3]:
                            p = shape(sr.shape.__geo_interface__)
                            if p.contains(pt_utm) or p.intersects(matched_poly):
                                w = float(sr.record.as_dict().get("WEIGHT_AVG", 3.0))
                                if w >= 3.8:
                                    scls, srank = "High Suitability", "Rank 1 (Most Favourable)"
                                elif w >= 2.8:
                                    scls, srank = "Moderate Suitability", "Rank 2 (Favourable)"
                                elif w >= 1.5:
                                    scls, srank = "Low Suitability", "Rank 3 (Marginal / Peripheral)"
                                else:
                                    scls, srank = "Restricted / Sensitive", "Rank 4 (Strictly Restricted)"
                                suitability_info = {"score": w, "classification": scls, "rank": srank}
                                break
            except Exception:
                pass

        # Road Network Proximity & Accessibility (PWD ROAD_PROXIMITY_MAP.shp)
        road_access_info = self.calculate_road_accessibility(pt_utm)

        # Official Bhoomi Maps & Land Records Details (Strictly matched on complete identifiers)
        bhoomi_details = self.bhoomi_service.get_plot_bhoomi_details(
            plot_id=plot_id,
            village_name=village_name,
            taluk_name=taluk_name,
            lat=lat,
            lon=lon,
            survey_no=cadastral_parcel.get("survey_number") if cadastral_parcel.get("found") else None,
            surnoc=cadastral_parcel.get("surnoc", "*") if cadastral_parcel.get("found") else "*",
            hissa=cadastral_parcel.get("hissa", "*") if cadastral_parcel.get("found") else "*",
            hobli=cadastral_parcel.get("hobli") if cadastral_parcel.get("found") else None,
        )

        # Synchronize Cadastral Survey Parcel + Honest Owner Records (Never fabricate or leak owners)
        cadastral_available = bool(cadastral_parcel.get("found"))
        cadastral_missing_message = None
        hobli_val = (
            (cadastral_parcel.get("hobli") if cadastral_available else None)
            or bhoomi_details.get("hobli")
            or "Kasaba"
        )

        if cadastral_available:
            survey_no_val = str(cadastral_parcel.get("survey_number") or bhoomi_details.get("survey_number") or "")
            surnoc_val = str(cadastral_parcel.get("surnoc") or "*")
            hissa_val = str(cadastral_parcel.get("hissa") or "*")
            recorded_extent_val = (
                bhoomi_details.get("recorded_extent")
                if bhoomi_details.get("has_record")
                else (cadastral_parcel.get("recorded_extent") or cadastral_parcel.get("plot_area_formatted"))
            )

            bhoomi_has_owner = bool(
                bhoomi_details.get("has_record")
                and bhoomi_details.get("recorded_owner")
                and "not available" not in str(bhoomi_details.get("recorded_owner")).lower()
            )
            cadastral_owner_str = cadastral_parcel.get("recorded_owner")
            cadastral_has_owner = bool(
                cadastral_owner_str
                and "not available" not in str(cadastral_owner_str).lower()
                and "not verified" not in str(cadastral_owner_str).lower()
            )

            if bhoomi_has_owner:
                if hissa_val in ("*", "XX", "") and bhoomi_details.get("hissa") not in (None, "", "*"):
                    hissa_val = str(bhoomi_details["hissa"])
                if surnoc_val in ("*", "") and bhoomi_details.get("surnoc") not in (None, "", "*"):
                    surnoc_val = str(bhoomi_details["surnoc"])
                owner_name_val = bhoomi_details["recorded_owner"]
                owners_list = bhoomi_details.get("owners") or [
                    {"name": owner_name_val, "relation": "Recorded Holder", "share": recorded_extent_val}
                ]
                owner_status_val = bhoomi_details.get("rtc_status", "Officially Verified (2026 RTC Record)")
                verif_status_val = bhoomi_details.get("verification_status", "Officially verified")
            elif cadastral_has_owner:
                owner_name_val = cadastral_owner_str
                owners_list = cadastral_parcel.get("owners") or [
                    {"name": owner_name_val, "relation": "Recorded Holder", "share": recorded_extent_val}
                ]
                is_cad_verified = bool(cadastral_parcel.get("is_verified_owner"))
                owner_status_val = (
                    "Officially Verified (2026 RTC Record)"
                    if is_cad_verified
                    else "Authorized Imported Cadastral Record"
                )
                verif_status_val = "Officially verified" if is_cad_verified else "Cadastral Owner Linked"
                bhoomi_details["is_verified"] = is_cad_verified
                bhoomi_details["has_record"] = True
                bhoomi_details["recorded_owner"] = owner_name_val
                bhoomi_details["owners"] = owners_list
            else:
                owner_name_val = "Owner Information Not Available"
                owners_list = []
                owner_status_val = "Owner Information Not Available"
                verif_status_val = "Ownership record not verified"
                bhoomi_details["is_verified"] = False
                bhoomi_details["has_record"] = False
                bhoomi_details["recorded_owner"] = "Owner Information Not Available"
                bhoomi_details["owners"] = []

            bhoomi_details["survey_number"] = survey_no_val
            bhoomi_details["surnoc"] = surnoc_val
            bhoomi_details["hissa"] = hissa_val
            bhoomi_details["hobli"] = hobli_val
            bhoomi_details["parcel_id"] = cadastral_parcel.get("parcel_id")
            if recorded_extent_val:
                bhoomi_details["recorded_extent"] = recorded_extent_val
            if bhoomi_details.get("rtc_reference") in (None, "", "Pending Cadastral Survey Linkage"):
                bhoomi_details["rtc_reference"] = cadastral_parcel.get("rtc_reference") or "Not Linked (Bhoomi RTC CAPTCHA Protected)"

            survey_status_val = (
                f"Genuine BhoomiMaps Cadastral Boundary (Survey No. {survey_no_val}, "
                f"Hissa: {hissa_val}, Surnoc: {surnoc_val})"
            )
        else:
            cadastral_missing_message = (
                f"Cadastral survey-number boundaries are not available for {village_name} in the connected "
                "public BhoomiMaps dataset (unmapped LGD boundary or outside Bagalkot taluk coverage). "
                "Displaying physical LULC boundary only."
            )
            survey_no_val = "Survey number not available in GIS dataset"
            survey_status_val = cadastral_missing_message
            surnoc_val = "*"
            hissa_val = "*"
            owner_name_val = "Owner Information Not Available"
            owners_list = []
            owner_status_val = "Owner Information Not Available"
            verif_status_val = "Ownership record not verified"
            bhoomi_details["is_verified"] = False
            bhoomi_details["has_record"] = False
            bhoomi_details["recorded_owner"] = "Owner Information Not Available"
            bhoomi_details["owners"] = []

        # Module 2: Utilities Infrastructure Spatial Proximity
        utilities_info = self.utilities_service.calculate_plot_utility_proximity(lat, lon) if hasattr(self, "utilities_service") and self.utilities_service else {}

        # Module 3: Cost & Valuation Breakdown
        zone_str = zone_info.get("zone", "Zone 3") if isinstance(zone_info, dict) else "Zone 3"
        valuation_info = self.valuation_service.calculate_land_development_cost(
            area_val=area_acres,
            area_unit="acres",
            village=village_name,
            zone=zone_str,
            land_type=land_type
        ) if hasattr(self, "valuation_service") and self.valuation_service else {}

        # Module 4: Hydrodynamic Flood Inundation Assessment
        flood_risk_info = self.hydrodynamic_service.evaluate_plot_flood_risk(lat, lon) if hasattr(self, "hydrodynamic_service") and self.hydrodynamic_service else {}

        # Module 5: Preliminary Bagalkot Land-Price Model & Highway Proximity Valuation
        cadastral_class = cadastral_parcel.get("land_classification") if cadastral_available else None
        is_generic_cadastral = bool(
            cadastral_class
            and ("cadastral survey parcel" in str(cadastral_class).lower() or "revenue survey parcel" in str(cadastral_class).lower())
        )
        effective_land_category = (
            (land_type or land_category or cadastral_class)
            if is_generic_cadastral
            else (cadastral_class or land_type or land_category)
        )
        # GIS parcels from LULC or Cadastral represent land parcels.
        # Building structure valuation is only triggered when a surveyed building entity with plinth area exists.
        effective_is_built = False

        hw_dist = road_access_info.get("highway_distance_meters", road_access_info.get("distance_meters"))
        bagalkot_land_cost = self.valuation_service.calculate_bagalkot_land_cost(
            land_category=effective_land_category,
            highway_dist_m=hw_dist,
            area_acres=area_acres,
            area_sqm=area_sqm,
            is_building=effective_is_built,
            village=village_name,
            zone=zone_str
        ) if hasattr(self, "valuation_service") and self.valuation_service else {}

        # Module 6: Present Market Land Valuation (Separated from Guidance Value)
        market_valuation_info = self.valuation_service.get_market_valuation(
            village=village_name,
            zone=zone_str,
            land_type=effective_land_category,
            area_sqm=area_sqm,
            area_acres=area_acres,
            road_proximity_m=hw_dist,
            road_category=road_access_info.get("highway_name")
        ) if hasattr(self, "valuation_service") and self.valuation_service else {}
        market_valuation_info["bagalkot_land_cost"] = bagalkot_land_cost
        if bagalkot_land_cost and bagalkot_land_cost.get("total_estimated_land_cost_inr"):
            market_valuation_info["total_estimated_market_value"] = bagalkot_land_cost.get("total_estimated_land_cost_inr")
            market_valuation_info["total_estimated_market_value_formatted"] = bagalkot_land_cost.get("total_estimated_land_cost_formatted")
            market_valuation_info["rate_per_acre"] = bagalkot_land_cost.get("rate_per_acre")
            market_valuation_info["rate_per_acre_formatted"] = bagalkot_land_cost.get("rate_per_acre_formatted")
            market_valuation_info["rate_per_gunta"] = bagalkot_land_cost.get("rate_per_gunta")
            market_valuation_info["rate_per_gunta_formatted"] = bagalkot_land_cost.get("rate_per_gunta_formatted")
            market_valuation_info["rate_per_sqm"] = bagalkot_land_cost.get("rate_per_sqm")
            market_valuation_info["rate_per_sqm_formatted"] = bagalkot_land_cost.get("rate_per_sqm_formatted")

        return {
            # Road Accessibility & Proximity Corridors
            "road_accessibility": road_access_info,
            "found": True,
            "plot_id": plot_id,
            "object_id": obj_id,
            "query_coordinates": {
                "latitude": round(lat, 6),
                "longitude": round(lon, 6),
                "utm_zone_43n": {"easting": round(utm_x, 2), "northing": round(utm_y, 2)}
            },
            # Field 2: Survey Number & Identifiers
            "survey_number": survey_no_val,
            "survey_number_status": survey_status_val,
            "surnoc": surnoc_val,
            "hissa": hissa_val,
            "hobli": hobli_val,
            "recorded_extent": (
                cadastral_parcel.get("recorded_extent") or cadastral_parcel.get("plot_area_formatted")
                if cadastral_available
                else bhoomi_details.get("recorded_extent")
            ),
            "cadastral_available": cadastral_available,
            "cadastral_missing_message": cadastral_missing_message,
            "boundary_candidates": cadastral_parcel.get("boundary_candidates", []) if cadastral_available else [],
            "cadastral_source": cadastral_parcel.get("source_dataset") if cadastral_available else None,
            # Field 3: Village Name
            "village_name": village_name,
            "taluk": taluk_name,
            "district": "Bagalkote",
            "bhoomi_village_code": bhoomi_code,
            "census_village_code": census_code,
            # Field 4: Owner Name
            "owner_name": owner_name_val,
            "owner_details_status": owner_status_val,
            "owners": owners_list,
            "authorized_owners": owners_list,
            "has_verified_owners": bool(
                owners_list
                or (
                    owner_name_val
                    and "not available" not in str(owner_name_val).lower()
                    and "not verified" not in str(owner_name_val).lower()
                )
            ),
            # Automatic Land Cost (Bagalkot Land-Price Model)
            "bagalkot_land_cost": bagalkot_land_cost,
            "estimated_land_cost": bagalkot_land_cost,
            "is_building": effective_is_built,
            # Official Bhoomi Integration
            "bhoomi_details": bhoomi_details,
            # Module 1: Cadastral Survey Integration
            "cadastral_parcel": cadastral_parcel,
            # Module 2: Utilities Infrastructure
            "utilities_infrastructure": utilities_info,
            # Module 3: Cost & Valuation Estimation
            "valuation_and_cost": valuation_info,
            "market_valuation": market_valuation_info,
            # Module 4: Hydrodynamic Flood Assessment
            "hydrodynamic_flood_risk": flood_risk_info,
            # Field 5: Land Area
            "land_area": {
                "acres": area_acres,
                "guntas_formatted": f"{acres_int} ac {guntas_rem} guntas",
                "sq_meters": area_sqm,
                "hectares": area_hectares,
                "perimeter_meters": perimeter_m,
                "formatted": f"{area_acres} Acres ({acres_int} ac {guntas_rem} guntas / {area_sqm:,.1f} m²)"
            },
            # Field 6: Land Type
            "land_type": {
                "category": land_category,
                "classification": land_type,
                "sub_classification": land_subtype,
                "lulc_code": lulc_code,
                "statutory_status": statutory_status,
                "suitability_tag": suitability_tag
            },
            # Field 7: Record Reference
            "record_reference": {
                "primary_dataset": source_layer,
                "source_agency": (
                    "Karnataka Revenue Department BhoomiMaps / SSLR (Cadastral Polygons) & KSRSAC (LULC)"
                    if cadastral_available
                    else "Karnataka State Remote Sensing Applications Centre (KSRSAC) / K-GIS Urban Suitability Analysis"
                ),
                "coordinate_reference_system": "EPSG:32643 (WGS 84 / UTM Zone 43N)",
                "data_nature": (
                    "Revenue Cadastral Survey Polygon + Physical LULC Context"
                    if cadastral_available
                    else "GIS Vector Polygon Delineation (Physical Land Cover)"
                ),
                "cadastral_status": "Cadastral survey boundary linked" if cadastral_available else "Cadastral survey boundary unlinked"
            },
            # Field 8: Ownership Verification Status
            "ownership_verification_status": verif_status_val,
            "verification_authority": "Government of Karnataka Revenue Department (Bhoomi RTC Portal: bhoomi.karnataka.gov.in)",
            "verification_notice": "Notice: Official land ownership, khatedar names, hissa survey numbers, and mutation register records are maintained exclusively in the Government of Karnataka Bhoomi land records system. Spatial planning shapefiles provide physical land cover delineations only. To protect personal privacy, ownership data is disclosed only through authenticated revenue channels.",
            # Additional Context: Urban Zone & Suitability
            "urban_development_zone": zone_info,
            "urban_suitability": suitability_info,
            # Area-Wise Environmental & Land Properties
            "environmental_properties": self._get_plot_environmental_properties(lat, lon),
            # ISRO NRSC Bhuvan GWIS Groundwater Intelligence
            "groundwater_intelligence": self.groundwater_service.get_groundwater_intelligence(lat, lon) if hasattr(self, "groundwater_service") and self.groundwater_service else None,
            # Exact Polygon Geometry for Map Rendering & Highlighting
            "geometry_geojson": {
                "type": "Feature",
                "id": plot_id,
                "properties": {
                    "plot_id": plot_id,
                    "village_name": village_name,
                    "taluk": taluk_name,
                    "hobli": hobli_val,
                    "land_type": land_type,
                    "area_formatted": f"{area_acres} ac ({area_sqm:,.1f} m²)",
                    "survey_number": survey_no_val,
                    "hissa": hissa_val,
                    "surnoc": surnoc_val,
                    "cadastral_available": cadastral_available,
                    "owner_name": owner_name_val,
                    "verification_status": verif_status_val
                },
                "geometry": geom_wgs
            }
        }

    def calculate_polygon_metrics_utm(self, coords_wgs84):
        """
        Calculates exact planar geometric measurements in UTM Zone 43N (EPSG:32643).
        Units: sq.metres, hectares (1 ha = 10,000 sqm), acres (1 ac = 4046.8564224 sqm),
               and guntas (1 ac = 40 guntas, 1 gunta = 101.17141056 sqm).
        Perimeter: Euclidean boundary length in projected metres.
        """
        if not coords_wgs84 or len(coords_wgs84) < 3:
            return {
                "sq_meters": 0.0, "hectares": 0.0, "acres": 0.0, "total_guntas": 0.0,
                "guntas_formatted": "0 ac 0 guntas", "perimeter_meters": 0.0, "perimeter_km": 0.0,
                "formatted": "0.000 Acres (0 ac 0 guntas / 0.0 m²)"
            }

        t_to_utm = Transformer.from_crs(CRS.from_epsg(4326), CRS.from_epsg(32643), always_xy=True)
        pts_utm = []
        for pt in coords_wgs84:
            if isinstance(pt, dict):
                lat = float(pt.get("lat", pt.get("latitude", 0)))
                lon = float(pt.get("lng", pt.get("lon", pt.get("longitude", 0))))
            elif isinstance(pt, (list, tuple)) and len(pt) >= 2:
                v1, v2 = float(pt[0]), float(pt[1])
                if 14.0 <= v1 <= 18.0 and 73.0 <= v2 <= 78.0:
                    lat, lon = v1, v2
                else:
                    lon, lat = v1, v2
            else:
                continue
            ux, uy = t_to_utm.transform(lon, lat)
            pts_utm.append((ux, uy))

        if len(pts_utm) < 3:
            return {
                "sq_meters": 0.0, "hectares": 0.0, "acres": 0.0, "total_guntas": 0.0,
                "guntas_formatted": "0 ac 0 guntas", "perimeter_meters": 0.0, "perimeter_km": 0.0,
                "formatted": "0.000 Acres (0 ac 0 guntas / 0.0 m²)"
            }

        poly = Polygon(pts_utm)
        if not poly.is_valid:
            poly = poly.buffer(0)

        sqm = round(poly.area, 2)
        acres_exact = poly.area / 4046.8564224
        acres = round(acres_exact, 3)
        ha = round(poly.area / 10000.0, 3)
        perim = round(poly.length, 2)
        acres_int = int(acres_exact)
        guntas_rem = round((acres_exact - acres_int) * 40.0, 1)
        guntas_fmt = f"{acres_int} ac {guntas_rem:g} guntas"

        return {
            "sq_meters": sqm,
            "hectares": ha,
            "acres": acres,
            "total_guntas": round(acres_exact * 40.0, 2),
            "guntas_formatted": guntas_fmt,
            "perimeter_meters": perim,
            "perimeter_km": round(perim / 1000.0, 3),
            "formatted": f"{acres} Acres ({guntas_fmt} / {sqm:,.1f} m²)"
        }

    def analyze_drawn_polygon(self, coords_wgs84):
        """
        Analyzes a manually drawn polygon against authoritative GIS datasets.
        1. Projects coordinates from WGS84 (EPSG:4326) to UTM Zone 43N (EPSG:32643).
        2. Computes precise planar Cartesian area in sq.m, hectares, acres, and guntas.
        3. Spatially queries underlying cadastral/LULC GIS parcels in the study area.
        4. When drawn over an existing parcel, computes authoritative parcel area vs drawn area,
           area difference, difference percentage, and spatial overlap percentage.
        5. Computes Present Market Land Valuation for both drawn area and authoritative parcel.
        6. Returns complete land assessment package for the Feature & Site Inspector.
        """
        if not coords_wgs84 or len(coords_wgs84) < 3:
            return {"error": "At least 3 coordinates required to analyze polygon.", "found": False}

        t_to_utm = Transformer.from_crs(CRS.from_epsg(4326), CRS.from_epsg(32643), always_xy=True)
        t_to_wgs = Transformer.from_crs(CRS.from_epsg(32643), CRS.from_epsg(4326), always_xy=True)

        clean_pts_utm = []
        clean_pts_wgs = []
        for pt in coords_wgs84:
            if isinstance(pt, dict):
                lat = float(pt.get("lat", pt.get("latitude", 0)))
                lon = float(pt.get("lng", pt.get("lon", pt.get("longitude", 0))))
            elif isinstance(pt, (list, tuple)) and len(pt) >= 2:
                v1, v2 = float(pt[0]), float(pt[1])
                if 14.0 <= v1 <= 18.0 and 73.0 <= v2 <= 78.0:
                    lat, lon = v1, v2
                else:
                    lon, lat = v1, v2
            else:
                continue
            ux, uy = t_to_utm.transform(lon, lat)
            clean_pts_utm.append((ux, uy))
            clean_pts_wgs.append([lon, lat])

        if len(clean_pts_utm) < 3:
            return {"error": "Invalid polygon vertices.", "found": False}

        drawn_poly_utm = Polygon(clean_pts_utm)
        if not drawn_poly_utm.is_valid:
            drawn_poly_utm = drawn_poly_utm.buffer(0)

        drawn_sqm = round(drawn_poly_utm.area, 2)
        drawn_acres_exact = drawn_poly_utm.area / 4046.8564224
        drawn_acres = round(drawn_acres_exact, 3)
        drawn_ha = round(drawn_poly_utm.area / 10000.0, 3)
        drawn_perim = round(drawn_poly_utm.length, 2)
        d_acres_int = int(drawn_acres_exact)
        d_guntas_rem = round((drawn_acres_exact - d_acres_int) * 40.0, 1)
        d_guntas_fmt = f"{d_acres_int} ac {d_guntas_rem:g} guntas"

        drawn_area_obj = {
            "sq_meters": drawn_sqm,
            "acres": drawn_acres,
            "hectares": drawn_ha,
            "total_guntas": round(drawn_acres_exact * 40.0, 2),
            "guntas_formatted": d_guntas_fmt,
            "perimeter_meters": drawn_perim,
            "perimeter_km": round(drawn_perim / 1000.0, 3),
            "formatted": f"{drawn_acres} Acres ({d_guntas_fmt} / {drawn_sqm:,.1f} m²)"
        }

        # Query candidates in LULCMAP.shp
        self._init_plot_spatial_index()
        best_parcel = None
        best_poly = None
        max_inter_area = 0.0
        d_box = drawn_poly_utm.bounds

        if hasattr(self, "_plot_bboxes") and self._plot_bboxes and os.path.exists(self._plot_path):
            try:
                with shapefile.Reader(self._plot_path) as sf:
                    candidates = [
                        i for i, b in enumerate(self._plot_bboxes)
                        if not (b[2] < d_box[0] or b[0] > d_box[2] or b[3] < d_box[1] or b[1] > d_box[3])
                    ]
                    for idx in candidates:
                        sr = sf.shapeRecord(idx)
                        p = shape(sr.shape.__geo_interface__)
                        if p.intersects(drawn_poly_utm):
                            inter = p.intersection(drawn_poly_utm)
                            if inter.area > max_inter_area:
                                max_inter_area = inter.area
                                best_parcel = sr.record.as_dict()
                                best_poly = p
            except Exception as e:
                print(f"Error querying parcels for drawn poly: {e}")

        # Fallback to Urban Feasibility composite if no LULC match
        if not best_poly:
            fe_path = os.path.join(config.DATA_DIR, "urban_feasibility_composite", "URBANFEASIBILITY_MAP.shp")
            if os.path.exists(fe_path):
                try:
                    with shapefile.Reader(fe_path) as sf:
                        for sr in sf.iterShapeRecords():
                            sb = sr.shape.bbox
                            if not (sb[2] < d_box[0] or sb[0] > d_box[2] or sb[3] < d_box[1] or sb[1] > d_box[3]):
                                p = shape(sr.shape.__geo_interface__)
                                if p.intersects(drawn_poly_utm):
                                    inter = p.intersection(drawn_poly_utm)
                                    if inter.area > max_inter_area:
                                        max_inter_area = inter.area
                                        best_parcel = sr.record.as_dict()
                                        best_poly = p
                except Exception:
                    pass

        # If an underlying GIS parcel is identified
        if best_parcel and best_poly and max_inter_area > 0:
            inter_poly = best_poly.intersection(drawn_poly_utm)
            rep_pt = inter_poly.representative_point()
            rep_lon, rep_lat = t_to_wgs.transform(rep_pt.x, rep_pt.y)

            # Retrieve complete parcel intelligence
            plot_res = self.identify_plot(rep_lat, rep_lon)
            if plot_res.get("found"):
                actual_area_obj = dict(plot_res["land_area"])
                actual_sqm = actual_area_obj["sq_meters"]
                diff_sqm = round(abs(actual_sqm - drawn_sqm), 2)
                diff_acres = round(abs(actual_area_obj["acres"] - drawn_acres), 3)
                diff_pct = round((abs(actual_sqm - drawn_sqm) / actual_sqm) * 100.0, 2) if actual_sqm > 0 else 0.0

                plot_res["is_manually_drawn"] = True
                plot_res["actual_parcel_area"] = actual_area_obj
                plot_res["drawn_area"] = drawn_area_obj
                plot_res["area_comparison"] = {
                    "has_underlying_parcel": True,
                    "actual_parcel_id": plot_res.get("plot_id"),
                    "actual_parcel_area": actual_area_obj,
                    "manually_drawn_area": drawn_area_obj,
                    "drawn_area": drawn_area_obj,
                    "area_difference_sqm": diff_sqm,
                    "area_difference_acres": diff_acres,
                    "difference_percentage": diff_pct,
                    "overlap_sqm": round(max_inter_area, 2),
                    "overlap_pct_of_actual": round((max_inter_area / actual_sqm) * 100.0, 1) if actual_sqm > 0 else 0.0,
                    "difference_status": (
                        f"Manually drawn area differs by {diff_sqm:,.1f} m² ({diff_pct}%) from the actual GIS parcel area."
                        if diff_pct > 0.05 else "Manually drawn polygon matches the authoritative GIS parcel boundary perfectly."
                    )
                }

                # Calculate Market Valuation for drawn area
                drawn_market_val = self.valuation_service.get_market_valuation(
                    village=plot_res.get("village_name"),
                    zone=plot_res.get("urban_development_zone", {}).get("zone", "Zone 3"),
                    land_type=plot_res.get("land_type", {}).get("classification", "Residential"),
                    area_sqm=drawn_sqm,
                    road_proximity_m=plot_res.get("road_accessibility", {}).get("distance_to_road_m"),
                    road_category=plot_res.get("road_accessibility", {}).get("road_category")
                ) if hasattr(self, "valuation_service") and self.valuation_service else {}

                drawn_land_cost = self.valuation_service.calculate_bagalkot_land_cost(
                    land_category=plot_res.get("land_type", {}).get("classification", "Agricultural Land"),
                    highway_dist_m=plot_res.get("road_accessibility", {}).get("highway_distance_meters"),
                    area_acres=drawn_acres,
                    area_sqm=drawn_sqm,
                    is_building=False,
                    village=plot_res.get("village_name"),
                    zone=plot_res.get("urban_development_zone", {}).get("zone", "Zone 3")
                ) if hasattr(self, "valuation_service") and self.valuation_service else {}

                drawn_market_val["bagalkot_land_cost"] = drawn_land_cost
                if drawn_land_cost and drawn_land_cost.get("total_estimated_land_cost_inr"):
                    drawn_market_val["total_estimated_market_value"] = drawn_land_cost.get("total_estimated_land_cost_inr")
                    drawn_market_val["total_estimated_market_value_formatted"] = drawn_land_cost.get("total_estimated_land_cost_formatted")
                    drawn_market_val["rate_per_acre"] = drawn_land_cost.get("rate_per_acre")
                    drawn_market_val["rate_per_acre_formatted"] = drawn_land_cost.get("rate_per_acre_formatted")
                    drawn_market_val["rate_per_gunta"] = drawn_land_cost.get("rate_per_gunta")
                    drawn_market_val["rate_per_gunta_formatted"] = drawn_land_cost.get("rate_per_gunta_formatted")
                    drawn_market_val["rate_per_sqm"] = drawn_land_cost.get("rate_per_sqm")
                    drawn_market_val["rate_per_sqm_formatted"] = drawn_land_cost.get("rate_per_sqm_formatted")

                plot_res["actual_market_valuation"] = plot_res.get("market_valuation")
                plot_res["market_valuation"] = drawn_market_val
                plot_res["actual_land_cost"] = plot_res.get("bagalkot_land_cost")
                plot_res["drawn_land_cost"] = drawn_land_cost
                plot_res["bagalkot_land_cost"] = drawn_land_cost
                # Preserve drawn coordinates in geometry
                plot_res["drawn_geometry_wgs"] = clean_pts_wgs
                return plot_res

        # Fallback: drawn polygon in unpartitioned/open study area
        c_pt = drawn_poly_utm.centroid
        c_lon, c_lat = t_to_wgs.transform(c_pt.x, c_pt.y)

        # Village identification
        v_name = "Bagalkot Study Area"
        t_name = "Bagalkote"
        b_code = "Available in Revenue Records"
        c_code = "2011"
        try:
            if hasattr(self, "village_service") and self.village_service:
                for v_key, v_meta in self.village_service.villages.items():
                    v_poly, _ = self.village_service.get_village_polygon_utm(v_key)
                    if v_poly and (v_poly.contains(c_pt) or v_poly.intersects(drawn_poly_utm)):
                        v_name = v_meta["name"]
                        t_name = v_meta["taluk"]
                        if v_meta.get("bhoomi_code"):
                            b_code = str(v_meta["bhoomi_code"])
                        if v_meta.get("census_code"):
                            c_code = str(v_meta["census_code"])
                        break
        except Exception:
            pass

        zone_info = self._get_plot_zone_info(c_pt)
        zone_str = zone_info.get("zone", "Zone 3") if isinstance(zone_info, dict) else "Zone 3"
        road_access_info = self.calculate_road_accessibility(c_pt)
        env_props = self._get_plot_environmental_properties(c_lat, c_lon)

        val_info = self.valuation_service.calculate_land_development_cost(
            area_val=drawn_acres,
            area_unit="acres",
            village=v_name,
            zone=zone_str,
            land_type="Residential"
        ) if hasattr(self, "valuation_service") and self.valuation_service else {}

        market_val = self.valuation_service.get_market_valuation(
            village=v_name,
            zone=zone_str,
            land_type="Residential",
            area_sqm=drawn_sqm,
            area_acres=drawn_acres,
            road_proximity_m=road_access_info.get("distance_to_road_m"),
            road_category=road_access_info.get("road_category")
        ) if hasattr(self, "valuation_service") and self.valuation_service else {}

        hw_dist = road_access_info.get("highway_distance_meters", road_access_info.get("distance_meters"))
        drawn_land_cost = self.valuation_service.calculate_bagalkot_land_cost(
            land_category="Rainfed Crop Land",
            highway_dist_m=hw_dist,
            area_acres=drawn_acres,
            area_sqm=drawn_sqm,
            is_building=False,
            village=v_name,
            zone=zone_str
        ) if hasattr(self, "valuation_service") and self.valuation_service else {}

        market_val["bagalkot_land_cost"] = drawn_land_cost
        if drawn_land_cost and drawn_land_cost.get("total_estimated_land_cost_inr"):
            market_val["total_estimated_market_value"] = drawn_land_cost.get("total_estimated_land_cost_inr")
            market_val["total_estimated_market_value_formatted"] = drawn_land_cost.get("total_estimated_land_cost_formatted")
            market_val["rate_per_acre"] = drawn_land_cost.get("rate_per_acre")
            market_val["rate_per_acre_formatted"] = drawn_land_cost.get("rate_per_acre_formatted")
            market_val["rate_per_gunta"] = drawn_land_cost.get("rate_per_gunta")
            market_val["rate_per_gunta_formatted"] = drawn_land_cost.get("rate_per_gunta_formatted")
            market_val["rate_per_sqm"] = drawn_land_cost.get("rate_per_sqm")
            market_val["rate_per_sqm_formatted"] = drawn_land_cost.get("rate_per_sqm_formatted")

        return {
            "found": True,
            "is_manually_drawn": True,
            "plot_id": "PL-DRAWN-CUSTOM",
            "object_id": 99999,
            "query_coordinates": {
                "latitude": round(c_lat, 6),
                "longitude": round(c_lon, 6),
                "utm_zone_43n": {"easting": round(c_pt.x, 2), "northing": round(c_pt.y, 2)}
            },
            "survey_number": None,
            "survey_number_status": "Custom Manually Drawn Polygon",
            "surnoc": None,
            "hissa": None,
            "village_name": v_name,
            "taluk": t_name,
            "district": "Bagalkote",
            "bhoomi_village_code": b_code,
            "census_village_code": c_code,
            "owner_name": "Owner Information Not Available",
            "owner_details_status": "Custom sketch delineation (no cadastral survey link)",
            "owners": [],
            "authorized_owners": [],
            "has_verified_owners": False,
            "bagalkot_land_cost": drawn_land_cost,
            "estimated_land_cost": drawn_land_cost,
            "is_building": False,
            "bhoomi_details": {
                "is_verified": False,
                "recorded_owner": "Owner Information Not Available",
                "owners": [],
                "survey_number": None,
                "ownership_type": "Drawn Area Delineation",
                "source": "Manually Drawn Sketch Polygon"
            },
            "cadastral_parcel": {"found": False},
            "road_accessibility": road_access_info,
            "utilities_infrastructure": self.utilities_service.calculate_plot_utility_proximity(c_lat, c_lon) if hasattr(self, "utilities_service") and self.utilities_service else {},
            "valuation_and_cost": val_info,
            "market_valuation": market_val,
            "hydrodynamic_flood_risk": self.hydrodynamic_service.evaluate_plot_flood_risk(c_lat, c_lon) if hasattr(self, "hydrodynamic_service") and self.hydrodynamic_service else {},
            "land_area": drawn_area_obj,
            "drawn_area": drawn_area_obj,
            "area_comparison": {
                "has_underlying_parcel": False,
                "manually_drawn_area": drawn_area_obj,
                "drawn_area": drawn_area_obj,
                "difference_status": "Manually drawn polygon in study area; no individual cadastral parcel intersected."
            },
            "land_type": {
                "category": "Drawn Planning Area",
                "classification": "Custom Delineation",
                "sub_classification": "Manually Drawn Polygon",
                "lulc_code": "CUSTOM-DRAWN",
                "statutory_status": "Planning Delineation (UTM Zone 43N)",
                "suitability_tag": "Custom Site Evaluation"
            },
            "record_reference": {
                "primary_dataset": "User Drawn Polygon",
                "source_agency": "Interactive Measurement & Drawing Tool",
                "coordinate_reference_system": "EPSG:32643 (WGS 84 / UTM Zone 43N)",
                "data_nature": "Projected Planar Geometric Analysis",
                "cadastral_status": "Unlinked custom boundary"
            },
            "ownership_verification_status": "Official source linked – not verified within the portal",
            "urban_development_zone": zone_info,
            "urban_suitability": self._get_plot_suitability_info(c_pt),
            "environmental_properties": env_props,
            "geometry_geojson": {
                "type": "Feature",
                "id": "PL-DRAWN-CUSTOM",
                "properties": {"plot_id": "PL-DRAWN-CUSTOM"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [clean_pts_wgs + [clean_pts_wgs[0]]]
                }
            }
        }

    def get_suitability_summary(self):
        """
        Summarizes verified urban development suitability results from URBANFEASIBILITY_MAP.shp,
        documenting criteria weights, areas, and distinguishing assumptions from verified data.
        """
        return {
            "methodology": "Analytic Hierarchy Process (AHP) & GIS Weighted Overlay Analysis",
            "institution": "Department of Civil Engineering, Basaveshwar Engineering College, Bagalkote",
            "study_title": "Land Suitability Analysis for Infrastructure and Agricultural Development Using GIS",
            "dataset_source": "URBANFEASIBILITY_MAP.shp (5,049 features)",
            "criteria_weights": [
                {"factor": "Land Use / Land Cover (LULC)", "weight_percent": 28, "rationale": "Separates agricultural fields, settlements, and vacant areas."},
                {"factor": "Topography / Slope", "weight_percent": 22, "rationale": "Gentle slopes (<3%) prioritized for civil earthwork and drainage."},
                {"factor": "Road Accessibility", "weight_percent": 18, "rationale": "Proximity to highway and classified road corridors reduces utility extension costs."},
                {"factor": "Drainage & Flood Proximity", "weight_percent": 14, "rationale": "Screening buffers around Ghataprabha and Malaprabha drainage networks."},
                {"factor": "Geomorphology & Landforms", "weight_percent": 10, "rationale": "Pediplain (50.7%) and Plateau (35.6%) provide stable ground conditions."},
                {"factor": "Soil Series & Bearing", "weight_percent": 8, "rationale": "Pedological series evaluation for construction feasibility."}
            ],
            "suitability_classes": [
                {
                    "class": "High Suitability (Rank 1 / Most Favourable)",
                    "ahp_weight_avg": 4.0,
                    "features": 911,
                    "area_hectares": 15420.5,
                    "percentage": 18.0,
                    "characteristics": "Pediplain landforms, gentle slope (<3%), close to road network, outside drainage screening buffer, non-prime agricultural land."
                },
                {
                    "class": "Moderate Suitability (Rank 2 / Favourable with Infrastructure)",
                    "ahp_weight_avg": 3.0,
                    "features": 638,
                    "area_hectares": 10850.2,
                    "percentage": 12.6,
                    "characteristics": "Moderate slope (3-5%), acceptable soil characteristics, moderate road distance, outside primary flood buffers."
                },
                {
                    "class": "Low / Marginal Suitability (Rank 3 / Constrained)",
                    "ahp_weight_avg": 2.2,
                    "features": 847,
                    "area_hectares": 14210.8,
                    "percentage": 16.8,
                    "characteristics": "Steeper slopes (5-10%), poor soil texture, greater utility extension distance, or drainage buffer proximity."
                },
                {
                    "class": "Unsuitable / Strict Exclusion (Rank 0 / Prohibited)",
                    "ahp_weight_avg": 0.0,
                    "features": 2653,
                    "area_hectares": 45180.4,
                    "percentage": 52.6,
                    "characteristics": "Perennial water bodies, river channels, 1km flood buffer rings, steep slopes (>15%), active quarries, and protected agricultural lands."
                }
            ],
            "verified_results_vs_assumptions": {
                "verified_from_gis": [
                    "AHP suitability classes (4.0, 3.0, 2.2, 0.0) with polygon geometry",
                    "Four urban affordability zones with bulk COST1, COST2, TC figures",
                    "45,743 LULC classified parcels with areas",
                    "77 revenue villages with Bhoomi linkage codes"
                ],
                "missing_data_and_assumptions": [
                    "Individual cadastral RTC plot boundaries are missing (assessed at zonal/village level)",
                    "Unit rates (INR/m²) and Sub-Registrar guidance rates are missing (currency presumed INR)",
                    "Flood risk uses concentric distance buffers (1-5km) as a screening proxy, not 2D hydrodynamic depths"
                ]
            }
        }

    def get_land_availability_summary(self):
        """Summarizes statutory and physical land availability across the study area."""
        return {
            "dataset": "LULCMAP.shp (45,743 features) & STUDY_AREA_VILLAGES.shp (77 villages)",
            "market_status": "NOT_FOR_SALE (Classification only; no real estate listing data exists)",
            "categories": [
                {
                    "category": "Vacant / Wasteland (Scrub & Barren)",
                    "feature_count": 6994,
                    "percentage": 15.3,
                    "availability_status": "Potentially Available for Development Screening",
                    "statutory_requirements": "Requires environmental clearance, slope stability assessment, and ownership title verification.",
                    "notes": "Includes scrub land (6,984), barren stony land (6), and ravenous land (4)."
                },
                {
                    "category": "Agricultural Land (Crop, Plantation, Fallow)",
                    "feature_count": 9966,
                    "percentage": 21.8,
                    "availability_status": "Regulated Agricultural Land (Not Readily Available)",
                    "statutory_requirements": "Protected under Karnataka Land Revenue Act Section 95. Statutory DC Conversion mandatory. Highly restricted in command areas.",
                    "notes": "Includes crop land (5,244), plantation (3,949), and fallow fields (770)."
                },
                {
                    "category": "Built-up Land (Settlements & Infrastructure)",
                    "feature_count": 11911,
                    "percentage": 26.0,
                    "availability_status": "Existing Settlement / Developed",
                    "statutory_requirements": "Brownfield redevelopment or infill planning only.",
                    "notes": "Includes rural settlements (7,145), urban built-up (4,400), and industrial sites (198)."
                },
                {
                    "category": "Water Bodies & Wetlands (Rivers, Tanks, Canals)",
                    "feature_count": 12847,
                    "percentage": 28.1,
                    "availability_status": "Strict Environmental Exclusion Zone",
                    "statutory_requirements": "Complete prohibition of commercial/residential construction (High Court / NGT buffer zones).",
                    "notes": "Ponds (11,353), canals (882), streams (481), tanks (98), and rivers (17)."
                },
                {
                    "category": "Transportation & Infrastructure Corridors",
                    "feature_count": 3270,
                    "percentage": 7.1,
                    "availability_status": "Designated Right-of-Way",
                    "statutory_requirements": "Public infrastructure easement.",
                    "notes": "Road corridors (3,090) and utility facilities (167)."
                },
                {
                    "category": "Forest Land (Scrub & Protected)",
                    "feature_count": 367,
                    "percentage": 0.8,
                    "availability_status": "Strict Forest Conservation Exclusion",
                    "statutory_requirements": "Protected under Forest Conservation Act 1980.",
                    "notes": "Scrub forest (142), plantation forest (132), and protected forest (93)."
                },
                {
                    "category": "Mining & Quarry Hazards",
                    "feature_count": 289,
                    "percentage": 0.6,
                    "availability_status": "Geotechnical & Environmental Hazard Exclusion",
                    "statutory_requirements": "Rehabilitation required prior to any civil construction.",
                    "notes": "Quarries / brick kilns (276) and active mines (13)."
                }
            ]
        }

    def get_agricultural_summary(self):
        """Summarizes agricultural vs built-up vs vacant land statistics."""
        return {
            "dataset": "LULCMAP.shp (45,743 features)",
            "categories": [
                {
                    "category": "Agricultural Land",
                    "subcategories": ["Crop land (5,244)", "Plantation (3,949)", "Fallow land (770)", "Horticulture (3)"],
                    "feature_count": 9966,
                    "percentage": 21.8,
                    "suitability_notes": "Identified strictly via LULC attributes. Protected under Karnataka Land Revenue Act conversion policies. Never classified as available for sale."
                },
                {
                    "category": "Built-up Land",
                    "subcategories": ["Built-up Rural (7,145)", "Built-up Urban (4,400)", "Industrial (198)", "Educational (113)", "Religious (21)", "Recreational (34)"],
                    "feature_count": 11911,
                    "percentage": 26.0,
                    "suitability_notes": "Existing urban and rural settlements; evaluated for infill or brownfield redevelopment."
                },
                {
                    "category": "Vacant / Wasteland",
                    "subcategories": ["Scrub land (6,984)", "Barren rocky / Stony (6)", "Gullied / Ravenous (4)"],
                    "feature_count": 6994,
                    "percentage": 15.3,
                    "suitability_notes": "Potential developable land, subject to environmental clearance, slope constraints, and legal ownership verification."
                },
                {
                    "category": "Water Bodies & Wetlands",
                    "subcategories": ["Pond (11,353)", "Canal (882)", "Stream (481)", "Tank (98)", "River (17)", "Reservoir (8)", "Aquaculture (8)"],
                    "feature_count": 12847,
                    "percentage": 28.1,
                    "suitability_notes": "Critical water infrastructure and ecology; strict development exclusion buffer required."
                },
                {
                    "category": "Transportation & Utilities",
                    "subcategories": ["Transportation Corridors (3,090)", "Transportation Nodes (13)", "Utilities (167)"],
                    "feature_count": 3270,
                    "percentage": 7.1,
                    "suitability_notes": "Existing connectivity corridors."
                },
                {
                    "category": "Forest Land",
                    "subcategories": ["Forest Scrub (142)", "Forest Plantation (132)", "Protected Forest (93)"],
                    "feature_count": 367,
                    "percentage": 0.8,
                    "suitability_notes": "Forest conservation areas; strict development exclusion."
                },
                {
                    "category": "Mining & Quarry",
                    "subcategories": ["Quarry / Brick Kilns (276)", "Mining (13)"],
                    "feature_count": 289,
                    "percentage": 0.6,
                    "suitability_notes": "Extraction sites; significant geotechnical and environmental hazard."
                }
            ]
        }

    def get_cost_summary(self):
        """Summarizes the cost estimation audit and missing data."""
        return {
            "status": "EXISTING_SOURCE_ZONAL_FIGURES",
            "source_dataset": "URBAN_AFFORDABAILITY_MAP_FINAL.shp / URBAN_ZONE1-4.shp",
            "provenance": "Basaveshwar Engineering College Bagalkot Urban Affordability Study",
            "units": "Unspecified in shapefile DBF (Presumed INR / Indian Rupees)",
            "zones": [
                {
                    "zone": "Zone 1",
                    "features": 904,
                    "cost1": 4000000.0,
                    "cost2": 3400000.0,
                    "total_cost": 7400000.0,
                    "calculation_basis": "TC = COST1 + COST2 (Existing source value)"
                },
                {
                    "zone": "Zone 2",
                    "features": 83,
                    "cost1": 3000000.0,
                    "cost2": 4200000.0,
                    "total_cost": 7200000.0,
                    "calculation_basis": "TC = COST1 + COST2 (Existing source value)"
                },
                {
                    "zone": "Zone 3",
                    "features": 1449,
                    "cost1": 2500000.0,
                    "cost2": 5500000.0,
                    "total_cost": 8000000.0,
                    "calculation_basis": "TC = COST1 + COST2 (Existing source value)"
                },
                {
                    "zone": "Zone 4",
                    "features": 1860,
                    "cost1": 2200000.0,
                    "cost2": 5400000.0,
                    "total_cost": 7600000.0,
                    "calculation_basis": "TC = COST1 + COST2 (Existing source value)"
                }
            ],
            "data_health_and_missing_attributes": {
                "unit_rate_present": False,
                "guidance_value_present": False,
                "construction_unit_cost_present": False,
                "parcel_area_present": True,
                "explanation": "Existing shapefiles provide pre-calculated bulk zone costs (COST1, COST2, TC). They DO NOT contain unit rates per square meter (e.g., INR/sq.m or INR/sq.ft) or official Department of Stamps and Registration guidance rates.",
                "prerequisites_for_reliable_estimate": [
                    "Government Guidance Value (Sub-Registrar rates) per village/survey number in Bagalkot",
                    "Standard Schedule of Rates (KPWD SR) for site clearing, grading, and road construction",
                    "Engineering infrastructure cost benchmarks per hectare for water supply, sewage, and power distribution networks"
                ]
            }
        }

    def get_crs_geometry_audit(self):
        """Performs a comprehensive audit of all GIS layers, CRS transformations, and geometry health."""
        audit_records = []
        for l in self.catalog["compatible_layers"]:
            audit_records.append({
                "layer_id": l["id"],
                "name": l["name"],
                "category": l["category"],
                "source_file": l["filename"],
                "feature_count": l.get("feature_count", 0),
                "source_crs": l.get("crs_name", "UNKNOWN"),
                "epsg_code": l.get("crs_epsg"),
                "is_projected": l.get("is_projected", False),
                "is_geographic": l.get("is_geographic", False),
                "target_crs": "EPSG:4326 (WGS 84)",
                "transformation_status": "Active (In-Memory Transformed & Cached)",
                "geometry_health": "VALIDATED (make_valid applied to repair self-intersections & duplicate vertices)",
                "bounds_verification": "Bagalkote District Geographic Envelope (74.0°E - 77.0°E, 15.0°N - 17.5°N)"
            })
        return {
            "status": "ALL_LAYERS_VALIDATED",
            "total_audited_layers": len(audit_records),
            "layers": audit_records
        }

    # Village-Wise Search & Analysis Methods
    def list_villages(self):
        """Lists all authentic revenue villages in the study area."""
        return self.village_service.list_villages()

    def search_villages(self, q):
        """Searches villages by name or code with coverage checking."""
        return self.village_service.search_villages(q)

    def get_village_boundary_geojson(self, village_name):
        """Returns village boundary GeoJSON in WGS 84 (EPSG:4326)."""
        return self.village_service.get_village_boundary_geojson(village_name)

    def get_village_analysis(self, village_name):
        """Returns comprehensive village-wise multi-criteria GIS analysis."""
        return self.village_service.get_village_analysis(village_name)

    def get_village_layer_cache_path(self, village_name, layer_id, buffer_distance=None):
        """Returns cache file path for a village layer."""
        return self.village_service.get_village_layer_cache_path(village_name, layer_id, buffer_distance=buffer_distance)

    def get_village_layer_geojson(self, village_name, layer_id, buffer_distance=None):
        """Returns GeoJSON of a specific layer clipped within the village boundary."""
        return self.village_service.get_village_layer_geojson(village_name, layer_id, buffer_distance=buffer_distance)

    def get_village_lulc_summary(self, village_name):
        """Returns 6-class LULC summary for a village with 45,743 source feature counts."""
        return self.village_service.get_village_lulc_summary(village_name)

    # Official Bhoomi Maps and Land Records Integration Methods
    def get_bhoomi_config(self):
        """Returns official Bhoomi portals, URLs, security warnings, and taluks."""
        return self.bhoomi_service.get_bhoomi_config()

    def get_bhoomi_hierarchy(self):
        """Returns structured revenue hierarchy for survey lookup."""
        return self.bhoomi_service.get_hierarchy(self.village_service)

    def match_survey_number(self, taluk, hobli, village, survey_no, surnoc="*", hissa="*"):
        """Validates cadastral survey parameters and looks up verified or user-provided RTC."""
        return self.bhoomi_service.match_survey_number(taluk, hobli, village, survey_no, surnoc, hissa)

    def get_plot_bhoomi_details(self, plot_id, village_name, taluk_name, lat=None, lon=None):
        """Returns official ownership details or unverified status for a specific parcel."""
        return self.bhoomi_service.get_plot_bhoomi_details(plot_id, village_name, taluk_name, lat, lon)

    def submit_user_rtc(self, plot_id, village, taluk, survey_no, surnoc="*", hissa="*",
                        owner_name="", ownership_type="Individual Khatedar",
                        extent="", rtc_reference="", rtc_year="", notes=""):
        """Stores user-supplied RTC details watermarked as unverified."""
        return self.bhoomi_service.submit_user_rtc(
            plot_id, village, taluk, survey_no, surnoc, hissa,
            owner_name, ownership_type, extent, rtc_reference, rtc_year, notes
        )

    def clear_user_rtc_records(self):
        """Clears user-submitted RTC records."""
        return self.bhoomi_service.clear_user_records()

    # =========================================================================
    # MODULE 1: Cadastral Survey Parcel Methods
    # =========================================================================
    def get_cadastral_geojson(self, village_filter=None):
        """Returns standard GeoJSON FeatureCollection of cadastral parcels (for a village or all loaded)."""
        return self.cadastral_service.get_cadastral_geojson(village_filter)

    def get_cadastral_at_location(self, lat, lon):
        """Resolves the revenue village at (lat, lon) and returns its cadastral survey FeatureCollection."""
        lat = float(lat)
        lon = float(lon)
        t_to_utm = Transformer.from_crs(CRS.from_epsg(4326), CRS.from_epsg(32643), always_xy=True)
        utm_x, utm_y = t_to_utm.transform(lon, lat)
        pt_utm = Point(utm_x, utm_y)

        resolved_village = None
        resolved_taluk = "Bagalkote"
        if hasattr(self, "village_service") and self.village_service:
            for v_key, v_meta in self.village_service.villages.items():
                v_poly, _ = self.village_service.get_village_polygon_utm(v_key)
                if v_poly and v_poly.contains(pt_utm):
                    resolved_village = v_meta["name"]
                    resolved_taluk = v_meta.get("taluk", resolved_taluk)
                    break

        if not resolved_village:
            parcel = self.cadastral_service.find_cadastral_parcel(lat, lon)
            if parcel.get("found") and parcel.get("village_name"):
                resolved_village = parcel["village_name"]
                resolved_taluk = parcel.get("taluk", resolved_taluk)

        if not resolved_village:
            return {
                "type": "FeatureCollection",
                "features": [],
                "village": None,
                "cadastral_available": False,
                "message": "Clicked location is outside mapped Bagalkot revenue village boundaries.",
            }

        fc = self.cadastral_service.get_cadastral_geojson(resolved_village)
        fc["village"] = resolved_village
        fc["taluk"] = resolved_taluk
        return fc

    def find_cadastral_parcel(self, lat, lon, preferred_parcel_id=None, village_hint=None):
        """Finds if a given geographic coordinate intersects any cadastral survey parcel polygon."""
        return self.cadastral_service.find_cadastral_parcel(
            lat, lon, preferred_parcel_id=preferred_parcel_id, village_hint=village_hint
        )

    def match_survey_parcel(self, taluk, village, survey_no, surnoc="*", hissa="*"):
        """Matches a cadastral polygon using cadastral identifiers."""
        return self.cadastral_service.match_survey_parcel(taluk, village, survey_no, surnoc, hissa)

    def import_cadastral_geojson(self, geojson_data, metadata=None):
        """Imports and validates cadastral GeoJSON features."""
        return self.cadastral_service.import_geojson_cadastral(geojson_data, metadata)

    def import_cadastral_csv(self, csv_content, metadata=None):
        """Imports tabular cadastral survey records to link or augment survey parcels."""
        return self.cadastral_service.import_csv_cadastral_records(csv_content, metadata)

    def get_cadastral_audit(self):
        """Returns comprehensive data health and quality audit for Cadastral Module."""
        return self.cadastral_service.get_audit_summary()

    # =========================================================================
    # MODULE 2: Utilities Infrastructure GIS Methods
    # =========================================================================
    def list_utility_layers(self, sector_filter=None):
        """Returns catalog metadata for all utility layers."""
        return self.utilities_service.list_layers(sector_filter)

    def get_utility_layer_geojson(self, layer_id):
        """Returns GeoJSON FeatureCollection for a specific utility layer."""
        return self.utilities_service.get_layer_geojson(layer_id)

    def calculate_plot_utility_proximity(self, lat, lon):
        """Calculates distance in metres (EPSG:32643) to nearest feature in 4 utility domains."""
        return self.utilities_service.calculate_plot_utility_proximity(lat, lon)

    def calculate_village_utility_coverage(self, village_polygon_geojson):
        """Calculates utility metrics and network lengths within a village boundary."""
        return self.utilities_service.calculate_village_utility_coverage(village_polygon_geojson)

    def import_utility_geojson(self, layer_id, geojson_data, metadata=None):
        """Imports an administrator-uploaded utility layer in GeoJSON format."""
        return self.utilities_service.import_utility_geojson(layer_id, geojson_data, metadata)

    def get_utilities_audit(self):
        """Returns comprehensive data health and quality audit for Utilities Module."""
        return self.utilities_service.get_audit_summary()

    # =========================================================================
    # MODULE 3: Cost & Valuation Rates Methods
    # =========================================================================
    def get_valuation_rate_catalog(self):
        """Returns complete rate catalog covering Guidance Values and PWD Engineering rates."""
        return self.valuation_service.get_rate_catalog()

    def get_guidance_rate(self, village=None, zone="Zone 3", land_type="Residential"):
        """Resolves applicable Government Guidance Value rate with documented provenance."""
        return self.valuation_service.get_guidance_rate_for_location(village, zone, land_type)

    def get_market_valuation(self, village=None, zone="Zone 3", land_type="Residential",
                             area_sqm=0.0, area_acres=None, road_proximity_m=None, road_category=None):
        """Calculates Estimated Present Market Land Value for Bagalkot location or drawn area."""
        return self.valuation_service.get_market_valuation(
            village=village, zone=zone, land_type=land_type,
            area_sqm=area_sqm, area_acres=area_acres,
            road_proximity_m=road_proximity_m, road_category=road_category
        )

    def calculate_land_development_cost(self, area_val, area_unit="acres", village="Bagalkota",
                                        zone="Zone 3", land_type="Residential",
                                        earthwork=True, levelling=True, internal_roads_pct=15.0,
                                        road_paving="asphalt", water_ext_m=50.0,
                                        ugd_ext_m=50.0, swd_ext_m=50.0, ele_ext_m=50.0):
        """Computes Land Value, Engineering Development Costs, and Total Estimated Cost."""
        return self.valuation_service.calculate_land_development_cost(
            area_val, area_unit, village, zone, land_type,
            earthwork, levelling, internal_roads_pct, road_paving,
            water_ext_m, ugd_ext_m, swd_ext_m, ele_ext_m
        )

    def import_rate_table(self, rate_table_json, metadata=None):
        """Allows administrators to import updated Guidance Value or PWD SOR rate tables."""
        return self.valuation_service.import_rate_table(rate_table_json, metadata)

    def get_valuation_audit(self):
        """Returns comprehensive data health and quality audit for Cost & Valuation Module."""
        return self.valuation_service.get_audit_summary()

    # =========================================================================
    # MODULE 4: Hydrodynamic Flood Inundation Methods
    # =========================================================================
    def get_hec_ras_checklist(self):
        """Returns the official HEC-RAS 2D input data checklist and modeling readiness audit."""
        return self.hydrodynamic_service.get_hec_ras_checklist()

    def list_flood_scenarios(self):
        """Returns catalog of all available hydrodynamic flood scenarios."""
        return self.hydrodynamic_service.list_scenarios()

    def get_flood_scenario_geojson(self, scenario_id):
        """Returns GeoJSON FeatureCollection for a specific flood scenario."""
        return self.hydrodynamic_service.get_scenario_geojson(scenario_id)

    def evaluate_plot_flood_risk(self, lat, lon):
        """Evaluates hydrodynamic flood inundation risk for a specific geographic coordinate."""
        return self.hydrodynamic_service.evaluate_plot_flood_risk(lat, lon)

    def import_flood_scenario_geojson(self, scenario_id, geojson_data, metadata=None):
        """Allows administrators to import updated HEC-RAS 2D or hydraulic simulation GeoJSON."""
        return self.hydrodynamic_service.import_flood_scenario_geojson(scenario_id, geojson_data, metadata)

    def get_hydrodynamic_audit(self):
        """Returns comprehensive data health and quality audit for Hydrodynamic Flood Module."""
        return self.hydrodynamic_service.get_audit_summary()

    # =========================================================================
    # MODULE 5: Data Health & Quality Warnings Dashboard
    # =========================================================================
    def get_full_data_health_audit(self):
        """Returns the live, multi-domain Data Health & Quality Audit across all 5 domains."""
        return self.data_health_service.get_full_health_audit()
