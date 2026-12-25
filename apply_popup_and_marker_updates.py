# apply_popup_and_marker_updates.py
import re
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# -----------------------------------------------------------------------------
# 1. Update static/css/style.css
# -----------------------------------------------------------------------------
css_path = os.path.join(BASE_DIR, "static", "css", "style.css")
with open(css_path, "r", encoding="utf-8") as f:
    css = f.read()

# Replace .gis-floating-hud top: 74px with bottom: 78px; top: auto; animation: gisHudSlideUp
css_norm = css.replace("\r\n", "\n")

old_hud_css = """.gis-floating-hud {
    position: absolute;
    top: 74px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 1045;
    width: 310px;
    max-width: calc(100vw - 24px);
    background: rgba(255, 255, 255, 0.94);
    backdrop-filter: blur(20px) saturate(180%);
    -webkit-backdrop-filter: blur(20px) saturate(180%);
    border: 1px solid rgba(255, 255, 255, 0.9);
    border-radius: 12px;
    box-shadow: 0 10px 30px rgba(15, 23, 42, 0.16), 0 2px 8px rgba(15, 23, 42, 0.08);
    overflow: hidden;
    animation: gisHudSlideDown 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    box-sizing: border-box;
}

@keyframes gisHudSlideDown {
    from {
        opacity: 0;
        transform: translate(-50%, -10px);
    }
    to {
        opacity: 1;
        transform: translate(-50%, 0);
    }
}"""

new_hud_css = """/* Positioned directly ABOVE bottom-center measurement toolbar with small gap */
.gis-floating-hud {
    position: absolute;
    bottom: 78px;
    top: auto;
    left: 50%;
    transform: translateX(-50%);
    z-index: 1060;
    width: 310px;
    max-width: calc(100vw - 24px);
    background: rgba(255, 255, 255, 0.95);
    backdrop-filter: blur(20px) saturate(180%);
    -webkit-backdrop-filter: blur(20px) saturate(180%);
    border: 1px solid rgba(255, 255, 255, 0.9);
    border-radius: 12px;
    box-shadow: 0 10px 30px rgba(15, 23, 42, 0.16), 0 2px 8px rgba(15, 23, 42, 0.08);
    overflow: hidden;
    animation: gisHudSlideUp 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    box-sizing: border-box;
}

@keyframes gisHudSlideUp {
    from {
        opacity: 0;
        transform: translate(-50%, 8px);
    }
    to {
        opacity: 1;
        transform: translate(-50%, 0);
    }
}"""

if old_hud_css in css_norm:
    css_norm = css_norm.replace(old_hud_css, new_hud_css)
    print("1.1 Desktop .gis-floating-hud replaced!")
else:
    print("1.1 WARNING: old_hud_css not found directly, checking regex replacement...")
    css_norm = re.sub(
        r'\.gis-floating-hud\s*\{\s*position:\s*absolute;\s*top:\s*74px;.*?@keyframes\s+gisHudSlideDown\s*\{[^}]+\}',
        new_hud_css,
        css_norm,
        flags=re.DOTALL
    )
    print("1.1 Replaced via regex.")

# Replace mobile media query for .gis-floating-hud
old_mob_css = """.gis-floating-hud {
        top: 68px;
        bottom: auto;
        width: calc(100vw - 20px);
        max-width: 320px;
    }"""
new_mob_css = """.gis-floating-hud {
        bottom: 70px;
        top: auto;
        width: calc(100vw - 20px);
        max-width: 320px;
    }"""

if old_mob_css in css_norm:
    css_norm = css_norm.replace(old_mob_css, new_mob_css)
    print("1.2 Mobile .gis-floating-hud replaced!")
else:
    print("1.2 Mobile query regex check...")
    css_norm = re.sub(
        r'\.gis-floating-hud\s*\{\s*top:\s*68px;\s*bottom:\s*auto;\s*width:\s*calc\(100vw\s*-\s*20px\);\s*max-width:\s*320px;\s*\}',
        new_mob_css,
        css_norm
    )
    print("1.2 Mobile query updated via regex.")

