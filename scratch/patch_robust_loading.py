app_js_path = r"C:\Users\VAISHNAVI\.gemini\antigravity\scratch\bagalkot_gis_urban_suitability\static\js\app.js"
with open(app_js_path, "r", encoding="utf-8") as f:
    text = f.read()

# 1. Update DOMContentLoaded with robust try-catches
old_dom_loaded = '''document.addEventListener("DOMContentLoaded", () => {
    initMap();
    loadCatalog();
    loadAllVillages();
    setupEventListeners();
    loadBhoomiHierarchy();'''

new_dom_loaded = '''document.addEventListener("DOMContentLoaded", () => {
    try { initMap(); } catch (e) { console.error("Map initialization failed:", e); }
    try { loadCatalog(); } catch (e) { console.error("Catalog load failed:", e); }
    try { loadAllVillages(); } catch (e) { console.error("Village list load failed:", e); }
    try { setupEventListeners(); } catch (e) { console.error("Event listeners setup failed:", e); }
    try { loadBhoomiHierarchy(); } catch (e) { console.error("Bhoomi hierarchy load failed:", e); }'''

assert old_dom_loaded in text, "old_dom_loaded not found"
text = text.replace(old_dom_loaded, new_dom_loaded, 1)

# 2. Update initMap to guard against missing L or elements
old_init_map = '''// Initialize Leaflet Map
function initMap() {
    const center = [16.18, 75.70]; // Bagalkot, Karnataka
    map = L.map("map", {'''

new_init_map = '''// Initialize Leaflet Map
function initMap() {
    const mapEl = document.getElementById("map");
    if (typeof L === "undefined") {
        console.error("Leaflet library (L) is not loaded or unavailable.");
        if (mapEl) {
            mapEl.innerHTML = `
                <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:100%; padding:20px; background:#f8fafc; color:#1e293b; text-align:center;">
                    <i class="fa-solid fa-triangle-exclamation" style="font-size:36px; color:#f59e0b; margin-bottom:12px;"></i>
                    <h3 style="margin-bottom:8px; font-weight:700;">GIS Map Engine Unavailable</h3>
                    <p style="max-width:480px; font-size:13px; color:#64748b; margin-bottom:16px;">
                        The Leaflet GIS mapping library could not be loaded from the network. Please verify your internet connection.
                    </p>
                    <button class="btn btn-primary" onclick="location.reload()" style="padding:6px 16px; font-size:12px;">
                        <i class="fa-solid fa-rotate-right"></i> Reload Portal
                    </button>
                </div>
            `;
        }
        return;
    }
    const center = [16.18, 75.70]; // Bagalkot, Karnataka
    map = L.map("map", {'''

assert old_init_map in text, "old_init_map not found"
text = text.replace(old_init_map, new_init_map, 1)

# 3. Guard mousemove and zoomend against null elements
old_listeners = '''    map.on("mousemove", (e) => {
        document.getElementById("cursor-coords").innerText = 
            `Lat: ${e.latlng.lat.toFixed(6)} | Lon: ${e.latlng.lng.toFixed(6)}`;
    });

    map.on("zoomend", () => {
        document.getElementById("zoom-level").innerText = `Zoom: ${map.getZoom()}`;
    });'''

new_listeners = '''    map.on("mousemove", (e) => {
        const el = document.getElementById("cursor-coords");
        if (el) el.innerText = `Lat: ${e.latlng.lat.toFixed(6)} | Lon: ${e.latlng.lng.toFixed(6)}`;
    });

    map.on("zoomend", () => {
        const el = document.getElementById("zoom-level");
        if (el) el.innerText = `Zoom: ${map.getZoom()}`;
    });'''

assert old_listeners in text, "old_listeners not found"
text = text.replace(old_listeners, new_listeners, 1)

with open(app_js_path, "w", encoding="utf-8") as f:
    f.write(text)

print("SUCCESS: Enhanced error handling and startup guards!")
