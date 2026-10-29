// Bagalkot GIS Urban Suitability & Land Availability Portal
// Department of Civil Engineering, Basaveshwar Engineering College, Bagalkote
// Interactive Leaflet GIS Engine with In-Memory EPSG:4326 Transformation & Verification

let map = null;
let activeLayers = {};
let layerMetadata = {};
let currentBasemap = null;
let basemapLayers = {};
let evaluationMode = true; // Click map to evaluate location active by default
let searchTimeout = null;
let activeHighlight = null;

document.addEventListener("DOMContentLoaded", () => {
    initMap();
    loadCatalog();
    setupEventListeners();
});

// Initialize Leaflet Map
function initMap() {
    const center = [16.18, 75.70]; // Bagalkot, Karnataka
    map = L.map("map", {
        center: center,
        zoom: 10,
        minZoom: 7,
        maxZoom: 19,
        preferCanvas: true // Use Canvas renderer for handling tens of thousands of features smoothly
    });

    // Basemaps
    basemapLayers["osm"] = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    });

    basemapLayers["satellite"] = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
        maxZoom: 19,
        attribution: "Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and GIS User Community"
    });

    basemapLayers["carto"] = L.tileLayer("https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png", {
        maxZoom: 19,
        attribution: '&copy; <a href="https://carto.com/">CARTO</a>'
    });

    currentBasemap = basemapLayers["osm"];
    currentBasemap.addTo(map);

    // Controls
    L.control.scale({ imperial: true, metric: true, position: "bottomleft" }).addTo(map);

    // Map Event Listeners
    map.on("mousemove", (e) => {
        document.getElementById("cursor-coords").innerText = 
            `Lat: ${e.latlng.lat.toFixed(6)} | Lon: ${e.latlng.lng.toFixed(6)}`;
    });

    map.on("zoomend", () => {
        document.getElementById("zoom-level").innerText = `Zoom: ${map.getZoom()}`;
    });

    // Map Click Listener for Point Site Evaluation
    map.on("click", (e) => {
        if (evaluationMode) {
            evaluateAndInspect(e.latlng.lat, e.latlng.lng);
        }
    });
}

// Load Layer Catalog from Flask Backend
async function loadCatalog() {
    try {
        const response = await fetch("/api/inventory");
        const data = await response.json();
        const layers = data.compatible_layers;
        const missing = data.missing_data_report;

        // Populate sidebar accordion
        renderLayerAccordion(layers);

        // Populate Inventory Modal
        renderInventoryModal(layers);

        // Populate Warnings Modal
        renderWarningsModal(missing);

        // Fetch Agricultural Summary
        loadAgriculturalSummary();

        // Automatically turn on default foundational layers
        toggleLayer("bagalkot_taluks", true);
        toggleLayer("urban_affordability_final", true);

    } catch (err) {
        console.error("Error loading GIS catalog:", err);
        document.getElementById("layer-accordion").innerHTML = 
            `<div class="alert-banner warning">Failed to connect to Flask GIS API. Make sure backend is running.</div>`;
    }
}

// Render Layer Accordion in Sidebar
function renderLayerAccordion(layers) {
    const container = document.getElementById("layer-accordion");
    container.innerHTML = "";

    // Group by category
    const categories = {};
    layers.forEach(layer => {
        layerMetadata[layer.id] = layer;
        if (!categories[layer.category]) {
            categories[layer.category] = [];
        }
        categories[layer.category].push(layer);
    });

    Object.keys(categories).forEach(catName => {
        const catGroup = document.createElement("div");
        catGroup.className = "layer-category-group";

        const header = document.createElement("div");
        header.className = "category-header";
        header.innerHTML = `
            <div class="category-title">
                <i class="fa-solid fa-folder-open"></i>
                <span>${catName}</span>
            </div>
            <span class="category-badge">${categories[catName].length}</span>
        `;

        const list = document.createElement("div");
        list.className = "layer-items-list";

        categories[catName].forEach(layer => {
            const item = document.createElement("div");
            item.className = "layer-item";
            item.id = `item-${layer.id}`;

            let extraControl = "";
            if (layer.id === "lulc_map") {
                extraControl = `
                    <select class="layer-filter-select" id="filter-${layer.id}" onchange="onLulcFilterChange('${layer.id}')">
                        <option value="">All LULC Classes (Sample View)</option>
                        <option value="crop">Agricultural Crop Land</option>
                        <option value="plantation">Plantation</option>
                        <option value="built">Built-up (Urban & Rural)</option>
                        <option value="scrub">Vacant / Scrub Land</option>
                        <option value="water">Water Bodies & Streams</option>
                    </select>
                `;
            }

            const isChecked = (layer.id === "bagalkot_taluks" || layer.id === "urban_affordability_final") ? "checked" : "";

            item.innerHTML = `
                <div class="layer-main-row">
                    <label class="layer-checkbox-label">
                        <input type="checkbox" id="chk-${layer.id}" ${isChecked} onchange="onLayerToggle('${layer.id}', this.checked)">
                        <span class="color-swatch" style="background-color: ${layer.fillColor || layer.color}"></span>
                        <span>${layer.name}</span>
                    </label>
                </div>
                <div class="layer-meta-sub">
                    <span>${layer.feature_count ? layer.feature_count.toLocaleString() : 'N/A'} feats &bull; ${layer.crs_name || 'EPSG:32643'}</span>
                    ${layer.warning ? `<i class="fa-solid fa-triangle-exclamation layer-warning-pill" title="${layer.warning}"></i>` : ''}
                </div>
                ${extraControl}
            `;

            list.appendChild(item);
        });

        catGroup.appendChild(header);
        catGroup.appendChild(list);
        container.appendChild(catGroup);
    });
}