# Add Blue Location Pin Marker CSS if not present
pin_css = """
/* ==========================================================================
   BLUE LOCATION PIN MARKER (SELECTED LOCATION COORDINATES)
   ========================================================================== */
.gis-selected-location-pin-wrapper {
    background: transparent !important;
    border: none !important;
    pointer-events: none !important; /* Never block map clicks, parcels, or drawing */
}

.gis-selected-location-pin {
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    pointer-events: none;
    transform-origin: bottom center;
    animation: gisPinDrop 0.25s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes gisPinDrop {
    0% {
        opacity: 0;
        transform: translateY(-16px) scale(0.85);
    }
    60% {
        opacity: 1;
        transform: translateY(2px) scale(1.04);
    }
    100% {
        opacity: 1;
        transform: translateY(0) scale(1);
    }
}

.gis-pin-coords-badge {
    position: absolute;
    bottom: 42px;
    background: rgba(15, 23, 42, 0.90);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    color: #ffffff;
    font-size: 10px;
    font-weight: 600;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", monospace;
    letter-spacing: 0.1px;
    padding: 3px 8px;
    border-radius: 6px;
    border: 1px solid rgba(255, 255, 255, 0.25);
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.25);
    white-space: nowrap;
    pointer-events: none;
    user-select: none;
    display: flex;
    align-items: center;
    gap: 4px;
}

.gis-pin-badge-icon {
    color: #60a5fa;
    font-size: 9px;
}
"""

if ".gis-selected-location-pin-wrapper" not in css_norm:
    css_norm += pin_css
    print("1.3 Blue Location Pin CSS appended!")

with open(css_path, "w", encoding="utf-8") as f:
    f.write(css_norm)
print("Saved style.css successfully!")


# -----------------------------------------------------------------------------
# 2. Update static/js/app.js
# -----------------------------------------------------------------------------
js_path = os.path.join(BASE_DIR, "static", "js", "app.js")
with open(js_path, "r", encoding="utf-8") as f:
    js = f.read()

js_norm = js.replace("\r\n", "\n")

