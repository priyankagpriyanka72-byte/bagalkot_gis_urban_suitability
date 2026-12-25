import urllib.request
import json
import time

BASE_URL = "http://127.0.0.1:5000"

def test_api(url, desc):
    print(f"Testing {desc}: {url} ...", end=" ", flush=True)
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'TestClient/1.0'})
        with urllib.request.urlopen(req, timeout=30) as resp:
            chunks = []
            while True:
                c = resp.read(65536)
                if not c:
                    break
                chunks.append(c)
            data = b"".join(chunks)
            dt = time.time() - t0
            parsed = json.loads(data.decode('utf-8'))
            print(f"OK ({dt:.2f}s) - HTTP {resp.status}")
            time.sleep(0.05)
            return parsed
    except Exception as e:
        print(f"FAILED: {e}")
        return None

def run_tests():
    print("=== BAGALKOT GIS LULC & VILLAGE LAYER VERIFICATION ===\n")
    
    # 1. Test Village LULC Summary for Bagalkota
    sum_data = test_api(f"{BASE_URL}/api/village/Bagalkota/lulc/summary", "LULC Summary (Bagalkota)")
    assert sum_data is not None, "Failed to load summary"
    assert sum_data.get("found") is True, "Village should be found"
    assert sum_data.get("total_source_features") == 45743, f"Expected 45743, got {sum_data.get('total_source_features')}"
    assert sum_data.get("village_total_features") == 914, f"Expected 914, got {sum_data.get('village_total_features')}"
    print(f"  -> Total source features: {sum_data.get('total_source_features'):,}")
    print(f"  -> Village total LULC parcels: {sum_data.get('village_total_features'):,}")
    print(f"  -> Village total acreage: {sum_data.get('village_total_area_acres')} acres")
    print("  -> Class Breakdown:")
    for opt_id, info in sum_data.get("classes", {}).items():
        print(f"     * {info['display_name']} ({opt_id}): {info['count']} parcels, {info['area_acres']} acres (Source: {info['source_class']})")
    
    # 2. Test Individual LULC Layers
    lulc_classes = [
        ("lulc_agriculture", "Agricultural Land", 129),
        ("lulc_builtup", "Built-up / Settlement Areas", 626),
        ("lulc_water", "Water Bodies", 49),
        ("lulc_forest", "Vegetation / Forest", 1),
        ("lulc_barren", "Barren / Fallow Land", 106),
        ("lulc_other", "Other / Unclassified Land", 3)
    ]
    
    total_parcels_sum = 0
    for layer_id, label, expected_count in lulc_classes:
        gj = test_api(f"{BASE_URL}/api/village/Bagalkota/layer/{layer_id}/geojson", f"LULC Layer {layer_id} ({label})")
        assert gj is not None, f"Failed for {layer_id}"
        assert gj.get("type") == "FeatureCollection"
        features = gj.get("features", [])
        print(f"     Features returned: {len(features)} (Expected: {expected_count})")
        assert len(features) == expected_count, f"Count mismatch for {layer_id}: got {len(features)}, expected {expected_count}"
        if layer_id != "lulc":
            total_parcels_sum += len(features)
        if features:
            f0 = features[0]
            props = f0.get("properties", {})
            print(f"     Sample Feature ID {props.get('feature_id')}: Class='{props.get('lulc_classification')}', Area={props.get('area_acres')} acres, Code={props.get('lulc_code')}")
            assert "cadastral_notice" in props, "cadastral_notice should be present"
            assert props.get("source_dataset") == "LULCMAP.shp", "Source dataset should be LULCMAP.shp"
            assert "geometry" in f0 and f0["geometry"] is not None
            assert f0["geometry"]["type"] in ["Polygon", "MultiPolygon"]

    assert total_parcels_sum == 914, f"Sum of 6 individual classes ({total_parcels_sum}) must equal total parcels (914)"

    # 3. Test Road Proximity Independent Buffers
    road_buffers = [
        ("road_proximity_100m", "100m Buffer"),
        ("road_proximity_250m", "250m Buffer"),
        ("road_proximity_500m", "500m Buffer"),
        ("road_proximity_1km", "1km Buffer"),
        ("road_proximity", "Combined Road Proximity")
    ]
    for layer_id, label in road_buffers:
        gj = test_api(f"{BASE_URL}/api/village/Bagalkota/layer/{layer_id}/geojson", f"Road Layer {layer_id} ({label})")
        assert gj is not None, f"Failed for {layer_id}"
        assert gj.get("type") == "FeatureCollection"
        print(f"     Features returned: {len(gj.get('features', []))}")

    # 4. Multi-Village Verification
    other_villages = ["Muchakhandi", "gaddhanakeri", "bandhakeri"]
    for v in other_villages:
        v_sum = test_api(f"{BASE_URL}/api/village/{v}/lulc/summary", f"LULC Summary for {v}")
        assert v_sum is not None
        assert v_sum.get("found") is True
        print(f"     {v} Total Parcels: {v_sum.get('village_total_features')} (Acreage: {v_sum.get('village_total_area_acres')} acres)")
        # Test pulling one LULC layer for this village
        v_agri = test_api(f"{BASE_URL}/api/village/{v}/layer/lulc_agriculture/geojson", f"Agri layer for {v}")
        assert v_agri is not None
        print(f"     {v} Agri parcels: {len(v_agri.get('features', []))}")
        
    print("\n=======================================================")
    print("ALL API ENDPOINTS & VERIFICATIONS PASSED SUCCESSFULLY!")
    print("=======================================================")

if __name__ == "__main__":
    run_tests()
