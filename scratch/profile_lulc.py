import sys
import os
import time

sys.path.insert(0, os.path.abspath("."))
from village_service import VillageService

vs = VillageService()

t0 = time.time()
print("Calling get_village_layer_geojson('Bagalkota', 'lulc')...")
res = vs.get_village_layer_geojson('Bagalkota', 'lulc')
t1 = time.time()
print(f"Total time: {t1 - t0:.2f}s")
print(f"Features: {len(res.get('features', []))}")
if res.get('features'):
    print("First feature properties:", res['features'][0]['properties'])