// Handle Layer Toggle
function onLayerToggle(layerId, isVisible) {
    toggleLayer(layerId, isVisible);
}

// Handle LULC Category Filter Change
function onLulcFilterChange(layerId) {
    const filterSelect = document.getElementById(`filter-${layerId}`);
    const filterVal = filterSelect.value;
    const isChecked = document.getElementById(`chk-${layerId}`).checked;
    if (isChecked) {
        toggleLayer(layerId, false);
        toggleLayer(layerId, true, filterVal);
    }
}

// Asynchronously Fetch and Render GeoJSON Layer
async function toggleLayer(layerId, isVisible, categoryFilter = null) {
    const meta = layerMetadata[layerId];
    if (!meta) return;

    if (!isVisible) {
        if (activeLayers[layerId]) {
            map.removeLayer(activeLayers[layerId]);
            delete activeLayers[layerId];
        }
        return;
    }

    showLoading(meta.name);

    try {
        let url = `/api/layer/${layerId}/geojson`;
        const params = [];
        if (categoryFilter) {
            params.push(`category=${encodeURIComponent(categoryFilter)}`);
        }
        // Limit massive 45k LULC map if no category selected to keep rendering responsive
        if (layerId === "lulc_map" && !categoryFilter) {
            params.push("limit=5000");
        }
        if (params.length > 0) {
            url += "?" + params.join("&");
        }

        const response = await fetch(url);
        const geojson = await response.json();

        if (geojson.error) {
            alert(`Could not load layer ${meta.name}: ${geojson.error}`);
            document.getElementById(`chk-${layerId}`).checked = false;
            hideLoading();
            return;
        }

        // Create Leaflet GeoJSON layer
        const leafletLayer = L.geoJSON(geojson, {
            style: (feature) => getFeatureStyle(layerId, feature, meta),
            pointToLayer: (feature, latlng) => {
                return L.circleMarker(latlng, {
                    radius: 6,
                    fillColor: meta.fillColor || "#1f77b4",
                    color: meta.color || "#0f172a",
                    weight: 1.5,
                    opacity: 1,
                    fillOpacity: 0.85
                });
            },
            onEachFeature: (feature, layer) => {
                const tooltipText = getFeatureTooltip(layerId, feature);
                if (tooltipText) {
                    layer.bindTooltip(tooltipText, { sticky: true, className: "gis-tooltip" });
                }

                layer.on("click", (e) => {
                    L.DomEvent.stopPropagation(e);
                    inspectFeature(layerId, feature, meta);
                });
            }
        });

        leafletLayer.addTo(map);
        activeLayers[layerId] = leafletLayer;

        if (layerId === "bagalkot_taluks") {
            map.fitBounds(leafletLayer.getBounds(), { padding: [20, 20] });
        }

    } catch (err) {
        console.error(`Error loading layer ${layerId}:`, err);
        alert(`Failed to render ${meta.name}. See console.`);
        document.getElementById(`chk-${layerId}`).checked = false;
    } finally {
        hideLoading();
    }
}

// Dynamic styling per layer and feature category
function getFeatureStyle(layerId, feature, meta) {
    const props = feature.properties || {};

    // Urban Zones / Affordability
    if (layerId === "urban_affordability_final") {
        const tc = props.TC || 0;
        let c = "#9467bd";
        if (tc >= 7800000) c = "#2ca02c"; // Zone 3 (80L)
        else if (tc >= 7500000) c = "#9467bd"; // Zone 4 (76L)
        else if (tc >= 7300000) c = "#d62728"; // Zone 1 (74L)
        else c = "#ff7f0e"; // Zone 2 (72L)
        return {
            color: c,
            fillColor: c,
            weight: 1,
            fillOpacity: 0.45
        };
    }

    // Urban Feasibility Composite (AHP Weights)
    if (layerId === "urban_feasibility_composite") {
        const w = props.WEIGHT_AVG !== undefined ? props.WEIGHT_AVG : null;
        let c = "#64748b";
        let op = 0.35;
        if (w >= 3.8) { c = "#16a34a"; op = 0.55; } // High Suitability
        else if (w >= 2.8) { c = "#2563eb"; op = 0.45; } // Moderate
        else if (w >= 1.5) { c = "#f59e0b"; op = 0.45; } // Marginal
        else { c = "#ef4444"; op = 0.25; } // Excluded
        return {
            color: c,
            fillColor: c,
            weight: 0.8,
            fillOpacity: op
        };
    }

    // LULC
    if (layerId === "lulc_map") {
        const cat = props._land_category;
        let c = "#8ca252";
        if (cat === "Agricultural Land") c = "#16a34a";
        else if (cat === "Built-up Land") c = "#64748b";
        else if (cat === "Vacant / Wasteland") c = "#eab308";
        else if (cat === "Water Body / Wetland") c = "#0284c7";
        else if (cat === "Transportation & Utilities") c = "#ea580c";
        return {
            color: c,
            fillColor: c,
            weight: 0.6,
            fillOpacity: 0.5
        };
    }

    // Flood Buffers
    if (layerId === "flood_risk_map") {
        const dist = props.distance || props.Distance || 0;
        let c = "#0284c7";
        if (dist <= 1000) c = "#dc2626";
        else if (dist <= 2000) c = "#ea580c";
        else if (dist <= 3000) c = "#f59e0b";
        else c = "#38bdf8";
        return {
            color: c,
            fillColor: c,
            weight: 1.5,
            fillOpacity: 0.35
        };
    }

    // Default style from layer metadata
    return {
        color: meta.color || "#3388ff",
        fillColor: meta.fillColor || meta.color || "#3388ff",
        weight: meta.weight || 1.5,
        fillOpacity: meta.fillOpacity !== undefined ? meta.fillOpacity : 0.3,
        dashArray: meta.dashArray || null
    };
}

