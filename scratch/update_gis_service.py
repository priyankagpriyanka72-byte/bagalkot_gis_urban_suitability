with open("gis_service.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Add groundwater_service import in __init__
if "self.groundwater_service" not in code:
    code = code.replace(
        "        from data_health_service import DataHealthService",
        "        from groundwater_service import groundwater_service\n        self.groundwater_service = groundwater_service\n\n        from data_health_service import DataHealthService"
    )
    print("Added self.groundwater_service to __init__")

# 2. Add groundwater_prospects to layer_definitions under Hydrology & Water Bodies
gw_layer_def = '''            {
                "id": "groundwater_prospects",
                "name": "Groundwater Prospects (ISRO NRSC Bhuvan GWIS)",
                "category": "Hydrology & Water Bodies",
                "filename": "GEOMORPHOLOGY.shp",
                "source_path": r"data\\\\geomorphology_map\\\\GEOMORPHOLOGY.shp",
                "source": "ISRO – NRSC Bhuvan Bhujal GWIS & CGWB",
                "date": "2024-2025",
                "capabilities": ["water_bodies", "terrain"],
                "color": "#0284c7",
                "fillColor": "#0ea5e9",
                "fillOpacity": 0.45,
                "weight": 1.2,
                "warning": "Hydrogeological groundwater prospect zones based on NRSC RGNDWM 1:50,000 hydro-geomorphology mapping. Identifies yield potential, aquifer types, and artificial recharge feasibility."
            },
'''

if '"id": "groundwater_prospects"' not in code:
    code = code.replace(
        '            # 6. Terrain & Geomorphology',
        gw_layer_def + '\n            # 6. Terrain & Geomorphology'
    )
    print("Added groundwater_prospects to layer_definitions")

# 3. Add cache filepath handling for groundwater_prospects
if 'if layer_id == "groundwater_prospects":' not in code:
    code = code.replace(
        '    def get_cache_filepath(self, layer_id, category_filter=None, limit=None):',
        '''    def get_cache_filepath(self, layer_id, category_filter=None, limit=None):
        if layer_id == "groundwater_prospects":
            cpath = os.path.join(self.cache_dir, "groundwater_prospects_cache.geojson")
            if os.path.exists(cpath):
                return cpath'''
    )
    print("Added get_cache_filepath hook for groundwater_prospects")

# 4. Add get_layer_geojson hook for groundwater_prospects
if 'if layer_id == "groundwater_prospects":' not in code:
    code = code.replace(
        '        layer_def = self.layers_by_id.get(layer_id)\n        if not layer_def:',
        '''        if layer_id == "groundwater_prospects":
            from groundwater_service import groundwater_service
            data = groundwater_service.get_groundwater_prospects_geojson()
            return data, 200

        layer_def = self.layers_by_id.get(layer_id)
        if not layer_def:'''
    )
    print("Added get_layer_geojson hook for groundwater_prospects")

# 5. Add groundwater_intelligence to identify_plot return
if '"groundwater_intelligence":' not in code:
    code = code.replace(
        '            # Area-Wise Environmental & Land Properties\n            "environmental_properties": self._get_plot_environmental_properties(lat, lon),',
        '''            # Area-Wise Environmental & Land Properties
            "environmental_properties": self._get_plot_environmental_properties(lat, lon),
            # ISRO NRSC Bhuvan GWIS Groundwater Intelligence
            "groundwater_intelligence": self.groundwater_service.get_groundwater_intelligence(lat, lon) if hasattr(self, "groundwater_service") and self.groundwater_service else None,'''
    )
    print("Added groundwater_intelligence to identify_plot return")

with open("gis_service.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Updated gis_service.py successfully.")
