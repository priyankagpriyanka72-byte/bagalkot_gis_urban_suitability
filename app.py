import os
import sys
import ctypes

# Increase Windows C-runtime file descriptor limit from default 512 to 8192
if sys.platform == "win32":
    try:
        ctypes.CDLL("ucrtbase.dll")._setmaxstdio(8192)
    except Exception:
        pass

from datetime import timedelta
import urllib.parse
from flask import Flask, render_template, jsonify, request, send_file, Response, session, redirect
from flask_cors import CORS
import config
from gis_service import GISService
from environmental_service import environmental_service
from qr_service import PortalQRService

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.permanent_session_lifetime = timedelta(days=30)
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.jinja_env.auto_reload = True
CORS(app)

gis_service = GISService()
qr_service = PortalQRService()

def is_request_remote_or_tunnel():
    """
    Detects if the incoming HTTP request is coming through Cloudflare Tunnel,
    reverse proxy, or external network rather than strictly local loopback.
    """
    host = (request.host or "").split(":")[0].lower()
    if host.endswith(".trycloudflare.com") or host not in ("localhost", "127.0.0.1", "0.0.0.0"):
        return True
    if request.headers.get("CF-Connecting-IP") or request.headers.get("CF-Ray") or request.headers.get("X-Forwarded-For"):
        return True
    return False

@app.before_request
def check_access_authorization():
    """
    Enforces secure access protection for sensitive cadastral & land ownership records.
    Publicly exposed tunnels require an Access PIN before granting access.
    """
    path = request.path

    # 1. Allow public static assets and health check
    if path.startswith("/static/") or path == "/api/health" or path == "/favicon.ico":
        return None

    # 2. Allow auth endpoints
    if path in ("/login", "/api/auth/verify-pin", "/logout"):
        return None

    # 3. Quick 1-tap mobile unlocking via ?pin=... query parameter
    q_pin = request.args.get("pin")
    if q_pin and q_pin == config.ACCESS_PIN:
        session["authenticated"] = True
        session.permanent = True
        if request.method == "GET":
            args = request.args.to_dict()
            args.pop("pin", None)
            clean_url = request.path
            if args:
                clean_url += "?" + urllib.parse.urlencode(args)
            return redirect(clean_url)
        return None

    # 4. Check if session is already authenticated
    if session.get("authenticated") is True:
        return None

    # 5. Check if local loopback bypass is active
    is_remote = is_request_remote_or_tunnel()
    if not is_remote and not config.REQUIRE_AUTH_LOCAL:
        return None

    # 6. Unauthenticated request:
    if path.startswith("/api/"):
        return jsonify({
            "status": "unauthorized",
            "message": "Authorized Access PIN required. Please unlock the portal at /login",
            "login_url": "/login"
        }), 401

    return render_template("login.html", default_pin_hint=(not is_remote)), 200

@app.route("/login", methods=["GET"])
def login():
    """Serves the secure access PIN lock screen."""
    if session.get("authenticated") is True:
        return redirect("/")
    is_remote = is_request_remote_or_tunnel()
    return render_template("login.html", default_pin_hint=(not is_remote)), 200

@app.route("/api/auth/verify-pin", methods=["POST"])
def verify_access_pin():
    """Verifies submitted Access PIN and establishes authenticated session."""
    data = request.get_json(silent=True) or {}
    pin = str(data.get("pin", "")).strip()
    remember = data.get("remember", True)

    if pin == config.ACCESS_PIN:
        session["authenticated"] = True
        if remember:
            session.permanent = True
        else:
            session.permanent = False
        return jsonify({
            "status": "success",
            "message": "Access granted. Loading Bagalkot GIS Portal...",
            "redirect": "/"
        }), 200
    else:
        return jsonify({
            "status": "error",
            "message": "Invalid Access PIN. Access denied."
        }), 401