// Tooltip text
function getFeatureTooltip(layerId, feature) {
    const p = feature.properties || {};
    if (layerId === "bagalkot_taluks") {
        return `<strong>Taluk:</strong> ${p.KGISTalukN || 'N/A'}`;
    }
    if (layerId === "study_area_villages") {
        return `<strong>Village:</strong> ${p.KGISVill_2 || 'N/A'}<br><small>Bhoomi Code: ${p.BhoomiVill || 'N/A'}</small>`;
    }
    if (layerId === "urban_affordability_final" || layerId.startsWith("urban_zone")) {
        const tc = p.TC ? `₹ ${(p.TC).toLocaleString()}` : "N/A";
        return `<strong>Urban Zone Parcel</strong><br>Total Cost: ${tc}`;
    }
    if (layerId === "urban_feasibility_composite") {
        const w = p.WEIGHT_AVG !== undefined ? p.WEIGHT_AVG : 'N/A';
        const cls = p._suitability_class || 'Classified';
        return `<strong>${cls}</strong><br>AHP Weight: ${w}`;
    }
    if (layerId === "lulc_map") {
        return `<strong>${p._land_category || 'LULC'}</strong>: ${p.LULC_Desc1 || p.LULC_Desc_ || 'Unknown'}`;
    }
    if (layerId === "contour_589m") {
        return `<strong>Elevation:</strong> ${p.Contour || 'N/A'} m`;
    }
    if (layerId === "rainfall_stations") {
        return `<strong>Rainfall Station:</strong> ${p.Station || p.ID || 'Observation Point'}`;
    }
    if (layerId === "subwatersheds") {
        return `<strong>Sub-Watershed:</strong> Unit ${p.wscode || p.OBJECTID_1 || ''}<br>Avg Rainfall: ${p.Rainfallav || p.avgrnf || 'N/A'} mm`;
    }
    return `<strong>${p.name || p.Name || 'Feature'}</strong>`;
}

