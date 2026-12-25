"""
Script to apply Stylish Blue Location Pin and Professional Feature & Site Inspector PDF Report updates.
"""
import os
import re

CSS_PATH = r"static/css/style.css"
JS_PATH = r"static/js/app.js"

NEW_PIN_CSS = """/* ==========================================================================
   STYLISH BLUE LOCATION PIN MARKER (MODERN GIS-STYLE PIN)
   ========================================================================== */
.gis-selected-location-pin-wrapper {
    background: transparent !important;
    border: none !important;
}

/* When measurement or polygon drawing is active, disable pin pointer events to prevent interference */
body.measuring-active .gis-selected-location-pin-wrapper,
.leaflet-container.measuring-active .gis-selected-location-pin-wrapper,
.gis-measuring-active .gis-selected-location-pin-wrapper {
    pointer-events: none !important;
}

.gis-selected-location-pin {
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    cursor: pointer;
    transform-origin: bottom center;
    animation: stylishPinDrop 0.32s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}

@keyframes stylishPinDrop {
    0% {
        opacity: 0;
        transform: translateY(-24px) scale(0.65);
    }
    65% {
        opacity: 1;
        transform: translateY(3px) scale(1.06);
    }
    85% {
        transform: translateY(-2px) scale(0.98);
    }
    100% {
        opacity: 1;
        transform: translateY(0) scale(1);
    }
}

/* Pulsing radar wave ring at the pin tip on the ground */
.gis-pin-pulse-wave {
    position: absolute;
    bottom: -3px;
    left: 50%;
    width: 28px;
    height: 12px;
    margin-left: -14px;
    border-radius: 50%;
    background: radial-gradient(ellipse at center, rgba(37, 99, 235, 0.45) 0%, rgba(59, 130, 246, 0.25) 45%, rgba(96, 165, 250, 0) 75%);
    border: 1.5px solid rgba(59, 130, 246, 0.85);
    box-shadow: 0 0 10px rgba(37, 99, 235, 0.5);
    pointer-events: none;
    transform-origin: center center;
    animation: pinPulseWave 2.2s infinite cubic-bezier(0.215, 0.61, 0.355, 1);
}

@keyframes pinPulseWave {
    0% {
        transform: scale(0.4);
        opacity: 0.95;
    }
    60% {
        transform: scale(1.6);
        opacity: 0.25;
    }
    100% {
        transform: scale(2.3);
        opacity: 0;
    }
}

/* Contact ground shadow directly underneath the pin tip */
.gis-pin-ground-shadow {
    position: absolute;
    bottom: -2px;
    left: 50%;
    width: 14px;
    height: 6px;
    margin-left: -7px;
    border-radius: 50%;
    background: rgba(15, 23, 42, 0.48);
    filter: blur(1px);
    pointer-events: none;
}

/* Coordinate floating pill directly above the pin */
.gis-pin-coords-badge {
    position: absolute;
    bottom: 48px;
    background: rgba(15, 23, 42, 0.92);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    color: #ffffff;
    font-size: 10px;
    font-weight: 600;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", monospace;
    letter-spacing: 0.15px;
    padding: 3px 8px;
    border-radius: 6px;
    border: 1px solid rgba(96, 165, 250, 0.55);
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.35), 0 0 8px rgba(37, 99, 235, 0.25);
    white-space: nowrap;
    pointer-events: none;
    user-select: none;
    display: flex;
    align-items: center;
    gap: 4.5px;
    z-index: 10;
}

.gis-pin-badge-icon {
    color: #60a5fa;
    font-size: 9.5px;
}

/* Stylish Leaflet popup for blue location pin */
.gis-pin-leaflet-popup .leaflet-popup-content-wrapper {
    background: rgba(15, 23, 42, 0.95) !important;
    backdrop-filter: blur(12px) !important;
    -webkit-backdrop-filter: blur(12px) !important;
    border: 1px solid #3b82f6 !important;
    border-radius: 10px !important;
    box-shadow: 0 10px 25px rgba(15, 23, 42, 0.45), 0 0 15px rgba(37, 99, 235, 0.3) !important;
    padding: 0 !important;
    color: #ffffff !important;
}

.gis-pin-leaflet-popup .leaflet-popup-tip {
    background: #0f172a !important;
    border: 1px solid #3b82f6 !important;
}

.gis-pin-leaflet-popup .leaflet-popup-close-button {
    color: #94a3b8 !important;
    padding: 6px 8px !important;
    font-size: 14px !important;
}

.gis-pin-leaflet-popup .leaflet-popup-close-button:hover {
    color: #ffffff !important;
}

.gis-pin-popup {
    padding: 10px 14px;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    min-width: 210px;
}

.gis-pin-popup-header {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 12.5px;
    font-weight: 700;
    color: #60a5fa;
    border-bottom: 1px solid rgba(255, 255, 255, 0.12);
    padding-bottom: 6px;
    margin-bottom: 7px;
}

.gis-pin-popup-header i {
    color: #38bdf8;
    font-size: 12px;
}

.gis-pin-popup-body {
    display: flex;
    flex-direction: column;
    gap: 4px;
}

.gis-pin-popup-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 11px;
    gap: 12px;
}

.gis-pin-prop {
    color: #94a3b8;
    font-weight: 500;
}

.gis-pin-val {
    color: #f8fafc;
    font-weight: 600;
    font-family: monospace;
}
"""

