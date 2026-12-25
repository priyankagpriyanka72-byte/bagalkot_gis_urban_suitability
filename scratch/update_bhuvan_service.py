with open("bhuvan_service.py", "r", encoding="utf-8") as f:
    code = f.read()

code = code.replace(
    '"status": "external_service_required",\n            "local_dataset_available": False,',
    '"status": "active_and_synchronized",\n            "local_dataset_available": True,\n            "features_count": 333,\n            "local_dataset_path": "data/geomorphology_map/GEOMORPHOLOGY.shp",\n            "scale": "1:50,000 Hydrogeological Prospect Mapping (RGNDWM / NRSC)",'
)

code = code.replace(
    '"layer_id": "groundwater_potential",',
    '"layer_id": "groundwater_prospects",'
)

with open("bhuvan_service.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Updated bhuvan_service.py successfully.")