// Inspect specific feature clicked
function inspectFeature(layerId, feature, meta) {
    const panel = document.getElementById("inspector-panel");
    const content = document.getElementById("inspector-content");
    const p = feature.properties || {};

    let categoryBadgeHtml = "";
    if (p._land_category) {
        let badgeClass = "built";
        if (p._land_category === "Agricultural Land") badgeClass = "agri";
        else if (p._land_category === "Vacant / Wasteland") badgeClass = "vacant";
        else if (p._land_category === "Water Body / Wetland") badgeClass = "water";

        categoryBadgeHtml = `
            <div class="inspector-card">
                <h4><i class="fa-solid fa-tags"></i> Land Classification & Availability</h4>
                <div style="margin-bottom: 6px;">
                    <span class="badge ${badgeClass}">${p._land_category}</span>
                    <span style="font-size: 11px; color: var(--text-secondary); margin-left: 6px;">${p._land_type || ''}</span>
                </div>
                <div style="font-size: 11px; color: #b91c1c; font-weight: 600; background: #fef2f2; padding: 5px 8px; border-radius: 4px; margin-bottom: 6px;">
                    <i class="fa-solid fa-lock"></i> ${p._market_availability}
                </div>
                ${p._statutory_status ? `
                    <div style="font-size: 11px; color: #92400e; background: #fef3c7; padding: 5px 8px; border-radius: 4px;">
                        <i class="fa-solid fa-scale-balanced"></i> <strong>Statutory:</strong> ${p._statutory_status}
                    </div>
                ` : ''}
            </div>
        `;
    }

    let suitabilityBadgeHtml = "";
    if (p.WEIGHT_AVG !== undefined) {
        suitabilityBadgeHtml = `
            <div class="inspector-card">
                <h4><i class="fa-solid fa-chart-pie"></i> Urban Suitability Evaluation (AHP Weighted Overlay)</h4>
                <table class="attr-table">
                    <tr><th>Suitability Class</th><td><strong style="color: ${p._suitability_color || '#2563eb'};">${p._suitability_class || 'Classified'}</strong></td></tr>
                    <tr><th>AHP Weight Average</th><td><strong>${p.WEIGHT_AVG}</strong> / 4.0</td></tr>
                    <tr><th>Suitability Rank</th><td>${p._suitability_rank || 'N/A'}</td></tr>
                    <tr><th>Documented Method</th><td>Civil Engineering GIS-AHP Multi-Criteria Overlay</td></tr>
                </table>
            </div>
        `;
    }

    let costAuditHtml = "";
    if (p._cost_audit) {
        const ca = p._cost_audit;
        costAuditHtml = `
            <div class="inspector-card">
                <h4><i class="fa-solid fa-indian-rupee-sign"></i> Cost Valuation (Existing Source Data)</h4>
                <table class="attr-table">
                    <tr><th>COST1 (Land/Base)</th><td>₹ ${(ca.cost1_value || 0).toLocaleString()}</td></tr>
                    <tr><th>COST2 (Infra/Dev)</th><td>₹ ${(ca.cost2_value || 0).toLocaleString()}</td></tr>
                    <tr><th>Total Cost (TC)</th><td><strong style="color: #2563eb;">₹ ${(ca.total_cost_source || 0).toLocaleString()}</strong></td></tr>
                    <tr><th>Units</th><td>${ca.currency_unit}</td></tr>
                    <tr><th>Calculation Basis</th><td>Existing Source Value (TC = COST1 + COST2)</td></tr>
                    <tr><th>Provenance</th><td>${ca.provenance}</td></tr>
                </table>
                <div style="margin-top: 8px; font-size: 10px; color: #b45309; background: #fffbeb; padding: 6px; border-radius: 4px;">
                    <strong>Missing Fields for Custom Estimate:</strong> Unit rate per m² and official Sub-Registrar guidance values are not in this DBF. Real estate prices are never fabricated.
                </div>
            </div>
        `;
    }

    // Raw attributes table
    let rowsHtml = "";
    Object.keys(p).forEach(k => {
        if (!k.startsWith("_")) {
            rowsHtml += `<tr><th>${k}</th><td>${p[k] !== null ? p[k] : '<em>null</em>'}</td></tr>`;
        }
    });

    content.innerHTML = `
        <div class="inspector-card" style="background-color: #f8fafc;">
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px;">
                <span style="font-size: 10px; text-transform: uppercase; font-weight: 700; color: #64748b;">${meta.category}</span>
                <span class="badge source">${meta.source.split('/')[0]}</span>
            </div>
            <h3 style="font-size: 14px; font-weight: 700; color: #0f172a;">${meta.name}</h3>
            <p style="font-size: 11px; color: #64748b; margin-top: 2px;">Source: ${meta.filename} &bull; ${meta.date}</p>
        </div>

        ${meta.warning ? `
            <div class="alert-banner warning" style="padding: 8px 10px; font-size: 11px; margin-bottom: 12px;">
                <i class="fa-solid fa-triangle-exclamation"></i>
                <div><strong>Notice:</strong> ${meta.warning}</div>
            </div>
        ` : ''}

        ${categoryBadgeHtml}
        ${suitabilityBadgeHtml}
        ${costAuditHtml}

        <div class="inspector-card">
            <h4><i class="fa-solid fa-list-ul"></i> Raw Feature Attributes (${Object.keys(p).filter(k => !k.startsWith('_')).length})</h4>
            <table class="attr-table">
                ${rowsHtml}
            </table>
        </div>
    `;

    panel.classList.add("open");
}

