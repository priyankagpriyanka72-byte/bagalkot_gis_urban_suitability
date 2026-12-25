# apply_compact_hud_changes.py
import re

# 1. Update templates/index.html
html_path = "templates/index.html"
with open(html_path, "r", encoding="utf-8") as f:
    html = f.read()

old_html_hud = """            <!-- GIS Measure Length Floating Panel -->
            <div class="gis-floating-hud" id="gis-measure-length-panel" style="display: none;">
                <div class="gis-hud-header">
                    <div class="gis-hud-title">
                        <i class="fa-solid fa-ruler-combined" style="color: #0284c7;"></i>
                        <span>Measure Length</span>
                    </div>
                    <button type="button" class="gis-hud-close" onclick="deactivateMeasureTools()">&times;</button>
                </div>
                <div class="gis-hud-body">
                    <div class="gis-metric-row">
                        <div class="gis-metric-card hero">
                            <span class="gis-metric-lbl">Total Measured Distance</span>
                            <span class="gis-metric-val big" id="gis-len-total-km">0.000 km</span>
                            <span class="gis-metric-sub" id="gis-len-total-m">0.00 metres</span>
                        </div>
                        <div class="gis-metric-card">
                            <span class="gis-metric-lbl">Waypoints</span>
                            <span class="gis-metric-val" id="gis-len-points-count">0</span>
                            <span class="gis-metric-sub" id="gis-len-segments-count">0 segments</span>
                        </div>
                    </div>
                    <div class="gis-hud-instruction" id="gis-len-instruction">
                        <i class="fa-solid fa-info-circle"></i> Click points on map to measure path distance. Click Finish when done.
                    </div>
                </div>
                <div class="gis-hud-actions">
                    <button type="button" class="gis-hud-btn primary" id="btn-finish-len" onclick="finishMeasureLength()">
                        <i class="fa-solid fa-check"></i> Finish
                    </button>
                    <button type="button" class="gis-hud-btn secondary" onclick="resetMeasureLength()">
                        <i class="fa-solid fa-rotate-left"></i> Clear
                    </button>
                    <button type="button" class="gis-hud-btn danger" onclick="deactivateMeasureTools()">
                        <i class="fa-solid fa-xmark"></i> Close
                    </button>
                </div>
            </div>

            <!-- GIS Measure Area Floating Panel -->
            <div class="gis-floating-hud" id="gis-measure-area-panel" style="display: none;">
                <div class="gis-hud-header">
                    <div class="gis-hud-title">
                        <i class="fa-solid fa-draw-polygon" style="color: #2563eb;"></i>
                        <span>Measure Area</span>
                    </div>
                    <button type="button" class="gis-hud-close" onclick="deactivateMeasureTools()">&times;</button>
                </div>
                <div class="gis-hud-body">
                    <div class="gis-metric-row">
                        <div class="gis-metric-card">
                            <span class="gis-metric-lbl">Area (Acres)</span>
                            <span class="gis-metric-val" id="gis-area-acres">0.00 ac</span>
                        </div>
                        <div class="gis-metric-card">
                            <span class="gis-metric-lbl">Area (Hectares)</span>
                            <span class="gis-metric-val" id="gis-area-hectares">0.00 ha</span>
                        </div>
                    </div>
                    <div class="gis-metric-row">
                        <div class="gis-metric-card">
                            <span class="gis-metric-lbl">Area (Square Metres)</span>
                            <span class="gis-metric-val" id="gis-area-sqm">0 m²</span>
                        </div>
                        <div class="gis-metric-card">
                            <span class="gis-metric-lbl">Perimeter</span>
                            <span class="gis-metric-val" id="gis-area-perimeter">0.00 m</span>
                        </div>
                    </div>
                    <div class="gis-hud-instruction" id="gis-area-instruction">
                        <i class="fa-solid fa-info-circle"></i> Click vertices on map to draw closed polygon. Click Finish to complete.
                    </div>
                </div>
                <div class="gis-hud-actions">
                    <button type="button" class="gis-hud-btn primary" id="btn-finish-area" onclick="finishMeasureArea()">
                        <i class="fa-solid fa-check"></i> Finish
                    </button>
                    <button type="button" class="gis-hud-btn secondary" onclick="resetMeasureArea()">
                        <i class="fa-solid fa-rotate-left"></i> Clear
                    </button>
                    <button type="button" class="gis-hud-btn danger" onclick="deactivateMeasureTools()">
                        <i class="fa-solid fa-xmark"></i> Close
                    </button>
                </div>
            </div>

            <!-- GIS Draw Custom Polygon Floating Panel -->
            <div class="gis-floating-hud" id="gis-draw-poly-panel" style="display: none;">
                <div class="gis-hud-header">
                    <div class="gis-hud-title">
                        <i class="fa-solid fa-pen-ruler" style="color: #7c3aed;"></i>
                        <span>Draw Polygon</span>
                    </div>
                    <button type="button" class="gis-hud-close" onclick="deactivateMeasureTools()">&times;</button>
                </div>
                <div class="gis-hud-body">
                    <div class="gis-metric-row">
                        <div class="gis-metric-card">
                            <span class="gis-metric-lbl">Polygon Extent</span>
                            <span class="gis-metric-val" id="gis-draw-acres">0.00 ac</span>
                            <span class="gis-metric-sub" id="gis-draw-sqm">0 m²</span>
                        </div>
                        <div class="gis-metric-card">
                            <span class="gis-metric-lbl">Vertices</span>
                            <span class="gis-metric-val" id="gis-draw-vertices">0</span>
                            <span class="gis-metric-sub" id="gis-draw-status">Drawing</span>
                        </div>
                    </div>
                    <div class="gis-hud-instruction" id="gis-draw-instruction">
                        <i class="fa-solid fa-info-circle"></i> Click map points to draw temporary polygon. Drag vertices to adjust boundary.
                    </div>
                </div>
                <div class="gis-hud-actions">
                    <button type="button" class="gis-hud-btn primary" id="btn-finish-draw" onclick="finishDrawPolygon()">
                        <i class="fa-solid fa-check"></i> Finish
                    </button>
                    <button type="button" class="gis-hud-btn secondary" onclick="resetDrawPolygon()">
                        <i class="fa-solid fa-rotate-left"></i> Clear
                    </button>
                    <button type="button" class="gis-hud-btn danger" onclick="deactivateMeasureTools()">
                        <i class="fa-solid fa-xmark"></i> Close
                    </button>
                </div>
            </div>"""

