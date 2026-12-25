import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Self-contained project data directory for standalone cloud production
DATA_DIR = os.path.join(BASE_DIR, "data")
PRIMARY_DATA_DIR = DATA_DIR
os.makedirs(DATA_DIR, exist_ok=True)

# External reference GIS Data directories on drive F: (fallback/original source if present)
_EXTERNAL_FALLBACKS = [
    r"F:\Major_Project_GIS_Data_Bagalkot-20260818T111859Z-1-001\Major_Project_GIS_Data_Bagalkot",
    r"F:\PROJECT_GHGHATAPRABHA_15092026"
]
GIS_DATA_DIRS = [DATA_DIR] + [p for p in _EXTERNAL_FALLBACKS if os.path.exists(p)]

def resolve_layer_path(layer_id, filename, external_fallback):
    """
    Resolves shapefile path prioritizing the self-contained project data/ directory.
    Falls back to drive F: if running locally and data/ is missing.
    """
    local_path = os.path.join(DATA_DIR, layer_id, filename)
    if os.path.exists(local_path):
        return local_path
    return external_fallback

# Cache directory for converted GeoJSON
CACHE_DIR = os.path.join(BASE_DIR, ".cache")
os.makedirs(CACHE_DIR, exist_ok=True)

# Map initial settings
DEFAULT_MAP_CENTER = [16.18, 75.70] # Bagalkot, Karnataka, India
DEFAULT_ZOOM = 10
MIN_ZOOM = 7
MAX_ZOOM = 19

# Target Coordinate Reference System
TARGET_CRS = "EPSG:4326"

# Production server configuration with environment variable support
DEBUG = os.environ.get("FLASK_DEBUG", "False").lower() in ("true", "1")
PORT = int(os.environ.get("PORT", 5000))
HOST = os.environ.get("HOST", "0.0.0.0")

# Access Protection & Privacy Security Configuration
# Protects sensitive land ownership, property records, and cadastral survey data
ACCESS_PIN = os.environ.get("GIS_ACCESS_PIN", "756534")  # Default: 756534 (Bagalkot Postal Code)
SECRET_KEY = os.environ.get("SECRET_KEY", "bgk_gis_portal_secure_key_2026_9e89d49b")
REQUIRE_AUTH_LOCAL = os.environ.get("REQUIRE_AUTH_LOCAL", "False").lower() in ("true", "1")
REQUIRE_AUTH_TUNNEL = True

# Permanent Deployed Public Website URL for Exhibition QR Code (e.g., https://bagalkot-gis-portal.onrender.com)
# Leave empty when running locally; do NOT set to localhost, 127.0.0.1, or temporary tunnel URLs.
PUBLIC_SITE_URL = os.environ.get("PUBLIC_SITE_URL", "").strip()