# A. Insert Blue Location Pin Marker helper function
pin_marker_functions = """// ==============================================================================
// BLUE LOCATION PIN MARKER (SELECTED LOCATION COORDINATES)
// ==============================================================================
let selectedLocationMarker = null;

function updateSelectedLocationMarker(lat, lon, label = null) {
    if (typeof map === "undefined" || !map) return;
    const pLat = parseFloat(lat);
    const pLon = parseFloat(lon);
    if (isNaN(pLat) || isNaN(pLon)) return;

    const coordsShort = `${pLat.toFixed(5)}°N, ${pLon.toFixed(5)}°E`;
    const fullTitle = label ? `${label} (${coordsShort})` : `Selected Coordinates: ${coordsShort}`;

    const pinIcon = L.divIcon({
        className: 'gis-selected-location-pin-wrapper',
        html: `
            <div class="gis-selected-location-pin" title="${escapeHtml(fullTitle)}">
                <div class="gis-pin-coords-badge">
                    <span class="gis-pin-badge-icon"><i class="fa-solid fa-location-dot"></i></span>
                    <span class="gis-pin-badge-text">${escapeHtml(label ? label + ': ' : '')}${coordsShort}</span>
                </div>
                <svg width="30" height="40" viewBox="0 0 30 40" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <filter id="gis-pin-shadow" x="-30%" y="-20%" width="160%" height="150%">
                        <feDropShadow dx="0" dy="3" stdDeviation="2.5" flood-color="#0f172a" flood-opacity="0.38"/>
                    </filter>
                    <path d="M15 0C6.716 0 0 6.716 0 15c0 11.5 15 25 15 25s15-13.5 15-25C30 6.716 23.284 0 15 0z" fill="#2563eb" filter="url(#gis-pin-shadow)"/>
                    <path d="M15 1C7.268 1 1 7.268 1 15c0 10.8 14 23.5 14 23.5S29 25.8 29 15C29 7.268 22.732 1 15 1z" stroke="#ffffff" stroke-width="1.5" stroke-opacity="0.85"/>
                    <circle cx="15" cy="14" r="5.5" fill="#ffffff"/>
                    <circle cx="15" cy="14" r="3" fill="#1d4ed8"/>
                </svg>
            </div>
        `,
        iconSize: [30, 40],
        iconAnchor: [15, 40],
        popupAnchor: [0, -40]
    });

    if (selectedLocationMarker) {
        selectedLocationMarker.setLatLng([pLat, pLon]);
        selectedLocationMarker.setIcon(pinIcon);
    } else {
        selectedLocationMarker = L.marker([pLat, pLon], {
            icon: pinIcon,
            zIndexOffset: 1250,
            interactive: false // Click through to map/parcels/measurement
        }).addTo(map);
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
}

// Dynamically position measurement HUD directly above bottom-center measurement toolbar
function positionMeasureHudAboveToolbar(panelId) {
    const hud = document.getElementById(panelId);
    if (!hud) return;
    const toolbar = document.querySelector(".map-bottom-center-toolbar");
    if (toolbar) {
        const tbRect = toolbar.getBoundingClientRect();
        const mapViewport = document.querySelector(".map-viewport") || document.getElementById("map") || document.body;
        const mvRect = mapViewport.getBoundingClientRect();
        const tbOffsetFromBottom = mvRect.bottom - tbRect.top;
        if (tbOffsetFromBottom > 0) {
            const gap = 10;
            hud.style.bottom = `${Math.round(tbOffsetFromBottom + gap)}px`;
            hud.style.top = "auto";
            return;
        }
    }
    // Responsive fallbacks based on viewport width
    if (window.innerWidth <= 480) {
        hud.style.bottom = "64px";
    } else if (window.innerWidth <= 768) {
        hud.style.bottom = "74px";
    } else {
        hud.style.bottom = "78px";
    }
    hud.style.top = "auto";
}

window.addEventListener("resize", () => {
    if (activeMeasureTool === 'length') positionMeasureHudAboveToolbar("gis-measure-length-panel");
    else if (activeMeasureTool === 'area') positionMeasureHudAboveToolbar("gis-measure-area-panel");
    else if (activeMeasureTool === 'draw') positionMeasureHudAboveToolbar("gis-draw-poly-panel");
});
"""

if "function updateSelectedLocationMarker" not in js_norm:
    # Insert before initMap
    idx_init = js_norm.find("function initMap()")
    if idx_init != -1:
        js_norm = js_norm[:idx_init] + pin_marker_functions + "\n\n" + js_norm[idx_init:]
        print("2.1 Inserted updateSelectedLocationMarker & positionMeasureHudAboveToolbar before initMap!")
    else:
        print("2.1 WARNING: initMap not found!")

# B. Update map click listener in initMap()
old_map_click = """    map.on("click", (e) => {
        if (activeMeasureTool) return; // Do not inspect plot when measuring or drawing polygons
        if (map) map.closePopup();
        if (e && e.latlng) {
            identifyAndInspectPlot(e.latlng.lat, e.latlng.lng);
        }
    });"""

new_map_click = """    map.on("click", (e) => {
        if (activeMeasureTool) return; // Do not inspect plot when measuring or drawing polygons
        if (map) map.closePopup();
        if (e && e.latlng) {
            updateSelectedLocationMarker(e.latlng.lat, e.latlng.lng);
            identifyAndInspectPlot(e.latlng.lat, e.latlng.lng);
        }
    });"""

if old_map_click in js_norm:
    js_norm = js_norm.replace(old_map_click, new_map_click)
    print("2.2 Updated map.on('click') in initMap!")