new_html_hud = """            <!-- GIS Measure Length Floating Panel (Compact Modern Glass HUD) -->
            <div class="gis-floating-hud" id="gis-measure-length-panel" style="display: none;">
                <div class="gis-hud-header">
                    <div class="gis-hud-title">
                        <i class="fa-solid fa-ruler-combined" style="color: #0284c7;"></i>
                        <span>Measure Length</span>
                    </div>
                    <button type="button" class="gis-hud-close" onclick="deactivateMeasureTools()" title="Close">&times;</button>
                </div>
                <div class="gis-hud-body">
                    <div class="gis-hud-stats-block">
                        <div class="gis-hud-primary-val">
                            <span class="gis-hud-big-num highlight" id="gis-len-total-km">0.000 km</span>
                            <span class="gis-hud-badge-tag"><span id="gis-len-points-count">0</span> pts</span>
                        </div>
                        <div class="gis-hud-sub-metrics">
                            <span><strong id="gis-len-total-m">0.00 metres</strong></span>
                            <span>&bull;</span>
                            <span id="gis-len-segments-count">0 segments</span>
                        </div>
                    </div>
                    <div class="gis-hud-instruction" id="gis-len-instruction">
                        <i class="fa-solid fa-info-circle"></i> Click map points to measure distance.
                    </div>
                </div>
                <div class="gis-hud-actions">
                    <button type="button" class="gis-hud-btn primary" id="btn-finish-len" onclick="finishMeasureLength()" title="Finish Measurement">
                        <i class="fa-solid fa-check"></i> Finish
                    </button>
                    <button type="button" class="gis-hud-btn secondary" onclick="resetMeasureLength()" title="Clear Points">
                        <i class="fa-solid fa-rotate-left"></i> Clear
                    </button>
                    <button type="button" class="gis-hud-btn danger" onclick="deactivateMeasureTools()" title="Close Tool">
                        <i class="fa-solid fa-xmark"></i> Close
                    </button>
                </div>
            </div>

            <!-- GIS Measure Area Floating Panel (Compact Modern Glass HUD) -->
            <div class="gis-floating-hud" id="gis-measure-area-panel" style="display: none;">
                <div class="gis-hud-header">
                    <div class="gis-hud-title">
                        <i class="fa-solid fa-draw-polygon" style="color: #2563eb;"></i>
                        <span>Measure Area</span>
                    </div>
                    <button type="button" class="gis-hud-close" onclick="deactivateMeasureTools()" title="Close">&times;</button>
                </div>
                <div class="gis-hud-body">
                    <div class="gis-hud-stats-block">
                        <div class="gis-hud-primary-val">
                            <span class="gis-hud-big-num area" id="gis-area-acres">0.00 ac</span>
                            <span class="gis-hud-badge-tag" id="gis-area-hectares">0.00 ha</span>
                        </div>
                        <div class="gis-hud-sub-metrics">
                            <span><strong id="gis-area-sqm">0 m²</strong></span>
                            <span>&bull;</span>
                            <span>Perimeter: <span id="gis-area-perimeter">0.00 m</span></span>
                        </div>
                    </div>
                    <div class="gis-hud-instruction" id="gis-area-instruction">
                        <i class="fa-solid fa-info-circle"></i> Click vertices on map to enclose area.
                    </div>
                </div>
                <div class="gis-hud-actions">
                    <button type="button" class="gis-hud-btn primary" id="btn-finish-area" onclick="finishMeasureArea()" title="Finish Area Calculation">
                        <i class="fa-solid fa-check"></i> Finish
                    </button>
                    <button type="button" class="gis-hud-btn secondary" onclick="resetMeasureArea()" title="Clear Vertices">
                        <i class="fa-solid fa-rotate-left"></i> Clear
                    </button>
                    <button type="button" class="gis-hud-btn danger" onclick="deactivateMeasureTools()" title="Close Tool">
                        <i class="fa-solid fa-xmark"></i> Close
                    </button>
                </div>
            </div>

            <!-- GIS Draw Custom Polygon Floating Panel (Compact Modern Glass HUD) -->
            <div class="gis-floating-hud" id="gis-draw-poly-panel" style="display: none;">
                <div class="gis-hud-header">
                    <div class="gis-hud-title">
                        <i class="fa-solid fa-pen-ruler" style="color: #7c3aed;"></i>
                        <span>Draw Polygon</span>
                    </div>
                    <button type="button" class="gis-hud-close" onclick="deactivateMeasureTools()" title="Close">&times;</button>
                </div>
                <div class="gis-hud-body">
                    <div class="gis-hud-stats-block">
                        <div class="gis-hud-primary-val">
                            <span class="gis-hud-big-num draw" id="gis-draw-acres">0.00 ac</span>
                            <span class="gis-hud-badge-tag"><span id="gis-draw-vertices">0</span> verts</span>
                        </div>
                        <div class="gis-hud-sub-metrics">
                            <span><strong id="gis-draw-sqm">0 m²</strong></span>
                            <span>&bull;</span>
                            <span>Perimeter: <span id="gis-draw-perimeter">0.00 m</span></span>
                            <span>&bull;</span>
                            <span id="gis-draw-status" style="font-weight:600; color:#7c3aed;">Drawing</span>
                        </div>
                    </div>
                    <div class="gis-hud-instruction" id="gis-draw-instruction">
                        <i class="fa-solid fa-info-circle"></i> Click map points to sketch polygon.
                    </div>
                </div>
                <div class="gis-hud-actions">
                    <button type="button" class="gis-hud-btn primary" id="btn-finish-draw" onclick="finishDrawPolygon()" title="Finish Drawing">
                        <i class="fa-solid fa-check"></i> Finish
                    </button>
                    <button type="button" class="gis-hud-btn secondary" onclick="resetDrawPolygon()" title="Clear Sketch">
                        <i class="fa-solid fa-rotate-left"></i> Clear
                    </button>
                    <button type="button" class="gis-hud-btn danger" onclick="deactivateMeasureTools()" title="Close Tool">
                        <i class="fa-solid fa-xmark"></i> Close
                    </button>
                </div>
            </div>"""