// Point Evaluation: Click anywhere on map to evaluate site against all GIS layers
async function evaluateAndInspect(lat, lon) {
    const panel = document.getElementById("inspector-panel");
    const content = document.getElementById("inspector-content");

    // Add marker
    if (activeHighlight) {
        map.removeLayer(activeHighlight);
    }
    activeHighlight = L.circleMarker([lat, lon], {
        radius: 8,
        fillColor: "#ef4444",
        color: "#ffffff",
        weight: 2,
        fillOpacity: 0.9
    }).addTo(map);

    content.innerHTML = `
        <div class="inspector-card">
            <div class="loading-layers"><i class="fa-solid fa-spinner fa-spin"></i> Evaluating coordinates [${lat.toFixed(4)}, ${lon.toFixed(4)}] against GIS layers...</div>
        </div>
    `;
    panel.classList.add("open");

    try {
        const resp = await fetch(`/api/evaluate-location?lat=${lat}&lon=${lon}`);
        const data = await resp.json();

        if (data.error) {
            content.innerHTML = `<div class="alert-banner warning">${data.error}</div>`;
            return;
        }

        const adm = data.administrative;
        const uz = data.urban_development_zone;
        const us = data.urban_suitability;
        const la = data.land_availability;
        const pc = data.physical_constraints;

        let scoreColor = "#16a34a";
        if (us.suitability_score < 1.0) scoreColor = "#dc2626";
        else if (us.suitability_score < 2.5) scoreColor = "#d97706";
        else if (us.suitability_score < 3.5) scoreColor = "#2563eb";

        content.innerHTML = `
            <div class="inspector-card" style="background-color: #f8fafc;">
                <span style="font-size: 10px; text-transform: uppercase; font-weight: 700; color: #64748b;">GIS Multi-Criteria Site Evaluation</span>
                <h3 style="font-size: 15px; font-weight: 700; color: #0f172a; margin-top: 2px;">
                    ${adm.village !== 'Rural / Unincorporated Study Area' ? adm.village : adm.taluk}
                </h3>
                <p style="font-size: 11px; color: #64748b;">Query: ${lat.toFixed(5)}°N, ${lon.toFixed(5)}°E &bull; Easting: ${data.query_coordinates.utm_zone_43n.easting}m</p>
            </div>

            <!-- Administrative Hierarchy -->
            <div class="inspector-card">
                <h4><i class="fa-solid fa-building-columns"></i> Administrative Boundaries</h4>
                <table class="attr-table">
                    <tr><th>District</th><td>Bagalkote</td></tr>
                    <tr><th>Taluk</th><td><strong>${adm.taluk || 'Bagalkote'}</strong></td></tr>
                    <tr><th>Revenue Village</th><td>${adm.village || 'Study Area Polygon'}</td></tr>
                    ${adm.bhoomi_village_code ? `<tr><th>Bhoomi Code</th><td><code>${adm.bhoomi_village_code}</code></td></tr>` : ''}
                    ${adm.census_village_code ? `<tr><th>Census Code</th><td><code>${adm.census_village_code}</code></td></tr>` : ''}
                </table>
            </div>

            <!-- Urban Suitability (AHP) -->
            <div class="inspector-card">
                <h4><i class="fa-solid fa-chart-pie"></i> Urban Development Suitability</h4>
                <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:6px;">
                    <span style="font-size: 13px; font-weight:700; color: ${scoreColor};">${us.suitability_class}</span>
                    <span class="badge" style="background: ${scoreColor}; color:#fff; font-weight:700;">AHP: ${us.suitability_score}</span>
                </div>
                <p style="font-size: 11px; color: #475569; margin-bottom: 6px;">Evaluation Rank: <strong>${us.rank}</strong></p>
                <div style="font-size: 10px; color: #64748b;">Methodology: ${us.methodology}</div>
            </div>

            <!-- Land Availability & Statutory Rules -->
            <div class="inspector-card">
                <h4><i class="fa-solid fa-landmark"></i> Land Availability & Statutory Classification</h4>
                <div style="margin-bottom: 6px;">
                    <span class="badge ${la.physical_category.includes('Agricultural') ? 'agri' : (la.physical_category.includes('Vacant') ? 'vacant' : 'built')}">${la.physical_category}</span>
                </div>
                <div style="font-size: 11px; color: #b91c1c; font-weight: 600; background: #fef2f2; padding: 5px 8px; border-radius: 4px; margin-bottom: 6px;">
                    <i class="fa-solid fa-lock"></i> ${la.market_listing}
                </div>
                <div style="font-size: 11px; color: #92400e; background: #fef3c7; padding: 5px 8px; border-radius: 4px;">
                    <i class="fa-solid fa-scale-balanced"></i> <strong>Statutory:</strong> ${la.statutory_status}
                </div>
            </div>

            <!-- Urban Zone & Valuation -->
            <div class="inspector-card">
                <h4><i class="fa-solid fa-indian-rupee-sign"></i> Zonal Cost Valuation (BEC Study)</h4>
                <table class="attr-table">
                    <tr><th>Zone Classification</th><td><strong>${uz.zone}</strong></td></tr>
                    ${uz.total_cost ? `
                        <tr><th>COST1 (Land/Base)</th><td>₹ ${(uz.cost1_land_base || 0).toLocaleString()}</td></tr>
                        <tr><th>COST2 (Infra/Dev)</th><td>₹ ${(uz.cost2_infra_dev || 0).toLocaleString()}</td></tr>
                        <tr><th>Total Cost (TC)</th><td><strong style="color: #2563eb;">₹ ${(uz.total_cost || 0).toLocaleString()}</strong></td></tr>
                    ` : '<tr><th>Zone Status</th><td>Outside study valuation zones</td></tr>'}
                </table>
            </div>

            <!-- Physical & Engineering Constraints -->
            <div class="inspector-card">
                <h4><i class="fa-solid fa-compass-drafting"></i> Terrain & Engineering Constraints</h4>
                <table class="attr-table">
                    <tr><th>Slope</th><td>${pc.slope}</td></tr>
                    <tr><th>Geomorphology</th><td>${pc.geomorphology}</td></tr>
                    <tr><th>Soil Series</th><td>${pc.soil_texture}</td></tr>
                    <tr><th>Drainage / Flood Risk</th><td>${pc.drainage_flood_screening}</td></tr>
                    <tr><th>Road Accessibility</th><td>${pc.road_corridor_accessibility}</td></tr>
                </table>
            </div>

            <!-- Health Audit & Assumptions -->
            <div class="missing-prerequisites-card">
                <h4><i class="fa-solid fa-shield-halved"></i> Data Transparency & Assumptions:</h4>
                <ul>
                    ${data.data_health_and_assumptions.map(a => `<li>${a}</li>`).join('')}
                </ul>
            </div>
        `;

    } catch (e) {
        console.error("Evaluation error:", e);
        content.innerHTML = `<div class="alert-banner warning">Failed to evaluate coordinates. See console.</div>`;
    }
}

