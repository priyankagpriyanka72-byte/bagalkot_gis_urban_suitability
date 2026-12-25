#!/bin/bash
echo "=== Installing Python dependencies for Bagalkot GIS Portal ==="
pip install --user flask-cors pyshp pyproj shapely waitress
echo "=== Done! Your dependencies are ready. ==="