if old_html_hud in html:
    html = html.replace(old_html_hud, new_html_hud)
    print("1. HTML HUD replaced successfully!")
else:
    # Try normalized CRLF
    html_norm = html.replace("\r\n", "\n")
    old_norm = old_html_hud.replace("\r\n", "\n")
    if old_norm in html_norm:
        html = html_norm.replace(old_norm, new_html_hud)
        print("1. HTML HUD replaced with newline normalization!")
    else:
        print("1. HTML HUD pattern not found!")

# Bump cache buster in index.html
html = html.replace("?v=20261122_1310", "?v=20261122_1515")

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html)


# 2. Update static/css/style.css
css_path = "static/css/style.css"
with open(css_path, "r", encoding="utf-8") as f:
    css = f.read()

old_css_hud_start = "/* ==========================================================================\n   GIS MEASUREMENT & DRAWING FLOATING HUD (APPLE LIQUID GLASS)\n   ========================================================================== */"
old_css_hud_end = "/* ==========================================================================\n   FEATURE & SITE INSPECTOR: PLOT MASTER PROPERTY CARD & OWNERSHIP DISCLOSURE"

new_css_hud = """/* ==========================================================================
   COMPACT FLOATING MEASUREMENT & DRAWING HUD (MODERN GLASS STYLE)
   ========================================================================== */
.gis-floating-hud {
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
}

.gis-hud-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 7px 12px;
    background: rgba(248, 250, 252, 0.95);
    border-bottom: 1px solid rgba(226, 232, 240, 0.85);
}

.gis-hud-title {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 11.5px;
    font-weight: 700;
    color: #0f172a;
    letter-spacing: 0.2px;
}

.gis-hud-close {
    background: transparent;
    border: none;
    font-size: 16px;
    line-height: 1;
    color: #94a3b8;
    cursor: pointer;
    padding: 2px 5px;
    border-radius: 4px;
    transition: all 0.15s ease;
}

.gis-hud-close:hover {
    color: #e11d48;
    background: rgba(225, 29, 72, 0.1);
}

.gis-hud-body {
    padding: 8px 12px;
}

.gis-hud-stats-block {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 6px 10px;
    margin-bottom: 5px;
}

.gis-hud-primary-val {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 6px;
}

.gis-hud-big-num {
    font-size: 15px;
    font-weight: 700;
    color: #0f172a;
    letter-spacing: -0.2px;
}

.gis-hud-big-num.highlight {
    color: #0284c7;
}

.gis-hud-big-num.area {
    color: #2563eb;
}

.gis-hud-big-num.draw {
    color: #7c3aed;
}

.gis-hud-badge-tag {
    font-size: 10px;
    font-weight: 600;
    color: #64748b;
    background: #e2e8f0;
    padding: 1px 6px;
    border-radius: 4px;
}

.gis-hud-sub-metrics {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 4px 8px;
    font-size: 10.5px;
    color: #475569;
    margin-top: 4px;
    padding-top: 4px;
    border-top: 1px dashed #e2e8f0;
}

.gis-hud-sub-metrics strong {
    color: #0f172a;
}

.gis-hud-instruction {
    font-size: 10px;
    color: #64748b;
    line-height: 1.35;
    display: flex;
    align-items: center;
    gap: 5px;
    margin-top: 4px;
}

.gis-hud-instruction i {
    font-size: 10.5px;
    color: #2563eb;
    flex-shrink: 0;
}

.gis-hud-actions {
    display: flex;
    gap: 5px;
    padding: 6px 12px 8px 12px;
    background: rgba(248, 250, 252, 0.8);
    border-top: 1px solid rgba(226, 232, 240, 0.85);
}

.gis-hud-btn {
    flex: 1;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 4px;
    height: 27px;
    border-radius: 6px;
    font-size: 10.5px;
    font-weight: 600;
    border: 1px solid transparent;
    cursor: pointer;
    transition: all 0.15s ease;
}

.gis-hud-btn.primary {
    background: #2563eb;
    color: #ffffff;
    box-shadow: 0 1px 3px rgba(37, 99, 235, 0.25);
}

.gis-hud-btn.primary:hover {
    background: #1d4ed8;
}

.gis-hud-btn.secondary {
    background: #ffffff;
    color: #334155;
    border-color: #cbd5e1;
}

.gis-hud-btn.secondary:hover {
    background: #f1f5f9;
}

.gis-hud-btn.danger {
    background: #ffffff;
    color: #dc2626;
    border-color: #fecdd3;
}

.gis-hud-btn.danger:hover {
    background: #fff1f2;
}

"""

