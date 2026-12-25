# update_app_js.py
import re

file_path = "static/js/app.js"

with open(file_path, "r", encoding="utf-8") as f:
    js = f.read()

# 1. Map click listener (close popup, call identifyAndInspectPlot)
old_map_click = """    // Map Click Listener for Plot Identification & Land Ownership Information
    map.on("click", (e) => {
        if (activeMeasureTool) return; // Do not inspect plot when measuring or drawing polygons
        if (e && e.latlng) {
            identifyAndInspectPlot(e.latlng.lat, e.latlng.lng);
        }
    });"""

new_map_click = """    // Map Click Listener for Plot Identification & Land Ownership Information
    map.on("click", (e) => {
        if (activeMeasureTool) return; // Do not inspect plot when measuring or drawing polygons
        if (map) map.closePopup();
        if (e && e.latlng) {
            identifyAndInspectPlot(e.latlng.lat, e.latlng.lng);
        }
    });"""

if old_map_click in js:
    js = js.replace(old_map_click, new_map_click)
    print("1. Map click updated successfully!")
else:
    print("1. Old map click pattern not found directly, checking normalized...")
    norm_old = "\n".join([line.strip() for line in old_map_click.splitlines()])
    # We will handle regex if needed

# 2. identifyAndInspectPlot layer click and popup removal
old_identify_block = """        // Draw amber polygon boundary highlight
        selectedPlotLayer = L.geoJSON(data.geometry_geojson, {
            style: {
                color: "#d97706",
                weight: 3.5,
                opacity: 1.0,
                fillColor: "#fbbf24",
                fillOpacity: 0.28,
                lineJoin: "round"
            },
            onEachFeature: (feat, lyr) => {
                lyr.on("click", (e) => {
                    L.DomEvent.stopPropagation(e);
                    openPlotPopup(lat, lon, data);
                });
            }
        }).addTo(map);

        selectedPlotLayer.bringToFront();

        // Smoothly zoom closer to selected plot for focused inspection
        if (selectedPlotLayer && typeof selectedPlotLayer.getBounds === "function") {
            const pb = selectedPlotLayer.getBounds();
            if (pb && pb.isValid()) {
                map.fitBounds(pb, { padding: [60, 60], maxZoom: 18 });
            }
        }

        // Open popup on map
        openPlotPopup(lat, lon, data);

        // Render inspector card
        renderPlotInspectorCard(data);"""

new_identify_block = """        // Draw amber polygon boundary highlight
        selectedPlotLayer = L.geoJSON(data.geometry_geojson, {
            style: {
                color: "#d97706",
                weight: 3.5,
                opacity: 1.0,
                fillColor: "#fbbf24",
                fillOpacity: 0.28,
                lineJoin: "round"
            },
            onEachFeature: (feat, lyr) => {
                lyr.on("click", (e) => {
                    L.DomEvent.stopPropagation(e);
                    if (map) map.closePopup();
                    renderPlotInspectorCard(data);
                    openInspector();
                });
            }
        }).addTo(map);

        selectedPlotLayer.bringToFront();

        // Smoothly zoom closer to selected plot for focused inspection
        if (selectedPlotLayer && typeof selectedPlotLayer.getBounds === "function") {
            const pb = selectedPlotLayer.getBounds();
            if (pb && pb.isValid()) {
                map.fitBounds(pb, { padding: [60, 60], maxZoom: 18 });
            }
        }

        // Close any lingering map popup - do not open floating balloon
        if (map) map.closePopup();

        // Render inspector card and focus inspector panel
        renderPlotInspectorCard(data);
        openInspector();"""

if old_identify_block in js:
    js = js.replace(old_identify_block, new_identify_block)
    print("2. identifyAndInspectPlot updated successfully!")
else:
    print("2. identifyAndInspectPlot pattern not matched directly!")

# 3. openPlotPopup function definition replacement
old_open_plot_popup_start = "function openPlotPopup(lat, lon, data) {"
idx_pop = js.find(old_open_plot_popup_start)
if idx_pop != -1:
    idx_end = js.find("\n// -------------------------------------------------------------------------", idx_pop)
    if idx_end != -1:
        new_open_plot_popup = """function openPlotPopup(lat, lon, data) {
    // Suppressed: Unwanted floating map popup removed as per requirement.
    // Directly updates and displays the Feature & Site Inspector panel instead.
    if (map) map.closePopup();
    if (data) {
        renderPlotInspectorCard(data);
        openInspector();
    }
}
"""
        js = js[:idx_pop] + new_open_plot_popup + js[idx_end:]
        print("3. openPlotPopup replaced successfully!")
    else:
        print("3. End of openPlotPopup not found!")