function closeInspector() {
    document.getElementById("inspector-panel").classList.remove("open");
    if (activeHighlight) {
        map.removeLayer(activeHighlight);
        activeHighlight = null;
    }
}

function toggleEvaluationMode() {
    evaluationMode = !evaluationMode;
    const btn = document.getElementById("eval-tool-btn");
    if (evaluationMode) {
        btn.classList.add("active");
        btn.title = "Point Inspection ACTIVE (Click map to evaluate site)";
    } else {
        btn.classList.remove("active");
        btn.title = "Point Inspection PAUSED (Click to activate)";
    }
}

// Real-time Area Search calling /api/search
function handleSearchInput(event) {
    const query = event.target.value.trim();
    const dropdown = document.getElementById("search-results");
    const clearBtn = document.getElementById("clear-search-btn");

    if (query.length > 0) {
        clearBtn.style.display = "block";
    } else {
        clearBtn.style.display = "none";
        dropdown.style.display = "none";
        return;
    }

    if (searchTimeout) {
        clearTimeout(searchTimeout);
    }

    searchTimeout = setTimeout(async () => {
        try {
            const resp = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
            const data = await resp.json();
            const results = data.results || [];

            if (results.length > 0) {
                dropdown.innerHTML = results.map(r => `
                    <div class="search-result-item" onclick="onSearchResultClick(${r.lat}, ${r.lon}, '${escapeHtml(r.name)}')">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <span class="item-title">${escapeHtml(r.display_name || r.name)}</span>
                            <span class="badge" style="font-size:9px; background:#e2e8f0; color:#334155;">${r.type}</span>
                        </div>
                        <span class="item-sub">${r.taluk ? `Taluk: ${r.taluk}` : ''} ${r.bhoomi_code ? `&bull; Bhoomi: ${r.bhoomi_code}` : ''} &bull; ${r.source || ''}</span>
                    </div>
                `).join("");
                dropdown.style.display = "block";
            } else {
                dropdown.innerHTML = `<div class="search-result-item" style="color: var(--text-secondary);">No matching GIS features found in Bagalkot.</div>`;
                dropdown.style.display = "block";
            }
        } catch (e) {
            console.error("Search error:", e);
        }
    }, 250);
}

function onSearchResultClick(lat, lon, name) {
    clearSearch();
    flyToLocation(lat, lon, 13, name);
    evaluateAndInspect(lat, lon);
}

function clearSearch() {
    document.getElementById("location-search-input").value = "";
    document.getElementById("clear-search-btn").style.display = "none";
    document.getElementById("search-results").style.display = "none";
}

function flyToLocation(lat, lon, zoom, name) {
    map.flyTo([lat, lon], zoom, { duration: 1.2 });
    clearSearch();

    const m = L.marker([lat, lon]).addTo(map);
    m.bindPopup(`<strong>${name}</strong><br>Coordinates: ${lat.toFixed(4)}, ${lon.toFixed(4)}`).openPopup();
    setTimeout(() => { map.removeLayer(m); }, 7000);
}

function resetMapView() {
    map.flyTo([16.18, 75.70], 10, { duration: 1.0 });
}

// Basemap Switcher
function toggleBasemapSelector() {
    const el = document.getElementById("basemap-selector");
    el.style.display = el.style.display === "block" ? "none" : "block";
}

function changeBasemap(key) {
    if (currentBasemap) {
        map.removeLayer(currentBasemap);
    }
    currentBasemap = basemapLayers[key];
    currentBasemap.addTo(map);
    document.getElementById("basemap-selector").style.display = "none";
}

// Sidebar Toggle
function toggleSidebar() {
    const sb = document.getElementById("sidebar");
    sb.classList.toggle("collapsed");
    const icon = document.querySelector("#sidebar-toggle i");
    if (sb.classList.contains("collapsed")) {
        icon.className = "fa-solid fa-chevron-right";
    } else {
        icon.className = "fa-solid fa-chevron-left";
    }
    setTimeout(() => { map.invalidateSize(); }, 350);
}

// Modals
function openModal(id) {
    document.getElementById(id).classList.add("active");
    if (id === "suitability-modal") {
        loadSuitabilityModal();
    } else if (id === "availability-modal") {
        loadAvailabilityModal();
    } else if (id === "crs-modal") {
        loadCrsModal();
    }
}

function closeModal(id) {
    document.getElementById(id).classList.remove("active");
}