norm_css = css.replace("\r\n", "\n")
idx_start = norm_css.find("/* ==========================================================================\n   GIS MEASUREMENT & DRAWING FLOATING HUD")
idx_end = norm_css.find("/* ==========================================================================\n   FEATURE & SITE INSPECTOR: PLOT MASTER PROPERTY CARD")

if idx_start != -1 and idx_end != -1:
    norm_css = norm_css[:idx_start] + new_css_hud + norm_css[idx_end:]
    print("2. CSS HUD replaced successfully!")
else:
    print(f"2. CSS HUD indices not found! idx_start={idx_start}, idx_end={idx_end}")

# Also update the mobile media query around line 5590
old_mob_hud = """.gis-floating-hud {
        bottom: 64px;
        width: calc(100vw - 24px);
    }"""
new_mob_hud = """.gis-floating-hud {
        top: 68px;
        bottom: auto;
        width: calc(100vw - 20px);
        max-width: 320px;
    }"""

if old_mob_hud in norm_css:
    norm_css = norm_css.replace(old_mob_hud, new_mob_hud)
    print("3. Mobile media query for HUD updated!")
else:
    print("3. Mobile media query not matched directly, checking whitespace...")
    norm_css = re.sub(
        r'\.gis-floating-hud\s*\{\s*bottom:\s*64px;\s*width:\s*calc\(100vw\s*-\s*24px\);\s*\}',
        """.gis-floating-hud {
        top: 68px;
        bottom: auto;
        width: calc(100vw - 20px);
        max-width: 320px;
    }""",
        norm_css
    )
    print("3. Mobile media query replaced via regex!")