def update_css():
    with open(CSS_PATH, 'r', encoding='utf-8') as f:
        content = f.read()

    pos = content.find("BLUE LOCATION PIN MARKER")
    if pos != -1:
        # Walk back to the comment start /* =====
        comment_start = content.rfind("/*", 0, pos)
        if comment_start != -1:
            base_content = content[:comment_start].rstrip()
            updated_content = base_content + "\n\n" + NEW_PIN_CSS
            with open(CSS_PATH, 'w', encoding='utf-8') as f:
                f.write(updated_content)
            print("CSS updated successfully!")
            return True
    print("Could not find BLUE LOCATION PIN MARKER in CSS")
    return False

NEW_MARKER_JS = """// ==============================================================================
// STYLISH BLUE LOCATION PIN MARKER (SELECTED LOCATION COORDINATES)
// ==============================================================================
let selectedLocationMarker = null;

function updateSelectedLocationMarker(lat, lon, label = null) {
    if (typeof map === "undefined" || !map) return;
    const pLat = parseFloat(lat);
    const pLon = parseFloat(lon);
    if (isNaN(pLat) || isNaN(pLon)) return;

    const coordsShort = `${pLat.toFixed(5)}°N, ${pLon.toFixed(5)}°E`;
    const locTitle = label ? label : "Selected Location";
    const fullTitle = `${locTitle} (${coordsShort})`;

    const pinIcon = L.divIcon({
        className: 'gis-selected-location-pin-wrapper',
        html: `
            <div class="gis-selected-location-pin" title="${escapeHtml(fullTitle)}">
                <div class="gis-pin-coords-badge">
                    <span class="gis-pin-badge-icon"><i class="fa-solid fa-location-dot"></i></span>
                    <span class="gis-pin-badge-text">${escapeHtml(label ? label + ': ' : '')}${coordsShort}</span>
                </div>
                <div class="gis-pin-pulse-wave"></div>
                <div class="gis-pin-ground-shadow"></div>
                <svg width="32" height="44" viewBox="0 0 32 44" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <defs>
                        <linearGradient id="gis-pin-gradient" x1="6" y1="2" x2="26" y2="38" gradientUnits="userSpaceOnUse">
                            <stop offset="0%" stop-color="#3b82f6"/>
                            <stop offset="45%" stop-color="#2563eb"/>
                            <stop offset="100%" stop-color="#1d4ed8"/>
                        </linearGradient>
                        <filter id="gis-pin-drop-shadow" x="-30%" y="-15%" width="160%" height="150%">
                            <feDropShadow dx="0" dy="4" stdDeviation="3" flood-color="#0f172a" flood-opacity="0.45"/>
                        </filter>
                    </defs>
                    <!-- Main Teardrop Body -->
                    <path d="M16 2C8.82 2 3 7.82 3 15C3 24.5 16 42 16 42S29 24.5 29 15C29 7.82 23.18 2 16 2Z" fill="url(#gis-pin-gradient)" filter="url(#gis-pin-drop-shadow)"/>
                    <!-- Smooth White Outline -->
                    <path d="M16 2.8C9.26 2.8 3.8 8.26 3.8 15C3.8 23.8 16 39.8 16 39.8S28.2 23.8 28.2 15C28.2 8.26 22.74 2.8 16 2.8Z" stroke="#ffffff" stroke-width="1.6" stroke-opacity="0.95"/>
                    <!-- 3D Specular Highlight Arc -->
                    <path d="M8 12C9 7.5 13 4.5 17 4.2" stroke="#ffffff" stroke-width="1.2" stroke-linecap="round" stroke-opacity="0.6"/>
                    <!-- Center Indicator Halo -->
                    <circle cx="16" cy="15" r="5.2" fill="#ffffff"/>
                    <!-- Deep Sapphire Core Dot -->
                    <circle cx="16" cy="15" r="2.8" fill="#0f2744"/>
                </svg>
            </div>
        `,
        iconSize: [32, 44],
        iconAnchor: [16, 44],
        popupAnchor: [0, -44]
    });

    const popupHtml = `
        <div class="gis-pin-popup">
            <div class="gis-pin-popup-header">
                <i class="fa-solid fa-location-dot"></i>
                <span>${escapeHtml(locTitle)}</span>
            </div>
            <div class="gis-pin-popup-body">
                <div class="gis-pin-popup-row">
                    <span class="gis-pin-prop">Latitude:</span>
                    <span class="gis-pin-val">${pLat.toFixed(6)}° N</span>
                </div>
                <div class="gis-pin-popup-row">
                    <span class="gis-pin-prop">Longitude:</span>
                    <span class="gis-pin-val">${pLon.toFixed(6)}° E</span>
                </div>
                <div class="gis-pin-popup-row">
                    <span class="gis-pin-prop">Datum:</span>
                    <span class="gis-pin-val">WGS 84 (EPSG:4326)</span>
                </div>
            </div>
        </div>
    `;

    if (selectedLocationMarker) {
        selectedLocationMarker.setLatLng([pLat, pLon]);
        selectedLocationMarker.setIcon(pinIcon);
        if (selectedLocationMarker.getPopup()) {
            selectedLocationMarker.setPopupContent(popupHtml);
        } else {
            selectedLocationMarker.bindPopup(popupHtml, {
                className: 'gis-pin-leaflet-popup',
                offset: [0, -42],
                autoPan: false
            });
        }
    } else {
        selectedLocationMarker = L.marker([pLat, pLon], {
            icon: pinIcon,
            zIndexOffset: 1250,
            interactive: true
        });
        selectedLocationMarker.bindPopup(popupHtml, {
            className: 'gis-pin-leaflet-popup',
            offset: [0, -42],
            autoPan: false
        });
        selectedLocationMarker.addTo(map);
    }

    if (!map.hasLayer(selectedLocationMarker)) {
        selectedLocationMarker.addTo(map);
    }

    // Update bottom cursor-coords display
    const cursorEl = document.getElementById("cursor-coords");
    if (cursorEl) {
        cursorEl.innerText = `Selected: Lat ${pLat.toFixed(6)} | Lon ${pLon.toFixed(6)}`;
    }
}

function clearSelectedLocationMarker() {
    if (selectedLocationMarker && map && map.hasLayer(selectedLocationMarker)) {
        map.removeLayer(selectedLocationMarker);
        selectedLocationMarker = null;
    }
}"""

