import os, sys
sys.path.insert(0, os.getcwd())
from app import app
import json

client = app.test_client()
resp = client.get("/api/utilities/layers")
print("utilities layers status:", resp.status_code)
data = json.loads(resp.data)
for l in data.get("layers", []):
    print(" ", l["layer_id"], ":", l["name"], "sector:", l.get("sector"))