with open(css_path, "w", encoding="utf-8") as f:
    f.write(norm_css)


# 3. Update static/js/app.js to support #gis-draw-perimeter and shorten instructions
js_path = "static/js/app.js"
with open(js_path, "r", encoding="utf-8") as f:
    js = f.read()

# updateDrawPolyMetrics update
old_update_draw = """function updateDrawPolyMetrics() {
    const metrics = calculatePolygonGeodesicMetrics(drawPolyPoints);
    const sqmEl = document.getElementById("gis-draw-sqm");
    const acEl = document.getElementById("gis-draw-acres");
    const vertEl = document.getElementById("gis-draw-vertices");
    const statEl = document.getElementById("gis-draw-status");

    if (sqmEl) sqmEl.textContent = `${metrics.sqm.toLocaleString(undefined, { maximumFractionDigits: 1 })} m²`;
    if (acEl) acEl.textContent = `${metrics.acres.toFixed(2)} ac`;
    if (vertEl) vertEl.textContent = drawPolyPoints.length;
    if (statEl) statEl.textContent = drawPolyPoints.length >= 3 ? "Polygon" : "Drawing";
}"""

new_update_draw = """function updateDrawPolyMetrics() {
    const metrics = calculatePolygonGeodesicMetrics(drawPolyPoints);
    const sqmEl = document.getElementById("gis-draw-sqm");
    const acEl = document.getElementById("gis-draw-acres");
    const vertEl = document.getElementById("gis-draw-vertices");
    const statEl = document.getElementById("gis-draw-status");
    const perimEl = document.getElementById("gis-draw-perimeter");

    if (sqmEl) sqmEl.textContent = `${metrics.sqm.toLocaleString(undefined, { maximumFractionDigits: 1 })} m²`;
    if (acEl) acEl.textContent = `${metrics.acres.toFixed(2)} ac`;
    if (vertEl) vertEl.textContent = drawPolyPoints.length;
    if (statEl) statEl.textContent = drawPolyPoints.length >= 3 ? "Polygon" : "Drawing";
    if (perimEl) perimEl.textContent = `${metrics.perimeter_m.toFixed(1)} m`;
}"""