NEW_SNAPSHOT_AND_DOWNLOAD_JS = """/**
 * Generates an authentic high-resolution satellite map view with the selected parcel
 * boundary in amber, stylish blue location pin, compass north arrow, and metric scale bar.
 */
async function generateSatelliteMapSnapshot(featureData) {
    try {
        const qCoords = featureData.query_coordinates || {};
        const centroid = featureData.centroid || {};
        const centerLat = parseFloat(qCoords.latitude || centroid.lat || featureData.center_lat || featureData.lat || 16.184);
        const centerLon = parseFloat(qCoords.longitude || centroid.lon || featureData.center_lon || featureData.lon || 75.698);

        const canvas = document.createElement("canvas");
        const width = 960;
        const height = 440;
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext("2d");

        // Determine zoom level (16 for rural parcels/villages)
        const zoom = 16;
        const n = Math.pow(2, zoom);
        const xExact = ((centerLon + 180) / 360) * n;
        const latRad = centerLat * Math.PI / 180;
        const yExact = (1 - Math.log(Math.tan(latRad) + 1 / Math.cos(latRad)) / Math.PI) / 2 * n;

        const centerTileX = Math.floor(xExact);
        const centerTileY = Math.floor(yExact);
        const tileOffsetX = (xExact - centerTileX) * 256;
        const tileOffsetY = (yExact - centerTileY) * 256;

        const originPxX = width / 2 - tileOffsetX;
        const originPxY = height / 2 - tileOffsetY;

        // Load 4x3 Esri World Imagery tiles around center
        const tilePromises = [];
        for (let dx = -2; dx <= 2; dx++) {
            for (let dy = -2; dy <= 2; dy++) {
                const tx = centerTileX + dx;
                const ty = centerTileY + dy;
                const px = originPxX + dx * 256;
                const py = originPxY + dy * 256;

                if (px + 256 < 0 || px > width || py + 256 < 0 || py > height) continue;

                const url = `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/${zoom}/${ty}/${tx}`;
                const p = new Promise(resolve => {
                    const img = new Image();
                    img.crossOrigin = "anonymous";
                    img.onload = () => resolve({ img, px, py });
                    img.onerror = () => resolve(null);
                    img.src = url;
                });
                tilePromises.push(p);
            }
        }

        // Wait up to 1800ms for satellite tiles
        const timeoutPromise = new Promise(resolve => setTimeout(() => resolve([]), 1800));
        const results = await Promise.race([Promise.all(tilePromises), timeoutPromise]);

        let tilesLoaded = 0;
        for (const res of results) {
            if (res && res.img) {
                ctx.drawImage(res.img, res.px, res.py, 256, 256);
                tilesLoaded++;
            }
        }

        // Fallback backdrop if tiles failed or partial
        if (tilesLoaded < 2) {
            ctx.fillStyle = "#2d3328";
            ctx.fillRect(0, 0, width, height);
            // Draw subtle agricultural plot textures
            const palette = ["#374230", "#4a583e", "#625644", "#736650", "#3c342a"];
            for (let r = 0; r < 6; r++) {
                for (let c = 0; c < 10; c++) {
                    ctx.fillStyle = palette[(r * 5 + c) % palette.length];
                    ctx.fillRect(c * 96, r * 74, 96, 74);
                    ctx.strokeStyle = "#232a1e";
                    ctx.lineWidth = 1;
                    ctx.strokeRect(c * 96, r * 74, 96, 74);
                }
            }
        }

        // Convert Lon/Lat to Canvas Pixel Coordinates
        function lonLatToCanvasPx(lon, lat) {
            const tx = ((lon + 180) / 360) * n;
            const r = lat * Math.PI / 180;
            const ty = (1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * n;
            const x = width / 2 + (tx - xExact) * 256;
            const y = height / 2 + (ty - yExact) * 256;
            return [x, y];
        }

        // 1. Draw Parcel Polygon Boundary (GeoJSON) in Amber
        let coords = [];
        const geom = featureData.geometry_geojson?.geometry || featureData.geometry_geojson || {};
        if (geom.type === "Polygon" && geom.coordinates) {
            coords = geom.coordinates[0];
        } else if (geom.type === "MultiPolygon" && geom.coordinates) {
            coords = geom.coordinates[0][0];
        }

        if (coords && coords.length >= 3) {
            ctx.beginPath();
            const firstPt = lonLatToCanvasPx(coords[0][0], coords[0][1]);
            ctx.moveTo(firstPt[0], firstPt[1]);
            for (let i = 1; i < coords.length; i++) {
                const pt = lonLatToCanvasPx(coords[i][0], coords[i][1]);
                ctx.lineTo(pt[0], pt[1]);
            }
            ctx.closePath();
            ctx.fillStyle = "rgba(245, 158, 11, 0.35)";
            ctx.fill();
            ctx.strokeStyle = "#d97706";
            ctx.lineWidth = 3.5;
            ctx.stroke();
            ctx.strokeStyle = "#fef08a";
            ctx.lineWidth = 1.2;
            ctx.stroke();
        }

        // 2. Draw STYLISH BLUE LOCATION PIN at Center
        const pinCenter = lonLatToCanvasPx(centerLon, centerLat);
        const pinX = pinCenter[0];
        const pinY = pinCenter[1];

        // A. Ground pulse ring
        ctx.save();
        ctx.beginPath();
        ctx.ellipse(pinX, pinY, 22, 9, 0, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(37, 99, 235, 0.35)";
        ctx.fill();
        ctx.strokeStyle = "rgba(59, 130, 246, 0.85)";
        ctx.lineWidth = 2;
        ctx.stroke();

        // Ground contact shadow
        ctx.beginPath();
        ctx.ellipse(pinX, pinY, 10, 4, 0, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(15, 23, 42, 0.55)";
        ctx.fill();

        // B. Blue Pin Teardrop Shape
        const headX = pinX;
        const headY = pinY - 26;
        const radius = 13;

        // Drop shadow for pin body
        ctx.shadowColor = "rgba(15, 23, 42, 0.55)";
        ctx.shadowBlur = 8;
        ctx.shadowOffsetY = 4;

        // White outline for contrast against satellite imagery
        ctx.beginPath();
        ctx.arc(headX, headY, radius + 2, Math.PI, 0, false);
        ctx.lineTo(pinX, pinY);
        ctx.closePath();
        ctx.fillStyle = "#ffffff";
        ctx.fill();

        // Reset shadow for inner elements
        ctx.shadowColor = "transparent";
        ctx.shadowBlur = 0;
        ctx.shadowOffsetY = 0;

        // Main Blue Pin Body
        const pinGrad = ctx.createLinearGradient(headX - radius, headY - radius, headX + radius, pinY);
        pinGrad.addColorStop(0, "#3b82f6");
        pinGrad.addColorStop(0.5, "#2563eb");
        pinGrad.addColorStop(1, "#1d4ed8");

        ctx.beginPath();
        ctx.arc(headX, headY, radius, Math.PI, 0, false);
        ctx.lineTo(pinX, pinY);
        ctx.closePath();
        ctx.fillStyle = pinGrad;
        ctx.fill();

        // White center halo circle
        ctx.beginPath();
        ctx.arc(headX, headY, 5.5, 0, Math.PI * 2);
        ctx.fillStyle = "#ffffff";
        ctx.fill();

        // Deep Sapphire Core Dot
        ctx.beginPath();
        ctx.arc(headX, headY, 3, 0, Math.PI * 2);
        ctx.fillStyle = "#0f2744";
        ctx.fill();
        ctx.restore();

        // 3. Top-Left Location / Coordinates Badge
        ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
        ctx.strokeStyle = "rgba(59, 130, 246, 0.85)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.roundRect(14, 14, 340, 40, 6);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = "#93c5fd";
        ctx.font = "bold 12px Inter, sans-serif";
        const locName = featureData.village_name || featureData.plot_id || "Selected Location";
        ctx.fillText(`SITE: ${locName}`, 24, 30);

        ctx.fillStyle = "#f8fafc";
        ctx.font = "11px Inter, monospace";
        ctx.fillText(`Lat: ${centerLat.toFixed(5)}°N  •  Lon: ${centerLon.toFixed(5)}°E  (WGS 84)`, 24, 46);

        // 4. North Arrow (Upper Right)
        const nx = width - 42;
        const ny = 38;
        ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
        ctx.strokeStyle = "rgba(148, 163, 184, 0.6)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.arc(nx, ny, 20, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();

        // North needle (red)
        ctx.beginPath();
        ctx.moveTo(nx, ny - 15);
        ctx.lineTo(nx - 5, ny + 1);
        ctx.lineTo(nx, ny);
        ctx.closePath();
        ctx.fillStyle = "#ef4444";
        ctx.fill();

        // South needle (white)
        ctx.beginPath();
        ctx.moveTo(nx, ny + 15);
        ctx.lineTo(nx + 5, ny - 1);
        ctx.lineTo(nx, ny);
        ctx.closePath();
        ctx.fillStyle = "#cbd5e1";
        ctx.fill();

        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 9px Inter, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("N", nx, ny - 16);
        ctx.textAlign = "left";

        // 5. Metric Scale Bar (Lower Left)
        const sx = 16;
        const sy = height - 28;
        const metersPerPx = (156543.03392 * Math.cos(latRad)) / Math.pow(2, zoom);
        const scaleMeters = 100;
        const scaleBarPx = Math.round(scaleMeters / metersPerPx);

        ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
        ctx.beginPath();
        ctx.roundRect(sx, sy - 18, scaleBarPx + 16, 32, 4);
        ctx.fill();

        ctx.fillStyle = "#ffffff";
        ctx.fillRect(sx + 8, sy, scaleBarPx / 2, 5);
        ctx.fillStyle = "#2563eb";
        ctx.fillRect(sx + 8 + scaleBarPx / 2, sy, scaleBarPx / 2, 5);

        ctx.fillStyle = "#ffffff";
        ctx.font = "9px Inter, sans-serif";
        ctx.fillText(`0      ${scaleMeters / 2}m      ${scaleMeters}m`, sx + 8, sy - 4);
        ctx.fillStyle = "#94a3b8";
        ctx.font = "8px Inter, sans-serif";
        ctx.fillText("Metric Scale Indicator", sx + 8, sy + 13);

        // 6. Map Legend (Lower Right)
        const lx = width - 210;
        const ly = height - 44;
        ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
        ctx.beginPath();
        ctx.roundRect(lx, ly, 196, 34, 4);
        ctx.fill();

        ctx.fillStyle = "#f59e0b";
        ctx.fillRect(lx + 8, ly + 8, 12, 8);
        ctx.strokeStyle = "#d97706";
        ctx.lineWidth = 1;
        ctx.strokeRect(lx + 8, ly + 8, 12, 8);

        ctx.fillStyle = "#e2e8f0";
        ctx.font = "10px Inter, sans-serif";
        ctx.fillText("Parcel Boundary", lx + 26, ly + 15);

        ctx.beginPath();
        ctx.arc(lx + 130, ly + 12, 4.5, 0, Math.PI * 2);
        ctx.fillStyle = "#2563eb";
        ctx.fill();
        ctx.strokeStyle = "#ffffff";
        ctx.stroke();

        ctx.fillStyle = "#e2e8f0";
        ctx.fillText("Selected Pin", lx + 140, ly + 15);

        ctx.fillStyle = "#94a3b8";
        ctx.font = "8.5px Inter, sans-serif";
        ctx.fillText("Esri World Imagery • KSRSAC Cadastre", lx + 8, ly + 28);

        return canvas.toDataURL("image/jpeg", 0.92);
    } catch (err) {
        console.warn("Satellite map snapshot generation failed:", err);
        return null;
    }
}

/**
 * Downloads a comprehensive high-precision A4 engineering PDF inspection report for the
 * selected feature, plot parcel, or village area.
 */
async function downloadInspectorPdfReport() {
    const featureData = selectedPlotData || activeVillage;

    if (!featureData || (!featureData.plot_id && !featureData.village_name && !featureData.found)) {
        showLocationToast("Please select an area on the map before downloading the PDF report.", "warning");
        return;
    }

    const btn = document.getElementById("btn-download-inspector-pdf");
    const originalHtml = btn ? btn.innerHTML : "";

    try {
        if (btn) {
            btn.disabled = true;
            btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> <span>Generating PDF Report...</span>`;
        }

        const featureId = featureData.plot_id || featureData.village_name || "Feature";
        const cleanId = String(featureId).replace(/[^a-zA-Z0-9_-]/g, "_");
        const filename = `Bagalkot_GIS_Site_Report_${cleanId}.pdf`;

        // 1. Generate client-side satellite map snapshot with parcel boundary & stylish blue pin
        let clientMapB64 = null;
        try {
            clientMapB64 = await generateSatelliteMapSnapshot(featureData);
        } catch (snapErr) {
            console.warn("Client snapshot fallback to server renderer:", snapErr);
        }

        // 2. Request PDF generation from backend
        const response = await fetch("/api/report/feature-pdf", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                feature_data: featureData,
                map_image: clientMapB64
            })
        });

        if (!response.ok) {
            const errData = await response.json().catch(() => ({}));
            throw new Error(errData.error || `Server responded with HTTP ${response.status}`);
        }

        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.style.display = "none";
        a.href = downloadUrl;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(downloadUrl);
        a.remove();

        showLocationToast(`PDF report downloaded: ${filename}`, "success");
    } catch (err) {
        console.error("PDF generation error:", err);
        showLocationToast(`Failed to generate PDF report: ${err.message || "Unknown error"}`, "error");
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = originalHtml || `<i class="fa-solid fa-file-pdf"></i> <span>Download PDF Report</span>`;
        }
    }
}"""