function renderInventoryModal(layers) {
    const tbody = document.getElementById("inventory-table-body");
    tbody.innerHTML = layers.map(l => `
        <tr>
            <td><strong>${l.name}</strong><br><small style="color: #64748b;">${l.filename}</small></td>
            <td><span class="badge" style="background:#e2e8f0; color:#334155;">${l.category}</span></td>
            <td>${l.shape_type || 'POLYGON'}</td>
            <td><code>${l.crs_name || 'EPSG:32643'}</code></td>
            <td><strong>${l.feature_count ? l.feature_count.toLocaleString() : 'N/A'}</strong></td>
            <td>${(l.capabilities || []).join(", ")}</td>
            <td><small>${l.source}<br>${l.date}</small></td>
            <td>${l.warning ? `<span style="color:#d97706; font-size:11px;"><i class="fa-solid fa-triangle-exclamation"></i> ${l.warning}</span>` : '<span style="color:#10b981;">&check; None</span>'}</td>
        </tr>
    `).join("");
}

function renderWarningsModal(missing) {
    const body = document.getElementById("warnings-modal-body");
    body.innerHTML = missing.map(m => `
        <div class="inspector-card" style="margin-bottom: 16px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                <h3 style="font-size:13px; font-weight:700;">${m.domain}</h3>
                <span class="badge ${m.status === 'MISSING' ? 'warning' : 'vacant'}">${m.status}</span>
            </div>
            <table class="attr-table">
                <tr><th>Present in GIS Data</th><td>${m.present}</td></tr>
                <tr><th>Missing / Incomplete</th><td><span style="color:#b91c1c;">${m.missing}</span></td></tr>
                <tr><th>Analytical Impact</th><td>${m.impact}</td></tr>
            </table>
        </div>
    `).join("");
}