# finishDrawPolygon update
old_finish_draw = """function finishDrawPolygon() {
    if (drawPolyPoints.length < 3) {
        alert("Please place at least 3 vertices on the map to define a polygon.");
        return;
    }
    map.off("click", onDrawPolyMapClick);
    map.getContainer().style.cursor = "";
    if (drawPolyLayer) {
        drawPolyLayer.setStyle({ fillOpacity: 0.38 });
    }
    const statEl = document.getElementById("gis-draw-status");
    const inst = document.getElementById("gis-draw-instruction");
    if (statEl) statEl.textContent = "Finished";
    if (inst) inst.innerHTML = `<i class="fa-solid fa-circle-check" style="color:#059669;"></i> Polygon geometry sketched. Drag vertices to fine-tune.`;
}"""

new_finish_draw = """function finishDrawPolygon() {
    if (drawPolyPoints.length < 3) {
        alert("Please place at least 3 vertices on the map to define a polygon.");
        return;
    }
    map.off("click", onDrawPolyMapClick);
    map.getContainer().style.cursor = "";
    if (drawPolyLayer) {
        drawPolyLayer.setStyle({ fillOpacity: 0.38 });
    }
    const statEl = document.getElementById("gis-draw-status");
    const inst = document.getElementById("gis-draw-instruction");
    const perimEl = document.getElementById("gis-draw-perimeter");
    const metrics = calculatePolygonGeodesicMetrics(drawPolyPoints);
    if (perimEl) perimEl.textContent = `${metrics.perimeter_m.toFixed(1)} m`;
    if (statEl) statEl.textContent = "Finished";
    if (inst) inst.innerHTML = `<i class="fa-solid fa-circle-check" style="color:#059669;"></i> Polygon finished. Drag points to adjust.`;
}"""

# resetDrawPolygon update
old_reset_draw = """    if (sqmEl) sqmEl.textContent = "0 m²";
    if (acEl) acEl.textContent = "0.00 ac";
    if (vertEl) vertEl.textContent = "0";
    if (statEl) statEl.textContent = "Drawing";
    if (inst) inst.innerHTML = `<i class="fa-solid fa-info-circle"></i> Click map points to draw temporary polygon. Drag vertices to adjust boundary.`;"""

new_reset_draw = """    const perimEl = document.getElementById("gis-draw-perimeter");
    if (sqmEl) sqmEl.textContent = "0 m²";
    if (acEl) acEl.textContent = "0.00 ac";
    if (vertEl) vertEl.textContent = "0";
    if (statEl) statEl.textContent = "Drawing";
    if (perimEl) perimEl.textContent = "0.00 m";
    if (inst) inst.innerHTML = `<i class="fa-solid fa-info-circle"></i> Click map points to sketch polygon.`;"""

# Shorten finish instructions in length & area
old_finish_len = """    const inst = document.getElementById("gis-len-instruction");
    if (inst) {
        inst.innerHTML = `<i class="fa-solid fa-circle-check" style="color:#059669;"></i> Measurement complete. Total distance displayed above.`;
    }"""
new_finish_len = """    const inst = document.getElementById("gis-len-instruction");
    if (inst) {
        inst.innerHTML = `<i class="fa-solid fa-circle-check" style="color:#059669;"></i> Length measurement complete.`;
    }"""

old_finish_area = """    const inst = document.getElementById("gis-area-instruction");
    if (inst) {
        inst.innerHTML = `<i class="fa-solid fa-circle-check" style="color:#059669;"></i> Area calculation complete. Final metrics displayed above.`;
    }"""
new_finish_area = """    const inst = document.getElementById("gis-area-instruction");
    if (inst) {
        inst.innerHTML = `<i class="fa-solid fa-circle-check" style="color:#059669;"></i> Area measurement complete.`;
    }"""

js_norm = js.replace("\r\n", "\n")
js_norm = js_norm.replace(old_update_draw.replace("\r\n", "\n"), new_update_draw)
js_norm = js_norm.replace(old_finish_draw.replace("\r\n", "\n"), new_finish_draw)
js_norm = js_norm.replace(old_reset_draw.replace("\r\n", "\n"), new_reset_draw)
js_norm = js_norm.replace(old_finish_len.replace("\r\n", "\n"), new_finish_len)
js_norm = js_norm.replace(old_finish_area.replace("\r\n", "\n"), new_finish_area)

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_norm)

print("4. JS updates applied successfully!")
print("ALL COMPACT MEASUREMENT HUD CHANGES APPLIED!")