def update_js():
    with open(JS_PATH, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Replace marker section
    marker_start = content.find("// BLUE LOCATION PIN MARKER (SELECTED LOCATION COORDINATES)")
    if marker_start != -1:
        # Find the comment header before it
        comment_hdr = content.rfind("// =", 0, marker_start)
        if comment_hdr != -1:
            marker_start = comment_hdr
        
        # Find end of clearSelectedLocationMarker
        end_marker = content.find("function clearSelectedLocationMarker()", marker_start)
        if end_marker != -1:
            close_brace = content.find("}", end_marker)
            if close_brace != -1:
                content = content[:marker_start] + NEW_MARKER_JS + content[close_brace+1:]
                print("Marker JS replaced successfully!")
            else:
                print("Could not find closing brace for clearSelectedLocationMarker")
        else:
            print("Could not find clearSelectedLocationMarker")
    else:
        print("Could not find BLUE LOCATION PIN MARKER in JS")

    # 2. Replace downloadInspectorPdfReport
    dl_start = content.find("async function downloadInspectorPdfReport()")
    if dl_start != -1:
        # Walk back to comment
        c_start = content.rfind("/**", 0, dl_start)
        if c_start != -1:
            dl_start = c_start
        
        # Find end of downloadInspectorPdfReport function
        dl_fn = content.find("async function downloadInspectorPdfReport()", dl_start)
        # Find next top-level comment or function
        next_sec = content.find("/* ==========================================================================", dl_fn)
        if next_sec != -1:
            content = content[:dl_start] + NEW_SNAPSHOT_AND_DOWNLOAD_JS + "\n\n" + content[next_sec:]
            print("Download and Snapshot JS replaced successfully!")
        else:
            print("Could not find next section after downloadInspectorPdfReport")
    else:
        print("Could not find downloadInspectorPdfReport in JS")

    with open(JS_PATH, 'w', encoding='utf-8') as f:
        f.write(content)
    print("JS file written successfully!")

if __name__ == "__main__":
    update_css()
    update_js()
