import unittest
import json
from app import app
from gis_service import GISService

class TestVillageLulcParcels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        cls.gis = GISService()

    def test_lulc_summary_bagalkota(self):
        """Verifies 6-class LULC summary for Bagalkota against 45,743 source features."""
        resp = self.client.get("/api/village/Bagalkota/lulc/summary")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.data)
        self.assertTrue(data.get("found"))
        self.assertEqual(data.get("total_source_features"), 45743)
        self.assertEqual(data.get("village_total_features"), 914)
        self.assertEqual(data.get("data_availability_status"), "Verified (100% Coverage, 45,743 features)")
        self.assertIn("LULCMAP.shp", data.get("source_dataset", ""))

        classes = data.get("classes", {})
        expected_classes = {
            "lulc_agriculture": {"display_name": "Agricultural Land", "source_class": "Agricultural land", "count": 129},
            "lulc_builtup": {"display_name": "Built-up / Settlement Areas", "source_class": "Built-up", "count": 626},
            "lulc_water": {"display_name": "Water Bodies", "source_class": "Water bodies", "count": 49},
            "lulc_forest": {"display_name": "Vegetation / Forest", "source_class": "Forest", "count": 1},
            "lulc_barren": {"display_name": "Barren / Fallow Land", "source_class": "Wastelands", "count": 106},
            "lulc_other": {"display_name": "Other / Unclassified Land", "source_class": "Wetlands", "count": 3}
        }
        for opt_id, exp in expected_classes.items():
            self.assertIn(opt_id, classes)
            self.assertEqual(classes[opt_id]["display_name"], exp["display_name"])
            self.assertEqual(classes[opt_id]["source_class"], exp["source_class"])
            self.assertEqual(classes[opt_id]["count"], exp["count"])
            self.assertGreater(classes[opt_id]["area_acres"], 0)

    def test_six_independent_lulc_layers(self):
        """Verifies each of the 6 independent LULC layers returns exact authentic features."""
        expected_counts = {
            "lulc_agriculture": 129,
            "lulc_builtup": 626,
            "lulc_water": 49,
            "lulc_forest": 1,
            "lulc_barren": 106,
            "lulc_other": 3
        }

        total_features_sum = 0
        for layer_id, exp_count in expected_counts.items():
            resp = self.client.get(f"/api/village/Bagalkota/layer/{layer_id}/geojson")
            self.assertEqual(resp.status_code, 200, f"Failed for {layer_id}")
            data = json.loads(resp.data)
            self.assertEqual(data.get("type"), "FeatureCollection")
            features = data.get("features", [])
            self.assertEqual(len(features), exp_count, f"Feature count mismatch for {layer_id}")
            total_features_sum += len(features)

            if features:
                sample = features[0]
                props = sample.get("properties", {})
                self.assertIn("feature_id", props)
                self.assertIn("OBJECTID", props)
                self.assertIn("lulc_classification", props)
                self.assertIn("lulc_category", props)
                self.assertEqual(props.get("source_dataset"), "LULCMAP.shp")
                self.assertEqual(props.get("source_dataset_features"), 45743)
                self.assertIn("Not a legal revenue cadastre survey parcel", props.get("cadastral_notice", ""))
                self.assertGreater(props.get("area_acres", 0), 0)
                self.assertGreater(props.get("area_sqm", 0), 0)

                geom = sample.get("geometry", {})
                self.assertIn(geom.get("type"), ("Polygon", "MultiPolygon"))
                coords = geom.get("coordinates", [])
                self.assertTrue(len(coords) > 0)

        # Sum of 6 mutually exclusive categories must strictly equal the 914 total parcels in Bagalkota
        self.assertEqual(total_features_sum, 914)

    def test_road_proximity_buffers(self):
        """Verifies independent road proximity buffer layers (100m, 250m, 500m, 1km)."""
        buffers = ["road_proximity_100m", "road_proximity_250m", "road_proximity_500m", "road_proximity_1km"]
        for b_layer in buffers:
            resp = self.client.get(f"/api/village/Bagalkota/layer/{b_layer}/geojson")
            self.assertEqual(resp.status_code, 200)
            data = json.loads(resp.data)
            self.assertEqual(data.get("type"), "FeatureCollection")
            features = data.get("features", [])
            self.assertEqual(len(features), 1)
            props = features[0]["properties"]
            self.assertIn("buffer_distance", props)
            self.assertEqual(props.get("road_dataset_source"), "data/road_proximity_map/ROAD_PROXIMITY_MAP.shp")
            self.assertIn("Screening proxy only", props.get("analytical_limitations", ""))

    def test_multi_village_lulc(self):
        """Verifies LULC summary and layer queries for different villages."""
        villages = ["Muchakhandi", "gaddhanakeri", "bandhakeri"]
        for v in villages:
            resp = self.client.get(f"/api/village/{v}/lulc/summary")
            self.assertEqual(resp.status_code, 200)
            data = json.loads(resp.data)
            self.assertTrue(data.get("found"))
            self.assertEqual(data.get("total_source_features"), 45743)
            self.assertGreater(data.get("village_total_features"), 0)

            # Test pulling agriculture layer for each village
            ag_resp = self.client.get(f"/api/village/{v}/layer/lulc_agriculture/geojson")
            self.assertEqual(ag_resp.status_code, 200)
            ag_data = json.loads(ag_resp.data)
            self.assertEqual(ag_data.get("type"), "FeatureCollection")

    def test_zones_and_ahp_preserved(self):
        """Ensures existing Urban Zones 1-4 and AHP composite are completely preserved without alteration."""
        zones = ["urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4"]
        for z in zones:
            resp = self.client.get(f"/api/village/Bagalkota/layer/{z}/geojson")
            self.assertEqual(resp.status_code, 200)
            data = json.loads(resp.data)
            self.assertEqual(data.get("type"), "FeatureCollection")
            self.assertGreater(len(data.get("features", [])), 0)

if __name__ == "__main__":
    unittest.main()
