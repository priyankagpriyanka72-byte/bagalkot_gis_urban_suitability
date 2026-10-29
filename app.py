import os
import sys
from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import config
from gis_service import GISService

app = Flask(__name__)
CORS(app)

gis_service = GISService()

@app.route("/")
def index():
    """Serves the interactive Leaflet GIS Portal for Bagalkot."""
    catalog = gis_service.get_catalog()
    return render_template(
        "index.html",
        catalog=catalog,
        default_center=config.DEFAULT_MAP_CENTER,
        default_zoom=config.DEFAULT_ZOOM
    )

@app.route("/api/health", methods=["GET"])
def health():
    """Returns application health status and dataset path availability."""
    paths_status = {}
    for p in config.GIS_DATA_DIRS:
        paths_status[p] = os.path.exists(p)

    return jsonify({
        "status": "healthy",
        "service": "Bagalkot GIS Portal Backend",
        "python_version": sys.version,
        "primary_data_paths": paths_status,
        "cache_directory": config.CACHE_DIR,
        "default_map_center": config.DEFAULT_MAP_CENTER,
        "total_compatible_layers": len(gis_service.get_catalog()["compatible_layers"])
    }), 200

@app.route("/api/inventory", methods=["GET"])
def inventory():
    """Returns full catalog inventory of all GIS layers, formats, CRS and warnings."""
    return jsonify(gis_service.get_catalog()), 200

@app.route("/api/layers", methods=["GET"])
def list_layers():
    """Returns a list of all compatible map layers."""
    return jsonify(gis_service.get_catalog()["compatible_layers"]), 200

@app.route("/api/layer/<layer_id>/geojson", methods=["GET"])
def get_geojson(layer_id):
    """
    Exposes GeoJSON for a layer in WGS 84 (EPSG:4326).
    Supports category_filter (e.g. for LULC) and limit query params.
    """
    category_filter = request.args.get("category")
    limit = request.args.get("limit")
    data, status_code = gis_service.get_layer_geojson(layer_id, category_filter=category_filter, limit=limit)
    return jsonify(data), status_code

@app.route("/api/layer/<layer_id>/metadata", methods=["GET"])
def get_layer_metadata(layer_id):
    """Returns metadata, source, date, and warnings for a specific layer."""
    meta = gis_service.get_layer_metadata(layer_id)
    if not meta:
        return jsonify({"error": f"Layer '{layer_id}' not found."}), 404
    return jsonify(meta), 200

@app.route("/api/agricultural-analysis", methods=["GET"])
def agricultural_analysis():
    """Returns land-use and agricultural classification summary."""
    return jsonify(gis_service.get_agricultural_summary()), 200

@app.route("/api/cost-analysis", methods=["GET"])
def cost_analysis():
    """Returns the cost and affordability estimation audit."""
    return jsonify(gis_service.get_cost_summary()), 200

@app.route("/api/search", methods=["GET"])
def search():
    """Searches GIS features (Taluks, 77 Villages, Urban Zones, and landmarks)."""
    q = request.args.get("q", "")
    results = gis_service.search_locations(q)
    return jsonify({"query": q, "count": len(results), "results": results}), 200

@app.route("/api/suitability-summary", methods=["GET"])
def suitability_summary():
    """Returns urban development suitability breakdown based on documented AHP criteria."""
    return jsonify(gis_service.get_suitability_summary()), 200

@app.route("/api/land-availability", methods=["GET"])
def land_availability():
    """Returns statutory and physical land availability classification."""
    return jsonify(gis_service.get_land_availability_summary()), 200

@app.route("/api/evaluate-location", methods=["GET"])
def evaluate_location():
    """Point inspection endpoint evaluating lat/lon coordinates against GIS layers."""
    lat = request.args.get("lat")
    lon = request.args.get("lon")
    if not lat or not lon:
        return jsonify({"error": "Query parameters 'lat' and 'lon' are required."}), 400
    try:
        data = gis_service.evaluate_location(lat, lon)
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"error": f"Evaluation error: {str(e)}"}), 500

@app.route("/api/crs-geometry-audit", methods=["GET"])
def crs_geometry_audit():
    """Returns comprehensive CRS transformation and geometry health audit for all layers."""
    return jsonify(gis_service.get_crs_geometry_audit()), 200

if __name__ == "__main__":
    print(f"Starting Bagalkot GIS Urban Suitability Portal on http://{config.HOST}:{config.PORT}")
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