@app.route("/logout", methods=["GET"])
def logout():
    """Clears the authenticated session and returns to the lock screen."""
    session.clear()
    return redirect("/login")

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
    Streams directly from pre-computed cache via send_file for ultra-fast response.
    Supports gzip Content-Encoding for 80%+ bandwidth reduction on mobile devices.
    Supports category_filter (e.g. for LULC) and limit query params.
    """
    category_filter = request.args.get("category")
    limit = request.args.get("limit")

    cache_path = gis_service.get_cache_filepath(layer_id, category_filter=category_filter, limit=limit)
    gz_cache_path = (cache_path + ".gz") if cache_path else None

    # Ultra-fast streaming from pre-computed .gz if raw .geojson was omitted from git
    if cache_path and not os.path.exists(cache_path) and gz_cache_path and os.path.exists(gz_cache_path):
        import gzip, shutil
        with gzip.open(gz_cache_path, "rb") as f_in, open(cache_path, "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)

    if not (cache_path and os.path.exists(cache_path)):
        # Generate cache if not present
        data, status_code = gis_service.get_layer_geojson(layer_id, category_filter=category_filter, limit=limit)
        if status_code != 200:
            return jsonify(data), status_code

    if cache_path and os.path.exists(cache_path):
        accepts_gzip = "gzip" in request.headers.get("Accept-Encoding", "").lower()
        if accepts_gzip:
            if not (gz_cache_path and os.path.exists(gz_cache_path)):
                import gzip
                with open(cache_path, "rb") as f_in, gzip.open(gz_cache_path, "wb", compresslevel=6) as f_out:
                    f_out.writelines(f_in)
            if gz_cache_path and os.path.exists(gz_cache_path):
                with open(gz_cache_path, "rb") as f_gz:
                    data_bytes = f_gz.read()
                resp = Response(data_bytes, mimetype="application/json")
                resp.headers["Content-Encoding"] = "gzip"
                return resp
        with open(cache_path, "rb") as f_raw:
            data_bytes = f_raw.read()
        return Response(data_bytes, mimetype="application/json")

    return jsonify({"error": f"Layer '{layer_id}' unavailable"}), 500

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
    """Searches GIS features (Taluks, 217 Authentic Revenue Villages, Urban Zones, and landmarks)."""
    q = request.args.get("q", "")
    results = gis_service.search_locations(q)
    is_covered = len(results) > 0
    message = None if is_covered else f"No GIS features or villages matching '{q}' found in available Bagalkot datasets."
    return jsonify({
        "query": q,
        "count": len(results),
        "found": is_covered,
        "message": message,
        "results": results
    }), 200

@app.route("/api/villages", methods=["GET"])
def get_villages_list():
    """Returns all 217 authentic GIS revenue villages with search filter support."""
    q = request.args.get("q")
    if q:
        search_res = gis_service.search_villages(q)
        return jsonify(search_res), 200
    villages = gis_service.list_villages()
    return jsonify({"count": len(villages), "villages": villages}), 200

@app.route("/api/village/<path:village_name>/geojson", methods=["GET"])
def get_village_geojson(village_name):
    """Returns boundary polygon GeoJSON in WGS 84 (EPSG:4326) for a specific village."""
    feat = gis_service.get_village_boundary_geojson(village_name)
    if not feat:
        return jsonify({
            "error": f"Village '{village_name}' not found or geometry unavailable in GIS datasets."
        }), 404
    return jsonify(feat), 200

@app.route("/api/village/<path:village_name>/analysis", methods=["GET"])
def get_village_analysis(village_name):
    """
    Returns dedicated village-wise multi-criteria GIS analysis across all 15 domains:
    Boundary, LULC, Residential, Commercial, Industrial, Agricultural, Public-use,
    Road proximity, Water bodies, Drainage flood proxy, Slope, Elevation, Soil,
    Geomorphology, Suitability assessment, and Interactive Cost Estimation.
    """
    analysis = gis_service.get_village_analysis(village_name)
    if not analysis or not analysis.get("found"):
        return jsonify(analysis or {"found": False, "message": f"Village '{village_name}' not covered."}), 404
    return jsonify(analysis), 200

@app.route("/api/village/<path:village_name>/layer/<layer_id>/geojson", methods=["GET"])
def get_village_layer_geojson(village_name, layer_id):
    """Returns GeoJSON features of a specific GIS layer clipped within the village boundary."""
    buffer_dist = request.args.get("buffer") or request.args.get("distance")
    cache_path = gis_service.get_village_layer_cache_path(village_name, layer_id, buffer_distance=buffer_dist)
    if cache_path and os.path.exists(cache_path):
        try:
            with open(cache_path, "rb") as f_raw:
                return Response(f_raw.read(), mimetype="application/json")
        except Exception:
            pass

    data = gis_service.get_village_layer_geojson(village_name, layer_id, buffer_distance=buffer_dist)
    if not data or "error" in data:
        status_code = 404 if "not found" in str(data.get("error", "")).lower() else 500
        return jsonify(data), status_code

    if cache_path and os.path.exists(cache_path):
        try:
            with open(cache_path, "rb") as f_raw:
                return Response(f_raw.read(), mimetype="application/json")
        except Exception:
            pass

    return Response(json.dumps(data), mimetype="application/json")

@app.route("/api/village/<path:village_name>/lulc/summary", methods=["GET"])
def get_village_lulc_summary(village_name):
    """Returns 6-class LULC summary for a village with 45,743 source feature counts."""
    data = gis_service.get_village_lulc_summary(village_name)
    if not data or not data.get("found"):
        return jsonify(data or {"found": False, "error": f"Village '{village_name}' not covered."}), 404
    return jsonify(data), 200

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

@app.route("/api/plot/identify", methods=["GET"])
def identify_plot():
    """Identifies the clicked land parcel polygon and returns land ownership & cadastral information."""
    lat = request.args.get("lat")
    lon = request.args.get("lon")
    preferred_parcel_id = request.args.get("parcel_id")
    if not lat or not lon:
        return jsonify({"error": "Query parameters 'lat' and 'lon' are required."}), 400
    try:
        data = gis_service.identify_plot(lat, lon, preferred_parcel_id=preferred_parcel_id)
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"error": f"Plot identification error: {str(e)}"}), 500

@app.route("/api/gis/analyze-drawn-polygon", methods=["POST"])
def analyze_drawn_polygon():
    """
    Analyzes manually drawn polygon coordinates using UTM Zone 43N projected geometry.
    Compares against underlying authoritative GIS parcels, computes area difference and variance,
    and returns Present Market Land Valuation and environmental attributes.
    """
    payload = request.get_json(silent=True) or {}
    coords = payload.get("coordinates") or payload.get("latlngs") or payload.get("points")
    if not coords or len(coords) < 3:
        return jsonify({"error": "Polygon requires at least 3 coordinates."}), 400
    try:
        data = gis_service.analyze_drawn_polygon(coords)
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"error": f"Drawn polygon analysis error: {str(e)}"}), 500

@app.route("/api/gis/calculate-geometry", methods=["POST"])
def calculate_geometry():
    """Calculates UTM Zone 43N projected area (sq.m, ha, acres, guntas) and perimeter."""
    payload = request.get_json(silent=True) or {}
    coords = payload.get("coordinates") or payload.get("latlngs") or payload.get("points")
    if not coords or len(coords) < 3:
        return jsonify({"error": "Polygon requires at least 3 coordinates."}), 400
    try:
        metrics = gis_service.calculate_polygon_metrics_utm(coords)
        return jsonify(metrics), 200
    except Exception as e:
        return jsonify({"error": f"Geometry calculation error: {str(e)}"}), 500

@app.route("/api/plot/environment", methods=["GET"])
def plot_environment():
    """Identifies the selected plot and returns its environmental & land properties."""
    lat = request.args.get("lat")
    lon = request.args.get("lon")
    if not lat or not lon:
        return jsonify({"error": "Query parameters 'lat' and 'lon' are required."}), 400
    try:
        data = environmental_service.analyze_plot_environment(lat, lon)
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"error": f"Environmental analysis error: {str(e)}"}), 500

@app.route("/api/village/<path:village_name>/environment", methods=["GET"])
def village_environment(village_name):
    """Calculates comprehensive environmental and land properties for a specific village boundary."""
    try:
        data = environmental_service.analyze_village_environment(village_name, gis_service.village_service)
        if not data or not data.get("found"):
            return jsonify(data or {"found": False, "error": f"Village '{village_name}' not covered."}), 404
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"error": f"Village environmental analysis error: {str(e)}"}), 500

@app.route("/api/crs-geometry-audit", methods=["GET"])
def crs_geometry_audit():
    """Returns comprehensive CRS transformation and geometry health audit for all layers."""
    return jsonify(gis_service.get_crs_geometry_audit()), 200

# ==============================================================================
# OFFICIAL BHOOMI MAPS & LAND RECORDS INTEGRATION ENDPOINTS
# ==============================================================================

@app.route("/api/bhoomi/config", methods=["GET"])
def bhoomi_config():
    """Returns official Bhoomi portals, URLs, security warnings, and taluks."""
    return jsonify(gis_service.get_bhoomi_config()), 200

@app.route("/api/bhoomi/hierarchy", methods=["GET"])
def bhoomi_hierarchy():
    """Returns structured Bagalkot revenue hierarchy (Taluks, Hoblis, Villages)."""
    return jsonify(gis_service.get_bhoomi_hierarchy()), 200

@app.route("/api/bhoomi/match-survey", methods=["POST", "GET"])
def bhoomi_match_survey():
    """
    Cadastral survey number matching endpoint.
    Accepts taluk, hobli, village, survey_no, surnoc, and hissa.
    Returns verified official record, user-supplied record, or honest unverified status.
    """
    if request.method == "POST":
        data = request.get_json(silent=True) or request.form.to_dict() or {}
    else:
        data = request.args.to_dict()

    taluk = data.get("taluk", "Bagalkot")
    hobli = data.get("hobli", "")
    village = data.get("village", "")
    survey_no = data.get("survey_no") or data.get("survey_number")
    surnoc = data.get("surnoc", "*")
    hissa = data.get("hissa", "*")

    if not survey_no:
        return jsonify({"matched": False, "error": "Query parameter or body field 'survey_no' is required."}), 400

    result = gis_service.match_survey_number(taluk, hobli, village, survey_no, surnoc, hissa)
    status_code = 200 if result.get("valid_input", True) else 400
    return jsonify(result), status_code

@app.route("/api/bhoomi/plot/<path:plot_id>", methods=["GET"])
def get_plot_bhoomi(plot_id):
    """Retrieves Bhoomi land ownership details or unverified status for a specific plot ID."""
    village_name = request.args.get("village", "Bagalkota")
    taluk_name = request.args.get("taluk", "Bagalkot")
    lat = request.args.get("lat")
    lon = request.args.get("lon")
    data = gis_service.get_plot_bhoomi_details(plot_id, village_name, taluk_name, lat, lon)
    return jsonify(data), 200

@app.route("/api/bhoomi/user-rtc", methods=["POST"])
def submit_user_rtc():
    """
    Allows users to input details from an officially obtained physical or digital RTC document.
    Watermarks information as 'User-Supplied Record (Unverified)'.
    """
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    plot_id = data.get("plot_id")
    village = data.get("village")
    taluk = data.get("taluk")
    survey_no = data.get("survey_no") or data.get("survey_number")
    surnoc = data.get("surnoc", "*")
    hissa = data.get("hissa", "*")
    owner_name = data.get("owner_name")
    ownership_type = data.get("ownership_type", "Individual Khatedar")
    extent = data.get("extent") or data.get("recorded_extent")
    rtc_reference = data.get("rtc_reference")
    rtc_year = data.get("rtc_year")
    notes = data.get("notes")

    if not survey_no:
        return jsonify({"success": False, "error": "Survey Number is required."}), 400

    res = gis_service.submit_user_rtc(
        plot_id=plot_id,
        village=village,
        taluk=taluk,
        survey_no=survey_no,
        surnoc=surnoc,
        hissa=hissa,
        owner_name=owner_name,
        ownership_type=ownership_type,
        extent=extent,
        rtc_reference=rtc_reference,
        rtc_year=rtc_year,
        notes=notes
    )
    status_code = 200 if res.get("success") else 400
    return jsonify(res), status_code

@app.route("/api/bhoomi/clear-user-records", methods=["POST"])
def clear_bhoomi_user_records():
    """Clears user-submitted RTC records."""
    return jsonify(gis_service.clear_user_rtc_records()), 200

# ==============================================================================
# MODULE 1: CADASTRAL AND SURVEY PARCEL API ENDPOINTS
# ==============================================================================

def _cadastral_json_response(payload):
    """Returns compact JSON, automatically gzip-compressed when client accepts gzip."""
    import gzip
    import json as _json

    raw = _json.dumps(payload, separators=(",", ":")).encode("utf-8")
    if "gzip" in request.headers.get("Accept-Encoding", "").lower():
        gz = gzip.compress(raw, compresslevel=6)
        resp = Response(gz, mimetype="application/json")
        resp.headers["Content-Encoding"] = "gzip"
        resp.headers["Vary"] = "Accept-Encoding"
        return resp, 200
    chunk_size = 32768
    if len(raw) > chunk_size:
        def _gen():
            for i in range(0, len(raw), chunk_size):
                yield raw[i:i + chunk_size]
        return Response(_gen(), mimetype="application/json"), 200
    return Response(raw, mimetype="application/json"), 200

@app.route("/api/cadastral/geojson", methods=["GET"])
def get_cadastral_geojson():
    """Exposes all cadastral survey parcels in EPSG:4326 GeoJSON format."""
    village_filter = request.args.get("village")
    return _cadastral_json_response(gis_service.get_cadastral_geojson(village_filter))

@app.route("/api/village/<path:village_name>/cadastral/geojson", methods=["GET"])
def get_village_cadastral_geojson(village_name):
    """Exposes cadastral survey parcels filtered by village."""
    return _cadastral_json_response(gis_service.get_cadastral_geojson(village_name))

@app.route("/api/cadastral/at-location", methods=["GET"])
def get_cadastral_at_location():
    """Resolves the revenue village at (lat, lon) and returns its individual cadastral survey polygons."""
    lat = request.args.get("lat")
    lon = request.args.get("lon")
    if not lat or not lon:
        return jsonify({"error": "Query parameters 'lat' and 'lon' are required."}), 400
    try:
        return _cadastral_json_response(gis_service.get_cadastral_at_location(lat, lon))
    except Exception as e:
        return jsonify({"error": f"Cadastral location lookup error: {str(e)}"}), 500

@app.route("/api/cadastral/match", methods=["POST", "GET"])
def match_cadastral_parcel():
    """Matches a cadastral survey parcel using administrative identifiers."""
    data = request.get_json(silent=True) or request.args.to_dict() or {}
    taluk = data.get("taluk", "Bagalkot")
    village = data.get("village", "")
    survey_no = data.get("survey_no") or data.get("survey_number")
    surnoc = data.get("surnoc", "*")
    hissa = data.get("hissa", "*")

    if not survey_no:
        return jsonify({"matched": False, "error": "Parameter 'survey_no' is required."}), 400

    res = gis_service.match_survey_parcel(taluk, village, survey_no, surnoc, hissa)
    return jsonify(res), 200

@app.route("/api/cadastral/import", methods=["POST"])
def import_cadastral_geojson():
    """Administrator endpoint to import and validate cadastral GeoJSON features."""
    data = request.get_json(silent=True) or {}
    geojson = data.get("geojson") or data
    metadata = dict(data.get("metadata", {}))
    for k in ["village", "default_village", "verification_authority", "authority", "source_department", "district", "taluk"]:
        if k in data and k not in metadata:
            metadata[k] = data[k]
    res = gis_service.import_cadastral_geojson(geojson, metadata)
    status_code = 200 if res.get("success") else 400
    return jsonify(res), status_code

@app.route("/api/cadastral/import-csv", methods=["POST"])
def import_cadastral_csv():
    """Administrator endpoint to import tabular cadastral survey records in CSV format."""
    csv_text = request.data.decode("utf-8") if request.data else ""
    if not csv_text:
        return jsonify({"success": False, "error": "CSV body content is required."}), 400
    res = gis_service.import_cadastral_csv(csv_text)
    return jsonify(res), 200

@app.route("/api/cadastral/audit", methods=["GET"])
def get_cadastral_audit():
    """Returns data health audit for the Cadastral Module."""
    return jsonify(gis_service.get_cadastral_audit()), 200

# ==============================================================================
# MODULE 2: UTILITIES INFRASTRUCTURE GIS API ENDPOINTS
# ==============================================================================

@app.route("/api/utilities/layers", methods=["GET"])
def list_utility_layers():
    """Returns metadata for all utility layers across Water, UGD, Power, and Stormwater."""
    sector = request.args.get("sector")
    layers = gis_service.list_utility_layers(sector)
    return jsonify({"layers": layers, "count": len(layers)}), 200

@app.route("/api/utilities/layer/<layer_id>/geojson", methods=["GET"])
def get_utility_layer_geojson(layer_id):
    """Returns GeoJSON FeatureCollection for a specific utility layer."""
    data, status_code = gis_service.get_utility_layer_geojson(layer_id)
    return jsonify(data), status_code

@app.route("/api/utilities/proximity", methods=["GET"])
def calculate_utility_proximity():
    """Computes projected metric distance (EPSG:32643) to nearest utility networks."""
    lat = request.args.get("lat")
    lon = request.args.get("lon")
    if not lat or not lon:
        return jsonify({"error": "Query parameters 'lat' and 'lon' are required."}), 400
    return jsonify(gis_service.calculate_plot_utility_proximity(lat, lon)), 200

@app.route("/api/village/<path:village_name>/utilities", methods=["GET"])
def get_village_utilities(village_name):
    """Calculates network lengths and coverage metrics within a village boundary."""
    b_feat = gis_service.get_village_boundary_geojson(village_name)
    if not b_feat:
        return jsonify({"error": f"Village '{village_name}' not found."}), 404
    metrics = gis_service.calculate_village_utility_coverage(b_feat["geometry"])
    return jsonify({
        "village": village_name,
        "village_name": village_name,
        "utility_metrics": metrics,
        "water_network_km": metrics.get("water_network_km", 0.0),
        "ugd_network_km": metrics.get("ugd_network_km", 0.0),
        "power_lines_km": metrics.get("power_lines_km", 0.0),
        "stormwater_density_km_per_sqkm": metrics.get("stormwater_density_km_per_sqkm", 0.0)
    }), 200

@app.route("/api/utilities/import", methods=["POST"])
def import_utility_geojson():
    """Administrator endpoint to import and validate utility GeoJSON features."""
    data = request.get_json(silent=True) or {}
    layer_id = data.get("layer_id")
    geojson = data.get("geojson") or data
    metadata = data.get("metadata", {})
    if not layer_id:
        return jsonify({"success": False, "error": "Field 'layer_id' is required."}), 400
    res = gis_service.import_utility_geojson(layer_id, geojson, metadata)
    status_code = 200 if res.get("success") else 400
    return jsonify(res), status_code

@app.route("/api/utilities/audit", methods=["GET"])
def get_utilities_audit():
    """Returns data health audit for the Utilities Module."""
    return jsonify(gis_service.get_utilities_audit()), 200

# ==============================================================================
# MODULE 3: COST & VALUATION RATES API ENDPOINTS
# ==============================================================================

@app.route("/api/valuation/rates", methods=["GET"])
def get_valuation_rate_catalog():
    """Returns the complete Government Guidance Values and PWD Engineering rates catalog."""
    return jsonify(gis_service.get_valuation_rate_catalog()), 200

@app.route("/api/valuation/guidance", methods=["GET"])
def get_guidance_rate():
    """Resolves applicable Government Guidance Value rate for a given location and land type."""
    village = request.args.get("village")
    zone = request.args.get("zone", "Zone 3")
    land_type = request.args.get("land_type", "Residential")
    return jsonify(gis_service.get_guidance_rate(village, zone, land_type)), 200

@app.route("/api/valuation/market", methods=["GET", "POST"])
def get_market_valuation():
    """
    Calculates Estimated Present Market Land Value for Bagalkot location or drawn area.
    Parameters: village, zone, land_type, area_sqm, area_acres, road_proximity_m, road_category.
    """
    if request.method == "POST":
        data = request.get_json(silent=True) or request.form.to_dict() or {}
    else:
        data = request.args.to_dict()

    village = data.get("village")
    zone = data.get("zone", "Zone 3")
    land_type = data.get("land_type", "Residential")
    area_sqm = data.get("area_sqm") or data.get("sq_meters") or 0.0
    area_acres = data.get("area_acres") or data.get("acres") or data.get("area")
    road_prox = data.get("road_proximity_m") or data.get("road_distance_m")
    road_cat = data.get("road_category")

    res = gis_service.get_market_valuation(
        village=village, zone=zone, land_type=land_type,
        area_sqm=area_sqm, area_acres=area_acres,
        road_proximity_m=road_prox, road_category=road_cat
    )
    return jsonify(res), 200

@app.route("/api/valuation/calculate", methods=["POST"])
def calculate_land_development_cost():
    """
    Interactive Land Development Cost Calculator.
    Calculates Land Value, Engineering Development Costs, and Total Estimated Cost.
    """
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    area_val = data.get("area") or data.get("plot_area") or 1.0
    area_unit = data.get("unit") or data.get("area_unit") or "acres"
    village = data.get("village", "Bagalkota")
    zone = data.get("zone", "Zone 3")
    land_type = data.get("land_type", "Residential")
    
    earthwork = data.get("earthwork", True)
    if isinstance(earthwork, str): earthwork = earthwork.lower() in ("true", "1", "yes")
    levelling = data.get("levelling", True)
    if isinstance(levelling, str): levelling = levelling.lower() in ("true", "1", "yes")
    
    internal_roads_pct = float(data.get("internal_roads_pct", 15.0))
    road_paving = data.get("road_paving", "asphalt")
    water_ext_m = float(data.get("water_ext_m", 50.0))
    ugd_ext_m = float(data.get("ugd_ext_m", 50.0))
    swd_ext_m = float(data.get("swd_ext_m", 50.0))
    ele_ext_m = float(data.get("ele_ext_m", 50.0))

    calc = gis_service.calculate_land_development_cost(
        area_val=area_val,
        area_unit=area_unit,
        village=village,
        zone=zone,
        land_type=land_type,
        earthwork=earthwork,
        levelling=levelling,
        internal_roads_pct=internal_roads_pct,
        road_paving=road_paving,
        water_ext_m=water_ext_m,
        ugd_ext_m=ugd_ext_m,
        swd_ext_m=swd_ext_m,
        ele_ext_m=ele_ext_m
    )
    return jsonify(calc), 200

@app.route("/api/valuation/import-rates", methods=["POST"])
def import_valuation_rates():
    """Administrator endpoint to import updated Guidance Value or PWD SOR rate tables."""
    data = request.get_json(silent=True) or {}
    res = gis_service.import_rate_table(data)
    status_code = 200 if res.get("success") else 400
    return jsonify(res), status_code

@app.route("/api/valuation/audit", methods=["GET"])
def get_valuation_audit():
    """Returns data health audit for the Cost & Valuation Module."""
    return jsonify(gis_service.get_valuation_audit()), 200

# ==============================================================================
# MODULE 4: HYDRODYNAMIC FLOOD INUNDATION API ENDPOINTS
# ==============================================================================

@app.route("/api/flood/checklist", methods=["GET"])
def get_hec_ras_checklist():
    """Returns the official HEC-RAS 2D input data checklist and modeling readiness audit."""
    return jsonify(gis_service.get_hec_ras_checklist()), 200

@app.route("/api/flood/scenarios", methods=["GET"])
def list_flood_scenarios():
    """Returns catalog of all available 2D hydrodynamic flood scenarios."""
    scenarios = gis_service.list_flood_scenarios()
    return jsonify({"scenarios": scenarios, "count": len(scenarios)}), 200

@app.route("/api/flood/scenario/<scenario_id>/geojson", methods=["GET"])
def get_flood_scenario_geojson(scenario_id):
    """Returns GeoJSON FeatureCollection for a specific flood scenario."""
    data, status_code = gis_service.get_flood_scenario_geojson(scenario_id)
    return jsonify(data), status_code

@app.route("/api/flood/evaluate", methods=["GET"])
def evaluate_flood_risk():
    """Evaluates hydrodynamic flood inundation risk, depth, and scenario intersection for coordinates."""
    lat = request.args.get("lat")
    lon = request.args.get("lon")
    if not lat or not lon:
        return jsonify({"error": "Query parameters 'lat' and 'lon' are required."}), 400
    return jsonify(gis_service.evaluate_plot_flood_risk(lat, lon)), 200

@app.route("/api/flood/import", methods=["POST"])
def import_flood_scenario_geojson():
    """Administrator endpoint to import and validate hydrodynamic flood scenario GeoJSON."""
    data = request.get_json(silent=True) or {}
    scenario_id = data.get("scenario_id")
    geojson = data.get("geojson") or data
    metadata = data.get("metadata", {})
    if not scenario_id:
        return jsonify({"success": False, "error": "Field 'scenario_id' is required."}), 400
    res = gis_service.import_flood_scenario_geojson(scenario_id, geojson, metadata)
    status_code = 200 if res.get("success") else 400
    return jsonify(res), status_code

@app.route("/api/flood/audit", methods=["GET"])
def get_hydrodynamic_audit():
    """Returns data health audit for the Hydrodynamic Flood Inundation Module."""
    return jsonify(gis_service.get_hydrodynamic_audit()), 200

# ==============================================================================
# MODULE 5: COMPREHENSIVE DATA HEALTH & QUALITY AUDITING
# ==============================================================================

@app.route("/api/data-health", methods=["GET"])
def get_full_data_health():
    """Returns live, multi-domain Data Health & Quality Audit report across all 5 domains."""
    return jsonify(gis_service.get_full_data_health_audit()), 200

# ==============================================================================
# FEATURE & SITE INSPECTOR: PDF REPORT GENERATION ENDPOINT
# ==============================================================================

@app.route("/api/report/feature-pdf", methods=["POST"])
def download_feature_pdf_report():
    """
    Generates and downloads a high-precision A4 engineering PDF report
    for the selected feature, parcel, or village area.
    """
    try:
        import io
        from pdf_report_service import feature_pdf_report_service

        payload = request.get_json(silent=True) or {}
        feature_data = payload.get("feature_data") or payload
        map_image_b64 = payload.get("map_image")

        if not feature_data or (not feature_data.get("plot_id") and not feature_data.get("village_name") and not feature_data.get("found")):
            return jsonify({
                "error": "No valid feature or area data provided for PDF generation."
            }), 400

        pdf_bytes = feature_pdf_report_service.generate_pdf_report(
            feature_data,
            client_map_base64=map_image_b64
        )

        raw_id = str(feature_data.get("plot_id") or feature_data.get("village_name") or "Feature")
        clean_id = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in raw_id)
        filename = f"Bagalkot_GIS_Site_Report_{clean_id}.pdf"

        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to generate PDF report: {str(e)}"}), 500

# =========================================================================
# BHUVAN-INSPIRED GIS SERVICE ROUTES
# =========================================================================
from bhuvan_service import bhuvan_service

@app.route("/api/bhuvan/tools/catalog", methods=["GET"])
def bhuvan_tools_catalog():
    """Returns the catalog of 9 Bhuvan-inspired GIS tools and capabilities."""
    return jsonify({
        "status": "success",
        "success": True,
        "title": "BHUVAN GIS TOOLS",
        "reference_portal": "https://bhuvan-app1.nrsc.gov.in/gwis/gwis.php",
        "tools": [
            {
                "id": "groundwater_potential",
                "name": "Groundwater Potential",
                "type": "layer_tool",
                "icon": "fa-water",
                "category": "Hydrology",
                "description": "Groundwater prospect zones from CGWB & NRSC Bhuvan Bhujal specification (requires external WMS or authorized GeoJSON; zero synthetic data)."
            },
            {
                "id": "watershed_drainage",
                "name": "Watershed & Drainage",
                "type": "layer_tool",
                "icon": "fa-diagram-project",
                "category": "Hydrology",
                "description": "Authentic Krishna Upper Sub-watershed boundaries (WRDO) and natural drainage/flood screening corridors."
            },
            {
                "id": "infrastructure",
                "name": "Infrastructure",
                "type": "layer_tool",
                "icon": "fa-road",
                "category": "Infrastructure",
                "description": "Verified water supply networks, UGD sewerage, electricity grid corridors, and road proximity corridors."
            },
            {
                "id": "settlement_locations",
                "name": "Settlement Locations",
                "type": "layer_tool",
                "icon": "fa-map-pin",
                "category": "Demographics",
                "description": "217 authentic revenue village settlement points with Census/LGD/Bhoomi identifiers and boundary linkage."
            },
            {
                "id": "measure_area",
                "name": "Measure Area",
                "type": "measurement_tool",
                "icon": "fa-draw-polygon",
                "category": "Measurement",
                "description": "Interactive polygon area measurement calculating metric area (m², ha, acres) and geodesic perimeter."
            },
            {
                "id": "measure_length",
                "name": "Measure Length",
                "type": "measurement_tool",
                "icon": "fa-ruler",
                "category": "Measurement",
                "description": "Multi-segment distance measurement calculating cumulative geodesic path length in metres and kilometres."
            },
            {
                "id": "draw_polygon",
                "name": "Draw Polygon",
                "type": "drawing_tool",
                "icon": "fa-pen-ruler",
                "category": "Analytical",
                "description": "Custom Area of Interest (AOI) polygon drawing with editable vertices and layer intersection inspection."
            },
            {
                "id": "add_gis_layer",
                "name": "Add GIS Layer",
                "type": "integration_tool",
                "icon": "fa-layer-group",
                "category": "Integration",
                "description": "Add external WMS, WMTS, GeoJSON, and KML map services or files with opacity and visibility control."
            },
            {
                "id": "satellite_view",
                "name": "Satellite View",
                "type": "basemap_tool",
                "icon": "fa-satellite",
                "category": "Basemap",
                "description": "High-resolution satellite, hybrid imagery, terrain, and standard street basemap switching."
            }
        ]
    }), 200

@app.route("/api/bhuvan/groundwater/metadata", methods=["GET"])
def bhuvan_groundwater_metadata():
    """Returns authentic metadata for Groundwater Potential mapping."""
    return jsonify(bhuvan_service.get_groundwater_metadata()), 200

@app.route("/api/bhuvan/settlements/geojson", methods=["GET"])
def bhuvan_settlements_geojson():
    """Returns GeoJSON FeatureCollection of 217 authentic Bagalkot revenue settlement points."""
    return jsonify(bhuvan_service.get_settlements_geojson()), 200

@app.route("/api/bhuvan/watersheds/geojson", methods=["GET"])
def bhuvan_watersheds_geojson():
    """Returns authentic Krishna Upper Sub-watershed boundary polygons."""
    return jsonify(bhuvan_service.get_watersheds_geojson()), 200

@app.route("/api/bhuvan/drainage/geojson", methods=["GET"])
def bhuvan_drainage_geojson():
    """Returns authentic drainage buffer screening corridors and natural water flow zones."""
    return jsonify(bhuvan_service.get_drainage_geojson()), 200

@app.route("/api/bhuvan/aoi/intersect", methods=["POST"])
def bhuvan_aoi_intersect():
    """Computes spatial area metrics and layer intersections for a user-drawn AOI polygon."""
    payload = request.get_json(silent=True) or {}
    geom = payload.get("geometry") or payload.get("aoi_geojson")
    if not geom:
        return jsonify({"status": "error", "message": "Missing 'geometry' or 'aoi_geojson' in request body"}), 400
    res = bhuvan_service.calculate_aoi_intersection(geom)
    res["success"] = (res.get("status") == "success")
    return jsonify(res), 200


# ==============================================================================
# EXHIBITION QR CODE & PUBLIC DEPLOYED URL ENDPOINTS
# ==============================================================================

def _get_effective_request_root():
    scheme = request.headers.get("X-Forwarded-Proto", request.scheme).split(",")[0].strip()
    host = request.headers.get("X-Forwarded-Host", request.host).split(",")[0].strip()
    return f"{scheme}://{host}/"

@app.route("/api/portal-qr/status", methods=["GET"])
def portal_qr_status():
    """Returns deployed public website URL status for the exhibition QR code."""
    status_info = qr_service.resolve_public_url(_get_effective_request_root())
    status_info.update({
        "heading": qr_service.HEADING,
        "subtitle": qr_service.SUBTITLE,
        "college": qr_service.COLLEGE_INFO,
        "caption": qr_service.CAPTION,
        "deployment_configs": ["render.yaml", "Dockerfile", "Procfile", "pythonanywhere_wsgi.py"]
    })
    return jsonify(status_info), 200

@app.route("/api/portal-qr/configure", methods=["POST", "DELETE"])
def portal_qr_configure():
    """Validates and persists (or clears) a permanent public HTTPS website URL."""
    if request.method == "DELETE":
        return jsonify(qr_service.clear_public_url()), 200
    payload = request.get_json(silent=True) or {}
    raw_url = payload.get("public_url") or payload.get("url") or ""
    res = qr_service.set_public_url(raw_url)
    return jsonify(res), (200 if res.get("success") else 400)

@app.route("/api/portal-qr/download/png", methods=["GET"])
def portal_qr_download_png():
    """Downloads high-resolution exhibition QR poster PNG for the deployed public URL."""
    status_info = qr_service.resolve_public_url(_get_effective_request_root())
    if not status_info.get("deployed") or not status_info.get("public_url"):
        return jsonify({
            "error": status_info.get("message", "Deployment required before generating QR code."),
            "status": "deployment_required"
        }), 400
    png_bytes = qr_service.generate_poster_png(status_info["public_url"])
    download_flag = request.args.get("download", "1") == "1"
    headers = {}
    if download_flag:
        headers["Content-Disposition"] = 'attachment; filename="Bagalkot_GIS_Portal_Exhibition_QR.png"'
    else:
        headers["Content-Disposition"] = 'inline; filename="Bagalkot_GIS_Portal_Exhibition_QR.png"'
    headers["Cache-Control"] = "no-store"
    return Response(png_bytes, mimetype="image/png", headers=headers)

@app.route("/api/portal-qr/download/svg", methods=["GET"])
def portal_qr_download_svg():
    """Downloads scalable vector exhibition QR poster SVG for posters and printing."""
    status_info = qr_service.resolve_public_url(_get_effective_request_root())
    if not status_info.get("deployed") or not status_info.get("public_url"):
        return jsonify({
            "error": status_info.get("message", "Deployment required before generating QR code."),
            "status": "deployment_required"
        }), 400
    svg_text = qr_service.generate_poster_svg(status_info["public_url"])
    download_flag = request.args.get("download", "1") == "1"
    headers = {}
    if download_flag:
        headers["Content-Disposition"] = 'attachment; filename="Bagalkot_GIS_Portal_Exhibition_QR.svg"'
    else:
        headers["Content-Disposition"] = 'inline; filename="Bagalkot_GIS_Portal_Exhibition_QR.svg"'
    headers["Cache-Control"] = "no-store"
    return Response(svg_text, mimetype="image/svg+xml", headers=headers)

if __name__ == "__main__":
    print(f"Starting Bagalkot GIS Urban Suitability Portal on http://{config.HOST}:{config.PORT}")
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG, threaded=True)