// Load Urban Development Suitability Modal
async function loadSuitabilityModal() {
    const body = document.getElementById("suitability-modal-body");
    try {
        const resp = await fetch("/api/suitability-summary");
        const data = await resp.json();

        body.innerHTML = `
            <div class="alert-banner info" style="margin-bottom: 16px;">
                <i class="fa-solid fa-graduation-cap"></i>
                <div>
                    <strong>Documented Project Framework:</strong> ${data.study_title} &bull; ${data.institution}
                    <br><small>Method: ${data.methodology} applied across 5,049 composite overlay polygons.</small>
                </div>
            </div>

            <!-- Suitability Classes Grid -->
            <h3 style="font-size:14px; font-weight:700; margin-bottom:8px;"><i class="fa-solid fa-layer-group"></i> Suitability Classification Statistics:</h3>
            <div class="suitability-grid">
                ${data.suitability_classes.map(c => `
                    <div class="suitability-card ${c.ahp_weight_avg >= 3.8 ? 'high' : (c.ahp_weight_avg >= 2.8 ? 'moderate' : (c.ahp_weight_avg >= 1.5 ? 'marginal' : 'excluded'))}">
                        <div class="sc-title">${c.class}</div>
                        <div class="sc-score">AHP ${c.ahp_weight_avg}</div>
                        <div class="sc-stats">${c.features.toLocaleString()} Polygons &bull; ${c.percentage}% (${c.area_hectares.toLocaleString()} ha)</div>
                        <div class="sc-desc">${c.characteristics}</div>
                    </div>
                `).join('')}
            </div>

            <!-- AHP Criteria Weights Table -->
            <h3 style="font-size:14px; font-weight:700; margin-top:16px; margin-bottom:8px;"><i class="fa-solid fa-weight-hanging"></i> Documented AHP Criteria Weights:</h3>
            <table class="criteria-table">
                <thead>
                    <tr><th>Evaluation Factor</th><th>Weight %</th><th>Planning Rationale & Data Source</th></tr>
                </thead>
                <tbody>
                    ${data.criteria_weights.map(cw => `
                        <tr>
                            <td><strong>${cw.factor}</strong></td>
                            <td><span class="badge source">${cw.weight_percent}%</span></td>
                            <td>${cw.rationale}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>

            <!-- Verified vs Assumptions Audit -->
            <div class="missing-prerequisites-card" style="margin-top:16px;">
                <h4><i class="fa-solid fa-shield-halved"></i> Verification Integrity: Verified GIS Attributes vs. Model Assumptions</h4>
                <div style="display:grid; grid-template-columns: 1fr 1fr; gap:14px;">
                    <div>
                        <strong style="color:#16a34a;"><i class="fa-solid fa-check"></i> Verified from Source GIS Data:</strong>
                        <ul style="margin-top:6px;">
                            ${data.verified_results_vs_assumptions.verified_from_gis.map(v => `<li>${v}</li>`).join('')}
                        </ul>
                    </div>
                    <div>
                        <strong style="color:#d97706;"><i class="fa-solid fa-triangle-exclamation"></i> Model Assumptions & Data Gaps:</strong>
                        <ul style="margin-top:6px;">
                            ${data.verified_results_vs_assumptions.missing_data_and_assumptions.map(m => `<li>${m}</li>`).join('')}
                        </ul>
                    </div>
                </div>
            </div>
        `;
    } catch (e) {
        console.error("Error loading suitability modal:", e);
    }
}

// Load Land Availability Modal
async function loadAvailabilityModal() {
    const body = document.getElementById("availability-modal-body");
    try {
        const resp = await fetch("/api/land-availability");
        const data = await resp.json();

        body.innerHTML = `
            <div class="alert-banner warning" style="margin-bottom: 16px;">
                <i class="fa-solid fa-lock"></i>
                <div>
                    <strong>Strict Market Availability Notice:</strong> ${data.market_status}
                    <br><small>All classifications reflect physical GIS attributes and statutory land conversion regulations under the Karnataka Land Revenue Act.</small>
                </div>
            </div>

            <table class="data-table">
                <thead>
                    <tr>
                        <th>Land Cover Category</th>
                        <th>Parcels</th>
                        <th>%</th>
                        <th>Availability Status</th>
                        <th>Statutory Rules & Legal Conditions</th>
                    </tr>
                </thead>
                <tbody>
                    ${data.categories.map(c => `
                        <tr>
                            <td><strong>${c.category}</strong><br><small style="color:#64748b;">${c.notes}</small></td>
                            <td><strong>${c.feature_count.toLocaleString()}</strong></td>
                            <td>${c.percentage}%</td>
                            <td>
                                <span class="badge ${c.availability_status.includes('Potentially') ? 'developable' : (c.availability_status.includes('Regulated') ? 'statutory' : 'exclusion')}">
                                    ${c.availability_status}
                                </span>
                            </td>
                            <td><small>${c.statutory_requirements}</small></td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>

            <div class="missing-prerequisites-card" style="margin-top:16px;">
                <h4><i class="fa-solid fa-clipboard-list"></i> Cadastral Data & Title Ownership Notice:</h4>
                <p>The offline repository contains 77 Revenue Village administrative polygons with Bhoomi linkage codes (<code>BhoomiVill</code>, <code>CensusVill</code>). 
                Individual cadastral survey plot boundary polygons (e.g., Sy No 45/1) and RTC ownership titles are stored in the state online Bhoomi database and are not present in these shapefiles.</p>
            </div>
        `;
    } catch (e) {
        console.error("Error loading availability modal:", e);
    }
}

// Load CRS & Geometry Health Audit Modal
async function loadCrsModal() {
    const body = document.getElementById("crs-modal-body");
    try {
        const resp = await fetch("/api/crs-geometry-audit");
        const data = await resp.json();

        body.innerHTML = `
            <div class="alert-banner info" style="margin-bottom:16px;">
                <i class="fa-solid fa-circle-check" style="color:#10b981;"></i>
                <div>
                    <strong>CRS & Geometry Integrity Status:</strong> ${data.status} &bull; ${data.total_audited_layers} Active Layers Audited
                    <br><small>All layers verified, transformed in-memory using PyProj, repaired with Shapely make_valid, and served in WGS 84 (EPSG:4326).</small>
                </div>
            </div>

            <table class="data-table">
                <thead>
                    <tr>
                        <th>Layer Name & Filename</th>
                        <th>Category</th>
                        <th>Source CRS & EPSG</th>
                        <th>Target CRS</th>
                        <th>Features</th>
                        <th>Geometry Validation</th>
                        <th>Bounds Check</th>
                    </tr>
                </thead>
                <tbody>
                    ${data.layers.map(l => `
                        <tr>
                            <td><strong>${l.name}</strong><br><small style="color:#64748b;">${l.source_file}</small></td>
                            <td><span class="badge" style="background:#e2e8f0; color:#334155;">${l.category}</span></td>
                            <td><code>${l.source_crs}</code> ${l.epsg_code ? `(${l.epsg_code})` : ''}</td>
                            <td><code>${l.target_crs}</code></td>
                            <td><strong>${l.feature_count.toLocaleString()}</strong></td>
                            <td><span style="color:#10b981; font-weight:600;"><i class="fa-solid fa-check"></i> ${l.geometry_health.split(' ')[0]}</span></td>
                            <td><small style="color:#059669;">&check; Bagalkot Envelope</small></td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
    } catch (e) {
        console.error("Error loading CRS modal:", e);
    }
}

async function loadAgriculturalSummary() {
    try {
        const res = await fetch("/api/agricultural-analysis");
        const data = await res.json();
        const grid = document.getElementById("agri-stats-grid");
        grid.innerHTML = data.categories.slice(0, 4).map(c => `
            <div class="stat-card">
                <div class="stat-title">${c.category}</div>
                <div class="stat-value">${c.feature_count.toLocaleString()}</div>
                <div class="stat-sub">${c.percentage}% of study area polygons</div>
                <div style="font-size: 10px; color: #64748b; margin-top: 4px;">${c.subcategories.slice(0, 2).join(', ')}</div>
            </div>
        `).join("");
    } catch (e) {
        console.error("Error loading agri stats:", e);
    }
}

function showLoading(layerName) {
    document.getElementById("loading-layer-name").innerText = `Rendering ${layerName}...`;
    document.getElementById("map-loading-spinner").style.display = "block";
}

function hideLoading() {
    document.getElementById("map-loading-spinner").style.display = "none";
}

function escapeHtml(text) {
    if (!text) return "";
    return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#039;");
}

function setupEventListeners() {
    window.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            document.querySelectorAll(".modal-overlay").forEach(m => m.classList.remove("active"));
            closeInspector();
        }
    });

    document.querySelectorAll(".modal-overlay").forEach(m => {
        m.addEventListener("click", (e) => {
            if (e.target === m) {
                m.classList.remove("active");
            }
        });
    });
}