else:
    print("2.2 Warning: old_map_click not found directly.")

# C. Update identifyAndInspectPlot to call updateSelectedLocationMarker(lat, lon)
old_identify_start = """function identifyAndInspectPlot(lat, lon) {
    const panel = document.getElementById("inspector-panel");"""

new_identify_start = """function identifyAndInspectPlot(lat, lon) {
    updateSelectedLocationMarker(lat, lon);
    const panel = document.getElementById("inspector-panel");"""

if old_identify_start in js_norm:
    js_norm = js_norm.replace(old_identify_start, new_identify_start)
    print("2.3 Updated identifyAndInspectPlot to call updateSelectedLocationMarker!")
else:
    print("2.3 Warning: old_identify_start not found directly.")

# D. Update flyToLocation to call updateSelectedLocationMarker(lat, lon, name)
old_fly = """function flyToLocation(lat, lon, zoom, name) {
    map.flyTo([lat, lon], zoom, { duration: 1.2 });
    clearSearch();
    if (map) map.closePopup();

    const m = L.circleMarker([lat, lon], {
        radius: 8,
        color: '#2563eb',
        weight: 2.5,
        fillColor: '#60a5fa',
        fillOpacity: 0.6
    }).addTo(map);
    setTimeout(() => { if (map && map.hasLayer(m)) map.removeLayer(m); }, 7000);

    // Identify plot at target coordinates and update Feature & Site Inspector directly
    identifyAndInspectPlot(lat, lon);
}"""

new_fly = """function flyToLocation(lat, lon, zoom, name) {
    map.flyTo([lat, lon], zoom, { duration: 1.2 });
    clearSearch();
    if (map) map.closePopup();

    updateSelectedLocationMarker(lat, lon, name);

    // Identify plot at target coordinates and update Feature & Site Inspector directly
    identifyAndInspectPlot(lat, lon);
}"""

if old_fly in js_norm:
    js_norm = js_norm.replace(old_fly, new_fly)
    print("2.4 Updated flyToLocation to call updateSelectedLocationMarker!")
else:
    print("2.4 Warning: old_fly not found directly.")

# E. Update selectMapSearchResult
old_search_res = """    if (isVillage) {
        selectAndAnalyzeVillage(item.name, item.lat, item.lon);
    } else if (isPlot) {
        map.flyTo([item.lat, item.lon], 17, { duration: 1.0 });
        identifyAndInspectPlot(item.lat, item.lon);
    } else if (isCadastral) {
        map.flyTo([item.lat, item.lon], 17, { duration: 1.0 });
        identifyAndInspectPlot(item.lat, item.lon);
    } else if (item.type === "Geographic Coordinates") {
        flyToLocation(item.lat, item.lon, 15, item.name);
        evaluateAndInspect(item.lat, item.lon);
    } else {
        flyToLocation(item.lat, item.lon, 13, item.name);
        evaluateAndInspect(item.lat, item.lon);
    }"""

new_search_res = """    updateSelectedLocationMarker(item.lat, item.lon, item.display_name || item.name);
    if (isVillage) {
        selectAndAnalyzeVillage(item.name, item.lat, item.lon);
    } else if (isPlot) {
        map.flyTo([item.lat, item.lon], 17, { duration: 1.0 });
        identifyAndInspectPlot(item.lat, item.lon);
    } else if (isCadastral) {
        map.flyTo([item.lat, item.lon], 17, { duration: 1.0 });
        identifyAndInspectPlot(item.lat, item.lon);
    } else if (item.type === "Geographic Coordinates") {
        flyToLocation(item.lat, item.lon, 15, item.name);
        evaluateAndInspect(item.lat, item.lon);
    } else {
        flyToLocation(item.lat, item.lon, 13, item.name);
        evaluateAndInspect(item.lat, item.lon);
    }"""