else:
    print("3. openPlotPopup start not found!")

# 4. renderPlotInspectorCard ensures openInspector is called
old_render_end = """                    <button type="button" class="btn-gis-action" onclick="downloadInspectorPdfReport()" title="Download Official PDF Land Assessment Report">
                        <i class="fa-solid fa-file-pdf"></i> Download PDF Report
                    </button>
                </div>
            </div>
        </div>
    `;
}"""

new_render_end = """                    <button type="button" class="btn-gis-action" onclick="downloadInspectorPdfReport()" title="Download Official PDF Land Assessment Report">
                        <i class="fa-solid fa-file-pdf"></i> Download PDF Report
                    </button>
                </div>
            </div>
        </div>
    `;
    openInspector();
}"""

if old_render_end in js:
    js = js.replace(old_render_end, new_render_end)
    print("4. renderPlotInspectorCard openInspector call added successfully!")
else:
    print("4. renderPlotInspectorCard end not matched directly!")

# 5. flyToLocation popup removal
old_fly = """function flyToLocation(lat, lon, zoom, name) {
    map.flyTo([lat, lon], zoom, { duration: 1.2 });
    clearSearch();

    const m = L.marker([lat, lon]).addTo(map);
    m.bindPopup(`<strong>${name}</strong><br>Coordinates: ${lat.toFixed(4)}, ${lon.toFixed(4)}`).openPopup();
    setTimeout(() => { map.removeLayer(m); }, 7000);
}"""

new_fly = """function flyToLocation(lat, lon, zoom, name) {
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

if old_fly in js:
    js = js.replace(old_fly, new_fly)
    print("5. flyToLocation updated successfully!")
else:
    print("5. flyToLocation not matched directly!")

# 6. activeVillageSubLayers click listener
old_sublayer_click = """                layer.on("click", (e) => {
                    L.DomEvent.stopPropagation(e);
                    showVillageFeatureDetails(layerId, feature, e.latlng, layer);
                });"""

new_sublayer_click = """                layer.on("click", (e) => {
                    L.DomEvent.stopPropagation(e);
                    if (map) map.closePopup();
                    if (e && e.latlng) {
                        identifyAndInspectPlot(e.latlng.lat, e.latlng.lng);
                    } else {
                        showVillageFeatureDetails(layerId, feature, null, layer);
                    }
                });"""

if old_sublayer_click in js:
    js = js.replace(old_sublayer_click, new_sublayer_click)
    print("6. activeVillageSubLayers click updated successfully!")
else:
    print("6. activeVillageSubLayers click not matched directly!")

# 7. showVillageFeatureDetails popup removal
old_village_popup = """    if (popupHtml && latlng) {
        L.popup({ maxWidth: 350, autoPan: true })
            .setLatLng(latlng)
            .setContent(popupHtml)
            .openOn(map);
    }"""

new_village_popup = """    if (map) map.closePopup();"""

if old_village_popup in js:
    js = js.replace(old_village_popup, new_village_popup)
    print("7. showVillageFeatureDetails popup removed successfully!")
else:
    print("7. showVillageFeatureDetails popup not matched directly!")

# 8. activeVillageBoundaryLayer click
old_boundary_click = """                    layer.on("click", (e) => {
                        L.DomEvent.stopPropagation(e);
                        openVillageAnalysisModal();
                    });"""

new_boundary_click = """                    layer.on("click", (e) => {
                        L.DomEvent.stopPropagation(e);
                        if (map) map.closePopup();
                        if (e && e.latlng) {
                            identifyAndInspectPlot(e.latlng.lat, e.latlng.lng);
                        } else {
                            openVillageAnalysisModal();
                        }
                    });"""

if old_boundary_click in js:
    js = js.replace(old_boundary_click, new_boundary_click)
    print("8. activeVillageBoundaryLayer click updated successfully!")
else:
    print("8. activeVillageBoundaryLayer click not matched directly!")

with open(file_path, "w", encoding="utf-8") as f:
    f.write(js)

print("ALL JS MODIFICATIONS WRITTEN!")