if old_search_res in js_norm:
    js_norm = js_norm.replace(old_search_res, new_search_res)
    print("2.5 Updated selectMapSearchResult with updateSelectedLocationMarker!")
else:
    print("2.5 Warning: old_search_res not found directly.")

# F. Update selectAndAnalyzeVillage
old_v_zoom = """        // Zoom map to village boundary bounds
        if (anData.bbox) {
            map.fitBounds(anData.bbox, { padding: [45, 45], maxZoom: 14 });
        } else if (targetLat && targetLon) {
            map.flyTo([targetLat, targetLon], 13);
        }"""

new_v_zoom = """        // Place Blue Pin Marker at village centroid or searched location
        if (targetLat && targetLon) {
            updateSelectedLocationMarker(targetLat, targetLon, villageName);
        } else if (anData.centroid) {
            updateSelectedLocationMarker(anData.centroid[0], anData.centroid[1], villageName);
        } else if (anData.bbox) {
            updateSelectedLocationMarker((anData.bbox[0][0] + anData.bbox[1][0]) / 2, (anData.bbox[0][1] + anData.bbox[1][1]) / 2, villageName);
        }

        // Zoom map to village boundary bounds
        if (anData.bbox) {
            map.fitBounds(anData.bbox, { padding: [45, 45], maxZoom: 14 });
        } else if (targetLat && targetLon) {
            map.flyTo([targetLat, targetLon], 13);
        }"""

if old_v_zoom in js_norm:
    js_norm = js_norm.replace(old_v_zoom, new_v_zoom)
    print("2.6 Updated selectAndAnalyzeVillage with updateSelectedLocationMarker!")
else:
    print("2.6 Warning: old_v_zoom not found directly.")

# G. Update measurement tools to call positionMeasureHudAboveToolbar
old_len_panel = """    const panel = document.getElementById("gis-measure-length-panel");
    if (panel) panel.style.display = "block";"""
new_len_panel = """    const panel = document.getElementById("gis-measure-length-panel");
    if (panel) {
        panel.style.display = "block";
        positionMeasureHudAboveToolbar("gis-measure-length-panel");
    }"""

old_area_panel = """    const panel = document.getElementById("gis-measure-area-panel");
    if (panel) panel.style.display = "block";"""
new_area_panel = """    const panel = document.getElementById("gis-measure-area-panel");
    if (panel) {
        panel.style.display = "block";
        positionMeasureHudAboveToolbar("gis-measure-area-panel");
    }"""

old_draw_panel = """    const panel = document.getElementById("gis-draw-poly-panel");
    if (panel) panel.style.display = "block";"""
new_draw_panel = """    const panel = document.getElementById("gis-draw-poly-panel");
    if (panel) {
        panel.style.display = "block";
        positionMeasureHudAboveToolbar("gis-draw-poly-panel");
    }"""

if old_len_panel in js_norm:
    js_norm = js_norm.replace(old_len_panel, new_len_panel)
    print("2.7 Updated toggleMeasureLengthTool!")
if old_area_panel in js_norm:
    js_norm = js_norm.replace(old_area_panel, new_area_panel)
    print("2.8 Updated toggleMeasureAreaTool!")
if old_draw_panel in js_norm:
    js_norm = js_norm.replace(old_draw_panel, new_draw_panel)
    print("2.9 Updated toggleDrawPolygonTool!")

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_norm)
print("Saved app.js successfully!")


# -----------------------------------------------------------------------------
# 3. Bump cache buster in templates/index.html
# -----------------------------------------------------------------------------
html_path = os.path.join(BASE_DIR, "templates", "index.html")
with open(html_path, "r", encoding="utf-8") as f:
    html = f.read()

html = html.replace("?v=20261122_1515", "?v=20261122_1645")
with open(html_path, "w", encoding="utf-8") as f:
    f.write(html)
print("Updated cache buster in templates/index.html!")

print("\nALL CHANGES APPLIED SUCCESSFULLY!")
