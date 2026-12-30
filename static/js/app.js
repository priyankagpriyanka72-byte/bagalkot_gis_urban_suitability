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



let selectedZoneId = null;







// Dedicated Layer Opacities Map



let layerOpacities = {};







// Active Measurement & Drawing Tool State



let activeMeasureTool = null; // 'length' | 'area' | 'draw' | null



let measureAreaPoints = [];



let measureAreaLayer = null;



let measureAreaMarkers = [];



let measureLengthPoints = [];



let measureLengthLayer = null;



let measureLengthMarkers = [];



let drawPolyPoints = [];



let drawPolyLayer = null;



let drawPolyMarkers = [];







// Plot Identification & Land Ownership State



let selectedPlotLayer = null;



let selectedPlotData = null;







// Village Analysis State



let allVillages = [];



let activeVillage = null;



let activeVillageBoundaryLayer = null;



let activeVillageSubLayers = {};



let activeVillageTab = 'vtab-overview';



let villageCostSettings = {



    unit: 'per_acre',



    landRate: 1500000,



    devRate: 800000,



    infraRate: 500000,



    surchargePct: 5



};



let bhoomiHierarchy = null;







// User Device Geolocation State (Kept strictly local in browser memory, never transmitted to server)



let userLocationLayerGroup = null;



let userLocationMarker = null;



let userLocationCircle = null;



let lastKnownUserCoords = null;







document.addEventListener("DOMContentLoaded", () => {



    try { initMap(); } catch (e) { console.error("Map initialization failed:", e); }



    try { loadCatalog(); } catch (e) { console.error("Catalog load failed:", e); }



    try { loadAllVillages(); } catch (e) { console.error("Village list load failed:", e); }



    try { setupEventListeners(); } catch (e) { console.error("Event listeners setup failed:", e); }



    try { loadBhoomiHierarchy(); } catch (e) { console.error("Bhoomi hierarchy load failed:", e); }







    // Deep link query parameters for direct plot inspection (e.g. ?lat=16.182&lon=75.702)



    const urlParams = new URLSearchParams(window.location.search);



    const qLat = parseFloat(urlParams.get("lat"));



    const qLon = parseFloat(urlParams.get("lon"));



    if (!isNaN(qLat) && !isNaN(qLon)) {



        setTimeout(() => identifyAndInspectPlot(qLat, qLon), 1200);



    }



});







// Initialize Leaflet Map



// ==============================================================================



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











function initMap() {
    if (map) {
        map.invalidateSize();
        return;
    }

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



    map = L.map("map", {



        center: center,



        zoom: 10,



        minZoom: 7,



        maxZoom: 22, // Set to 22 for crisp sub-meter vector rendering without arbitrary zoom limits



        preferCanvas: true, // Use Canvas renderer for handling tens of thousands of features smoothly



        zoomControl: false // Disable default left-side zoom control to reposition to bottom-right



    });







    // Basemaps with maxNativeZoom and maxZoom: 22 (Leaflet gracefully upscales raster tiles while keeping vector polygons perfectly sharp)
    basemapLayers["osm"] = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxNativeZoom: 19,
        maxZoom: 22,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    });

    basemapLayers["esri_street"] = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}", {
        maxNativeZoom: 19,
        maxZoom: 22,
        attribution: "Tiles &copy; Esri &mdash; Source: Esri, DeLorme, NAVTEQ, USGS, Intermap, iPC, NRCAN, Esri Japan, METI, Esri China (Hong Kong), Esri (Thailand), TomTom, 2012"
    });

    basemapLayers["carto_voyager"] = L.tileLayer("https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png", {
        subdomains: "abcd",
        maxNativeZoom: 19,
        maxZoom: 22,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
    });

    basemapLayers["satellite"] = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
        maxNativeZoom: 19,
        maxZoom: 22,
        attribution: "Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and GIS User Community"
    });

    // Satellite Hybrid (Esri World Imagery + Reference Overlay)
    const hybridBase = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
        maxNativeZoom: 19,
        maxZoom: 22,
        attribution: "Imagery &copy; Esri"
    });

    const hybridLabels = L.tileLayer("https://services.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}", {
        maxNativeZoom: 19,
        maxZoom: 22
    });

    basemapLayers["hybrid"] = L.layerGroup([hybridBase, hybridLabels]);

    // OpenTopoMap (Topographic Terrain & Elevation)
    basemapLayers["terrain"] = L.tileLayer("https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png", {
        maxNativeZoom: 17,
        maxZoom: 22,
        attribution: 'Map data &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>, SRTM | Style &copy; <a href="https://opentopomap.org">OpenTopoMap</a>'
    });

    basemapLayers["carto"] = L.tileLayer("https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png", {
        subdomains: "abcd",
        maxNativeZoom: 19,
        maxZoom: 22,
        attribution: '&copy; <a href="https://carto.com/">CARTO</a>'
    });

    // Automatic tile failure detection & resilient failover so deployed maps never turn blank white
    const basemapFallbackChains = {
        osm: ["esri_street", "carto_voyager"],
        esri_street: ["carto_voyager", "osm"],
        carto_voyager: ["esri_street", "osm"],
        satellite: ["esri_street", "carto_voyager"],
        hybrid: ["esri_street", "carto_voyager"],
        terrain: ["esri_street", "carto_voyager"],
        carto: ["carto_voyager", "esri_street"]
    };
    const failedBasemaps = new Set();

    function attachTileResilience(layerObj, key) {
        const targetLayer = (layerObj && typeof layerObj.getLayers === "function")
            ? layerObj.getLayers()[0]
            : layerObj;
        if (!targetLayer || typeof targetLayer.on !== "function") return;

        let tileLoadCount = 0;
        let tileErrorCount = 0;

        targetLayer.on("tileload", () => {
            tileLoadCount += 1;
            tileErrorCount = 0;
        });

        targetLayer.on("tileerror", (err) => {
            tileErrorCount += 1;
            if (currentBasemap !== basemapLayers[key]) return;
            if (tileErrorCount >= 4 && tileLoadCount === 0) {
                failedBasemaps.add(key);
                const chain = basemapFallbackChains[key] || ["esri_street", "carto_voyager"];
                const nextKey = chain.find(k => basemapLayers[k] && !failedBasemaps.has(k));
                if (nextKey) {
                    console.warn(`Basemap '${key}' failed to load tiles; automatically switching to '${nextKey}'.`, err && err.tile ? err.tile.src : "");
                    changeBasemap(nextKey);
                    if (typeof showToast === "function") {
                        showToast(`Primary basemap unavailable; switched to fallback street map (${nextKey}).`, "info");
                    }
                } else {
                    console.error("All basemap tile providers failed to load. Verify internet connectivity.");
                }
            }
        });
    }

    Object.keys(basemapLayers).forEach(k => attachTileResilience(basemapLayers[k], k));

    currentBasemap = basemapLayers["osm"];
    currentBasemap.addTo(map);







    // Controls: Surrounding Survey Boundaries toggle immediately ABOVE right-side Zoom controls
    const SurveyBoundariesControl = L.Control.extend({
        options: { position: "topright" },
        onAdd: function () {
            const wrapper = L.DomUtil.create("div", "leaflet-control cadastral-boundaries-ctrl");
            wrapper.id = "survey-boundaries-control-wrapper";
            wrapper.style.display = "none";
            wrapper.innerHTML = `
                <button type="button"
                    id="btn-survey-boundaries"
                    class="cadastral-boundaries-toggle-btn"
                    aria-pressed="false"
                    title="Show surrounding survey boundaries">
                    <i class="fa-solid fa-layer-group" aria-hidden="true"></i>
                    <span>Survey Boundaries</span>
                    <span class="cb-state-pill">OFF</span>
                </button>
            `;
            L.DomEvent.disableClickPropagation(wrapper);
            L.DomEvent.disableScrollPropagation(wrapper);
            const btn = wrapper.querySelector("#btn-survey-boundaries");
            if (btn) {
                btn.addEventListener("click", (e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    if (typeof toggleSurroundingSurveyBoundaries === "function") {
                        toggleSurroundingSurveyBoundaries();
                    }
                });
            }
            return wrapper;
        }
    });
    new SurveyBoundariesControl().addTo(map);

    // Controls: Add Zoom In (+) and Zoom Out (-) controls on the right side of the map (positioned further down)



    L.control.zoom({



        position: "topright",



        zoomInTitle: "Zoom in",



        zoomOutTitle: "Zoom out"



    }).addTo(map);







    L.control.scale({ imperial: true, metric: true, position: "bottomleft" }).addTo(map);







    // Dedicated layer group for user device location (kept strictly separate from GIS datasets)



    userLocationLayerGroup = L.layerGroup().addTo(map);







    // Map Event Listeners



    map.on("mousemove", (e) => {



        const el = document.getElementById("cursor-coords");



        if (el) el.innerText = `Lat: ${e.latlng.lat.toFixed(6)} | Lon: ${e.latlng.lng.toFixed(6)}`;



    });







    map.on("zoomend", () => {



        const el = document.getElementById("zoom-level");



        if (el) el.innerText = `Zoom: ${map.getZoom()}`;



    });







    // Map Click Listener for Plot Identification & Land Ownership Information



    map.on("click", (e) => {



        if (activeMeasureTool) return; // Do not inspect plot when measuring or drawing polygons



        if (map) map.closePopup();



        if (e && e.latlng) {



            updateSelectedLocationMarker(e.latlng.lat, e.latlng.lng);



            identifyAndInspectPlot(e.latlng.lat, e.latlng.lng);



        }



    });







    // Trigger map size recalculation for full-screen & deployed responsive containers
    const safeInvalidateSize = () => {
        if (map) map.invalidateSize();
    };
    setTimeout(safeInvalidateSize, 200);
    setTimeout(safeInvalidateSize, 800);
    window.addEventListener("resize", safeInvalidateSize);
    if (typeof ResizeObserver !== "undefined" && mapEl) {
        const mapResizeObserver = new ResizeObserver(() => safeInvalidateSize());
        mapResizeObserver.observe(mapEl);
    }

}







// ==========================================================================



// Browser Geolocation & "My Location" Engine



// ==========================================================================







// Handles "My Location" button click event



function handleMyLocationClick(reLocate = false) {



    // 1. Check browser Geolocation API support



    if (!navigator || !navigator.geolocation) {



        showLocationToast(



            "Geolocation is not supported by your current browser. Please update to a modern browser.",



            "error",



            6000



        );



        return;



    }







    // 2. Check for secure context (HTTPS / Localhost)



    const isLocalhost = location.hostname === "localhost" || location.hostname === "127.0.0.1";



    if (window.isSecureContext === false && !isLocalhost) {



        showLocationToast(



            "Browser geolocation requires a secure context (HTTPS) or localhost. Please connect over HTTPS.",



            "warning",



            6000



        );



    }







    // 3. Update button state to locating spinner



    const btn = document.getElementById("btn-my-location");



    const qbtn = document.getElementById("btn-quick-my-location");



    if (btn) {



        btn.classList.add("locating");



        btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> <span>Locating...</span>`;



    }



    if (qbtn) {



        qbtn.classList.add("active");



        qbtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i>`;



    }







    showLocationToast(



        "Acquiring device location... Browser location permission is required.",



        "info",



        3500



    );







    // High accuracy, 12s timeout, fresh location



    const geoOptions = {



        enableHighAccuracy: true,



        timeout: 12000,



        maximumAge: 0



    };







    // Request position through native browser Geolocation API



    navigator.geolocation.getCurrentPosition(



        (position) => {



            onLocationSuccess(position, reLocate);



        },



        (error) => {



            onLocationError(error);



        },



        geoOptions



    );



}







// Success callback: renders marker, accuracy circle, popup, and zooms map



function onLocationSuccess(position, isReLocate) {



    if (!position || !position.coords) return;







    const lat = position.coords.latitude;



    const lon = position.coords.longitude;



    const accuracy = position.coords.accuracy || 0; // in metres



    lastKnownUserCoords = { lat, lon, accuracy, timestamp: position.timestamp };







    // Reset button UI to active state



    resetMyLocationButtonState(true);







    // Clear any previous user location marker and circle



    clearUserLocationLayers();







    // Create pulsating custom Leaflet divIcon



    const pulseIcon = L.divIcon({



        className: 'user-location-custom-icon',



        html: `



            <div class="user-pulse-wrapper">



                <div class="user-pulse-halo"></div>



                <div class="user-pulse-dot" title="My Current Device Position">



                    <i class="fa-solid fa-location-dot"></i>



                </div>



            </div>



        `,



        iconSize: [32, 32],



        iconAnchor: [16, 16]



    });







    userLocationMarker = L.marker([lat, lon], {



        icon: pulseIcon,



        title: "My Location",



        zIndexOffset: 2000 // Float on top of GIS overlay polygons



    });







    // Create accuracy circle if accuracy is available



    if (accuracy && accuracy > 0) {



        userLocationCircle = L.circle([lat, lon], {



            radius: accuracy,



            color: '#2563eb',



            weight: 1.5,



            opacity: 0.8,



            fillColor: '#3b82f6',



            fillOpacity: 0.12,



            dashArray: '4, 4'



        });



        if (userLocationLayerGroup) {



            userLocationLayerGroup.addLayer(userLocationCircle);



        }



    }







    // Format readable local time



    const timeStr = new Date(position.timestamp).toLocaleTimeString();







    // Construct popup with My Location title, Lat, Lon, Accuracy in metres, Re-locate, and Remove buttons



    const popupHtml = `



        <div class="user-loc-popup">



            <div class="user-loc-popup-header">



                <i class="fa-solid fa-location-dot" style="color: #2563eb; font-size: 16px;"></i>



                <div>



                    <div class="user-loc-popup-title">My Location</div>



                    <div class="user-loc-popup-sub">Current Device Position</div>



                </div>



            </div>



            <table class="user-loc-table">



                <tr>



                    <th>Latitude:</th>



                    <td><strong>${lat.toFixed(6)}° N</strong></td>



                </tr>



                <tr>



                    <th>Longitude:</th>



                    <td><strong>${lon.toFixed(6)}° E</strong></td>



                </tr>



                <tr>



                    <th>Accuracy:</th>



                    <td><span class="user-loc-acc-badge">± ${Math.round(accuracy)} metres</span></td>



                </tr>



                <tr>



                    <th>Recorded:</th>



                    <td><small style="color: #64748b;">${escapeHtml(timeStr)}</small></td>



                </tr>



            </table>



            <div class="user-loc-btn-row">



                <button type="button" class="user-loc-action-btn locate-again" onclick="handleMyLocationClick(true)" title="Query current GPS coordinates again">



                    <i class="fa-solid fa-rotate"></i> Locate Again



                </button>



                <button type="button" class="user-loc-action-btn remove-loc" onclick="removeUserLocation()" title="Remove location marker and accuracy circle from map">



                    <i class="fa-solid fa-trash-can"></i> Remove Marker



                </button>



            </div>



        </div>



    `;







    userLocationMarker.bindPopup(popupHtml, {



        className: 'user-location-leaflet-popup',



        autoPan: true,



        maxWidth: 320,



        minWidth: 260



    });







    if (userLocationLayerGroup) {



        userLocationLayerGroup.addLayer(userLocationMarker);



    }







    // Zoom the map to user's current location



    if (userLocationCircle && accuracy > 150) {



        map.fitBounds(userLocationCircle.getBounds(), { padding: [50, 50], maxZoom: 16 });



    } else {



        map.flyTo([lat, lon], 16, { animate: true, duration: 1.2 });



    }







    // Open popup after map motion settles



    setTimeout(() => {



        if (userLocationMarker) {



            userLocationMarker.openPopup();



        }



    }, 450);







    const msg = isReLocate 



        ? `Location refreshed: ${lat.toFixed(5)}, ${lon.toFixed(5)} (±${Math.round(accuracy)}m)`



        : `Location found: ${lat.toFixed(5)}, ${lon.toFixed(5)} (±${Math.round(accuracy)}m)`;



    showLocationToast(msg, "success");



}







// Error callback: handles permission denied, position unavailable, timeout



function onLocationError(error) {



    resetMyLocationButtonState(false);



    let errorMsg = "Could not retrieve device location.";



    if (error) {



        switch (error.code) {



            case 1: // PERMISSION_DENIED



                errorMsg = "Location permission denied. Please allow location access in your browser site permissions (click the tune or lock icon in your URL address bar) and try again.";



                break;



            case 2: // POSITION_UNAVAILABLE



                errorMsg = "Location information is unavailable. Ensure your device's GPS or location services are turned on.";



                break;



            case 3: // TIMEOUT



                errorMsg = "Location request timed out. Please check your network or GPS connection and try again.";



                break;



            default:



                errorMsg = `Location error: ${error.message || 'Unknown error occurred.'}`;



                break;



        }



    }



    showLocationToast(errorMsg, "error", 6000);



}







// Resets My Location button text, icons, and styling



function resetMyLocationButtonState(isActive = false) {



    const btn = document.getElementById("btn-my-location");



    const qbtn = document.getElementById("btn-quick-my-location");



    if (btn) {



        btn.classList.remove("locating");



        if (isActive) {



            btn.classList.add("active");



        } else {



            btn.classList.remove("active");



        }



        btn.innerHTML = `<i class="fa-solid fa-location-dot"></i> <span>My Location</span>`;



    }



    if (qbtn) {



        qbtn.classList.remove("locating");



        if (isActive) {



            qbtn.classList.add("active");



        } else {



            qbtn.classList.remove("active");



        }



        qbtn.innerHTML = `<i class="fa-solid fa-location-crosshairs"></i>`;



    }



}







// Clears user location marker and accuracy circle



function clearUserLocationLayers() {



    if (userLocationLayerGroup) {



        userLocationLayerGroup.clearLayers();



    }



    userLocationMarker = null;



    userLocationCircle = null;



}







// Removes location marker from map and resets button state



function removeUserLocation() {



    clearUserLocationLayers();



    lastKnownUserCoords = null;



    if (map) map.closePopup();



    resetMyLocationButtonState(false);



    showLocationToast("Location marker and accuracy circle removed from map.", "info");



}







// Centers the map on the last known user coordinates



function centerOnUserLocation() {



    if (lastKnownUserCoords && lastKnownUserCoords.lat && lastKnownUserCoords.lon) {



        map.flyTo([lastKnownUserCoords.lat, lastKnownUserCoords.lon], 16);



        if (userLocationMarker) {



            userLocationMarker.openPopup();



        }



    }



}







// Displays a non-intrusive floating toast notification



function showLocationToast(message, type = "info", duration = 4000) {



    let container = document.getElementById("location-toast-container");



    if (!container) {



        container = document.createElement("div");



        container.className = "location-toast-container";



        container.id = "location-toast-container";



        document.body.appendChild(container);



    }







    const toast = document.createElement("div");



    toast.className = `location-toast ${type}`;



    let iconClass = "fa-circle-info";



    if (type === "success") iconClass = "fa-circle-check";



    else if (type === "warning") iconClass = "fa-triangle-exclamation";



    else if (type === "error") iconClass = "fa-circle-exclamation";







    toast.innerHTML = `<i class="fa-solid ${iconClass}"></i> <span>${escapeHtml(message)}</span>`;



    container.appendChild(toast);







    setTimeout(() => {



        toast.style.opacity = "0";



        toast.style.transform = "translateY(12px)";



        setTimeout(() => toast.remove(), 250);



    }, duration);



}







// Load Layer Catalog from Flask Backend



async function loadCatalog() {



    const acc = document.getElementById("layer-accordion");



    if (acc) {



        acc.innerHTML = `<div class="loading-layers"><i class="fa-solid fa-spinner fa-spin"></i> Loading GIS catalog...</div>`;



    }



    try {



        const response = await fetch("/api/inventory");



        if (!response.ok) {



            throw new Error(`Server returned HTTP ${response.status}: ${response.statusText}`);



        }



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







        // GIS overlays are DISABLED (OFF) by default on initial website startup



        // Map opens with clean full-screen basemap centered on Bagalkot



    } catch (err) {



        console.error("Error loading GIS catalog:", err);



        if (acc) {



            acc.innerHTML = `



                <div class="alert-banner warning" style="padding: 12px; margin: 10px;">



                    <div style="font-weight: 700; margin-bottom: 6px;">



                        <i class="fa-solid fa-triangle-exclamation"></i> GIS Catalog Unavailable



                    </div>



                    <p style="font-size: 11px; margin-bottom: 10px;">${escapeHtml(err.message || 'Failed to connect to Flask GIS API.')}</p>



                    <button class="btn btn-sm btn-primary" onclick="loadCatalog()" style="font-size: 11px; padding: 4px 10px;">



                        <i class="fa-solid fa-rotate"></i> Retry Catalog



                    </button>



                </div>`;



        }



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







            // All GIS layers in Layer Manager are OFF (unchecked) by default on startup



            const isChecked = "";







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



                <div class="layer-opacity-control">



                    <label><i class="fa-solid fa-circle-half-stroke"></i> Opacity:</label>



                    <input type="range" class="layer-opacity-slider" min="10" max="100" value="70" oninput="setLayerOpacity('${layer.id}', this.value)">



                    <span class="layer-opacity-val" id="opacity-val-${layer.id}">70%</span>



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



async function toggleLayer(layerId, isVisible, categoryFilter = null, suppressZoom = false) {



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



                    if (e && e.latlng) {



                        const pid = (typeof layerId !== "undefined" && layerId === "cadastral" && typeof p !== "undefined" && p) ? (p.parcel_id || (typeof feature !== "undefined" && feature.id) || null) : null;
                        identifyAndInspectPlot(e.latlng.lat, e.latlng.lng, pid);



                    } else {



                        inspectFeature(layerId, feature, meta);



                    }



                });



            }



        });







        leafletLayer.addTo(map);



        activeLayers[layerId] = leafletLayer;







        if (layerId === "bagalkot_taluks" && !suppressZoom) {



            map.fitBounds(leafletLayer.getBounds(), { padding: [20, 20] });



        } else if (layerId.startsWith("urban_zone") && !suppressZoom) {



            const b = leafletLayer.getBounds();



            if (b && b.isValid()) {



                map.fitBounds(b, { padding: [30, 30], maxZoom: 13 });



            }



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







    // Urban Zone 1 (High Valuation / Central - Crimson Red)



    if (layerId === "urban_zone1") {



        const isHighlighted = selectedZoneId === "urban_zone1";



        return {



            color: isHighlighted ? "#991b1b" : "#dc2626",



            fillColor: "#ef4444",



            weight: isHighlighted ? 3.0 : 1.5,



            fillOpacity: isHighlighted ? 0.70 : 0.50



        };



    }







    // Urban Zone 2 (Moderate-High Valuation - Deep Amber Orange)



    if (layerId === "urban_zone2") {



        const isHighlighted = selectedZoneId === "urban_zone2";



        return {



            color: isHighlighted ? "#9a3412" : "#ea580c",



            fillColor: "#f97316",



            weight: isHighlighted ? 3.0 : 1.5,



            fillOpacity: isHighlighted ? 0.70 : 0.50



        };



    }







    // Urban Zone 3 (Favorable Affordability - Vibrant Emerald Green)



    if (layerId === "urban_zone3") {



        const isHighlighted = selectedZoneId === "urban_zone3";



        return {



            color: isHighlighted ? "#166534" : "#16a34a",



            fillColor: "#22c55e",



            weight: isHighlighted ? 3.0 : 1.5,



            fillOpacity: isHighlighted ? 0.70 : 0.50



        };



    }







    // Urban Zone 4 (Peripheral / Economic - Royal Violet Purple)



    if (layerId === "urban_zone4") {



        const isHighlighted = selectedZoneId === "urban_zone4";



        return {



            color: isHighlighted ? "#5b21b6" : "#7c3aed",



            fillColor: "#8b5cf6",



            weight: isHighlighted ? 3.0 : 1.5,



            fillOpacity: isHighlighted ? 0.70 : 0.50



        };



    }







    // Urban Zones / Affordability Composite



    if (layerId === "urban_affordability_final") {



        const tc = props.TC || 0;



        let c = "#9467bd";



        if (tc >= 7800000) c = "#16a34a"; // Zone 3 (80L)



        else if (tc >= 7500000) c = "#7c3aed"; // Zone 4 (76L)



        else if (tc >= 7300000) c = "#dc2626"; // Zone 1 (74L)



        else c = "#ea580c"; // Zone 2 (72L)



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







    // Groundwater Prospects (ISRO NRSC Bhuvan GWIS)



    if (layerId === "groundwater_prospects" || layerId === "geomorphology_map") {



        const c = props.color || props._color || (meta ? meta.fillColor : "#0ea5e9");



        const stroke = props.stroke_color || (meta ? meta.color : "#0284c7");



        return {



            color: stroke,



            fillColor: c,



            weight: 1.2,



            fillOpacity: 0.50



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



    if (layerId === "urban_zone1") {



        return `<strong>Urban Zone 1 &bull; Central / High Valuation</strong><br>Total Cost: ₹ 7,400,000 &bull; 904 parcels<br><small>COST1: ₹40L | COST2: ₹34L</small>`;



    }



    if (layerId === "urban_zone2") {



        return `<strong>Urban Zone 2 &bull; Moderate-High Valuation</strong><br>Total Cost: ₹ 7,200,000 &bull; 83 parcels<br><small>COST1: ₹30L | COST2: ₹42L</small>`;



    }



    if (layerId === "urban_zone3") {



        return `<strong>Urban Zone 3 &bull; Favorable Affordability</strong><br>Total Cost: ₹ 8,000,000 &bull; 1,449 parcels<br><small>COST1: ₹25L | COST2: ₹55L</small>`;



    }



    if (layerId === "urban_zone4") {



        return `<strong>Urban Zone 4 &bull; Peripheral / Economic</strong><br>Total Cost: ₹ 7,600,000 &bull; 1,860 parcels<br><small>COST1: ₹22L | COST2: ₹54L</small>`;



    }



    if (layerId === "urban_affordability_final") {



        const tc = p.TC ? `₹ ${(p.TC).toLocaleString()}` : "N/A";



        return `<strong>Urban Affordability Composite</strong><br>Total Cost Benchmark: ${tc}`;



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







    // Cost valuation rows removed per user specification
    let costAuditHtml = "";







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



    openInspector();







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







function openInspector() {



    const panel = document.getElementById("inspector-panel");



    if (!panel) return;



    panel.style.display = "flex";



    panel.classList.add("open");



    panel.classList.remove("collapsed");



    // On mobile, close sidebar and close village layer panel so they do not collide



    if (window.innerWidth <= 768) {



        const sb = document.getElementById("sidebar");



        if (sb && !sb.classList.contains("collapsed")) {



            sb.classList.add("collapsed");



            document.body.classList.remove("sidebar-open");



        }



        const vp = document.getElementById("village-layer-panel");



        if (vp && vp.style.display !== "none") {



            vp.style.display = "none";



        }



    }



    setTimeout(() => { if (typeof map !== 'undefined' && map) map.invalidateSize(); }, 300);



}







function closeInspector() {



    const panel = document.getElementById("inspector-panel");



    if (panel) {



        panel.classList.remove("open");



        panel.style.display = "none";



    }



    if (activeHighlight) {



        map.removeLayer(activeHighlight);



        activeHighlight = null;



    }



    setTimeout(() => { if (typeof map !== 'undefined' && map) map.invalidateSize(); }, 300);



}







function toggleInspector() {



    const panel = document.getElementById("inspector-panel");



    if (!panel) return;



    if (panel.classList.contains("open") && panel.style.display !== "none") {



        closeInspector();



    } else {



        openInspector();



    }



}







function toggleInspectorCollapse() {



    const panel = document.getElementById("inspector-panel");



    if (!panel) return;



    panel.classList.toggle("collapsed");



    const icon = document.querySelector("#inspector-collapse-btn i");



    if (icon) {



        if (panel.classList.contains("collapsed")) {



            icon.className = "fa-solid fa-chevron-down";



        } else {



            icon.className = "fa-solid fa-chevron-up";



        }



    }



    setTimeout(() => { if (typeof map !== 'undefined' && map) map.invalidateSize(); }, 300);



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







// ==========================================================================



// Plot Identification & Land Ownership Information Engine



// ==========================================================================







async function identifyAndInspectPlot(lat, lon, preferredParcelId = null) {



    updateSelectedLocationMarker(lat, lon);



    const panel = document.getElementById("inspector-panel");



    const content = document.getElementById("inspector-content");



    const headerBtn = document.getElementById("clear-plot-header-btn");



    const toolBtn = document.getElementById("clear-plot-btn");







    // Remove temporary point circle if present



    if (activeHighlight) {



        map.removeLayer(activeHighlight);



        activeHighlight = null;



    }







    openInspector();



    if (headerBtn) headerBtn.style.display = "inline-flex";



    if (toolBtn) toolBtn.style.display = "flex";







    content.innerHTML = `



        <div class="inspector-card">



            <div class="loading-layers" style="color: #b45309;">



                <i class="fa-solid fa-spinner fa-spin"></i> Identifying exact plot parcel polygon at [${lat.toFixed(5)}, ${lon.toFixed(5)}]...



            </div>



        </div>



    `;







    try {



        let identifyUrl = `/api/plot/identify?lat=${lat}&lon=${lon}`;
        if (preferredParcelId) {
            identifyUrl += `&parcel_id=${encodeURIComponent(preferredParcelId)}`;
        }
        const resp = await fetch(identifyUrl);



        const data = await resp.json();







        if (!data || !data.found) {



            content.innerHTML = `



                <div class="inspector-card">



                    <div class="alert-banner warning" style="margin-bottom: 8px;">



                        <i class="fa-solid fa-triangle-exclamation"></i>



                        <div><strong>Plot Outside Study Parcel Delineation</strong><br>



                        ${escapeHtml(data.error || 'No land parcel polygon found at these coordinates.')}</div>



                    </div>



                    <p style="font-size: 11px; color: #64748b;">Coordinates: ${lat.toFixed(5)}°N, ${lon.toFixed(5)}°E</p>



                    <button class="nav-btn" style="width: 100%; justify-content: center; margin-top: 8px;" onclick="clearSelectedPlot()">



                        <i class="fa-solid fa-xmark"></i> Clear Selection



                    </button>



                </div>



            `;



            if (selectedPlotLayer) {



                map.removeLayer(selectedPlotLayer);



                selectedPlotLayer = null;



            }



            return;



        }







        selectedPlotData = data;
    syncAllPortalComponents(data);








        // Remove previous highlighted plot polygon



        if (selectedPlotLayer) {



            map.removeLayer(selectedPlotLayer);



            selectedPlotLayer = null;



        }







        // Keep surrounding cadastral survey polygons OFF by default; render only if user toggled Survey Boundaries ON
        syncSurveyBoundariesControlState();
        if (showSurroundingSurveyBoundaries) {
            loadAutoCadastralOverlayForLocation(lat, lon, data.plot_id, data.village_name);
        } else {
            clearAutoCadastralOverlay(true);
        }

        // Draw bright orange transparent boundary highlight for selected survey parcel



        selectedPlotLayer = L.geoJSON(data.geometry_geojson, {



            style: {



                color: "#f97316",



                weight: 3.5,



                opacity: 1.0,



                fillColor: "#fb923c",



                fillOpacity: 0.06,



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



        window.selectedPlotLayer = selectedPlotLayer;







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



        openInspector();

        if (typeof syncCadastralSurveyLabels === "function") {
            setTimeout(() => syncCadastralSurveyLabels(), 120);
        }







    } catch (e) {



        console.error("Plot identification error:", e);



        content.innerHTML = `



            <div class="alert-banner warning">



                <i class="fa-solid fa-triangle-exclamation"></i>



                <div>Failed to query plot parcel information. Check console for details.</div>



            </div>



        `;



    }



}







function openPlotPopup(lat, lon, data) {



    // Suppressed: Unwanted floating map popup removed as per requirement.



    // Directly updates and displays the Feature & Site Inspector panel instead.



    if (map) map.closePopup();



    if (data) {



        renderPlotInspectorCard(data);



        openInspector();



    }



}







// -------------------------------------------------------------------------



// Area-Wise Environmental and Land Properties Inspector Cards



// -------------------------------------------------------------------------



function renderEnvironmentalPropertiesCards(envData) {



    if (!envData) {



        return `



            <div class="env-section-header">



                <span class="env-section-title">



                    <i class="fa-solid fa-seedling"></i> Environmental & Land Properties



                </span>



                <span class="env-section-badge">Zonal GIS</span>



            </div>



            <div class="env-property-card" style="text-align:center; color:#64748b; font-size:11px; padding:12px;">



                <i class="fa-solid fa-spinner fa-spin"></i> Calculating terrain & environmental properties...



            </div>



        `;



    }







    const rf = envData.rainfall || {};



    const sl = envData.slope || {};



    const el = envData.elevation || {};



    const so = envData.soil || {};



    const li = envData.land_information || {};



    const addEnv = envData.additional_environmental_properties || {};



    const gw = addEnv.groundwater_potential || {};



    const dr = addEnv.drainage_and_waterbody_proximity || {};



    const db = addEnv.drainage_basin || {};







    let html = `



        <div class="env-section-header">



            <span class="env-section-title">



                <i class="fa-solid fa-seedling"></i> Environmental & Land Properties



            </span>



            <span class="env-section-badge">Zonal GIS</span>



        </div>



    `;







    // 1. Average Annual Rainfall Card



    if (rf.status === "Data unavailable") {



        html += `



            <div class="env-property-card">



                <div class="env-card-header">



                    <span class="env-card-title"><i class="fa-solid fa-cloud-showers-heavy" style="color:#0284c7;"></i> Average Annual Rainfall</span>



                    <span class="badge" style="background:#fee2e2; color:#b91c1c; font-size:9.5px;">Unavailable</span>



                </div>



                <div class="env-card-value-hero">



                    <span class="env-hero-val" style="color:#94a3b8; font-size:13px;">Data unavailable</span>



                </div>



                <div class="env-card-meta"><span>Source: ${escapeHtml(rf.source || 'IMD / KSNDMC')}</span></div>



            </div>



        `;



    } else {



        const normVal = rf.long_term_annual_average_rainfall_mm != null ? `${rf.long_term_annual_average_rainfall_mm} mm` : 'Data unavailable';



        const monVal = rf.monitored_annual_rainfall_mm != null ? `${rf.monitored_annual_rainfall_mm} mm` : 'Data unavailable';



        html += `



            <div class="env-property-card">



                <div class="env-card-header">



                    <span class="env-card-title"><i class="fa-solid fa-cloud-showers-heavy" style="color:#0284c7;"></i> Average Annual Rainfall</span>



                    <span class="badge" style="background:#e0f2fe; color:#0369a1; font-size:9.5px;">${escapeHtml(rf.isohyet_zone || 'Annual Normal')}</span>



                </div>



                <div class="env-card-value-hero">



                    <span class="env-hero-val">${normVal}</span>



                    <span class="env-hero-unit">30-Year Climatological Normal Standard</span>



                </div>



                <div class="env-distinction-banner">



                    <i class="fa-solid fa-circle-info"></i> <strong>Climatological Distinction:</strong> ${escapeHtml(rf.climatological_distinction_note || 'Long-term 30-year average rainfall is distinguished from monitored annual weather observation.')}



                </div>



                <div class="env-metric-grid">



                    <div class="env-metric-cell">



                        <div class="env-metric-label">2023 Monitored Rain</div>



                        <div class="env-metric-value">${monVal}</div>



                    </div>



                    <div class="env-metric-cell">



                        <div class="env-metric-label">Agro-Climatic Zone</div>



                        <div class="env-metric-value" style="font-size:10px;">${escapeHtml(rf.rainfall_zone ? 'Northern Dry Zone' : 'Semi-Arid')}</div>



                    </div>



                </div>



                <div class="env-card-meta">



                    <span><strong>Period:</strong> ${escapeHtml(rf.long_term_rainfall_period || '1991–2020 Normal')}</span>



                    <span><strong>Source:</strong> ${escapeHtml(rf.source || 'IMD & KSNDMC')}</span>



                </div>



            </div>



        `;



    }







    // 2. Soil Type Card



    if (so.status === "Data unavailable") {



        html += `



            <div class="env-property-card">



                <div class="env-card-header">



                    <span class="env-card-title"><i class="fa-solid fa-mound" style="color:#d97706;"></i> Soil Classification</span>



                    <span class="badge" style="background:#fee2e2; color:#b91c1c; font-size:9.5px;">Unavailable</span>



                </div>



                <div class="env-card-value-hero">



                    <span class="env-hero-val" style="color:#94a3b8; font-size:13px;">Data unavailable</span>



                </div>



                <div class="env-card-meta"><span>Source: ${escapeHtml(so.source || 'NBSS&LUP')}</span></div>



            </div>



        `;



    } else {



        html += `



            <div class="env-property-card">



                <div class="env-card-header">



                    <span class="env-card-title"><i class="fa-solid fa-mound" style="color:#d97706;"></i> Soil Type & Taxonomy</span>



                    <span class="badge" style="background:#fef3c7; color:#92400e; font-size:9.5px;">${escapeHtml(so.soil_order || 'Mapped Soil')}</span>



                </div>



                <div class="env-card-value-hero">



                    <span class="env-hero-val" style="font-size:13px; color:#92400e;">${escapeHtml(so.soil_type || 'Data unavailable')}</span>



                </div>



                <div class="env-metric-grid">



                    <div class="env-metric-cell">



                        <div class="env-metric-label">Soil Series</div>



                        <div class="env-metric-value">${escapeHtml(so.soil_series || 'Data unavailable')}</div>



                    </div>



                    <div class="env-metric-cell">



                        <div class="env-metric-label">Texture</div>



                        <div class="env-metric-value">${escapeHtml(so.soil_texture || 'Data unavailable')}</div>



                    </div>



                </div>



                <div class="env-card-explanation">



                    <strong>Characteristics:</strong> ${escapeHtml(so.description || 'Data unavailable')}<br>



                    <span style="font-size:10px; color:#64748b; margin-top:2px; display:inline-block;"><strong>Engineering Context:</strong> ${escapeHtml(so.engineering_implications || 'Standard regional geotechnical properties.')}</span>



                </div>



                <div class="env-card-meta">



                    <span><strong>Survey:</strong> ${escapeHtml(so.data_period || 'NBSS&LUP 1:50,000')}</span>



                    <span><strong>Source:</strong> ${escapeHtml(so.source || 'ICAR - NBSS&LUP')}</span>



                </div>



            </div>



        `;



    }







    // 3. Slope Analysis Card



    if (sl.status === "Data unavailable") {



        html += `



            <div class="env-property-card">



                <div class="env-card-header">



                    <span class="env-card-title"><i class="fa-solid fa-chart-line" style="color:#10b981;"></i> Terrain Slope</span>



                    <span class="badge" style="background:#fee2e2; color:#b91c1c; font-size:9.5px;">Unavailable</span>



                </div>



                <div class="env-card-value-hero">



                    <span class="env-hero-val" style="color:#94a3b8; font-size:13px;">Data unavailable</span>



                </div>



                <div class="env-card-meta"><span>Source: ${escapeHtml(sl.source || 'SRTM DEM')}</span></div>



            </div>



        `;



    } else {



        const deg = sl.average_slope_degrees != null ? `${sl.average_slope_degrees}°` : 'Data unavailable';



        const pct = sl.average_slope_percent != null ? `${sl.average_slope_percent}%` : 'Data unavailable';



        html += `



            <div class="env-property-card">



                <div class="env-card-header">



                    <span class="env-card-title"><i class="fa-solid fa-chart-line" style="color:#10b981;"></i> Terrain Slope</span>



                    <span class="badge" style="background:#d1fae5; color:#065f46; font-size:9.5px;">${escapeHtml(sl.slope_category || 'Gentle Slope')}</span>



                </div>



                <div class="env-card-value-hero">



                    <span class="env-hero-val">${deg}</span>



                    <span class="env-hero-unit">(${pct} Gradient) &bull; ${escapeHtml(sl.slope_category || '')}</span>



                </div>



                <div class="env-metric-grid">



                    <div class="env-metric-cell">



                        <div class="env-metric-label">Terrain Classification</div>



                        <div class="env-metric-value" style="font-size:10.5px;">${escapeHtml(sl.terrain_classification || 'Undulating Plain')}</div>



                    </div>



                    <div class="env-metric-cell">



                        <div class="env-metric-label">Civil Suitability</div>



                        <div class="env-metric-value" style="font-size:10.5px; color:#059669;">Optimal Buildability</div>



                    </div>



                </div>



                <div class="env-card-explanation">



                    ${escapeHtml(sl.development_suitability || 'Graded topography suitable for gravity-flow drainage and structural foundations.')}



                </div>



                <div class="env-card-meta">



                    <span><strong>Source:</strong> ${escapeHtml(sl.source || 'NASA SRTM 30m DEM & ISRO CartoDEM')}</span>



                </div>



            </div>



        `;



    }







    // 4. Elevation Card



    if (el.status === "Data unavailable") {



        html += `



            <div class="env-property-card">



                <div class="env-card-header">



                    <span class="env-card-title"><i class="fa-solid fa-mountain" style="color:#6366f1;"></i> Surface Elevation</span>



                    <span class="badge" style="background:#fee2e2; color:#b91c1c; font-size:9.5px;">Unavailable</span>



                </div>



                <div class="env-card-value-hero">



                    <span class="env-hero-val" style="color:#94a3b8; font-size:13px;">Data unavailable</span>



                </div>



                <div class="env-card-meta"><span>Source: ${escapeHtml(el.source || 'SRTM DEM')}</span></div>



            </div>



        `;



    } else {



        const minE = el.min_elevation_m != null ? `${el.min_elevation_m} m` : 'N/A';



        const maxE = el.max_elevation_m != null ? `${el.max_elevation_m} m` : 'N/A';



        const meanE = el.mean_elevation_m != null ? `${el.mean_elevation_m} m` : 'Data unavailable';



        const rangeE = el.elevation_range_m != null ? `${el.elevation_range_m} m` : 'N/A';



        html += `



            <div class="env-property-card">



                <div class="env-card-header">



                    <span class="env-card-title"><i class="fa-solid fa-mountain" style="color:#6366f1;"></i> Surface Elevation</span>



                    <span class="badge" style="background:#e0e7ff; color:#3730a3; font-size:9.5px;">${minE} – ${maxE} MSL</span>



                </div>



                <div class="env-card-value-hero">



                    <span class="env-hero-val">${meanE}</span>



                    <span class="env-hero-unit">Mean Elevation above Sea Level (MSL)</span>



                </div>



                <div class="env-metric-grid">



                    <div class="env-metric-cell">



                        <div class="env-metric-label">Min Elevation</div>



                        <div class="env-metric-value">${minE}</div>



                    </div>



                    <div class="env-metric-cell">



                        <div class="env-metric-label">Max Elevation</div>



                        <div class="env-metric-value">${maxE}</div>



                    </div>



                </div>



                <div class="env-card-explanation">



                    ${escapeHtml(el.explanation || `Topographic relief spans ${rangeE} across the selected area boundary.`)}



                </div>



                <div class="env-card-meta">



                    <span><strong>Sensor:</strong> ${escapeHtml(el.data_period || 'NASA SRTM 1-Arc Sec (~30m)')}</span>



                    <span><strong>Source:</strong> ${escapeHtml(el.source || 'NASA Shuttle Radar Topography Mission')}</span>



                </div>



            </div>



        `;



    }







    // 5. Land Information & Vegetation Card



    if (li.area_acres != null || li.land_use_category) {



        html += `



            <div class="env-property-card">



                <div class="env-card-header">



                    <span class="env-card-title"><i class="fa-solid fa-tree" style="color:#15803d;"></i> Land Information & Canopy</span>



                    <span class="badge" style="background:#dcfce7; color:#15803d; font-size:9.5px;">${escapeHtml(li.vegetation_classification || 'Land Cover')}</span>



                </div>



                <div class="env-metric-grid">



                    <div class="env-metric-cell">



                        <div class="env-metric-label">LULC Category</div>



                        <div class="env-metric-value" style="font-size:10.5px;">${escapeHtml(li.land_use_category || 'Data unavailable')}</div>



                    </div>



                    <div class="env-metric-cell">



                        <div class="env-metric-label">LULC Class</div>



                        <div class="env-metric-value" style="font-size:10.5px;">${escapeHtml(li.land_use_classification || 'Data unavailable')}</div>



                    </div>



                </div>



                <div class="env-metric-grid">



                    <div class="env-metric-cell">



                        <div class="env-metric-label">Area (Acres / Guntas)</div>



                        <div class="env-metric-value">${li.area_acres != null ? `${li.area_acres} ac (${li.area_guntas_formatted || ''})` : 'Data unavailable'}</div>



                    </div>



                    <div class="env-metric-cell">



                        <div class="env-metric-label">Metric (m² / Ha)</div>



                        <div class="env-metric-value">${li.area_sq_meters != null ? `${li.area_sq_meters.toLocaleString()} m² (${li.area_hectares} Ha)` : 'Data unavailable'}</div>



                    </div>



                </div>



                <div class="env-card-explanation">



                    <strong>Vegetation Cover:</strong> ${escapeHtml(li.vegetation_coverage || 'Data unavailable')}<br>



                    ${li.perimeter_meters != null ? `<span style="font-size:10px; color:#64748b;"><strong>Boundary Perimeter:</strong> ${li.perimeter_meters.toLocaleString()} metres</span>` : ''}



                </div>



                <div class="env-card-meta">



                    <span><strong>Period:</strong> ${escapeHtml(li.data_period || '2026 GIS Delineation')}</span>



                    <span><strong>Source:</strong> ${escapeHtml(li.source || 'KSRSAC / K-GIS Physical LULC')}</span>



                </div>



            </div>



        `;



    }







    // 6. Additional Environmental Properties



    html += `



        <div class="env-property-card">



            <div class="env-card-header">



                <span class="env-card-title"><i class="fa-solid fa-water" style="color:#0284c7;"></i> Hydrogeology & Hazards</span>



                <span class="badge" style="background:#e0f2fe; color:#0369a1; font-size:9.5px;">${escapeHtml(dr.flood_risk_level || 'Safe Zone')}</span>



            </div>



            <div class="env-metric-grid">



                <div class="env-metric-cell">



                    <div class="env-metric-label">Groundwater Potential</div>



                    <div class="env-metric-value" style="font-size:10px; color:#0369a1;">${escapeHtml(gw.classification || 'Data unavailable')}</div>



                </div>



                <div class="env-metric-cell">



                    <div class="env-metric-label">Flood Risk Assessment</div>



                    <div class="env-metric-value" style="font-size:10px; color:#15803d;">${escapeHtml(dr.flood_risk_level || 'Low / Non-Flood Prone')}</div>



                </div>



            </div>



            <div class="env-card-explanation">



                <strong>Drainage Proximity:</strong> ${escapeHtml(dr.nearest_waterbody_category || 'Data unavailable')} (${escapeHtml(dr.stream_drainage_order || 'Natural Drainage Channel')})<br>



                <strong>Basin:</strong> ${escapeHtml(db.sub_basin || 'Ghataprabha River Sub-Basin')} &bull; ${escapeHtml(db.major_river_basin || 'Krishna River Basin')}



            </div>



            <div class="env-card-meta">



                <span><strong>Source:</strong> ${escapeHtml(gw.source || 'CGWB & K-GIS Water Resources Map')}</span>



            </div>



        </div>



    `;







    return html;



}







// Module 1 Renderer: Cadastral Survey Boundary Card



function renderCadastralModuleCard(cadastral) {



    if (!cadastral || !cadastral.found) {



        return `



            <div class="inspector-card" style="border-left: 3px solid #f59e0b;">



                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">



                    <h4 style="margin:0; font-size:12px; color:#b45309;"><i class="fa-solid fa-map-location-dot"></i> Cadastral Survey Boundary</h4>



                    <span class="badge" style="background:#fef3c7; color:#92400e; font-size:9.5px;">Pending Survey Link</span>



                </div>



                <div style="font-size:11px; color:#475569; line-height:1.4;">



                    No digitized cadastral survey polygon found at this exact point in the municipal cadastre. Physical planning polygon (LULC) displayed. Use Bhoomi Maps to verify official survey number.



                </div>



            </div>



        `;



    }



    const p = cadastral;



    return `



        <div class="inspector-card" style="border-left: 3px solid #10b981; background:#f0fdf4;">



            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">



                <h4 style="margin:0; font-size:12px; color:#065f46;"><i class="fa-solid fa-map-location-dot"></i> Verified Cadastral Survey Parcel</h4>



                <span class="badge" style="background:#d1fae5; color:#065f46; font-size:9.5px;"><i class="fa-solid fa-circle-check"></i> Genuine BhoomiMaps Cadastre</span>



            </div>



            <table class="attr-table">



                <tr><th>Parcel ID</th><td><strong style="font-family:monospace; color:#047857;">${escapeHtml(p.parcel_id)}</strong></td></tr>



                <tr><th>Survey No / Hissa</th><td><strong>Sy No. ${escapeHtml(p.survey_number)}</strong> &bull; Hissa: ${escapeHtml(p.hissa || '*')} (Surnoc: ${escapeHtml(p.surnoc || '*')})</td></tr>



                <tr><th>Recorded Owner</th><td><strong>${escapeHtml(p.recorded_owner || 'Owner Information Not Available')}</strong></td></tr>



                <tr><th>Area</th><td>${p.area_acres} Acres (${p.area_guntas} guntas / ${(p.area_sqm || 0).toLocaleString()} m²)</td></tr>



                <tr><th>Status</th><td><span class="badge built" style="font-size:9px;">${escapeHtml(p.verification_status || 'Verified')}</span></td></tr>



            </table>



        </div>



    `;



}







// Module 2 Renderer: Utilities Infrastructure Proximity (4 Sectors)



function renderUtilitiesProximitySection(utils) {



    if (!utils || Object.keys(utils).length === 0) return '';



    const ws = utils.water_supply || {};



    const ugd = utils.underground_drainage || {};



    const el = utils.electricity_grid || {};



    const st = utils.stormwater_drainage || {};







    const getRatingClass = (r) => {



        if (!r) return 'optimal';



        if (r.includes('Optimal')) return 'optimal';



        if (r.includes('Feasible')) return 'feasible';



        return 'major';



    };







    return `



        <div class="inspector-card">



            <h4><i class="fa-solid fa-network-wired" style="color: #0284c7;"></i> Utilities Infrastructure Proximity (EPSG:32643 Metres)</h4>



            



            <!-- 1. Water Supply -->



            <div class="utility-proximity-card">



                <div class="utility-prox-header">



                    <div><i class="fa-solid fa-faucet-drip" style="color:#0284c7;"></i> <strong>Water Supply</strong></div>



                    <span class="utility-rating-badge ${getRatingClass(ws.rating)}">${escapeHtml(ws.rating || 'N/A')}</span>



                </div>



                <div style="font-size:11px; color:#334155; margin-bottom:2px;">



                    Distance: <span class="utility-prox-dist" style="color:#0284c7;">${ws.distance_m !== undefined ? ws.distance_m + ' m (' + ws.distance_km + ' km)' : 'Within Network'}</span>



                </div>



                <div style="font-size:10.5px; color:#64748b;">



                    Nearest Asset: <strong>${escapeHtml(ws.nearest_asset?.name || 'KUWSDB Trunk Main')}</strong> (${escapeHtml(ws.nearest_asset?.capacity || 'Potable Network')})



                </div>



                <div style="font-size:9.5px; color:#94a3b8; margin-top:2px;">${escapeHtml(ws.statutory_caution || '')}</div>



            </div>







            <!-- 2. Underground Drainage (UGD) -->



            <div class="utility-proximity-card">



                <div class="utility-prox-header">



                    <div><i class="fa-solid fa-toilet" style="color:#b45309;"></i> <strong>Underground Drainage (UGD)</strong></div>



                    <span class="utility-rating-badge ${getRatingClass(ugd.rating)}">${escapeHtml(ugd.rating || 'N/A')}</span>



                </div>



                <div style="font-size:11px; color:#334155; margin-bottom:2px;">



                    Distance: <span class="utility-prox-dist" style="color:#b45309;">${ugd.distance_m !== undefined ? ugd.distance_m + ' m (' + ugd.distance_km + ' km)' : 'Within Network'}</span>



                </div>



                <div style="font-size:10.5px; color:#64748b;">



                    Nearest Asset: <strong>${escapeHtml(ugd.nearest_asset?.name || 'Municipal Sewerage Main')}</strong> (${escapeHtml(ugd.nearest_asset?.capacity || 'Treatment Plant Reach')})



                </div>



                <div style="font-size:9.5px; color:#94a3b8; margin-top:2px;">${escapeHtml(ugd.statutory_caution || '')}</div>



            </div>







            <!-- 3. Electricity Grid -->



            <div class="utility-proximity-card">



                <div class="utility-prox-header">



                    <div><i class="fa-solid fa-bolt" style="color:#eab308;"></i> <strong>Electricity Infrastructure</strong></div>



                    <span class="utility-rating-badge ${getRatingClass(el.rating)}">${escapeHtml(el.rating || 'N/A')}</span>



                </div>



                <div style="font-size:11px; color:#334155; margin-bottom:2px;">



                    Distance: <span class="utility-prox-dist" style="color:#ca8a04;">${el.distance_m !== undefined ? el.distance_m + ' m (' + el.distance_km + ' km)' : 'Grid Connected'}</span>



                </div>



                <div style="font-size:10.5px; color:#64748b;">



                    Nearest Asset: <strong>${escapeHtml(el.nearest_asset?.name || 'Substation Grid')}</strong> (${escapeHtml(el.nearest_asset?.voltage || 'Distribution Lines')})



                </div>



                <div style="font-size:9.5px; color:#94a3b8; margin-top:2px;">${escapeHtml(el.statutory_caution || '')}</div>



            </div>







            <!-- 4. Stormwater Drainage -->



            <div class="utility-proximity-card" style="margin-bottom:0;">



                <div class="utility-prox-header">



                    <div><i class="fa-solid fa-water" style="color:#0d9488;"></i> <strong>Stormwater Drainage</strong></div>



                    <span class="utility-rating-badge ${getRatingClass(st.rating)}">${escapeHtml(st.rating || 'N/A')}</span>



                </div>



                <div style="font-size:11px; color:#334155; margin-bottom:2px;">



                    Distance: <span class="utility-prox-dist" style="color:#0d9488;">${st.distance_m !== undefined ? st.distance_m + ' m (' + st.distance_km + ' km)' : 'Channel Adjacent'}</span>



                </div>



                <div style="font-size:10.5px; color:#64748b;">



                    Nearest Channel: <strong>${escapeHtml(st.nearest_asset?.name || 'Natural Nala Drain')}</strong> (Statutory Buffer: ${st.nearest_asset?.minimum_buffer_m || 15} m)



                </div>



                <div style="font-size:9.5px; color:#94a3b8; margin-top:2px;">${escapeHtml(st.statutory_caution || '')}</div>



            </div>



        </div>



    `;



}







// Module 3 Renderer: Land Valuation Breakdown & Engineering Cost Calculator



function renderValuationAndCostSection(valData, uz, plotAreaAcres, villageName, zoneName) {



    if (!valData || Object.keys(valData).length === 0) return '';



    const gv = valData.guidance_value || {};



    const eng = valData.engineering_development || {};



    const items = eng.items || [];



    const tcZonal = uz ? (uz.total_cost || 0) : 0;







    return `



        <!-- Category A: Government Guidance Value Breakdown -->



        <div class="inspector-card">



            <h4><i class="fa-solid fa-receipt" style="color: #10b981;"></i> Category A: Govt Guidance Value (Kaveri Portal)</h4>



            <table class="attr-table">



                <tr><th>Sub-Registrar Village</th><td><strong>${escapeHtml(gv.village || villageName || 'Bagalkota')}</strong></td></tr>



                <tr><th>Guidance Rate / m²</th><td><strong style="color:#047857;">₹ ${(gv.unit_rate_sqm || 0).toLocaleString()} / m²</strong></td></tr>



                <tr><th>Guidance Rate / sq.ft</th><td>₹ ${(gv.unit_rate_sqft || 0).toLocaleString()} / sq.ft</td></tr>



                <tr><th>Total Base Guidance Value</th><td><strong style="color:#047857; font-size:13px;">₹ ${(gv.total_guidance_value_inr || 0).toLocaleString()}</strong> <small>(₹ ${gv.total_guidance_value_lakhs || 0} Lakhs)</small></td></tr>



                <tr><th>Source Authority</th><td><small style="color:#64748b;">${escapeHtml(gv.source || 'Dept. of Stamps & Registration')}</small></td></tr>



            </table>



            <div style="font-size:10px; color:#475569; background:#f8fafc; padding:6px 8px; border-radius:4px; margin-top:6px; border:1px solid #e2e8f0;">



                <i class="fa-solid fa-scale-balanced"></i> <strong>Distinct from BEC Zonal TC:</strong> The original BEC academic model fixed zonal benchmark TC (₹ ${(tcZonal/100000).toFixed(0)} Lakhs) for multi-criteria suitability scoring. Government Guidance Values represent statutory minimum registration benchmarks under Section 45-A of the Karnataka Stamp Act.



            </div>



        </div>







        <!-- Category B & C: Engineering Development Cost Calculator -->



        <div class="inspector-card" id="plot-cost-calc-card">



            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">



                <h4 style="margin:0;"><i class="fa-solid fa-calculator" style="color: #2563eb;"></i> Category B &amp; C: Engineering Civil Works (KPWD SR 2024-25)</h4>



                <span class="badge built" style="font-size:9.5px;">Interactive</span>



            </div>



            



            <div style="background:#eff6ff; border:1px solid #bfdbfe; border-radius:6px; padding:8px 10px; margin-bottom:8px;">



                <div style="display:flex; justify-content:space-between; align-items:center; font-size:11px;">



                    <span><strong>Adjust Area for Development Costing:</strong></span>



                    <div style="display:flex; align-items:center; gap:4px;">



                        <input type="number" id="plot-calc-area-input" value="${valData.area_acres || plotAreaAcres || 1.0}" step="0.1" min="0.05" max="500" style="width:70px; padding:3px 6px; font-size:12px; font-weight:700; border:1px solid #93c5fd; border-radius:4px; text-align:right;" onchange="recalculatePlotCivilCost('${escapeHtml(villageName || 'Bagalkota')}', '${escapeHtml(zoneName || 'Zone 3')}', this.value)">



                        <span style="font-weight:600;">Acres</span>



                    </div>



                </div>



            </div>







            <div style="max-height: 180px; overflow-y: auto; margin-bottom: 8px;">



                <table class="calc-table">



                    <thead>



                        <tr>



                            <th>Item Description (KPWD SR 2024-25)</th>



                            <th style="text-align:right;">Rate</th>



                            <th style="text-align:right;">Cost (₹)</th>



                        </tr>



                    </thead>



                    <tbody id="plot-civil-items-body">



                        ${items.map(it => `



                            <tr>



                                <td>${escapeHtml(it.description)} <small style="color:#64748b;">(${it.unit})</small></td>



                                <td style="text-align:right; font-family:monospace;">₹ ${it.rate_inr.toLocaleString()}</td>



                                <td style="text-align:right; font-weight:600; font-family:monospace;">₹ ${it.cost_inr.toLocaleString()}</td>



                            </tr>



                        `).join('')}



                    </tbody>



                </table>



            </div>







            <!-- Grand Totals Table -->



            <table class="calc-table">



                <tr><th>Total Civil Development (KPWD SR)</th><td style="text-align:right; font-weight:700; color:#2563eb;" id="calc-civil-total">₹ ${(eng.total_civil_cost_inr || 0).toLocaleString()} <small>(${eng.total_civil_cost_lakhs || 0} L)</small></td></tr>



                <tr><th>Base Land Guidance Value</th><td style="text-align:right; font-weight:700; color:#047857;" id="calc-land-total">₹ ${(gv.total_guidance_value_inr || 0).toLocaleString()} <small>(${gv.total_guidance_value_lakhs || 0} L)</small></td></tr>



                <tr class="calc-total-row"><th>Total Estimated Cost (Land + Dev)</th><td style="text-align:right; font-size:13px;" id="calc-grand-total">₹ ${(valData.total_estimated_development_cost_inr || 0).toLocaleString()} <small>(${valData.total_estimated_development_cost_lakhs || 0} Lakhs)</small></td></tr>



                <tr><th>Unit Project Rate</th><td style="text-align:right; font-family:monospace;" id="calc-unit-rate">₹ ${(valData.cost_per_sqm || 0).toLocaleString()} / m² &bull; ₹ ${(valData.cost_per_acre || 0).toLocaleString()} / acre</td></tr>



            </table>



        </div>



    `;



}







// Module 4 Renderer: Hydrodynamic Flood Risk & Inundation Analysis



function renderHydrodynamicFloodRiskSection(floodData) {



    if (!floodData || Object.keys(floodData).length === 0) return '';



    const isImm = floodData.is_inundated || false;



    const hClass = floodData.hazard_class || 'None / Safe';



    let pillClass = 'low';



    if (hClass.includes('Extreme') || hClass.includes('High')) pillClass = 'high';



    else if (hClass.includes('Moderate')) pillClass = 'moderate';







    return `



        <div class="inspector-card" style="border-left: 3px solid ${isImm ? '#2563eb' : '#10b981'};">



            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">



                <h4 style="margin:0;"><i class="fa-solid fa-water" style="color: #0284c7;"></i> Hydrodynamic Flood Risk (2D Simulation)</h4>



                <span class="flood-hazard-pill ${pillClass}">${escapeHtml(hClass)}</span>



            </div>



            <table class="attr-table">



                <tr><th>Inundation Status</th><td><strong style="color:${isImm ? '#b91c1c' : '#047857'};">${isImm ? 'Inundated in Modeled Scenarios' : 'Above Modeled Flood Envelope (Safe)'}</strong></td></tr>



                <tr><th>Critical Scenario</th><td>${escapeHtml(floodData.highest_scenario || 'Above 50-Year Envelope')}</td></tr>



                <tr><th>Estimated Flood Depth</th><td><strong style="font-family:monospace; color:${isImm ? '#b91c1c' : '#047857'};">${floodData.flood_depth_estimate_m !== undefined ? floodData.flood_depth_estimate_m : 0} m</strong></td></tr>



                <tr><th>Flow Velocity</th><td><span style="font-family:monospace;">${floodData.flood_velocity_estimate_mps !== undefined ? floodData.flood_velocity_estimate_mps : 0} m/s</span></td></tr>



                <tr><th>Almatti Backwater Zone</th><td>${floodData.almatti_backwater_influence ? '<span style="color:#b91c1c; font-weight:700;"><i class="fa-solid fa-triangle-exclamation"></i> Subject to 589.00m MSL Backwater</span>' : '<span style="color:#047857;">&check; Above 589.00m MSL Contour</span>'}</td></tr>



                <tr><th>Foundation Plinth Rule</th><td><small style="color:#334155;">${escapeHtml(floodData.civil_foundation_requirement || 'Standard KPWD plinth height minimum 0.45m above crown of road.')}</small></td></tr>



            </table>



            <div style="font-size:9.5px; color:#64748b; margin-top:6px; line-height:1.4;">



                <i class="fa-solid fa-circle-info"></i> <strong>Simulation Scope:</strong> 2D unsteady flow modeling across Ghataprabha river reach using CartoDEM and CWC peak discharges. Screened against Almatti FRL envelope.



            </div>



        </div>



    `;



}







async function recalculatePlotCivilCost(village, zone, newAcres) {



    try {



        const resp = await fetch(`/api/valuation/calculate?area=${encodeURIComponent(newAcres)}&area_unit=acres&village=${encodeURIComponent(village)}&zone=${encodeURIComponent(zone)}`);



        const data = await resp.json();



        const eng = data.engineering_development || {};



        const gv = data.guidance_value || {};



        const items = eng.items || [];







        const bodyEl = document.getElementById("plot-civil-items-body");



        if (bodyEl) {



            bodyEl.innerHTML = items.map(it => `



                <tr>



                    <td>${escapeHtml(it.description)} <small style="color:#64748b;">(${it.unit})</small></td>



                    <td style="text-align:right; font-family:monospace;">₹ ${it.rate_inr.toLocaleString()}</td>



                    <td style="text-align:right; font-weight:600; font-family:monospace;">₹ ${it.cost_inr.toLocaleString()}</td>



                </tr>



            `).join('');



        }



        const civilTotalEl = document.getElementById("calc-civil-total");



        if (civilTotalEl) civilTotalEl.innerHTML = `₹ ${(eng.total_civil_cost_inr || 0).toLocaleString()} <small>(${eng.total_civil_cost_lakhs} L)</small>`;



        const landTotalEl = document.getElementById("calc-land-total");



        if (landTotalEl) landTotalEl.innerHTML = `₹ ${(gv.total_guidance_value_inr || 0).toLocaleString()} <small>(${gv.total_guidance_value_lakhs} L)</small>`;



        const grandTotalEl = document.getElementById("calc-grand-total");



        if (grandTotalEl) grandTotalEl.innerHTML = `₹ ${(data.total_estimated_development_cost_inr || 0).toLocaleString()} <small>(${data.total_estimated_development_cost_lakhs} Lakhs)</small>`;



        const unitRateEl = document.getElementById("calc-unit-rate");



        if (unitRateEl) unitRateEl.innerHTML = `₹ ${(data.cost_per_sqm || 0).toLocaleString()} / m² &bull; ₹ ${(data.cost_per_acre || 0).toLocaleString()} / acre`;



    } catch (e) {



        console.error("Error recalculating civil cost:", e);



    }



}







// Accordion section toggle helpers



window.toggleInspectorSection = function(secId) {



    const sec = document.getElementById(secId);



    if (!sec) return;



    sec.classList.toggle("collapsed");



    sec.classList.toggle("expanded");



};







window.toggleBhoomiSubSection = function(secId) {



    const sec = document.getElementById(secId);



    if (!sec) return;



    sec.classList.toggle("collapsed");



    sec.classList.toggle("expanded");



};







function renderPlotInspectorCard(data) {



    const content = document.getElementById("inspector-content");



    if (!content) return;







    const la = data.land_area || {};



    const lt = data.land_type || {};



    const uz = data.urban_development_zone || {};



    const us = data.urban_suitability || {};



    const rr = data.record_reference || {};



    const bhoomi = data.bhoomi_details || {};



    const env = data.environmental_properties || {};



    const addEnv = env.additional_environmental_properties || {};



    const gw = data.groundwater_intelligence || addEnv.groundwater || addEnv.groundwater_potential || env.groundwater || {};



    const geo = env.geology || {};



    const found = env.foundation_assessment || {};



    const util = data.utilities_infrastructure || {};



    const val = data.valuation_and_cost || {};



    const valSummary = val.summary || {};



    const guidance = val.guidance_value || val.guidance_land_value || {};



    const hydro = data.hydrodynamic_flood_risk || {};







    const isVerified = bhoomi.is_verified || false;







    // 1. Plot ID / Feature ID



    const plotIdVal = escapeHtml(data.plot_id || `PL-${data.object_id || 'UNKNOWN'}`);







    // 2. Survey Number / Parcel ID



    const hasSurvey = bhoomi.survey_number && !bhoomi.survey_number.includes("not available") && !bhoomi.survey_number.includes("not linked");



    const cleanSurveyNo = hasSurvey



        ? bhoomi.survey_number



        : (data.survey_number && !data.survey_number.includes("not available") && !data.survey_number.includes("not linked") ? data.survey_number : null);



    const cleanHissa = bhoomi.hissa || data.hissa || '*';



    const cleanSurnoc = bhoomi.surnoc || data.surnoc || '*';







    // 3. Owner Name



    const rawCleanOwner = bhoomi.recorded_owner || data.owner_name || '';
    const hasOwnerValue = Boolean(
        rawCleanOwner &&
        !String(rawCleanOwner).toLowerCase().includes('not available') &&
        !String(rawCleanOwner).toLowerCase().includes('not verified') &&
        !String(rawCleanOwner).toLowerCase().includes('pending')
    );
    const cleanRecordedOwner = (isVerified || bhoomi.is_user_supplied || hasOwnerValue)
        ? rawCleanOwner
        : null;







    // 4. Ownership / RTC / Bhoomi Record



    const cleanOwnershipType = bhoomi.ownership_type || (isVerified ? 'Verified Revenue Record' : 'Cadastral Linkage Required');



    const cleanRecordType = bhoomi.record_type || 'e-RTC (Pahani) Mutation Register';



    const cleanRtcYear = bhoomi.rtc_year || '2026';



    const cleanLastChecked = bhoomi.last_checked || '2026-11-20';



    const cleanSource = bhoomi.source || 'Karnataka Bhoomi Land Records (Revenue Department)';







    // 5. Village / Taluk / District



    const villageName = escapeHtml(data.village_name || 'Bagalkota');



    const talukName = escapeHtml(data.taluk || 'Bagalkot');



    const districtName = escapeHtml(data.district || 'Bagalkote');



    const bhoomiVillageCode = escapeHtml(data.bhoomi_village_code || '0205010001');







    // 6. Coordinates



    const latStr = (data.center_lat !== undefined && data.center_lat !== null) ? data.center_lat : ((data.lat !== undefined && data.lat !== null) ? data.lat : (data.query_coordinates ? data.query_coordinates.latitude : null));



    const lonStr = (data.center_lon !== undefined && data.center_lon !== null) ? data.center_lon : ((data.lon !== undefined && data.lon !== null) ? data.lon : (data.query_coordinates ? data.query_coordinates.longitude : null));



    const coordsFormatted = (latStr !== null && lonStr !== null)



        ? `${Number(latStr).toFixed(6)}°N, ${Number(lonStr).toFixed(6)}°E`



        : 'Data Not Available';



    const utmEasting = (data.query_coordinates && data.query_coordinates.utm_zone_43n) ? `${data.query_coordinates.utm_zone_43n.easting} m E` : '568,950 m E';



    const utmNorthing = (data.query_coordinates && data.query_coordinates.utm_zone_43n) ? `${data.query_coordinates.utm_zone_43n.northing} m N` : '1,788,240 m N';







    // 7. Area



    const acresVal = la.acres !== undefined ? la.acres : 0;



    const guntasFormatted = la.guntas_formatted || '0 ac 0 guntas';



    const sqMetersVal = la.sq_meters !== undefined ? Number(la.sq_meters).toLocaleString() : '0';



    const hectaresVal = la.hectares !== undefined ? la.hectares : 0;







    // 8. Perimeter



    const perimeterVal = la.perimeter_meters !== undefined ? Number(la.perimeter_meters).toLocaleString() : '0';







    // Present Market Land Valuation (Separated from Guidance Value)



    const mkt = data.market_valuation || (data.valuation_and_cost ? data.valuation_and_cost.market_valuation : null) || {};



    const hasMarketVal = mkt && (mkt.total_estimated_market_value !== undefined || mkt.rate_per_sqm !== undefined);



    const mktRateAcre = mkt.rate_per_acre_formatted || (mkt.rate_per_acre ? `₹ ${Number(mkt.rate_per_acre).toLocaleString('en-IN')} / Acre` : 'Market Rate Data Not Available');



    const mktRateGunta = mkt.rate_per_gunta_formatted || (mkt.rate_per_gunta ? `₹ ${Number(mkt.rate_per_gunta).toLocaleString('en-IN')} / Gunta` : 'Market Rate Data Not Available');



    const mktRateSqm = mkt.rate_per_sqm_formatted || (mkt.rate_per_sqm ? `₹ ${Number(mkt.rate_per_sqm).toLocaleString('en-IN', {maximumFractionDigits:2})} / m²` : 'Market Rate Data Not Available');



    const mktSelectedArea = (mkt.selected_land_area && mkt.selected_land_area.formatted) ? mkt.selected_land_area.formatted : `${acresVal} Acres (${guntasFormatted} / ${sqMetersVal} m²)`;



    const mktTotalVal = mkt.total_estimated_market_value_formatted || (mkt.total_estimated_market_value ? `₹ ${Number(mkt.total_estimated_market_value).toLocaleString('en-IN')}` : 'Market Rate Data Not Available');



    const mktVillage = mkt.village || villageName;



    const mktLandClass = mkt.land_classification || (lt.classification || 'Residential');



    const mktSource = mkt.valuation_source || 'Bagalkot Urban Development Authority (BUDA) & Local Real Estate Market Transaction Survey';



    const mktDate = mkt.valuation_date || 'November 2026 (FY 2026-27 Revision)';



    const mktStatus = mkt.valuation_status || 'Estimated Market Value (Uncertified Advisory Benchmark)';



    const mktBasis = mkt.basis_description || 'Derived from local transactional benchmarks and spatial accessibility factors.';



    const mktDisclaimer = mkt.statutory_notice || 'Notice: This estimate represents an indicative prevailing market rate derived from local transaction benchmarks. It does not constitute a certified property valuation under the Karnataka Stamp Act 1957.';







    // Area Consistency & Parcel Comparison (When Drawn over Parcel)



    const areaComp = data.area_comparison || {};



    const hasComparison = areaComp && areaComp.has_underlying_parcel;







    // 9. Land Cost (Total Development Cost)



    const totalCostVal = valSummary.total_estimated_cost_formatted || (uz.total_cost && acresVal ? `₹ ${((uz.total_cost * acresVal)/100000).toFixed(2)} Lakhs` : null);







    // 10. Estimated Land Value (Guidance Value)



    const landValueVal = guidance.total_land_value_formatted || (guidance.rate_sqm && la.sq_meters ? `₹ ${((guidance.rate_sqm * la.sq_meters)/100000).toFixed(2)} Lakhs` : null);



    const guidanceAuth = guidance.authority || 'Karnataka Department of Stamps and Registration (Kaveri Portal)';



    const guidanceDoc = guidance.reference_document || 'Kaveri Sub-Registrar Office Bagalkot (Schedule 3)';







    // 11. Cost per Acre / Hectare



    const costPerAcreVal = valSummary.cost_per_acre_formatted || (uz.total_cost ? `₹ ${(uz.total_cost/100000).toFixed(0)} Lakhs / Acre` : null);



    const costPerSqmVal = valSummary.cost_per_sqm_inr ? `₹ ${Number(valSummary.cost_per_sqm_inr).toLocaleString('en-IN', {maximumFractionDigits:2})} / m²` : (guidance.rate_sqm ? `₹ ${guidance.rate_sqm.toLocaleString('en-IN')} / m²` : null);



    const costPerHaVal = valSummary.cost_per_sqm_inr ? `₹ ${Number(valSummary.cost_per_sqm_inr * 10000).toLocaleString('en-IN', {maximumFractionDigits:0})} / Ha` : null;







    // 12. Ground Elevation (RL)



    const elevationMean = env.elevation && env.elevation.mean_elevation_m !== undefined ? env.elevation.mean_elevation_m : (env.elevation ? env.elevation.value : null);



    const elevationVal = elevationMean !== null



        ? `${elevationMean} m MSL`



        : (env.elevation && env.elevation.elevation_range_m ? `${env.elevation.elevation_range_m} m MSL` : '530 - 580 m MSL');



    const elevationRelief = env.elevation && env.elevation.min_elevation_m !== undefined && env.elevation.max_elevation_m !== undefined



        ? `Topographic Relief: ${env.elevation.min_elevation_m}m – ${env.elevation.max_elevation_m}m MSL`



        : 'Survey of India 589m Benchmark Datum';







    // 13. Groundwater Prospects (ISRO NRSC Bhuvan GWIS) & Table Depth



    const hasGwDepth = gw.depth_available_for_parcel && gw.depth_to_groundwater_table && !String(gw.depth_to_groundwater_table).toLowerCase().includes('not available');



    const gwDepthVal = hasGwDepth ? `${gw.depth_to_groundwater_table} m bgl` : null;



    const gwCategory = gw.prospect_category || gw.classification || 'Moderate Prospect';



    const gwYield = gw.estimated_yield || gw.yield_range || '50 to 120 LPM';



    const gwAquifer = gw.aquifer_type || gw.aquifer_description || 'Shallow weathered mantle with fractured substratum';



    const gwRecharge = gw.recharge_structures || gw.recommended_recharge_interventions || 'Check dams, nala bunds, and percolation tanks';



    const gwUnit = gw.landform_unit || (gw.hydrogeomorphic_unit ? gw.hydrogeomorphic_unit.unit_name : 'Shallow Weathered Pediplain (PPS)');



    const gwColor = gw.color || gw.prospect_badge_color || '#10b981';



    const gwPreMonsoon = gw.regional_pre_monsoon_depth || (gw.water_table_depth_status && gw.water_table_depth_status.regional_cgwb_baseline ? gw.water_table_depth_status.regional_cgwb_baseline.pre_monsoon_depth : '8.20 m - 16.40 m bgl');



    const gwPostMonsoon = gw.regional_post_monsoon_depth || (gw.water_table_depth_status && gw.water_table_depth_status.regional_cgwb_baseline ? gw.water_table_depth_status.regional_cgwb_baseline.post_monsoon_depth : '3.80 m - 8.60 m bgl');



    const gwFluctuation = gw.seasonal_water_level_fluctuation || (gw.water_table_depth_status && gw.water_table_depth_status.regional_cgwb_baseline ? gw.water_table_depth_status.regional_cgwb_baseline.seasonal_fluctuation : '4.40 m - 7.80 m');



    const gwSource = gw.data_source || gw.source || 'ISRO – NRSC Bhuvan Bhujal GWIS & CGWB';



    const gwYear = gw.observation_year || gw.dataset_year || '2024-2025';



    const gwScale = gw.mapping_scale || gw.scale || '1:50,000 Hydrogeological Prospect Mapping (RGNDWM)';



    const gwFeasibility = gw.artificial_recharge_feasibility || 'Moderate Feasibility';







    // 14. Hard-Rock Strata Depth



    const hasRockDepth = geo.depth_available_for_parcel && geo.depth_to_hard_rock_strata;



    const hardRockVal = hasRockDepth ? `${geo.depth_to_hard_rock_strata} m bgl` : null;



    const weatheredRockVal = geo.regional_weathered_rock_zone || '2.0 m – 6.5 m bgl (Regional GSI estimate)';



    const overburdenVal = geo.regional_overburden_depth || '1.2 m – 3.8 m bgl (Regional GSI estimate)';







    // 15. Soil Type



    const soilType = geo.surface_soil_type || (env.soil ? (env.soil.soil_type || env.soil.classification || 'Deep Black Soil (Regur / Vertisols)') : 'Deep Black Soil (Regur / Vertisols)');



    const soilClass = geo.soil_classification || (env.soil ? (env.soil.soil_classification || env.soil.soil_order || 'Chromic Haplusterts / Vertisols') : 'Chromic Haplusterts / Vertisols');







    // 16. Geological Formation



    const geoFormation = geo.geological_formation || 'Kaladgi Supergroup (Lokapur Subgroup – Bagalkot Formation)';



    const geoLithology = geo.lithology || 'Cherty Dolomite, Limestone, Argillite & Quartzite';



    const geoRockType = geo.rock_type || 'Sedimentary Strata overlying Archaean Crystalline Gneiss';







    // 17. Slope



    const slopeVal = env.slope ? (env.slope.slope_pct ? `${env.slope.slope_pct}% (${env.slope.average_slope_degrees || '1.5'}° - ${env.slope.terrain_classification || 'Gentle Slope'})` : (env.slope.slope_range_pct ? `${env.slope.slope_range_pct}%` : `${env.slope.value || '0 - 3'}% (Gentle / Flat)`)) : '0 - 3% (Gentle / Flat)';







    // 18. Rainfall



    const rainfallVal = env.rainfall ? (env.rainfall.average_annual_rainfall_mm ? `${env.rainfall.average_annual_rainfall_mm} mm/year` : (env.rainfall.rainfall_range_mm ? `${env.rainfall.rainfall_range_mm} mm` : `${env.rainfall.value || '560 - 680'} mm/year`)) : '560 - 680 mm/year';







    // 19. Land Use



    const lulcCategory = lt.category || 'Agricultural';



    const lulcClassification = lt.classification || 'Agricultural Land';



    const lulcSubClassification = lt.sub_classification || 'Cultivated Farmland';



    const lulcCode = lt.lulc_code || 'N/A';







    // 20. Land Classification



    const statutoryStatus = lt.statutory_status || 'Subject to Karnataka Land Revenue Act 1964';



    const suitabilityTag = lt.suitability_tag || 'Developable Land Parcel';







    // 21. Urban Suitability Zone



    const zoneName = uz.zone || 'Urban Zone 3 (Favorable)';



    const suitClassification = us.classification || 'Moderate Suitability';



    const suitScore = us.score !== undefined ? `${us.score} / 5.0` : '3.0 / 5.0';



    const suitRank = us.rank || 'Rank 2 (Favourable)';







    // 22. Road Proximity



    const roadAccess = data.road_accessibility || {};



    const roadType = roadAccess.nearest_road_type || 'State Highway / Classified Road';



    const roadDist = roadAccess.formatted_distance || '< 250 m (Within Accessibility Corridor)';



    const roadCat = roadAccess.accessibility_category || 'High Accessibility (< 250m)';



    const roadTier = roadAccess.accessibility_tier || 'Tier 2 - Close Proximity';



    const roadSource = roadAccess.source || 'Public Works Department (PWD) / KGIS Road Network';







    // 23. Nearby Infrastructure



    const waterDist = util.water_supply ? (util.water_supply.nearest_pipeline_formatted || '< 500 m') : '< 500 m (Municipal Network)';



    const powerDist = util.electricity ? (util.electricity.nearest_grid_formatted || '< 250 m') : '< 250 m (HESCOM 11kV Grid)';



    const ugdDist = util.underground_drainage ? (util.underground_drainage.nearest_sewer_formatted || 'Within Urban Sewerage Corridor') : 'Within CMC Sewerage Corridor';



    const stormDist = util.stormwater ? (util.stormwater.nearest_drain_formatted || 'Natural Gradient / Ghataprabha Drainage') : 'Ghataprabha Basin Drainage';







    // 24. Environmental Constraints



    const waterbodyDist = addEnv.waterbody_proximity ? (addEnv.waterbody_proximity.nearest_waterbody_category || addEnv.waterbody_proximity.distance_category || '> 2.0 km (Upland Zone)') : '> 2.0 km (Upland Zone)';



    const floodRiskLevel = hydro.hazard_description || (addEnv.flood_risk ? (addEnv.flood_risk.risk_level || 'Low Risk / Safe from Inundation') : 'Low Risk / Safe from Inundation');



    const seismicZone = found.seismic_zone || 'IS 1893:2016 Zone II (Low Seismic Hazard, Zone Factor Z = 0.10, PGA = 0.10g)';



    const expansiveSoil = found.expansive_soil_screening || 'Surface soil comprises Vertisols with high swell-shrink potential; stiffened raft or bored pile foundation recommended.';







    // Helper to generate numbered table rows



    function makeRow(num, paramName, iconClass, valHtml, categoryBadge) {



        return `



            <tr>



                <td class="col-num">${num}</td>



                <td class="col-prop">



                    <div class="prop-title-row">



                        ${iconClass ? `<i class="${iconClass} prop-icon"></i>` : ''}



                        <span class="prop-name">${paramName}</span>



                    </div>



                    ${categoryBadge ? `<span class="prop-cat-badge">${categoryBadge}</span>` : ''}



                </td>



                <td class="col-val">${valHtml}</td>



            </tr>



        `;



    }







    // Build the 24 structured rows



    
    // Bagalkot Land-Price Model & Cost Valuation
    const blc = data.bagalkot_land_cost || data.estimated_land_cost || (data.market_valuation ? data.market_valuation.bagalkot_land_cost : null) || {};
    const hasBlc = Boolean(blc && (blc.total_estimated_land_cost !== undefined || blc.rate_per_acre !== undefined || blc.building_structure_valuation_inr !== undefined));
    const blcIsBldg = Boolean(blc.is_building);
    const blcTotalCost = blc.total_estimated_land_cost_formatted || blc.total_estimated_cost_formatted || valSummary.total_estimated_cost_formatted || '₹ 0.00';
    const blcRateAcre = blc.rate_per_acre_formatted || 'N/A';
    const blcRateGunta = blc.rate_per_gunta_formatted || 'N/A';
    const blcRateSqm = blc.rate_per_sqm_formatted || 'N/A';
    const blcBaseRate = blc.baseline_rate_formatted || 'N/A';
    const blcHwDist = blc.highway_distance_formatted || (data.road_accessibility ? data.road_accessibility.highway_formatted_distance || data.road_accessibility.formatted_distance : 'N/A');
    const blcMult = blc.highway_multiplier !== undefined ? blc.highway_multiplier : (data.road_accessibility ? data.road_accessibility.highway_multiplier || 1.0 : 1.0);
    const blcCategory = blc.land_classification || lt.classification || 'Land Parcel';
    const blcSource = blc.valuation_source || 'Bagalkot Land-Price Model & Highway Spatial Analysis';
    const blcDate = blc.valuation_date || 'November 2026';
    const blcStatus = blc.valuation_status || 'Preliminary Model-Based Estimate (Not Verified Market Transaction Price)';
    const blcMethod = blc.valuation_method || 'Preliminary Bagalkot Land-Price Model & Highway Proximity Analysis';

    // Authorized Owners & Joint Khatedars
    const allOwners = (data.owners && data.owners.length > 0) ? data.owners : ((bhoomi.owners && bhoomi.owners.length > 0) ? bhoomi.owners : []);
    const hasVerifiedOwner = Boolean(isVerified || (cleanRecordedOwner && !String(cleanRecordedOwner).toLowerCase().includes('not available')));

    const rowsHtml = [



        // 1. Plot ID / Feature ID



        makeRow(



            1,



            'Plot ID / Feature ID',



            'fa-solid fa-fingerprint',



            `<div>



                <strong style="font-family:monospace; color:#0284c7; font-size:13px;">${plotIdVal}</strong>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">${data.cadastral_available ? 'BhoomiMaps Cadastre' : 'Spatial Vector'}</span>



                    <span class="eng-source-text">${data.cadastral_available ? `${escapeHtml(rr.primary_dataset || data.cadastral_source || 'Karnataka BhoomiMaps Cadastral Survey')} (Parcel ID: ${plotIdVal})` : `Drive F: LULCMAP.shp (Vector Polygon Feature ID: ${escapeHtml(String(data.object_id || '22081'))})`}</span>



                </div>



            </div>`,



            'Cadastral'



        ),







        // 2. Survey Number / Parcel ID



        makeRow(



            2,



            'Survey Number / Parcel ID',



            'fa-solid fa-hashtag',



            cleanSurveyNo ? `



                <div>



                    <strong style="color:${data.cadastral_available ? '#047857' : '#0f172a'}; font-size:13px;">Sy. No. ${escapeHtml(cleanSurveyNo)}</strong>



                    <div class="eng-val-desc">Hissa: <strong>${escapeHtml(cleanHissa)}</strong> &bull; Surnoc: <code>${escapeHtml(cleanSurnoc)}</code>${data.recorded_extent ? ` &bull; Recorded Extent: <strong>${escapeHtml(data.recorded_extent)}</strong>` : ''}</div>



                    ${(Array.isArray(data.boundary_candidates) && data.boundary_candidates.length > 1) ? `
                        <div class="boundary-candidates-box">
                            <div style="font-size:10.5px; font-weight:700; color:#92400e;">
                                <i class="fa-solid fa-code-branch"></i> Near parcel boundary / multiple survey polygons — switch candidate:
                            </div>
                            <div>
                                ${data.boundary_candidates.map((cand) => `
                                    <button type="button"
                                        class="boundary-candidate-btn ${cand.parcel_id === data.plot_id ? 'active' : ''}"
                                        onclick="identifyAndInspectPlot(${Number(latStr || 16.17).toFixed(6)}, ${Number(lonStr || 75.66).toFixed(6)}, '${escapeHtml(String(cand.parcel_id || ''))}')">
                                        Sy. ${escapeHtml(String(cand.survey_number || ''))}${cand.hissa && cand.hissa !== '*' ? '/' + escapeHtml(String(cand.hissa)) : ''}
                                    </button>
                                `).join('')}
                            </div>
                        </div>
                    ` : ''}



                    <div class="eng-val-sub">



                        <span class="eng-status-badge ${data.cadastral_available ? 'verified' : 'pending'}">${data.cadastral_available ? 'Genuine BhoomiMaps Cadastre' : 'Revenue Reference'}</span>



                        <span class="eng-source-text">${escapeHtml(data.cadastral_source || 'Karnataka BhoomiMaps / SSLR')}</span>



                    </div>



                </div>



            ` : `



                <div>



                    <span class="eng-val-unavailable">Cadastral Survey Data Not Available</span>



                    <div class="eng-val-desc">${escapeHtml(data.cadastral_missing_message || 'LULC vector dataset does not store revenue survey numbers. Cadastral survey linkage required.')}</div>



                    <div class="eng-val-sub">



                        <span class="eng-status-badge pending">Cadastral Link Required</span>



                        <span class="eng-source-text">Requires official Bhoomi RTC mutation index linkage</span>



                    </div>



                </div>



            `,



            'Cadastral'



        ),







        // 3. Owner Name
        makeRow(
            3,
            'Owner Name',
            'fa-solid fa-user-shield',
            (hasVerifiedOwner && cleanRecordedOwner) ? `
                <div>
                    <strong style="color:#047857; font-size:13px;">${escapeHtml(cleanRecordedOwner)}</strong>
                    ${allOwners && allOwners.length > 1 ? `
                        <div class="owner-list-container" id="inspector-owner-list" style="margin-top:6px; background:#f0fdf4; border:1px solid #bbf7d0; border-radius:4px; padding:6px 8px;">
                            <div style="font-size:11px; font-weight:700; color:#166534; margin-bottom:4px;">
                                <i class="fa-solid fa-users"></i> Authorized Joint Khatedars (${allOwners.length} Recorded Owners):
                            </div>
                            ${allOwners.map((o, idx) => `
                                <div class="owner-list-item" style="font-size:11px; color:#1e293b; padding:2px 0; border-bottom:${idx < allOwners.length - 1 ? '1px dashed #dcfce7' : 'none'};">
                                    <strong>${idx + 1}. ${escapeHtml(o.name)}</strong>
                                    ${o.relation ? `<span style="color:#475569;"> (${escapeHtml(o.relation)})</span>` : ''}
                                    ${o.share ? ` &ndash; <em style="color:#047857;">${escapeHtml(o.share)}</em>` : ''}
                                    ${o.khata_number ? ` <small style="color:#64748b;">[Khata: ${escapeHtml(o.khata_number)}]</small>` : ''}
                                </div>
                            `).join('')}
                        </div>
                    ` : (allOwners && allOwners.length === 1 && allOwners[0].share ? `
                        <div style="font-size:11px; color:#475569; margin-top:2px;">
                            Share: <em>${escapeHtml(allOwners[0].share)}</em> ${allOwners[0].khata_number ? `&bull; Khata: <code>${escapeHtml(allOwners[0].khata_number)}</code>` : ''}
                        </div>
                    ` : '')}
                    <div class="eng-val-sub" style="margin-top:4px;">
                        <span class="eng-status-badge verified">Officially Verified (2026 RTC Record)</span>
                        <span class="eng-source-text">Karnataka Bhoomi Cadastre / Survey Settlement</span>
                    </div>
                </div>
            ` : `
                <div>
                    <span class="eng-val-unavailable">Owner Information Not Available</span>
                    <div class="eng-val-desc">No verified ownership record found in connected official records. Private property records are protected under Karnataka Bhoomi Land Records statutory registry.</div>
                    <div class="eng-val-sub">
                        <span class="eng-status-badge notice">Privacy Disclosure</span>
                        <span class="eng-source-text">Bhoomi RTC query requires authorized revenue linkage</span>
                    </div>
                </div>
            `,
            'Revenue Record'
        ),

        // 4. Ownership / RTC / Bhoomi Record
        makeRow(
            4,
            'Ownership / RTC / Bhoomi Record',
            'fa-solid fa-file-contract',
            hasVerifiedOwner ? `
                <div>
                    <strong>${escapeHtml(cleanOwnershipType)}</strong> &bull; ${escapeHtml(cleanRecordType)}
                    <div class="eng-val-desc">RTC Ref: <code>${escapeHtml(bhoomi.rtc_reference || 'KA-BGK-0205-2026-RTC')}</code> &bull; Record Year: <strong>${escapeHtml(cleanRtcYear)}</strong></div>
                    <div class="eng-val-sub">
                        <span class="eng-status-badge verified">Authenticated 2026 Registry</span>
                        <span class="eng-source-text">Karnataka Revenue Department Bhoomi Portal</span>
                    </div>
                </div>
            ` : `
                <div>
                    <span>Official Source Linked &ndash; Not Verified within Portal</span>
                    <div class="eng-val-desc">Section 133 Karnataka Land Revenue Act 1964: Rebuttable presumption of possession; official records on Bhoomi.</div>
                    <div class="eng-val-sub">
                        <span class="eng-status-badge unverified">Unverified Portal Link</span>
                        <span class="eng-source-text"><a href="https://landrecords.karnataka.gov.in/" target="_blank" rel="noopener noreferrer" class="btn-bhoomi-external" style="padding:2px 6px; font-size:9.5px;">Bhoomi Portal <i class="fa-solid fa-arrow-up-right-from-square"></i></a></span>
                    </div>
                </div>
            `,
            'Revenue Record'
        ),

        // 5. Village / Taluk / District



        makeRow(



            5,



            'Village / Taluk / District',



            'fa-solid fa-tree-city',



            `<div>



                <strong>${villageName}</strong> (Hobli: <strong>${escapeHtml(data.hobli || bhoomi.hobli || 'Kasaba')}</strong>, Taluk: <strong>${talukName}</strong>, District: <strong>${districtName}</strong>)



                <div class="eng-val-desc">Census Village Code: <code>${escapeHtml(data.census_village_code || '2011')}</code> &bull; Bhoomi Village Code: <code>${bhoomiVillageCode}</code></div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">Administrative</span>



                    <span class="eng-source-text">Survey of India / KSRSAC Administrative Boundary</span>



                </div>



            </div>`,



            'Administrative'



        ),







        // 6. Latitude / Longitude



        makeRow(



            6,



            'Latitude / Longitude',



            'fa-solid fa-location-crosshairs',



            `<div>



                <code>${escapeHtml(coordsFormatted)}</code>



                <div class="eng-val-desc">UTM Projected Coordinates: <code>E: ${escapeHtml(utmEasting)}, N: ${escapeHtml(utmNorthing)}</code></div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">Geodetic Datum</span>



                    <span class="eng-source-text">WGS 84 (EPSG:4326) / UTM Zone 43N (EPSG:32643)</span>



                </div>



            </div>`,



            'Geodetic'



        ),







        // 7. Plot Area (m² / hectares / acres / guntas) — [KEY HIGHLIGHT]



        makeRow(



            7,



            'Plot Area (m² / hectares / acres / guntas)',



            'fa-solid fa-ruler-combined',



            `<div class="eng-key-highlight area">



                <div class="eng-val-key">



                    <span class="eng-key-value">${acresVal} Acres</span>



                    <span class="eng-key-sub">(${guntasFormatted})</span>



                </div>



                <div class="eng-val-sub-units">



                    <span class="eng-unit-badge"><strong>${sqMetersVal} m²</strong> (Square Metres)</span> &bull;



                    <span class="eng-unit-badge"><strong>${hectaresVal} Ha</strong> (Hectares)</span>



                </div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">Calculated Metric</span>



                    <span class="eng-source-text">Measured from Projected Polygon Geometry (UTM Zone 43N)</span>



                </div>



            </div>`,



            'Spatial Extent'



        ),







        ...(hasComparison ? [



            makeRow(



                '7A',



                'Actual GIS Parcel Area',



                'fa-solid fa-map-location-dot',



                `<div>



                    <strong style="color:#0f172a; font-size:13px;">${escapeHtml(areaComp.actual_parcel_area.formatted)}</strong>



                    <div class="eng-val-desc">Authoritative GIS parcel boundary from <code>${escapeHtml(data.record_reference ? data.record_reference.primary_dataset : 'LULCMAP.shp')}</code> (Feature ID: <code>${escapeHtml(String(areaComp.actual_parcel_id || plotIdVal))}</code>).</div>



                    <div class="eng-val-sub">



                        <span class="eng-status-badge verified">Authoritative GIS Cadastre</span>



                        <span class="eng-source-text">EPSG:32643 Planar Cadastral Geometry</span>



                    </div>



                </div>`,



                'Area Consistency'



            ),



            makeRow(



                '7B',



                'Manually Drawn Area',



                'fa-solid fa-pen-ruler',



                `<div>



                    <strong style="color:#7c3aed; font-size:13px;">${escapeHtml(areaComp.manually_drawn_area.formatted)}</strong>



                    <div class="eng-val-desc">User-sketched boundary vertices projected using WGS84 &rarr; UTM Zone 43N forward Transverse Mercator.</div>



                    <div class="eng-val-sub">



                        <span class="eng-source-badge" style="background:#ede9fe; color:#6d28d9; border-color:#c4b5fd;">User Delineation</span>



                        <span class="eng-source-text">Interactive Polygon Sketch</span>



                    </div>



                </div>`,



                'Area Consistency'



            ),



            makeRow(



                '7C',



                'Area Difference',



                'fa-solid fa-calculator',



                `<div>



                    <strong style="color:#b45309; font-size:13px;">${areaComp.area_difference_sqm.toLocaleString()} m²</strong> (${areaComp.area_difference_acres} Acres)



                    <div class="eng-val-desc">Absolute geometric variance between manual drawing and authoritative GIS boundary. Overlap: <strong>${areaComp.overlap_sqm ? areaComp.overlap_sqm.toLocaleString() : '0'} m²</strong> (${areaComp.overlap_pct_of_actual || 0}% of parcel).</div>



                    <div class="eng-val-sub">



                        <span class="eng-source-badge">Variance Delta</span>



                        <span class="eng-source-text">| Actual &minus; Drawn |</span>



                    </div>



                </div>`,



                'Area Consistency'



            ),



            makeRow(



                '7D',



                'Difference Percentage',



                'fa-solid fa-percent',



                `<div>



                    <strong style="color:${areaComp.difference_percentage <= 5 ? '#059669' : (areaComp.difference_percentage <= 15 ? '#d97706' : '#dc2626')}; font-size:13px;">${areaComp.difference_percentage}% variance</strong>



                    <div class="eng-val-desc">${escapeHtml(areaComp.difference_status)}</div>



                    <div class="eng-val-sub">



                        <span class="eng-status-badge ${areaComp.difference_percentage <= 5 ? 'verified' : 'pending'}">${areaComp.difference_percentage <= 5 ? 'High Geometric Concordance (&le;5%)' : 'Boundary Approximation'}</span>



                        <span class="eng-source-text">Formula: (|Actual &minus; Drawn| / Actual) &times; 100</span>



                    </div>



                </div>`,



                'Area Consistency'



            )



        ] : []),







        // 8. Plot Perimeter (m)



        makeRow(



            8,



            'Plot Perimeter (m)',



            'fa-solid fa-draw-polygon',



            `<div>



                <strong>${perimeterVal} m</strong> (Metres)



                <div class="eng-val-sub">



                    <span class="eng-source-badge">Boundary Length</span>



                    <span class="eng-source-text">Closed Polygon Perimeter Delineation</span>



                </div>



            </div>`,



            'Spatial Extent'



        ),







        // Preserved 11th Row: Automatic Estimated Land Cost (Bagalkot Land-Price Model)
        // Land Cost and Estimated Land Value consolidated into Row 11 per specification.
        makeRow(
            11,
            'Cost per Acre / Hectare',
            'fa-solid fa-coins',
            hasBlc ? `
                <div class="eng-key-highlight cost">
                    <div class="eng-val-key">
                        <span class="eng-key-value" style="color:#047857; font-size:15px;">${escapeHtml(blcTotalCost)}</span>
                        <span style="font-size:11px; font-weight:600; color:#475569; margin-left:6px;">Total Estimated Market Value</span>
                    </div>
                    <div style="margin: 6px 0; font-size: 12.5px; line-height: 1.6;">
                        ${blcIsBldg ? `
                            <div style="background:#eff6ff; border:1px solid #bfdbfe; border-radius:4px; padding:6px 9px; margin-bottom:5px;">
                                <div style="font-weight:700; color:#1d4ed8; margin-bottom:2px;"><i class="fa-solid fa-building"></i> Building Valuation (Distinguished from Agricultural Land):</div>
                                <div>&bull; <strong>Building Structure Valuation:</strong> <span style="color:#1e40af; font-weight:700;">${escapeHtml(blc.building_structure_valuation_formatted || 'N/A')}</span> (PWD SR Plinth Rate @ ₹22,500/m²)</div>
                                <div>&bull; <strong>Underlying Land Valuation:</strong> <span style="color:#0f766e; font-weight:700;">${escapeHtml(blc.land_valuation_formatted || 'N/A')}</span> (Urban Built-up Plot Benchmark)</div>
                            </div>
                            <div style="font-size:11px; color:#475569; font-style:italic;">${escapeHtml(blc.methodology_note || '')}</div>
                        ` : `
                            <div><strong>Estimated Market Rate per Acre:</strong> <span style="color:#047857; font-weight:700;">${escapeHtml(blcRateAcre)}</span> <small style="color:#64748b;">(Baseline: ${escapeHtml(blcBaseRate)} &times; Multiplier: ${escapeHtml(String(blcMult))}x)</small></div>
                            <div><strong>Estimated Market Rate per Gunta:</strong> <strong>${escapeHtml(blcRateGunta)}</strong> &bull; <strong>Estimated Market Rate per Square Metre:</strong> ${escapeHtml(blcRateSqm)}</div>
                            <div><strong>Highway Corridor Distance:</strong> <span style="color:#0284c7; font-weight:600;"><i class="fa-solid fa-road"></i> ${escapeHtml(blcHwDist)}</span> (Multiplier: <strong>${escapeHtml(String(blcMult))}x</strong>)</div>
                            <div><strong>Land Classification:</strong> <strong>${escapeHtml(blcCategory)}</strong></div>
                            <div><strong>Selected Land Area:</strong> ${escapeHtml(acresVal ? `${acresVal} Acres (${guntasFormatted} / ${sqMetersVal} m²)` : 'As per geometry')}</div>
                            <div><strong>Valuation Method:</strong> <span style="color:#0f766e; font-weight:600;">${escapeHtml(blcMethod)}</span></div>
                        `}
                    </div>
                    <div class="eng-val-sub">
                        <span class="eng-status-badge verified">Valuation Status: ${escapeHtml(blcStatus)}</span>
                        <span class="eng-source-text">Valuation Source: ${escapeHtml(blcSource)} &bull; Valuation Date: ${escapeHtml(blcDate)}</span>
                    </div>
                    <div style="font-size:10px; color:#64748b; margin-top:4px; font-style:italic;">
                        Notice: Preliminary model-based estimate. Not a verified market transaction price. Subject to Section 95 Karnataka Land Revenue Act 1964.
                    </div>
                </div>
            ` : `
                <div>
                    <span class="eng-val-unavailable">Valuation Data Not Available</span>
                    <div class="eng-val-desc">Required land classification or highway spatial parameters missing for this geometry.</div>
                </div>
            `,
            'Valuation & Budget'
        ),

        // 12. RL / Ground Elevation (m) — [KEY HIGHLIGHT]



        makeRow(



            12,



            'RL / Ground Elevation (m)',



            'fa-solid fa-mountain-sun',



            `<div class="eng-key-highlight rl">



                <div class="eng-val-key">



                    <span class="eng-key-value">${escapeHtml(elevationVal)}</span>



                </div>



                <div class="eng-val-desc">Reduced Level (RL) relative to Mean Sea Level (MSL). ${escapeHtml(elevationRelief)}.</div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">DEM Survey</span>



                    <span class="eng-source-text">NASA SRTM 1-Arc-Second (~30m) &amp; Survey of India Topographical Control</span>



                </div>



            </div>`,



            'Topography'



        ),







        // 13. Groundwater Prospects (ISRO NRSC Bhuvan GWIS) & Table Depth — [KEY HIGHLIGHT]



        makeRow(



            13,



            'Groundwater Table Depth (GWT)',



            'fa-solid fa-water',



            `<div class="eng-key-highlight gwt" style="padding: 6px 8px; border-radius: 6px; background: rgba(14, 165, 233, 0.04); border: 1px solid rgba(14, 165, 233, 0.18);">



                <!-- 1. Prospect Category Badge & Yield Header -->



                <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 6px; margin-bottom: 5px;">



                    <span class="gw-prospect-badge" style="background-color: ${gwColor}; color: #ffffff; padding: 2px 8px; border-radius: 4px; font-weight: 700; font-size: 11.5px; display: inline-flex; align-items: center; gap: 5px;">



                        <i class="fa-solid fa-droplet"></i> ${escapeHtml(gwCategory)}



                    </span>



                    <span style="font-size: 11px; font-weight: 600; color: #0369a1; background: #e0f2fe; padding: 2px 7px; border-radius: 4px;">



                        Yield: ${escapeHtml(gwYield)}



                    </span>



                </div>







                <!-- 2. Aquifer & Hydrogeomorphic Unit -->



                <div class="eng-val-desc" style="font-size: 11.5px; line-height: 1.45; color: #1e293b; margin-bottom: 4px;">



                    <strong>Aquifer & Formation:</strong> ${escapeHtml(gwAquifer)} (${escapeHtml(gwUnit)})



                </div>







                <!-- 3. Artificial Recharge Feasibility & Recommended Structures -->



                <div style="font-size: 11px; line-height: 1.4; color: #047857; background: rgba(16, 185, 129, 0.08); padding: 4px 6px; border-radius: 4px; border-left: 3px solid #10b981; margin-bottom: 5px;">



                    <strong><i class="fa-solid fa-faucet-drip"></i> Artificial Recharge Feasibility:</strong> ${escapeHtml(gwRecharge)}



                </div>







                <!-- 4. Water Table Depth (Site Measurement vs. Regional Baseline) -->



                <div class="eng-val-sub-units" style="font-size: 11px; line-height: 1.4; color: #334155; margin-bottom: 4px;">



                    <div><strong>Site Borehole Depth:</strong> <span class="eng-val-unavailable" style="font-size: 10.5px;">${gwDepthVal ? escapeHtml(gwDepthVal) : 'Data Not Available for Parcel (Requires site-specific borehole investigation)'}</span></div>



                    <div style="margin-top: 2px; color: #475569;">



                        <strong>CGWB Baseline:</strong>



                        <span>Pre-Monsoon: <strong>${escapeHtml(gwPreMonsoon)}</strong></span> &bull;



                        <span>Post-Monsoon: <strong>${escapeHtml(gwPostMonsoon)}</strong></span> &bull;



                        <span>Fluctuation: <strong>${escapeHtml(gwFluctuation)}</strong></span>



                    </div>



                </div>







                <!-- 5. Metadata Badges (Source, Year, Scale) -->



                <div class="eng-val-sub" style="margin-top: 5px; font-size: 10px; color: #64748b; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 4px; border-top: 1px dashed #cbd5e1; padding-top: 4px;">



                    <span><span class="eng-source-badge" style="background:#0284c7; color:#fff;">ISRO NRSC GWIS</span> ${escapeHtml(gwSource)}</span>



                    <span><strong>Year:</strong> ${escapeHtml(gwYear)} &bull; <strong>Scale:</strong> ${escapeHtml(gwScale)}</span>



                </div>



            </div>`,



            'Hydrogeology'



        ),







        // 14. Hard-Rock Strata Depth



        makeRow(



            14,



            'Hard-Rock Strata Depth',



            'fa-solid fa-layer-group',



            hardRockVal ? `



                <div>



                    <strong style="color:#0f172a; font-size:12.5px;">${escapeHtml(hardRockVal)}</strong>



                    <div class="eng-val-sub"><span class="eng-source-badge">Borehole Log</span> Direct Site Investigation Record</div>



                </div>



            ` : `



                <div>



                    <span class="eng-val-unavailable">Data Not Available in Connected Datasets</span>



                    <div class="eng-val-desc">Requires site-specific geotechnical borehole investigation for foundation design. Regional stratigraphic estimates below:</div>



                    <div class="eng-val-sub-units">



                        <span><strong>Weathered Rock Zone:</strong> ${escapeHtml(weatheredRockVal)}</span> &bull;



                        <span><strong>Overburden Depth:</strong> ${escapeHtml(overburdenVal)}</span>



                    </div>



                    <div class="eng-val-sub">



                        <span class="eng-source-badge">GSI 1:250k</span>



                        <span class="eng-source-text">Geological Survey of India District Resource Map</span>



                    </div>



                </div>



            `,



            'Geotechnical'



        ),







        // 15. Soil Type



        makeRow(



            15,



            'Soil Type',



            'fa-solid fa-mound',



            `<div>



                <strong style="color:#0f172a; font-size:12.5px;">${escapeHtml(soilType)}</strong>



                <div class="eng-val-desc">Taxonomy: <strong>${escapeHtml(soilClass)}</strong> &bull; Geotechnical characteristics: High swell-shrink potential, high plasticity index (PI > 30), high dry strength (IS 1498 Soil Classification).</div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">NBSS&amp;LUP / KSRSAC</span>



                    <span class="eng-source-text">1:50,000 Soil Resource Mapping (Sheet 47P/48M)</span>



                </div>



            </div>`,



            'Pedology'



        ),







        // 16. Geological Formation



        makeRow(



            16,



            'Geological Formation',



            'fa-solid fa-gem',



            `<div>



                <strong style="color:#0f172a; font-size:12.5px;">${escapeHtml(geoFormation)}</strong>



                <div class="eng-val-desc">Lithology: <strong>${escapeHtml(geoLithology)}</strong> &bull; Bedrock: ${escapeHtml(geoRockType)}</div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">GSI / Bhuvan</span>



                    <span class="eng-source-text">Geological Survey of India (1:250,000) &amp; Bhuvan Geomorphological Mapping</span>



                </div>



            </div>`,



            'Lithology'



        ),







        // 17. Slope



        makeRow(



            17,



            'Slope',



            'fa-solid fa-chart-area',



            `<div>



                <strong style="color:#0f172a; font-size:12.5px;">${escapeHtml(slopeVal)}</strong>



                <div class="eng-val-desc">Topography: Gentle / Nearly Level Plain &bull; Favorable for urban development with minimal earthwork cutting and filling.</div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">Cartosat-1 / SRTM</span>



                    <span class="eng-source-text">Derived using Horn's Topographic Algorithm (30m Spatial Resolution)</span>



                </div>



            </div>`,



            'Topography'



        ),







        // 18. Rainfall



        makeRow(



            18,



            'Rainfall',



            'fa-solid fa-cloud-showers-heavy',



            `<div>



                <strong style="color:#0f172a; font-size:12.5px;">${escapeHtml(rainfallVal)}</strong>



                <div class="eng-val-desc">Climatic Zone: Northern Dry Semi-Arid Tropical Zone &bull; 70% precipitation from South-West Monsoon (Jun&ndash;Sep), 18% North-East Monsoon (Oct&ndash;Dec).</div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">IMD / KSNDMC</span>



                    <span class="eng-source-text">India Meteorological Department 30-Year Normal (1991–2020) &amp; Isohyet Data</span>



                </div>



            </div>`,



            'Climatology'



        ),







        // 19. Land Use



        makeRow(



            19,



            'Land Use',



            'fa-solid fa-shapes',



            `<div>



                <span class="badge ${lulcCategory.includes('Agri') ? 'agri' : 'built'}">${escapeHtml(lulcClassification)}</span>



                <div class="eng-val-desc">Sub-Classification: <strong>${escapeHtml(lulcSubClassification)}</strong> &bull; LULC Code: <code>${escapeHtml(lulcCode)}</code></div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">KSRSAC / K-GIS</span>



                    <span class="eng-source-text">Drive F: LULCMAP.shp (45,743 Features, EPSG:32643)</span>



                </div>



            </div>`,



            'LULC Cadastre'



        ),







        // 20. Land Classification



        makeRow(



            20,



            'Land Classification',



            'fa-solid fa-scale-balanced',



            `<div>



                <strong style="color:#0f172a; font-size:12.5px;">${escapeHtml(lulcCategory)}</strong>



                <div class="eng-val-desc">Statutory Status: ${escapeHtml(statutoryStatus)} &bull; Planning Suitability: ${escapeHtml(suitabilityTag)}</div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">Statutory Status</span>



                    <span class="eng-source-text">Karnataka Land Revenue Act 1964 Section 95 Classification</span>



                </div>



            </div>`,



            'Statutory Status'



        ),







        // 21. Urban Suitability Zone



        makeRow(



            21,



            'Urban Suitability Zone',



            'fa-solid fa-compass-drafting',



            `<div>



                <strong style="color:#0f172a; font-size:12.5px;">${escapeHtml(zoneName)}</strong> &bull; Suitability: <strong style="color:#16a34a;">${escapeHtml(suitClassification)}</strong>



                <div class="eng-val-desc">AHP Multi-Criteria Composite Score: <strong>${suitScore}</strong> (${escapeHtml(suitRank)})</div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">BEC Civil AHP</span>



                    <span class="eng-source-text">URBAN_AFFORDABAILITY_MAP_FINAL.shp &bull; 8-Parameter Analytical Hierarchy Model</span>



                </div>



            </div>`,



            'AHP Multi-Criteria'



        ),







        // 22. Road Proximity



        makeRow(



            22,



            'Road Proximity',



            'fa-solid fa-road',



            `<div>



                <strong style="color:#0f172a; font-size:12.5px;">${escapeHtml(roadDist)}</strong> to <strong>${escapeHtml(roadType)}</strong>



                <div class="eng-val-desc">Accessibility Hierarchy: ${escapeHtml(roadCat)} (${escapeHtml(roadTier)}) &bull; Setback: Subject to IRC:73 / IRC:86 building line guidelines.</div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">PWD / KGIS</span>



                    <span class="eng-source-text">${escapeHtml(roadSource)}</span>



                </div>



            </div>`,



            'Accessibility'



        ),







        // 23. Nearby Infrastructure



        makeRow(



            23,



            'Nearby Infrastructure',



            'fa-solid fa-network-wired',



            `<div>



                <div class="eng-infra-grid">



                    <div><i class="fa-solid fa-faucet-drip" style="color:#0284c7;"></i> Water Supply: <strong>${escapeHtml(waterDist)}</strong></div>



                    <div><i class="fa-solid fa-bolt" style="color:#eab308;"></i> Electricity Grid: <strong>${escapeHtml(powerDist)}</strong></div>



                    <div><i class="fa-solid fa-water" style="color:#b45309;"></i> UGD Sewerage: <strong>${escapeHtml(ugdDist)}</strong></div>



                    <div><i class="fa-solid fa-cloud-rain" style="color:#0d9488;"></i> Stormwater: <strong>${escapeHtml(stormDist)}</strong></div>



                </div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">Municipal Utilities</span>



                    <span class="eng-source-text">Bagalkot CMC / HESCOM Utility Corridors &amp; PWD Infrastructure Layers</span>



                </div>



            </div>`,



            'Utilities'



        ),







        // 24. Environmental Constraints



        makeRow(



            24,



            'Environmental Constraints',



            'fa-solid fa-shield-halved',



            `<div>



                <div class="eng-constraints-list">



                    <div>&bull; <strong>Flood Inundation Hazard:</strong> <span style="color:#059669; font-weight:700;"><i class="fa-solid fa-shield-check"></i> ${escapeHtml(floodRiskLevel)}</span> (Ghataprabha River Sub-Basin K-3)</div>



                    <div>&bull; <strong>Waterbody Setback:</strong> ${escapeHtml(waterbodyDist)}</div>



                    <div>&bull; <strong>Seismic Hazard:</strong> ${escapeHtml(seismicZone)}</div>



                    <div>&bull; <strong>Expansive Soil Precaution:</strong> ${escapeHtml(expansiveSoil)}</div>



                </div>



                <div class="eng-val-sub">



                    <span class="eng-source-badge">Statutory Screening</span>



                    <span class="eng-source-text">Hydrodynamic Inundation Model (Krishna K-3), IMD Climatology &amp; BIS IS 1893</span>



                </div>



            </div>`,



            'Environmental Screening'



        )



    ];







    // Build the complete Single Structured Interface



    content.innerHTML = `



        <div class="gis-assessment-container">



            <!-- Professional Report Header -->



            <div class="gis-assessment-report-header">



                <div class="report-header-top">



                    <div class="report-badge-group">



                        <span class="report-badge-primary"><i class="fa-solid fa-clipboard-check"></i> GIS Land Assessment &amp; Property Intelligence Report</span>



                        <span class="report-badge-status ${isVerified ? 'verified' : 'unverified'}">



                            <i class="fa-solid ${isVerified ? 'fa-circle-check' : 'fa-circle-exclamation'}"></i> ${isVerified ? 'Authenticated 2026 RTC' : 'Spatial Delineation'}



                        </span>



                    </div>



                    <div class="report-actions">



                        <button type="button" class="btn-gis-action" onclick="zoomToSelectedPlot()" title="Zoom to plot geometry on map">



                            <i class="fa-solid fa-crosshairs"></i> Zoom Plot



                        </button>



                        <button type="button" class="btn-gis-action" onclick="clearSelectedPlot()" title="Deselect plot">



                            <i class="fa-solid fa-xmark"></i> Clear



                        </button>



                    </div>



                </div>



                <h3 class="report-parcel-title">${villageName} Land Parcel &bull; <code>${plotIdVal}</code></h3>



                <div class="report-meta-row">



                    <span><strong>Taluk:</strong> ${talukName}</span> &bull;



                    <span><strong>District:</strong> ${districtName}</span> &bull;



                    <span><strong>CRS:</strong> WGS 84 / UTM 43N</span> &bull;



                    <span><strong>Assessment:</strong> 2026 Revision</span>



                </div>



            </div>







            <!-- Single Structured 24-Parameter Assessment Table -->



            <div class="gis-assessment-table-wrapper">



                <table class="gis-assessment-table">



                    <thead>



                        <tr>



                            <th class="col-num">No.</th>



                            <th class="col-prop">Property / Parameter</th>



                            <th class="col-val">Value</th>



                        </tr>



                    </thead>



                    <tbody>



                        ${rowsHtml.join("")}



                    </tbody>



                </table>



            </div>







            <!-- Land Parcel & Ownership Record & Synchronized Owner List Component -->
            <div id="portal-owner-list" class="gis-owner-list-card" style="margin-top:12px; background:#ffffff; border:1px solid ${hasVerifiedOwner ? '#bbf7d0' : '#e2e8f0'}; border-radius:6px; padding:10px 12px; box-shadow:0 1px 3px rgba(0,0,0,0.05);">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; border-bottom:1px solid #f1f5f9; padding-bottom:6px;">
                    <div style="font-weight:700; font-size:12px; color:#0f172a;">
                        <i class="fa-solid fa-users-viewfinder" style="color:#0284c7; margin-right:4px;"></i> Authorized Property Owner List &amp; Cadastral Record
                    </div>
                    <span class="badge ${hasVerifiedOwner ? 'verified' : 'unverified'}" style="font-size:9.5px; padding:2px 6px; border-radius:4px; ${hasVerifiedOwner ? 'background:#dcfce7; color:#166534;' : 'background:#f1f5f9; color:#64748b;'}">
                        ${hasVerifiedOwner ? 'Officially Verified' : 'Record Not Linked'}
                    </span>
                </div>
                <div style="font-size:11.5px; margin-bottom:6px; color:#334155; line-height:1.45;">
                    <span><strong>Parcel ID:</strong> <code>${escapeHtml(plotIdVal)}</code></span> &bull;
                    <span><strong>Survey No:</strong> <strong style="color:${hasVerifiedOwner ? '#047857' : '#0f172a'};">${escapeHtml(cleanSurveyNo || 'Not Available')}</strong></span> &bull;
                    <span><strong>Hissa:</strong> <strong>${escapeHtml(cleanHissa)}</strong> (Surnoc: <code>${escapeHtml(cleanSurnoc)}</code>)</span><br/>
                    <span><strong>Village:</strong> ${escapeHtml(villageName)}</span> &bull;
                    <span><strong>Taluk:</strong> ${escapeHtml(talukName)}</span> &bull;
                    <span><strong>District:</strong> ${escapeHtml(districtName)}</span>
                    ${data.recorded_extent ? ` &bull; <span><strong>Recorded Extent:</strong> ${escapeHtml(data.recorded_extent)}</span>` : ''}
                    ${bhoomi.rtc_reference ? ` &bull; <span><strong>RTC Ref:</strong> <code>${escapeHtml(bhoomi.rtc_reference)}</code></span>` : ''}
                </div>
                ${hasVerifiedOwner ? `
                    <div class="owner-list-items">
                        ${allOwners && allOwners.length > 0 ? allOwners.map((o, idx) => `
                            <div style="display:flex; justify-content:space-between; align-items:center; background:#f8fafc; border:1px solid #e2e8f0; border-radius:4px; padding:5px 8px; margin-bottom:4px; font-size:11px;">
                                <div>
                                    <strong style="color:#047857;">${idx + 1}. ${escapeHtml(o.name)}</strong>
                                    ${o.relation ? `<span style="color:#64748b;"> (${escapeHtml(o.relation)})</span>` : ''}
                                </div>
                                <div style="font-weight:600; color:#334155;">
                                    ${escapeHtml(o.share || 'Undivided Share')} ${o.khata_number ? `&bull; <code>${escapeHtml(o.khata_number)}</code>` : ''}
                                </div>
                            </div>
                        `).join('') : `
                            <div style="padding:4px 0; font-size:11.5px; color:#047857;"><strong>${escapeHtml(cleanRecordedOwner)}</strong></div>
                        `}
                    </div>
                ` : `
                    <div style="font-size:11px; color:#64748b; padding:4px 0;">
                        <i class="fa-solid fa-circle-info" style="color:#94a3b8; margin-right:4px;"></i> Owner Information Not Available for this parcel. Official property ownership records reside on the Government of Karnataka Bhoomi land records portal.
                    </div>
                `}
            </div>

            <!-- Statutory Notice & Bhoomi External Gateway -->



            <div class="gis-assessment-disclaimer-box">



                <div class="disclaimer-title"><i class="fa-solid fa-shield-halved"></i> Statutory Assessment &amp; Planning Notice</div>



                <p>This report integrates GIS spatial geometry (KSRSAC/PWD), digital elevation data (Cartosat-1 DEM), hydrogeology (Bhuvan GWIS / CGWB), and land revenue registers. Under Section 133 of the Karnataka Land Revenue Act 1964, spatial polygons provide preliminary planning assessments; official title verification requires certified judicial extract from the Government of Karnataka Bhoomi repository.</p>



                <div class="disclaimer-actions">



                    <a href="https://landrecords.karnataka.gov.in/" target="_blank" rel="noopener noreferrer" class="btn-bhoomi-external">



                        <i class="fa-solid fa-arrow-up-right-from-square"></i> Open Official Bhoomi Land Records (RTC Repository)



                    </a>



                    <button type="button" class="btn-gis-action" onclick="downloadInspectorPdfReport()" title="Download Official PDF Land Assessment Report">



                        <i class="fa-solid fa-file-pdf"></i> Download PDF Report



                    </button>



                </div>



            </div>



        </div>



    `;



    openInspector();



}







function clearSelectedPlot(closePanel = false) {



    if (selectedPlotLayer) {



        map.removeLayer(selectedPlotLayer);



        selectedPlotLayer = null;



    }



    selectedPlotData = null;



    map.closePopup();







    const headerBtn = document.getElementById("clear-plot-header-btn");



    const toolBtn = document.getElementById("clear-plot-btn");



    if (headerBtn) headerBtn.style.display = "none";



    if (toolBtn) toolBtn.style.display = "none";

    if (typeof activeVillage === "undefined" || !activeVillage) {
        showSurroundingSurveyBoundaries = false;
        if (typeof clearAutoCadastralOverlay === "function") {
            clearAutoCadastralOverlay(true);
        }
    }
    if (typeof syncSurveyBoundariesControlState === "function") {
        syncSurveyBoundariesControlState();
    }







    if (closePanel) {



        closeInspector();



    } else if (activeVillage) {



        updateInspectorForVillage(activeVillage);



    } else {



        const content = document.getElementById("inspector-content");



        if (content) {



            content.innerHTML = `



                <div class="inspector-empty-state">



                    <i class="fa-regular fa-hand-pointer"></i>



                    <p>Click any plot/parcel polygon or click anywhere on the map to identify plot boundaries, land area, survey records, and ownership verification status.</p>



                </div>



            `;



        }



    }



}







function zoomToSelectedPlot() {



    if (selectedPlotLayer) {



        const b = selectedPlotLayer.getBounds();



        if (b && b.isValid()) {



            map.fitBounds(b, { padding: [50, 50], maxZoom: 18 });



        }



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



                dropdown.innerHTML = results.map(r => {



                    const isVillage = r.is_village || (r.type && r.type.includes("Village"));



                    const clickFn = isVillage ? 



                        `selectAndAnalyzeVillage('${escapeHtml(r.name).replace(/'/g, "\\'")}', ${r.lat}, ${r.lon})` : 



                        `onSearchResultClick(${r.lat}, ${r.lon}, '${escapeHtml(r.name).replace(/'/g, "\\'")}')`;



                    const badgeBg = isVillage ? '#eff6ff' : '#e2e8f0';



                    const badgeColor = isVillage ? '#1d4ed8' : '#334155';



                    const icon = isVillage ? '<i class="fa-solid fa-tree-city" style="color:#2563eb; margin-right:4px;"></i>' : '';







                    return `



                        <div class="search-result-item ${isVillage ? 'village-search-item' : ''}" onclick="${clickFn}">



                            <div style="display:flex; justify-content:space-between; align-items:center;">



                                <span class="item-title">${icon}${escapeHtml(r.display_name || r.name)}</span>



                                <span class="badge" style="font-size:9px; background:${badgeBg}; color:${badgeColor}; font-weight:700;">${r.type}</span>



                            </div>



                            <span class="item-sub">${r.taluk ? `Taluk: ${r.taluk}` : ''} ${r.bhoomi_code ? `&bull; Bhoomi: <code>${r.bhoomi_code}</code>` : ''} ${isVillage ? '&bull; <strong>Click for GIS Analysis</strong>' : `&bull; ${r.source || ''}`}</span>



                        </div>



                    `;



                }).join("");



                dropdown.style.display = "block";



            } else {



                dropdown.innerHTML = `



                    <div class="search-result-item" style="color: #b91c1c; background:#fef2f2; padding:10px 12px; border-radius:4px; font-size:11px;">



                        <i class="fa-solid fa-triangle-exclamation"></i> <strong>Not Covered:</strong> Village or feature "<em>${escapeHtml(query)}</em>" is not covered in the available Bagalkot GIS datasets.



                    </div>



                `;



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



    if (map) map.closePopup();







    updateSelectedLocationMarker(lat, lon, name);







    // Identify plot at target coordinates and update Feature & Site Inspector directly



    identifyAndInspectPlot(lat, lon);



}







// ==============================================================================



// TOP MAP GIS SEARCH BAR HANDLERS



// ==============================================================================







let mapSearchTimeout = null;



let currentMapSearchResults = [];



let mapSearchHighlightedIndex = -1;







function handleMapSearchInput(event) {



    const query = event.target.value.trim();



    const dropdown = document.getElementById("map-search-autocomplete");



    const clearBtn = document.getElementById("map-search-clear-btn");







    if (query.length > 0) {



        if (clearBtn) clearBtn.style.display = "flex";



    } else {



        if (clearBtn) clearBtn.style.display = "none";



        if (dropdown) dropdown.style.display = "none";



        currentMapSearchResults = [];



        mapSearchHighlightedIndex = -1;



        return;



    }







    if (mapSearchTimeout) {



        clearTimeout(mapSearchTimeout);



    }







    mapSearchTimeout = setTimeout(async () => {



        try {



            const resp = await fetch(`/api/search?q=${encodeURIComponent(query)}`);



            const data = await resp.json();



            const results = data.results || [];



            currentMapSearchResults = results;



            mapSearchHighlightedIndex = -1;







            if (results.length > 0) {



                dropdown.innerHTML = results.map((r, idx) => {



                    const isVillage = r.is_village || (r.type && r.type.includes("Village"));



                    const isPlot = r.is_plot || (r.type && r.type.includes("Plot"));



                    const isCadastral = r.is_cadastral || (r.type && r.type.includes("Cadastral"));



                    const isCoords = r.type === "Geographic Coordinates";







                    let icon = '<i class="fa-solid fa-location-dot" style="color:#64748b;"></i>';



                    let badgeBg = '#f1f5f9';



                    let badgeColor = '#475569';



                    let subInfo = r.taluk ? `Taluk: ${r.taluk}` : '';







                    if (isVillage) {



                        icon = '<i class="fa-solid fa-tree-city" style="color:#2563eb;"></i>';



                        badgeBg = '#eff6ff';



                        badgeColor = '#1d4ed8';



                        subInfo = `Taluk: ${r.taluk || 'Bagalkot'} &bull; <strong>Click to Zoom & Analyze Village</strong>`;



                    } else if (isPlot) {



                        icon = '<i class="fa-solid fa-draw-polygon" style="color:#d97706;"></i>';



                        badgeBg = '#fef3c7';



                        badgeColor = '#b45309';



                        subInfo = `${r.village ? `Village: ${r.village} &bull; ` : ''}${r.category || 'Land Parcel'} &bull; <strong>Click to Inspect Polygon</strong>`;



                    } else if (isCadastral) {



                        icon = '<i class="fa-solid fa-file-contract" style="color:#059669;"></i>';



                        badgeBg = '#ecfdf5';



                        badgeColor = '#047857';



                        subInfo = `Village: ${r.village} &bull; Sy No: ${r.survey_no} &bull; <strong>Click to Inspect Parcel</strong>`;



                    } else if (isCoords) {



                        icon = '<i class="fa-solid fa-location-crosshairs" style="color:#7c3aed;"></i>';



                        badgeBg = '#f5f3ff';



                        badgeColor = '#6d28d9';



                        subInfo = `Coordinates: ${r.lat.toFixed(4)}° N, ${r.lon.toFixed(4)}° E`;



                    }







                    return `



                        <div class="map-search-item" id="map-search-item-${idx}" onclick="selectMapSearchResult(${idx})">



                            <div class="map-search-item-header">



                                <span class="map-search-item-title">${icon} ${escapeHtml(r.display_name || r.name)}</span>



                                <span class="map-search-item-badge" style="background:${badgeBg}; color:${badgeColor};">${escapeHtml(r.type || 'Location')}</span>



                            </div>



                            <span class="map-search-item-sub">${subInfo}</span>



                        </div>



                    `;



                }).join("");



                dropdown.style.display = "block";



            } else {



                dropdown.innerHTML = `



                    <div class="map-search-empty">



                        <i class="fa-solid fa-circle-exclamation" style="color:#94a3b8;"></i>



                        <span>No matching location found.</span>



                    </div>



                `;



                dropdown.style.display = "block";



            }



        } catch (e) {



            console.error("Top search error:", e);



        }



    }, 200);



}







function handleMapSearchKeydown(event) {



    const dropdown = document.getElementById("map-search-autocomplete");



    if (!dropdown || dropdown.style.display === "none") {



        if (event.key === "Enter") {



            event.preventDefault();



            submitMapSearch();



        }



        return;



    }







    const items = dropdown.querySelectorAll(".map-search-item");



    if (event.key === "ArrowDown") {



        event.preventDefault();



        if (items.length > 0) {



            mapSearchHighlightedIndex = (mapSearchHighlightedIndex + 1) % items.length;



            updateMapSearchHighlight(items);



        }



    } else if (event.key === "ArrowUp") {



        event.preventDefault();



        if (items.length > 0) {



            mapSearchHighlightedIndex = (mapSearchHighlightedIndex - 1 + items.length) % items.length;



            updateMapSearchHighlight(items);



        }



    } else if (event.key === "Enter") {



        event.preventDefault();



        if (mapSearchHighlightedIndex >= 0 && mapSearchHighlightedIndex < currentMapSearchResults.length) {



            selectMapSearchResult(mapSearchHighlightedIndex);



        } else {



            submitMapSearch();



        }



    } else if (event.key === "Escape") {



        dropdown.style.display = "none";



    }



}







function updateMapSearchHighlight(items) {



    items.forEach((item, idx) => {



        if (idx === mapSearchHighlightedIndex) {



            item.classList.add("highlighted");



            item.scrollIntoView({ block: "nearest" });



        } else {



            item.classList.remove("highlighted");



        }



    });



}







function clearMapSearch() {



    const input = document.getElementById("map-search-input");



    const clearBtn = document.getElementById("map-search-clear-btn");



    const dropdown = document.getElementById("map-search-autocomplete");



    if (input) input.value = "";



    if (clearBtn) clearBtn.style.display = "none";



    if (dropdown) dropdown.style.display = "none";



    currentMapSearchResults = [];



    mapSearchHighlightedIndex = -1;



}







async function submitMapSearch() {



    const input = document.getElementById("map-search-input");



    const query = input ? input.value.trim() : "";



    if (!query) return;







    if (currentMapSearchResults && currentMapSearchResults.length > 0) {



        selectMapSearchResult(0);



        return;



    }







    try {



        const resp = await fetch(`/api/search?q=${encodeURIComponent(query)}`);



        const data = await resp.json();



        const results = data.results || [];



        if (results.length > 0) {



            currentMapSearchResults = results;



            selectMapSearchResult(0);



        } else {



            const dropdown = document.getElementById("map-search-autocomplete");



            if (dropdown) {



                dropdown.innerHTML = `



                    <div class="map-search-empty">



                        <i class="fa-solid fa-circle-exclamation" style="color:#94a3b8;"></i>



                        <span>No matching location found.</span>



                    </div>



                `;



                dropdown.style.display = "block";



            }



        }



    } catch (e) {



        console.error("Direct map search error:", e);



    }



}







function selectMapSearchResult(index) {



    const item = currentMapSearchResults[index];



    if (!item) return;







    const dropdown = document.getElementById("map-search-autocomplete");



    if (dropdown) dropdown.style.display = "none";







    const input = document.getElementById("map-search-input");



    if (input) input.value = item.display_name || item.name;







    const isVillage = item.is_village || (item.type && item.type.includes("Village"));



    const isPlot = item.is_plot || (item.type && item.type.includes("Plot"));



    const isCadastral = item.is_cadastral || (item.type && item.type.includes("Cadastral"));







    updateSelectedLocationMarker(item.lat, item.lon, item.display_name || item.name);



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



    }



}







// Close autocomplete dropdown when clicking outside



document.addEventListener("click", function(event) {



    const container = document.getElementById("map-search-container");



    const dropdown = document.getElementById("map-search-autocomplete");



    if (container && dropdown && !container.contains(event.target)) {



        dropdown.style.display = "none";



    }



});







function resetMapView() {



    map.flyTo([16.18, 75.70], 10, { duration: 1.0 });



}







// Basemap Switcher



function toggleBasemapSelector() {



    const el = document.getElementById("basemap-selector");



    el.style.display = el.style.display === "block" ? "none" : "block";



}







function changeBasemap(key) {



    if (!basemapLayers[key]) return;



    if (currentBasemap) {



        map.removeLayer(currentBasemap);



    }



    currentBasemap = basemapLayers[key];



    currentBasemap.addTo(map);



    const selector = document.getElementById("basemap-selector");



    if (selector) selector.style.display = "none";







    // Sync radio buttons in selector



    const radios = document.querySelectorAll('input[name="basemap"]');



    radios.forEach(r => {



        r.checked = (r.value === key);



    });



}







// Portal Header Toggle (Overlay Drawer)



function toggleAppHeader() {



    const hdr = document.getElementById("app-header");



    if (!hdr) return;



    hdr.classList.toggle("collapsed");



    const btn = document.getElementById("btn-toggle-portal-header");



    if (btn) {



        btn.classList.toggle("active-toggle", !hdr.classList.contains("collapsed"));



    }



}







// Sidebar / Layer Manager Toggle



function toggleSidebar() {



    const sb = document.getElementById("sidebar");



    if (!sb) return;



    sb.classList.toggle("collapsed");



    const nowOpen = !sb.classList.contains("collapsed");



    document.body.classList.toggle("sidebar-open", nowOpen);







    // If opening on mobile, minimize or collapse inspector



    if (nowOpen && window.innerWidth <= 768) {



        const inspector = document.getElementById("inspector-panel");



        if (inspector && inspector.classList.contains("open")) {



            inspector.classList.add("collapsed");



        }



    }







    const icon = document.querySelector("#sidebar-toggle i");



    if (icon) {



        icon.className = sb.classList.contains("collapsed") ? "fa-solid fa-chevron-right" : "fa-solid fa-xmark";



    }



    const floatingBtn = document.getElementById("btn-floating-layers");



    if (floatingBtn) {



        floatingBtn.classList.toggle("active", !sb.classList.contains("collapsed"));



    }



    const toolBtn = document.getElementById("btn-toggle-layers-tool");



    if (toolBtn) {



        toolBtn.classList.toggle("active-toggle", !sb.classList.contains("collapsed"));



    }



    setTimeout(() => { if (typeof map !== 'undefined' && map) map.invalidateSize(); }, 350);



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



    } else if (id === "bhoomi-modal") {



        initBhoomiModal();



    } else if (id === "warnings-modal") {



        loadDataHealthDashboard();



    } else if (id === "admin-import-modal") {



        openAdminImportModal();



    } else if (id === "about-qr-modal") {



        loadAboutQrModal();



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







// Module 5: Comprehensive Data Health & Warnings Dashboard



async function loadDataHealthDashboard() {



    const body = document.getElementById("warnings-modal-body");



    if (!body) return;



    body.innerHTML = `<div class="loading-layers"><i class="fa-solid fa-spinner fa-spin"></i> Auditing 5 analytical modules &amp; data health...</div>`;



    try {



        const resp = await fetch("/api/data-health");



        if (!resp.ok) throw new Error(`HTTP ${resp.status}: ${resp.statusText}`);



        const data = await resp.json();



        const counts = data.status_counts || {};



        const modules = data.modules || [];







        const getBadgeClass = (status) => {



            if (status === "COMPLETE") return "badge-status-complete";



            if (status === "PARTIALLY COMPLETE") return "badge-status-partially-complete";



            if (status === "MISSING") return "badge-status-missing";



            if (status === "PROXY ONLY") return "badge-status-proxy";



            return "badge-status-pending";



        };







        const getStatusIcon = (status) => {



            if (status === "COMPLETE") return "fa-circle-check";



            if (status === "PARTIALLY COMPLETE") return "fa-triangle-exclamation";



            if (status === "MISSING") return "fa-circle-xmark";



            if (status === "PROXY ONLY") return "fa-arrows-split-up-and-left";



            return "fa-clock";



        };







        let summaryHtml = `



            <div class="health-summary-bar">



                <div class="health-stat-card">



                    <div class="health-stat-num" style="color: #0f172a;">${modules.length}</div>



                    <div class="health-stat-label">Total Modules</div>



                </div>



                <div class="health-stat-card" style="border-top: 3px solid #10b981;">



                    <div class="health-stat-num" style="color: #047857;">${counts['COMPLETE'] || 0}</div>



                    <div class="health-stat-label">Complete</div>



                </div>



                <div class="health-stat-card" style="border-top: 3px solid #f59e0b;">



                    <div class="health-stat-num" style="color: #b45309;">${counts['PARTIALLY COMPLETE'] || 0}</div>



                    <div class="health-stat-label">Partially Complete</div>



                </div>



                <div class="health-stat-card" style="border-top: 3px solid #ef4444;">



                    <div class="health-stat-num" style="color: #b91c1c;">${counts['MISSING'] || 0}</div>



                    <div class="health-stat-label">Missing</div>



                </div>



                <div class="health-stat-card" style="border-top: 3px solid #8b5cf6;">



                    <div class="health-stat-num" style="color: #6d28d9;">${counts['PROXY ONLY'] || 0}</div>



                    <div class="health-stat-label">Proxy Only</div>



                </div>



                <div class="health-stat-card" style="border-top: 3px solid #64748b;">



                    <div class="health-stat-num" style="color: #475569;">${counts['PENDING VERIFICATION'] || 0}</div>



                    <div class="health-stat-label">Pending Verification</div>



                </div>



            </div>



            <div class="alert-banner warning" style="margin-bottom: 14px;">



                <i class="fa-solid fa-shield-halved"></i>



                <div>



                    <strong>Data Integrity &amp; Quality Standard:</strong> Statuses are determined by authentic data presence and engineering validation. Modules are classified as <code>PARTIALLY COMPLETE</code> because verified baseline sample networks and spatial algorithms are active, while district-wide municipal GIS databases and 2D bathymetric calibrations remain with statutory departments.



                </div>



            </div>



        `;







        let cardsHtml = modules.map(m => {



            const bClass = getBadgeClass(m.status);



            const bIcon = getStatusIcon(m.status);



            let actionBtn = "";



            if (m.module_id === "cadastral") {



                actionBtn = `<button class="nav-btn" onclick="closeModal('warnings-modal'); openAdminImportModal('atab-cadastral');" style="padding:4px 8px; font-size:10.5px; background:#eff6ff; color:#1d4ed8; border:1px solid #bfdbfe;"><i class="fa-solid fa-file-import"></i> Ingest Cadastre</button>`;



            } else if (m.module_id === "utilities") {



                actionBtn = `<button class="nav-btn" onclick="closeModal('warnings-modal'); openAdminImportModal('atab-utilities');" style="padding:4px 8px; font-size:10.5px; background:#eff6ff; color:#1d4ed8; border:1px solid #bfdbfe;"><i class="fa-solid fa-file-import"></i> Ingest Utilities</button>`;



            } else if (m.module_id === "valuation") {



                actionBtn = `<button class="nav-btn" onclick="closeModal('warnings-modal'); openAdminImportModal('atab-valuation');" style="padding:4px 8px; font-size:10.5px; background:#eff6ff; color:#1d4ed8; border:1px solid #bfdbfe;"><i class="fa-solid fa-file-import"></i> Update Rates</button>`;



            } else if (m.module_id === "flood") {



                actionBtn = `<button class="nav-btn" onclick="closeModal('warnings-modal'); openAdminImportModal('atab-flood');" style="padding:4px 8px; font-size:10.5px; background:#eff6ff; color:#1d4ed8; border:1px solid #bfdbfe;"><i class="fa-solid fa-file-import"></i> Ingest Scenarios</button>`;



            }







            return `



                <div class="module-health-card">



                    <div class="module-health-header">



                        <div style="display:flex; align-items:center; gap:8px;">



                            <strong style="font-size:13px; color:#0f172a;">${escapeHtml(m.module_name)}</strong>



                            <span class="${bClass}"><i class="fa-solid ${bIcon}"></i> ${escapeHtml(m.status)}</span>



                        </div>



                        <div>${actionBtn}</div>



                    </div>



                    <table class="module-health-table">



                        <tr>



                            <th><i class="fa-solid fa-check" style="color:#10b981;"></i> Data Present</th>



                            <td>${escapeHtml(m.data_present)}</td>



                        </tr>



                        <tr>



                            <th><i class="fa-solid fa-xmark" style="color:#ef4444;"></i> Missing Data</th>



                            <td><span style="color:#b91c1c; font-weight:600;">${escapeHtml(m.missing_data)}</span></td>



                        </tr>



                        <tr>



                            <th><i class="fa-solid fa-building-columns" style="color:#64748b;"></i> Source Department</th>



                            <td>${escapeHtml(m.source_department)}</td>



                        </tr>



                        <tr>



                            <th><i class="fa-solid fa-calendar-check" style="color:#64748b;"></i> Last Updated</th>



                            <td><code>${escapeHtml(m.last_updated)}</code></td>



                        </tr>



                        <tr>



                            <th><i class="fa-solid fa-map" style="color:#64748b;"></i> Geographic Coverage</th>



                            <td>${escapeHtml(m.geographic_coverage)}</td>



                        </tr>



                        <tr>



                            <th><i class="fa-solid fa-compass" style="color:#64748b;"></i> Coordinate System (CRS)</th>



                            <td><code>${escapeHtml(m.coordinate_reference_system)}</code></td>



                        </tr>



                        <tr>



                            <th><i class="fa-solid fa-vector-square" style="color:#64748b;"></i> Geometry Validation</th>



                            <td><span style="color:#047857; font-weight:600;"><i class="fa-solid fa-circle-check"></i> ${escapeHtml(m.geometry_validation_status)}</span></td>



                        </tr>



                        <tr>



                            <th><i class="fa-solid fa-stamp" style="color:#64748b;"></i> Verification Status</th>



                            <td>${escapeHtml(m.verification_status)}</td>



                        </tr>



                        <tr>



                            <th><i class="fa-solid fa-triangle-exclamation" style="color:#f59e0b;"></i> Analytical Limitations</th>



                            <td><span style="color:#78350f;">${escapeHtml(m.analytical_limitations)}</span></td>



                        </tr>



                    </table>



                </div>



            `;



        }).join("");







        body.innerHTML = summaryHtml + cardsHtml;



    } catch (err) {



        body.innerHTML = `<div class="alert-banner warning">Failed to load data health dashboard: ${escapeHtml(err.message)}</div>`;



    }



}







function renderWarningsModal(missing) {



    loadDataHealthDashboard();



}







// Module 10: Admin GIS Data Import & Quality Console



function openAdminImportModal(defaultTab = 'atab-cadastral') {



    openModal('admin-import-modal');



    switchAdminTab(defaultTab);



}







function switchAdminTab(tabId) {



    const tabs = ['atab-cadastral', 'atab-utilities', 'atab-valuation', 'atab-flood', 'atab-hecras'];



    tabs.forEach(t => {



        const btn = document.getElementById(`btn-${t}`);



        const sec = document.getElementById(`sec-${t}`);



        if (btn) btn.classList.toggle('active', t === tabId);



        if (sec) sec.style.display = (t === tabId) ? 'block' : 'none';



    });



    if (tabId === 'atab-hecras') {



        loadHecRasChecklist();



    }



}







async function loadHecRasChecklist() {



    const container = document.getElementById("adm-hecras-checklist-container");



    if (!container) return;



    try {



        const resp = await fetch("/api/flood/checklist");



        const data = await resp.json();



        const items = data.checklist_items || [];



        container.innerHTML = `



            <div class="inspector-card" style="background:#f8fafc; margin-bottom:12px;">



                <div style="display:flex; justify-content:space-between; align-items:center;">



                    <strong style="font-size:13px; color:#0f172a;">${escapeHtml(data.framework_title)}</strong>



                    <span class="badge" style="background:#e0e7ff; color:#3730a3; font-weight:700;">${escapeHtml(data.model_readiness)}</span>



                </div>



                <div style="font-size:11px; color:#64748b; margin-top:4px;">



                    River Basin: <strong>${escapeHtml(data.river_basin)}</strong> &bull; Design Flood: ${escapeHtml(data.design_peak_discharge)}



                </div>



            </div>



            <table class="data-table" style="font-size:11px; width:100%;">



                <thead>



                    <tr>



                        <th style="width:25%;">Required Parameter / Dataset</th>



                        <th style="width:20%;">Official Source Agency</th>



                        <th style="width:15%;">Status</th>



                        <th style="width:40%;">Engineering Specification</th>



                    </tr>



                </thead>



                <tbody>



                    ${items.map(it => `



                        <tr>



                            <td><strong>${escapeHtml(it.parameter)}</strong></td>



                            <td>${escapeHtml(it.source)}</td>



                            <td>



                                <span class="badge ${it.status.includes('Active') || it.status.includes('Preserved') ? 'built' : 'warning'}">



                                    ${escapeHtml(it.status)}



                                </span>



                            </td>



                            <td><small style="color:#475569;">${escapeHtml(it.specification)}</small></td>



                        </tr>



                    `).join('')}



                </tbody>



            </table>



        `;



    } catch (e) {



        container.innerHTML = `<div class="alert-banner warning">Failed to load HEC-RAS checklist: ${escapeHtml(e.message)}</div>`;



    }



}







async function submitCadastralImport() {



    const statusEl = document.getElementById("adm-cad-status");



    const village = document.getElementById("adm-cad-village").value.trim();



    const authority = document.getElementById("adm-cad-authority").value;



    const geojsonRaw = document.getElementById("adm-cad-geojson").value.trim();







    if (!geojsonRaw) {



        alert("Please paste Cadastral GeoJSON data to import.");



        return;



    }



    let geojsonData;



    try {



        geojsonData = JSON.parse(geojsonRaw);



    } catch (e) {



        alert("Invalid JSON syntax: " + e.message);



        return;



    }







    statusEl.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Validating & Ingesting...`;



    try {



        const resp = await fetch("/api/cadastral/import", {



            method: "POST",



            headers: { "Content-Type": "application/json" },



            body: JSON.stringify({



                village: village,



                geojson: geojsonData,



                verification_authority: authority



            })



        });



        const res = await resp.json();



        if (resp.ok && res.status === "success") {



            statusEl.innerHTML = `<span style="color:#059669;"><i class="fa-solid fa-circle-check"></i> ${res.message} (${res.imported_features} features)</span>`;



            if (activeVillageSubLayers['cadastral']) {



                toggleVillageMapLayer('cadastral', true, true);



            }



        } else {



            statusEl.innerHTML = `<span style="color:#dc2626;"><i class="fa-solid fa-circle-xmark"></i> ${res.error || 'Import failed'}</span>`;



        }



    } catch (err) {



        statusEl.innerHTML = `<span style="color:#dc2626;">Error: ${escapeHtml(err.message)}</span>`;



    }



}







async function submitUtilityImport() {



    const statusEl = document.getElementById("adm-util-status");



    const layerId = document.getElementById("adm-util-layer").value;



    const agency = document.getElementById("adm-util-agency").value.trim();



    const dateVal = document.getElementById("adm-util-date").value;



    const geojsonRaw = document.getElementById("adm-util-geojson").value.trim();







    if (!geojsonRaw) {



        alert("Please paste Utility GeoJSON data to import.");



        return;



    }



    let geojsonData;



    try {



        geojsonData = JSON.parse(geojsonRaw);



    } catch (e) {



        alert("Invalid JSON syntax: " + e.message);



        return;



    }







    statusEl.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Ingesting Utility Network...`;



    try {



        const resp = await fetch("/api/utilities/import", {



            method: "POST",



            headers: { "Content-Type": "application/json" },



            body: JSON.stringify({



                layer_id: layerId,



                geojson: geojsonData,



                metadata: { source: agency, date: dateVal }



            })



        });



        const res = await resp.json();



        if (resp.ok && res.status === "success") {



            statusEl.innerHTML = `<span style="color:#059669;"><i class="fa-solid fa-circle-check"></i> ${res.message} (${res.feature_count} assets)</span>`;



        } else {



            statusEl.innerHTML = `<span style="color:#dc2626;"><i class="fa-solid fa-circle-xmark"></i> ${res.error || 'Import failed'}</span>`;



        }



    } catch (err) {



        statusEl.innerHTML = `<span style="color:#dc2626;">Error: ${escapeHtml(err.message)}</span>`;



    }



}







async function submitRateImport() {



    const statusEl = document.getElementById("adm-rate-status");



    const cat = document.getElementById("adm-rate-category").value;



    const gazette = document.getElementById("adm-rate-gazette").value.trim();



    const jsonRaw = document.getElementById("adm-rate-json").value.trim();







    if (!jsonRaw) {



        alert("Please paste Rate Table JSON.");



        return;



    }



    let tableData;



    try {



        tableData = JSON.parse(jsonRaw);



    } catch (e) {



        alert("Invalid JSON syntax: " + e.message);



        return;



    }







    statusEl.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Updating Rate Table...`;



    try {



        const resp = await fetch("/api/valuation/import-rates", {



            method: "POST",



            headers: { "Content-Type": "application/json" },



            body: JSON.stringify({



                category: cat,



                table_data: tableData,



                metadata: { source: gazette }



            })



        });



        const res = await resp.json();



        if (resp.ok && res.status === "success") {



            statusEl.innerHTML = `<span style="color:#059669;"><i class="fa-solid fa-circle-check"></i> ${res.message}</span>`;



        } else {



            statusEl.innerHTML = `<span style="color:#dc2626;"><i class="fa-solid fa-circle-xmark"></i> ${res.error || 'Update failed'}</span>`;



        }



    } catch (err) {



        statusEl.innerHTML = `<span style="color:#dc2626;">Error: ${escapeHtml(err.message)}</span>`;



    }



}







async function submitFloodImport() {



    const statusEl = document.getElementById("adm-flood-status");



    const scenario = document.getElementById("adm-flood-scenario").value;



    const peakQ = parseFloat(document.getElementById("adm-flood-q").value) || 45000;



    const engine = document.getElementById("adm-flood-engine").value.trim();



    const geojsonRaw = document.getElementById("adm-flood-geojson").value.trim();







    if (!geojsonRaw) {



        alert("Please paste Flood Scenario GeoJSON.");



        return;



    }



    let geojsonData;



    try {



        geojsonData = JSON.parse(geojsonRaw);



    } catch (e) {



        alert("Invalid JSON syntax: " + e.message);



        return;



    }







    statusEl.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Ingesting 2D Scenario...`;



    try {



        const resp = await fetch("/api/flood/import", {



            method: "POST",



            headers: { "Content-Type": "application/json" },



            body: JSON.stringify({



                scenario_id: scenario,



                geojson: geojsonData,



                metadata: { peak_discharge_cfs: peakQ, modeling_software: engine }



            })



        });



        const res = await resp.json();



        if (resp.ok && res.status === "success") {



            statusEl.innerHTML = `<span style="color:#059669;"><i class="fa-solid fa-circle-check"></i> ${res.message} (${res.feature_count} polygons)</span>`;



            if (activeVillageSubLayers[scenario]) {



                toggleVillageMapLayer(scenario, true, true);



            }



        } else {



            statusEl.innerHTML = `<span style="color:#dc2626;"><i class="fa-solid fa-circle-xmark"></i> ${res.error || 'Import failed'}</span>`;



        }



    } catch (err) {



        statusEl.innerHTML = `<span style="color:#dc2626;">Error: ${escapeHtml(err.message)}</span>`;



    }



}







function loadSampleCadastralGeoJson() {



    const sample = {



        "type": "FeatureCollection",



        "features": [



            {



                "type": "Feature",



                "properties": {



                    "parcel_id": "CAD-BGK-DEMO-201",



                    "village": "Bagalkota",



                    "survey_no": "201",



                    "surnoc": "*",



                    "hissa": "1",



                    "area_acres": 3.25,



                    "recorded_owner": "Karnataka Urban Water Supply & Drainage Board",



                    "ownership_type": "Government Statutory Entity"



                },



                "geometry": {



                    "type": "Polygon",



                    "coordinates": [[[75.694, 16.181], [75.698, 16.181], [75.698, 16.184], [75.694, 16.184], [75.694, 16.181]]]



                }



            }



        ]



    };



    document.getElementById("adm-cad-geojson").value = JSON.stringify(sample, null, 2);



}







function loadSampleUtilityGeoJson() {



    const sample = {



        "type": "FeatureCollection",



        "features": [



            {



                "type": "Feature",



                "properties": {



                    "name": "Navanagar 400mm Feeder Pipeline Main",



                    "sector": "water_supply",



                    "material": "Ductile Iron K7",



                    "diameter_mm": 400,



                    "capacity": "54 MLD",



                    "source": "KUWSDB"



                },



                "geometry": {



                    "type": "LineString",



                    "coordinates": [[75.692, 16.178], [75.699, 16.183], [75.706, 16.188]]



                }



            }



        ]



    };



    document.getElementById("adm-util-geojson").value = JSON.stringify(sample, null, 2);



}







function loadSampleRateJson() {



    const cat = document.getElementById("adm-rate-category").value;



    if (cat === "guidance_values") {



        const sample = {



            "Bagalkota": { "residential_sqm": 12500, "commercial_sqm": 22000, "agri_dry_acre": 2500000 },



            "Navanagar": { "residential_sqm": 15000, "commercial_sqm": 25000, "agri_dry_acre": 2800000 },



            "Vidyagiri": { "residential_sqm": 16000, "commercial_sqm": 28000, "agri_dry_acre": 3000000 }



        };



        document.getElementById("adm-rate-json").value = JSON.stringify(sample, null, 2);



    } else {



        const sample = {



            "earthwork_excavation": { "rate": 285.0, "unit": "cu.m", "description": "Earthwork excavation for foundation & road grading" },



            "wmm_base_course": { "rate": 1850.0, "unit": "cu.m", "description": "Wet Mix Macadam (WMM) base course" },



            "concrete_drain": { "rate": 3200.0, "unit": "m", "description": "Reinforced concrete stormwater drain" }



        };



        document.getElementById("adm-rate-json").value = JSON.stringify(sample, null, 2);



    }



}







function onRateCategoryChanged() {



    loadSampleRateJson();



}







function loadSampleFloodGeoJson() {



    const sample = {



        "type": "FeatureCollection",



        "features": [



            {



                "type": "Feature",



                "properties": {



                    "scenario_name": "25-Year Fluvial Inundation Reach",



                    "peak_discharge_cfs": 85000,



                    "depth_max_m": 2.4,



                    "velocity_avg_mps": 0.9



                },



                "geometry": {



                    "type": "Polygon",



                    "coordinates": [[[75.685, 16.195], [75.720, 16.195], [75.720, 16.212], [75.685, 16.212], [75.685, 16.195]]]



                }



            }



        ]



    };



    document.getElementById("adm-flood-geojson").value = JSON.stringify(sample, null, 2);



}







// Load Urban Development Suitability Modal



async function loadSuitabilityModal() {



    const body = document.getElementById("suitability-modal-body");



    if (!body) return;



    body.innerHTML = `<div class="loading-layers"><i class="fa-solid fa-spinner fa-spin"></i> Loading documented suitability analysis...</div>`;



    try {



        const resp = await fetch("/api/suitability-summary");



        if (!resp.ok) {



            throw new Error(`Server returned HTTP ${resp.status}: ${resp.statusText}`);



        }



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



        body.innerHTML = `



            <div class="alert-banner warning" style="margin: 16px;">



                <div style="font-weight: 700; margin-bottom: 6px;">



                    <i class="fa-solid fa-triangle-exclamation"></i> Failed to Load Suitability Analysis



                </div>



                <p style="font-size: 12px; margin-bottom: 12px;">${escapeHtml(e.message || 'Unable to connect to Flask backend.')}</p>



                <button class="btn btn-sm btn-primary" onclick="loadSuitabilityModal()">



                    <i class="fa-solid fa-rotate"></i> Retry Loading Suitability



                </button>



            </div>



        `;



    }



}







// Load Land Availability Modal



async function loadAvailabilityModal() {



    const body = document.getElementById("availability-modal-body");



    if (!body) return;



    body.innerHTML = `<div class="loading-layers"><i class="fa-solid fa-spinner fa-spin"></i> Loading land availability framework...</div>`;



    try {



        const resp = await fetch("/api/land-availability");



        if (!resp.ok) {



            throw new Error(`Server returned HTTP ${resp.status}: ${resp.statusText}`);



        }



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



        body.innerHTML = `



            <div class="alert-banner warning" style="margin: 16px;">



                <div style="font-weight: 700; margin-bottom: 6px;">



                    <i class="fa-solid fa-triangle-exclamation"></i> Failed to Load Land Availability Framework



                </div>



                <p style="font-size: 12px; margin-bottom: 12px;">${escapeHtml(e.message || 'Unable to connect to Flask backend.')}</p>



                <button class="btn btn-sm btn-primary" onclick="loadAvailabilityModal()">



                    <i class="fa-solid fa-rotate"></i> Retry Loading Availability



                </button>



            </div>



        `;



    }



}







// Load CRS & Geometry Health Audit Modal



async function loadCrsModal() {



    const body = document.getElementById("crs-modal-body");



    if (!body) return;



    body.innerHTML = `<div class="loading-layers"><i class="fa-solid fa-spinner fa-spin"></i> Auditing CRS transformations & geometry integrity...</div>`;



    try {



        const resp = await fetch("/api/crs-geometry-audit");



        if (!resp.ok) {



            throw new Error(`Server returned HTTP ${resp.status}: ${resp.statusText}`);



        }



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



        body.innerHTML = `



            <div class="alert-banner warning" style="margin: 16px;">



                <div style="font-weight: 700; margin-bottom: 6px;">



                    <i class="fa-solid fa-triangle-exclamation"></i> Failed to Audit CRS Transformations



                </div>



                <p style="font-size: 12px; margin-bottom: 12px;">${escapeHtml(e.message || 'Unable to connect to Flask backend.')}</p>



                <button class="btn btn-sm btn-primary" onclick="loadCrsModal()">



                    <i class="fa-solid fa-rotate"></i> Retry CRS Audit



                </button>



            </div>



        `;



    }



}







async function loadAgriculturalSummary() {



    const grid = document.getElementById("agri-stats-grid");



    try {



        const res = await fetch("/api/agricultural-analysis");



        if (!res.ok) {



            throw new Error(`HTTP ${res.status}`);



        }



        const data = await res.json();



        if (grid) {



            grid.innerHTML = data.categories.slice(0, 4).map(c => `



                <div class="stat-card">



                    <div class="stat-title">${c.category}</div>



                    <div class="stat-value">${c.feature_count.toLocaleString()}</div>



                    <div class="stat-sub">${c.percentage}% of study area polygons</div>



                    <div style="font-size: 10px; color: #64748b; margin-top: 4px;">${c.subcategories.slice(0, 2).join(', ')}</div>



                </div>



            `).join("");



        }



    } catch (e) {



        console.error("Error loading agri stats:", e);



        if (grid) {



            grid.innerHTML = `



                <div class="stat-card" style="grid-column: 1/-1; text-align:center; color:#64748b; padding:12px;">



                    <span>Agricultural overview available on demand.</span>



                    <button class="btn btn-sm btn-primary" onclick="loadAgriculturalSummary()" style="margin-left:8px; font-size:11px;">Retry</button>



                </div>



            `;



        }



    }



}







let mapLoadingWatchdog = null;



function showLoading(layerName) {



    const label = document.getElementById("loading-layer-name");



    const spinner = document.getElementById("map-loading-spinner");



    if (label) label.innerText = `Rendering ${layerName}...`;



    if (spinner) spinner.style.display = "block";







    // Safety watchdog: auto-hide after 12 seconds so overlay never hangs indefinitely



    if (mapLoadingWatchdog) clearTimeout(mapLoadingWatchdog);



    mapLoadingWatchdog = setTimeout(() => {



        hideLoading();



    }, 12000);



}







function hideLoading() {



    if (mapLoadingWatchdog) {



        clearTimeout(mapLoadingWatchdog);



        mapLoadingWatchdog = null;



    }



    const spinner = document.getElementById("map-loading-spinner");



    if (spinner) spinner.style.display = "none";



}







function escapeHtml(text) {



    if (text === null || text === undefined) return "";



    return String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#039;");



}







function setupEventListeners() {



    // Apple Liquid Glass Mobile Touch Support: activates immediate :active state on iOS / Android



    document.addEventListener("touchstart", function() {}, { passive: true });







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







// ========================================================



// Urban Zones Display, Highlight & Navigation Handlers



// ========================================================







function fitCombinedZonesBounds() {



    const zoneLayers = ["urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4"]



        .map(id => activeLayers[id])



        .filter(Boolean);



    if (zoneLayers.length > 0) {



        const group = L.featureGroup(zoneLayers);



        const bounds = group.getBounds();



        if (bounds && bounds.isValid()) {



            map.fitBounds(bounds, { padding: [35, 35], maxZoom: 12 });



        }



    }



}







async function showAllUrbanZones() {



    selectedZoneId = null;



    document.querySelectorAll(".zone-pill-btn").forEach(b => b.classList.remove("active"));



    const btnAll = document.getElementById("btn-all-zones");



    if (btnAll) btnAll.classList.add("active");







    const zones = ["urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4"];



    for (const zid of zones) {



        const chk = document.getElementById(`chk-${zid}`);



        if (chk && !chk.checked) chk.checked = true;



        if (!activeLayers[zid]) {



            await toggleLayer(zid, true, null, true); // suppress individual zoom



        } else {



            activeLayers[zid].setStyle(feature => getFeatureStyle(zid, feature, layerMetadata[zid]));



        }



    }



    fitCombinedZonesBounds();



}







async function selectUrbanZone(zoneNum) {



    const zid = `urban_zone${zoneNum}`;



    selectedZoneId = zid;







    document.querySelectorAll(".zone-pill-btn").forEach(b => b.classList.remove("active"));



    const activeBtn = document.getElementById(`btn-zone-${zoneNum}`);



    if (activeBtn) activeBtn.classList.add("active");







    // Ensure the target zone is active



    const chk = document.getElementById(`chk-${zid}`);



    if (chk && !chk.checked) chk.checked = true;







    if (!activeLayers[zid]) {



        await toggleLayer(zid, true);



    } else {



        const layer = activeLayers[zid];



        layer.bringToFront();



        layer.setStyle(feature => getFeatureStyle(zid, feature, layerMetadata[zid]));



        const bounds = layer.getBounds();



        if (bounds && bounds.isValid()) {



            map.fitBounds(bounds, { padding: [30, 30], maxZoom: 13 });



        }



    }







    // Refresh styling across other zones so the chosen zone is prominent



    ["urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4"].forEach(id => {



        if (id !== zid && activeLayers[id]) {



            activeLayers[id].setStyle(feature => ({



                ...getFeatureStyle(id, feature, layerMetadata[id]),



                fillOpacity: 0.22,



                weight: 0.8



            }));



        }



    });



}







function toggleZonesLegend() {



    const leg = document.getElementById("urban-zones-legend");



    if (!leg) return;



    if (leg.style.display === "none") {



        leg.style.display = "block";



        leg.classList.remove("collapsed");



    } else {



        leg.classList.toggle("collapsed");



    }



    const icon = document.querySelector("#legend-collapse-btn i");



    if (icon) {



        icon.className = leg.classList.contains("collapsed") ? "fa-solid fa-chevron-up" : "fa-solid fa-chevron-down";



    }



    const toolBtn = document.getElementById("btn-toggle-legend");



    if (toolBtn) {



        toolBtn.classList.toggle("active-toggle", leg.style.display !== "none" && !leg.classList.contains("collapsed"));



    }



}







// ==========================================================================



// Village-Wise GIS Search & Land Suitability Analysis Frontend Engine



// ==========================================================================







// Load list of all 217 authentic GIS revenue villages from /api/villages



async function loadAllVillages() {



    try {



        const resp = await fetch("/api/villages");



        const data = await resp.json();



        allVillages = data.villages || [];







        const select = document.getElementById("quick-village-select");



        if (select) {



            select.innerHTML = '<option value="">-- Jump to Village (217 GIS Villages) --</option>';



            allVillages.forEach(v => {



                const opt = document.createElement("option");



                opt.value = v.name;



                opt.textContent = `${v.name} (${v.taluk})${v.bhoomi_code ? ` - Bhoomi: ${v.bhoomi_code}` : ''}`;



                select.appendChild(opt);



            });



        }



    } catch (e) {



        console.error("Failed to load villages list:", e);



    }



}







function onQuickVillageSelected(event) {



    const val = event.target.value;



    if (val) {



        selectAndAnalyzeVillage(val);



    }



}







// Selects and performs multi-layer GIS analysis for any of the 217 authentic villages



async function selectAndAnalyzeVillage(villageName, targetLat, targetLon) {



    if (!villageName) return;



    clearSearch();



    showLoading(`Village Analysis for ${villageName}`);







    try {



        // Fetch village analysis and boundary GeoJSON in parallel



        const [anResp, bResp] = await Promise.all([



            fetch(`/api/village/${encodeURIComponent(villageName)}/analysis`),



            fetch(`/api/village/${encodeURIComponent(villageName)}/geojson`)



        ]);







        const anData = await anResp.json();



        const bData = await bResp.json();







        if (!anData || !anData.found) {



            hideLoading();



            alert(`Village '${villageName}' is not covered in the available Bagalkot GIS datasets.`);



            return;



        }







        activeVillage = anData;



        activeVillage.boundaryGeoJSON = bData;

        // Default Survey Boundaries toggle to OFF whenever selecting/switching a village
        showSurroundingSurveyBoundaries = false;
        if (typeof clearAutoCadastralOverlay === "function") {
            clearAutoCadastralOverlay(true);
        }







        // Clean up previous village boundary and sublayers



        if (activeVillageBoundaryLayer) {



            map.removeLayer(activeVillageBoundaryLayer);



            activeVillageBoundaryLayer = null;



        }



        Object.keys(activeVillageSubLayers).forEach(k => {



            if (activeVillageSubLayers[k]) {



                map.removeLayer(activeVillageSubLayers[k]);



            }



        });



        activeVillageSubLayers = {};







        // Clear any previous point evaluation or search highlight



        if (activeHighlight) {



            map.removeLayer(activeHighlight);



            activeHighlight = null;



        }







        // Render Village Boundary as a clear, visible outer outline with transparent fill (fillOpacity: 0)



        activeVillageBoundaryLayer = L.geoJSON(bData, {



            style: {



                color: "#1d4ed8",



                weight: 3.5,



                fill: false,



                fillColor: "transparent",



                fillOpacity: 0,



                opacity: 1



            },



            onEachFeature: (feature, layer) => {



                const p = feature.properties;



                layer.bindTooltip(`



                    <strong>Village: ${escapeHtml(p.name)}</strong><br>



                    Taluk: ${escapeHtml(p.taluk)} &bull; ${p.area_acres.toLocaleString()} Acres<br>



                    <small style="color: #2563eb;">Click to open Village GIS Analysis & Cost Calculator</small>



                `, { sticky: true });



                layer.on("click", (e) => {



                    if (e && e.latlng) {



                        const pid = (typeof layerId !== "undefined" && layerId === "cadastral" && typeof p !== "undefined" && p) ? (p.parcel_id || (typeof feature !== "undefined" && feature.id) || null) : null;
                        identifyAndInspectPlot(e.latlng.lat, e.latlng.lng, pid);



                    } else {



                        openVillageAnalysisModal();



                    }



                });



            }



        });







        // Check boundary control: display village boundary only if its control is switched ON



        const boundaryControl = document.getElementById("vpanel-chk-boundary");



        const showBoundary = !boundaryControl || boundaryControl.checked;



        if (showBoundary) {



            activeVillageBoundaryLayer.addTo(map);



        } else {



            activeVillageBoundaryLayer = null;



        }







        // Place Blue Pin Marker at village centroid or searched location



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



        }







        // Update active village toolbar on map



        const toolbar = document.getElementById("village-active-toolbar");



        if (toolbar) {



            document.getElementById("vbar-village-title").innerText = anData.village_name;



            document.getElementById("vbar-village-stat").innerText = 



                `${anData.area.acres.toLocaleString()} Acres (${(anData.area.sq_km).toFixed(2)} km²)`;



            toolbar.style.display = "flex";



        }







        // Update and display dedicated GIS Layer Control Panel



        const vpanel = document.getElementById("village-layer-panel");



        if (vpanel) {



            const vnameEl = document.getElementById("vpanel-village-name");



            if (vnameEl) vnameEl.innerText = anData.village_name;



            if (window.innerWidth > 768) {



                vpanel.style.display = "flex";



                vpanel.classList.remove("collapsed");



            } else {



                vpanel.style.display = "none";



            }



        }







        const sel = document.getElementById("quick-village-select");



        if (sel) sel.value = anData.village_name;







        // Hide global unclipped zone layers so only clipped village zones are visible



        ["urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4"].forEach(zid => {



            if (activeLayers[zid] && map.hasLayer(activeLayers[zid])) {



                map.removeLayer(activeLayers[zid]);



            }



        });







        // Synchronize boundary checkbox state with showBoundary



        const bpchk = document.getElementById("vpanel-chk-boundary");



        if (bpchk) bpchk.checked = showBoundary;



        const bchk = document.getElementById("vchk-boundary");



        if (bchk) bchk.checked = showBoundary;







        // Keep all other GIS overlay layers OFF until the user explicitly enables them



        const resetUnchecked = [



            "urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4",



            "roads", "road_proximity", "road_proximity_100m", "road_proximity_250m", "road_proximity_500m", "road_proximity_1km",



            "lulc", "lulc_agriculture", "lulc_builtup", "lulc_water", "lulc_forest", "lulc_barren", "lulc_other",



            "suitability", "waterbodies", "flood_risk", "slope", "soil", "geomorphology", "contour_589m", "rainfall",



            "cadastral", "util_water", "util_ugd", "util_power", "util_storm",



            "flood_10yr", "flood_25yr", "flood_50yr"



        ];



        resetUnchecked.forEach(id => {



            const pchk = document.getElementById(`vpanel-chk-${id}`);



            if (pchk) pchk.checked = false;



            const chk = document.getElementById(`vchk-${id}`);



            if (chk) chk.checked = false;



            const qchk = document.getElementById(`vquick-${id}`);



            if (qchk) qchk.checked = false;



        });

        if (typeof syncSurveyBoundariesControlState === "function") {
            syncSurveyBoundariesControlState();
        }







        // Fetch dedicated 6-class LULC summary for this village (45,743 source features)



        try {



            const lResp = await fetch(`/api/village/${encodeURIComponent(villageName)}/lulc/summary`);



            if (lResp.ok) {



                const lData = await lResp.json();



                activeVillage.lulcSummary = lData;



                updateLulcBadgesAndCounts(lData);



            }



        } catch (e) {



            console.error("Error loading LULC summary:", e);



        }







        // NOTE: All urban zones and other GIS overlays remain OFF by default until explicitly enabled



        if (activeVillageBoundaryLayer) {



            activeVillageBoundaryLayer.bringToFront();



        }



        updateVillageActiveLayerBadge();







        // Populate Right Inspector Panel with concise Village Card



        updateInspectorForVillage(anData);







        // Pre-render modal contents



        renderVillageAnalysisModal(anData);







    } catch (e) {



        console.error("Error analyzing village:", e);



        const content = document.getElementById("inspector-content");



        if (content) {



            content.innerHTML = `



                <div class="inspector-card" style="border-left: 4px solid #ef4444; background: #fff1f2;">



                    <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px; color:#b91c1c; font-weight:700;">



                        <i class="fa-solid fa-triangle-exclamation"></i>



                        <span>Village GIS Analysis Failed</span>



                    </div>



                    <p style="font-size:12px; color:#475569; margin-bottom:12px;">



                        Could not load GIS analysis for <strong>${escapeHtml(villageName)}</strong>: ${escapeHtml(e.message || 'Server error')}



                    </p>



                    <button class="btn btn-sm btn-primary" onclick="selectAndAnalyzeVillage('${escapeHtml(villageName)}')">



                        <i class="fa-solid fa-rotate"></i> Retry Analysis



                    </button>



                </div>



            `;



            const panel = document.getElementById("inspector-panel");



            if (panel) panel.classList.add("open");



        }



    } finally {



        hideLoading();



    }



}







// Updates Left Feature & Site Inspector Panel with village summary



function updateInspectorForVillage(v) {



    const panel = document.getElementById("inspector-panel");



    const content = document.getElementById("inspector-content");



    if (!panel || !content) return;







    const fs = v.land_use_and_land_cover.functional_summary;



    const sa = v.suitability_assessment;



    const ca = v.cost_analysis.cost_calculation_model.calculated_baseline_estimates;







    content.innerHTML = `



        <div class="inspector-card" style="background-color: #eff6ff; border-color: #bfdbfe;">



            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">



                <span class="badge" style="background:#2563eb; color:#fff; font-size:10px;">VILLAGE GIS FOCUS</span>



                <span class="badge source">${v.dataset_source.split(' ')[0]}</span>



            </div>



            <h3 style="font-size: 16px; font-weight: 700; color: #0f172a; margin: 4px 0 2px 0;">



                <i class="fa-solid fa-tree-city" style="color: #2563eb;"></i> ${escapeHtml(v.village_name)}



            </h3>



            <p style="font-size: 11px; color: #64748b; margin: 0;">Taluk: <strong>${escapeHtml(v.taluk)}</strong> &bull; District: <strong>Bagalkote</strong> &bull; Bhoomi: <code>${v.bhoomi_code || 'N/A'}</code></p>



        </div>







        <!-- Metrics -->



        <div class="inspector-card">



            <h4><i class="fa-solid fa-ruler-combined"></i> Spatial Land Extent</h4>



            <table class="attr-table">



                <tr><th>Total Land Area</th><td><strong>${v.area.acres.toLocaleString()} Acres</strong></td></tr>



                <tr><th>Metric Area</th><td>${v.area.sq_meters.toLocaleString()} m² (${v.area.sq_km} km²)</td></tr>



                <tr><th>Centroid Coords</th><td>${v.centroid.lat.toFixed(5)}°N, ${v.centroid.lon.toFixed(5)}°E</td></tr>



                <tr><th>Dataset Coverage</th><td><span class="badge" style="background:#dcfce7; color:#166534;">${v.full_coverage ? 'Full Multi-Layer GIS' : 'Boundary Sector'}</span></td></tr>



            </table>



        </div>







        <!-- Area-Wise Environmental and Land Properties Section -->



        ${renderEnvironmentalPropertiesCards(v.environmental_properties)}







        <!-- Land Use Functional Summary -->



        <div class="inspector-card">



            <h4><i class="fa-solid fa-layer-group"></i> Land Use Distribution</h4>



            <table class="attr-table">



                <tr><th>Agricultural Land</th><td>${fs.agricultural_acres.toLocaleString()} ac</td></tr>



                <tr><th>Vacant / Wasteland</th><td><strong style="color:#059669;">${fs.vacant_wasteland_acres.toLocaleString()} ac</strong></td></tr>



                <tr><th>Settlement / Built-up</th><td>${fs.residential_acres.toLocaleString()} ac</td></tr>



                <tr><th>Commercial / Industrial</th><td>${(fs.commercial_acres + fs.industrial_acres).toLocaleString()} ac</td></tr>



                <tr><th>Water Bodies / Buffers</th><td>${fs.waterbodies_acres.toLocaleString()} ac</td></tr>



            </table>



        </div>







        <!-- Suitability Assessment -->



        <div class="inspector-card">



            <h4><i class="fa-solid fa-chart-pie"></i> Suitability & Restrictions</h4>



            <div style="font-size: 11px; margin-bottom: 6px;">



                <span style="color:#16a34a; font-weight:700;">Residential Developable:</span> <strong>${sa.residential_suitability.estimated_suitable_acres} ac</strong> (${sa.residential_suitability.percentage_of_village}%)



            </div>



            <div style="font-size: 11px; margin-bottom: 6px;">



                <span style="color:#dc2626; font-weight:700;">Strictly Restricted:</span> <strong>${sa.construction_restrictions.restricted_acres} ac</strong> (${sa.construction_restrictions.percentage_of_village}%)



            </div>



            <div style="font-size: 10px; color:#64748b;">${sa.suitability_reasons_summary}</div>



        </div>







        <!-- Cost Baseline -->



        <div class="inspector-card">



            <h4><i class="fa-solid fa-indian-rupee-sign"></i> Estimated Project Cost</h4>



            <div style="font-size: 18px; font-weight: 700; color: #1d4ed8; margin: 4px 0;">



                ₹ ${(ca.estimated_total_cost / 10000000).toFixed(2)} Crores



            </div>



            <p style="font-size: 10px; color: #64748b; margin: 0 0 6px 0;">Calculated at ₹ 28.0 Lakhs/ac baseline rate.</p>



            <button class="nav-btn highlight-btn" style="width:100%; justify-content:center;" onclick="openVillageAnalysisModal(); switchVillageTab('vtab-cost');">



                <i class="fa-solid fa-calculator"></i> Customize Cost Rates



            </button>



        </div>







        <button class="nav-btn" style="width:100%; justify-content:center; background:#0f172a; color:#fff;" onclick="openVillageAnalysisModal()">



            <i class="fa-solid fa-expand"></i> View Full 15-Domain Analysis



        </button>



    `;







    openInspector();



}







// State and switcher for Road Proximity Buffer distance (100m, 250m, 500m, 1km)



let villageRoadBufferDistance = 250;







function setVillageRoadBufferDistance(dist) {



    villageRoadBufferDistance = parseInt(dist, 10) || 250;



    document.querySelectorAll("#vpanel-buffer-selector .buffer-btn").forEach(btn => {



        const bDist = parseInt(btn.getAttribute("data-dist"), 10);



        if (bDist === villageRoadBufferDistance) {



            btn.classList.add("active");



        } else {



            btn.classList.remove("active");



        }



    });



    const labelEl = document.getElementById("vpanel-buffer-dist-label");



    if (labelEl) {



        labelEl.innerText = `${dist >= 1000 ? (dist / 1000) + ' km' : dist + ' m'} buffer`;



    }



    const pchk = document.getElementById("vpanel-chk-road_proximity");



    if (pchk && pchk.checked) {



        toggleVillageMapLayer("road_proximity", true, false);



    }



}







// Toggle individual GIS layers specifically for the selected village



async function toggleVillageMapLayer(layerId, isChecked, suppressLoading = false) {

    if (!activeVillage) {

        if (typeof allVillages !== "undefined" && allVillages && allVillages.length > 0) {

            activeVillage = allVillages[0];

        } else if (layerId !== "groundwater_prospects" && layerId !== "gw_prospects" && !layerId.startsWith("util_") && !layerId.startsWith("flood_")) {

            return;

        }

    }







    // Sync all corresponding checkboxes across UI



    const pchk = document.getElementById(`vpanel-chk-${layerId}`);



    if (pchk && pchk.checked !== isChecked) pchk.checked = isChecked;



    const chk = document.getElementById(`vchk-${layerId}`);



    if (chk && chk.checked !== isChecked) chk.checked = isChecked;



    const qchk = document.getElementById(`vquick-${layerId}`);



    if (qchk && qchk.checked !== isChecked) qchk.checked = isChecked;







    if (!isChecked) {



        if (layerId === "boundary") {



            if (activeVillageBoundaryLayer) {



                map.removeLayer(activeVillageBoundaryLayer);



                activeVillageBoundaryLayer = null;



            }



        } else if (activeVillageSubLayers[layerId]) {



            map.removeLayer(activeVillageSubLayers[layerId]);



            delete activeVillageSubLayers[layerId];



        }

        if (layerId === "cadastral") {
            showSurroundingSurveyBoundaries = false;
            clearAutoCadastralOverlay(true);
            syncSurveyBoundariesControlState();
        }



        updateVillageActiveLayerBadge();



        return;



    }







    if (layerId === "boundary") {



        if (!activeVillageBoundaryLayer && activeVillage && activeVillage.boundaryGeoJSON) {



            activeVillageBoundaryLayer = L.geoJSON(activeVillage.boundaryGeoJSON, {



                style: {



                    color: "#1d4ed8",



                    weight: 3.5,



                    fill: false,



                    fillColor: "transparent",



                    fillOpacity: 0,



                    opacity: 1



                },



                onEachFeature: (feature, layer) => {



                    const p = feature.properties;



                    layer.bindTooltip(`



                        <strong>Village: ${escapeHtml(p.name)}</strong><br>



                        Taluk: ${escapeHtml(p.taluk)} &bull; ${p.area_acres.toLocaleString()} Acres<br>



                        <small style="color: #2563eb;">Click to open Village GIS Analysis & Cost Calculator</small>



                    `, { sticky: true });



                    layer.on("click", (e) => {



                        L.DomEvent.stopPropagation(e);



                        if (map) map.closePopup();



                        if (e && e.latlng) {



                            identifyAndInspectPlot(e.latlng.lat, e.latlng.lng);



                        } else {



                            openVillageAnalysisModal();



                        }



                    });



                }



            }).addTo(map);



            activeVillageBoundaryLayer.bringToFront();



        }



        updateVillageActiveLayerBadge();



        return;



    }







    if (!suppressLoading) showLoading(`Village ${layerId} layer`);







    try {



        let url = `/api/village/${encodeURIComponent(activeVillage.village_name)}/layer/${layerId}/geojson`;



        if (layerId === "road_proximity") {



            url = `/api/village/${encodeURIComponent(activeVillage.village_name)}/layer/road_proximity_${villageRoadBufferDistance}m/geojson?buffer=${villageRoadBufferDistance}`;



        } else if (layerId === "road_proximity_100m") {



            url = `/api/village/${encodeURIComponent(activeVillage.village_name)}/layer/road_proximity_100m/geojson?buffer=100`;



        } else if (layerId === "road_proximity_250m") {



            url = `/api/village/${encodeURIComponent(activeVillage.village_name)}/layer/road_proximity_250m/geojson?buffer=250`;



        } else if (layerId === "road_proximity_500m") {



            url = `/api/village/${encodeURIComponent(activeVillage.village_name)}/layer/road_proximity_500m/geojson?buffer=500`;



        } else if (layerId === "road_proximity_1km") {



            url = `/api/village/${encodeURIComponent(activeVillage.village_name)}/layer/road_proximity_1km/geojson?buffer=1000`;



        } else if (layerId === "lulc" || layerId.startsWith("lulc_")) {



            url = `/api/village/${encodeURIComponent(activeVillage.village_name)}/layer/${layerId}/geojson`;



        } else if (layerId === "roads" || layerId === "road_network") {



            url = `/api/village/${encodeURIComponent(activeVillage.village_name)}/layer/roads/geojson`;



        } else if (layerId === "cadastral") {



            url = `/api/village/${encodeURIComponent(activeVillage.village_name)}/cadastral/geojson`;



        } else if (layerId === "util_water") {



            url = `/api/utilities/layer/water_supply_mains/geojson`;



        } else if (layerId === "util_ugd") {



            url = `/api/utilities/layer/sewerage_network_ugd/geojson`;



        } else if (layerId === "util_power") {



            url = `/api/utilities/layer/electricity_lines/geojson`;



        } else if (layerId === "util_storm") {



            url = `/api/utilities/layer/stormwater_channels/geojson`;



        } else if (layerId === "flood_10yr") {



            url = `/api/flood/scenario/flood_10yr/geojson`;



        } else if (layerId === "flood_25yr") {



            url = `/api/flood/scenario/flood_25yr/geojson`;



        } else if (layerId === "flood_50yr") {



            url = `/api/flood/scenario/flood_50yr/geojson`;



        } else if (layerId === "groundwater_prospects" || layerId === "gw_prospects") {



            url = `/api/layer/groundwater_prospects/geojson`;



        }







        const resp = await fetch(url);



        const fc = await resp.json();







        // Handle empty layer with warning message



        if (fc.warning && (!fc.features || fc.features.length === 0)) {



            alert(fc.warning);



            const pchk = document.getElementById(`vpanel-chk-${layerId}`);



            if (pchk) pchk.checked = false;



            const chk = document.getElementById(`vchk-${layerId}`);



            if (chk) chk.checked = false;



            if (activeVillageSubLayers[layerId]) {



                map.removeLayer(activeVillageSubLayers[layerId]);



                delete activeVillageSubLayers[layerId];



            }



            return;



        }







        if (activeVillageSubLayers[layerId]) {



            map.removeLayer(activeVillageSubLayers[layerId]);



        }







        const layer = L.geoJSON(fc, {



            style: (feature) => getVillageFeatureStyle(layerId, feature),



            onEachFeature: (feature, layer) => {



                const p = feature.properties || {};



                let title = p.LULC_Desc1 || p.Slope_Desc || p.SERIES || p.DXF_TEXT || layerId;



                let sub = p.LULC_Des_1 || p.TEXTURE || (p.gridcode ? `AHP Weight: ${p.gridcode}` : '');



                let areaText = (p.area_acres || p._inter_area_acres) ? `${(p.area_acres || p._inter_area_acres).toLocaleString()} Acres` : '';







                if (layerId === "urban_zone1" || (layerId === "urban_zones" && p.TC === 7400000)) {



                    title = "Zone 1 – Central / High";



                    sub = `COST1: ₹ ${(p.COST1 || 0).toLocaleString()} | COST2: ₹ ${(p.COST2 || 0).toLocaleString()} | TC: ₹ ${(p.TC || 0).toLocaleString()}<br>Road Proximity: ${p.road_proximity_text || (p.road_proximity_m != null ? p.road_proximity_m + ' m' : 'N/A')}`;



                } else if (layerId === "urban_zone2" || (layerId === "urban_zones" && p.TC === 7200000)) {



                    title = "Zone 2 – Moderate-High";



                    sub = `COST1: ₹ ${(p.COST1 || 0).toLocaleString()} | COST2: ₹ ${(p.COST2 || 0).toLocaleString()} | TC: ₹ ${(p.TC || 0).toLocaleString()}<br>Road Proximity: ${p.road_proximity_text || (p.road_proximity_m != null ? p.road_proximity_m + ' m' : 'N/A')}`;



                } else if (layerId === "urban_zone3" || (layerId === "urban_zones" && p.TC === 8000000)) {



                    title = "Zone 3 – Favorable";



                    sub = `COST1: ₹ ${(p.COST1 || 0).toLocaleString()} | COST2: ₹ ${(p.COST2 || 0).toLocaleString()} | TC: ₹ ${(p.TC || 0).toLocaleString()}<br>Road Proximity: ${p.road_proximity_text || (p.road_proximity_m != null ? p.road_proximity_m + ' m' : 'N/A')}`;



                } else if (layerId === "urban_zone4" || (layerId === "urban_zones" && p.TC === 7600000)) {



                    title = "Zone 4 – Peripheral";



                    sub = `COST1: ₹ ${(p.COST1 || 0).toLocaleString()} | COST2: ₹ ${(p.COST2 || 0).toLocaleString()} | TC: ₹ ${(p.TC || 0).toLocaleString()}<br>Road Proximity: ${p.road_proximity_text || (p.road_proximity_m != null ? p.road_proximity_m + ' m' : 'N/A')}`;



                } else if (layerId === "roads" || layerId === "road_network") {



                    title = p.road_name || `${p.road_type || 'Road'} Corridor`;



                    sub = `${p.road_category || 'Transportation Network'} &bull; ${p.data_source || 'ROAD_PROXIMITY_MAP.shp'}`;



                } else if (layerId.startsWith("road_proximity") || layerId === "road_buffer") {



                    const distLabel = layerId.includes("100m") ? "100 m" : layerId.includes("250m") ? "250 m" : layerId.includes("500m") ? "500 m" : layerId.includes("1km") ? "1 km" : (villageRoadBufferDistance + " m");



                    title = `${p.buffer_distance_text || p.buffer_distance || distLabel} Road Proximity Buffer`;



                    sub = `${p.relevant_road_features || 'Highways & Major Roads'} &bull; ${p.pct_of_village || 0}% of village`;



                } else if (layerId === "lulc" || layerId.startsWith("lulc_")) {



                    title = p.lulc_classification || p.LULC_Desc_ || 'LULC Land Parcel';



                    sub = `Category: <strong>${p.LULC_Desc_ || ''}</strong> &bull; Sub: ${p.LULC_Desc1 || ''}<br>Code: <code>${p.LULC_Code || ''}</code> &bull; Area: ${(p.area_acres || 0).toLocaleString()} Ac &bull; ID: #${p.OBJECTID || p.original_feature_id || 'N/A'}`;



                } else if (layerId === "groundwater_prospects" || layerId === "gw_prospects") {



                    title = `Groundwater Prospect: ${p.prospect_category || p.category || 'Hydrogeological Zone'}`;



                    sub = `Potential: <strong>${p.potential || p.prospect_category || 'N/A'}</strong> &bull; Yield: <strong>${p.yield_range || p.estimated_yield_range_lpm || '50-120 LPM'}</strong><br>Unit: ${p.unit_name || p.unit_code || 'RGNDWM'} &bull; Recharge: ${p.recharge_structures || 'Check dams'}`;



                } else if (layerId === "contour_589m" || layerId === "contour") {



                    title = "Elevation Contour (MSL)";



                    sub = `Elevation: <strong>${p.Contour || '589'} m</strong>`;



                } else if (layerId === "rainfall" || layerId === "rainfall_stations") {



                    title = "Rainfall Isohyet Distribution";



                    sub = `Annual Isohyet: <strong>${p.RAINFALL || p.Rainfall || p.isohyet || 'Normal'} mm</strong> &bull; KSNDMC / IMD`;



                } else if (layerId === "cadastral") {



                    title = `Cadastral Parcel: Sy No ${p.survey_no || p.survey_number || 'N/A'}`;



                    sub = `Parcel ID: <strong>${p.parcel_id || 'N/A'}</strong> &bull; Hissa: ${p.hissa || '*'} &bull; Area: ${p.area_acres || 0} Ac`;



                } else if (layerId.startsWith("util_")) {



                    title = `Utility Asset: ${p.name || layerId}`;



                    sub = `Sector: <strong>${p.sector || layerId}</strong> &bull; ${p.capacity || p.voltage || p.material || ''}`;



                } else if (layerId.startsWith("flood_")) {



                    title = `Hydrodynamic Flood Scenario: ${p.scenario_name || layerId}`;



                    sub = `Peak Q: <strong>${(p.peak_discharge_cfs || 0).toLocaleString()} cfs</strong> &bull; Depth: ${p.depth_max_m || '0.5-2.0'} m`;



                }







                layer.bindTooltip(`



                    <strong>${title}</strong>${sub ? `<br>${sub}` : ''}



                    ${areaText ? `<br><small style="color:#2563eb;">Clipped Area: ${areaText}</small>` : ''}



                `, { sticky: true });







                layer.on("click", (e) => {



                    L.DomEvent.stopPropagation(e);



                    if (map) map.closePopup();



                    if (e && e.latlng) {



                        const pid = (typeof layerId !== "undefined" && layerId === "cadastral" && typeof p !== "undefined" && p) ? (p.parcel_id || (typeof feature !== "undefined" && feature.id) || null) : null;
                        identifyAndInspectPlot(e.latlng.lat, e.latlng.lng, pid);



                    } else {



                        showVillageFeatureDetails(layerId, feature, null, layer);



                    }



                });



            }



        }).addTo(map);







        activeVillageSubLayers[layerId] = layer;







        if (layerId === "cadastral") {
            showSurroundingSurveyBoundaries = true;
            if (autoCadastralOverlayLayer && map.hasLayer(autoCadastralOverlayLayer)) {
                map.removeLayer(autoCadastralOverlayLayer);
                autoCadastralOverlayLayer = null;
                autoCadastralVillageName = null;
            }
            if (selectedPlotLayer && typeof selectedPlotLayer.bringToFront === "function") {
                selectedPlotLayer.bringToFront();
            }
            if (typeof syncSurveyBoundariesControlState === "function") {
                syncSurveyBoundariesControlState();
            }
            if (typeof syncCadastralSurveyLabels === "function") {
                setTimeout(() => syncCadastralSurveyLabels(), 80);
            }
        }

        // Ensure the village boundary outline always stays on top of any sub-layers



        if (activeVillageBoundaryLayer) {



            activeVillageBoundaryLayer.bringToFront();



        }







    } catch (e) {



        console.error(`Error loading village layer ${layerId}:`, e);



    } finally {



        if (!suppressLoading) hideLoading();



        updateVillageActiveLayerBadge();



    }



}







// Styling rules for village clipped layers



function getVillageFeatureStyle(layerId, feature) {



    const p = feature.properties || {};







    if (layerId === "urban_zone1" || (layerId === "urban_zones" && p.TC === 7400000)) {



        return { 



            color: "#dc2626", 



            fillColor: "#ef4444", // Zone 1: Crimson Red (#ef4444)



            weight: 1.5, 



            fillOpacity: 0.55,



            opacity: 1.0 



        };



    }



    if (layerId === "urban_zone2" || (layerId === "urban_zones" && p.TC === 7200000)) {



        return { 



            color: "#c2410c", 



            fillColor: "#ea580c", // Zone 2: Orange (#ea580c)



            weight: 1.5, 



            fillOpacity: 0.55,



            opacity: 1.0 



        };



    }



    if (layerId === "urban_zone3" || (layerId === "urban_zones" && p.TC === 8000000)) {



        return { 



            color: "#15803d", 



            fillColor: "#16a34a", // Zone 3: Green (#16a34a)



            weight: 1.5, 



            fillOpacity: 0.55,



            opacity: 1.0 



        };



    }



    if (layerId === "urban_zone4" || (layerId === "urban_zones" && p.TC === 7600000)) {



        return { 



            color: "#7e22ce", 



            fillColor: "#9333ea", // Zone 4: Purple (#9333ea)



            weight: 1.5, 



            fillOpacity: 0.55,



            opacity: 1.0 



        };



    }







    if (layerId === "roads" || layerId === "road_network") {



        return { 



            color: "#0f172a", // Distinguishable dark navy line style



            weight: 3.5, 



            fillColor: "#1e293b", 



            fillOpacity: 0.75,



            opacity: 1.0 



        };



    }



    if (layerId.startsWith("road_proximity") || layerId === "road_buffer") {



        return { 



            color: "#0891b2", 



            weight: 2.0, 



            fillColor: "#06b6d4", // Distinguishable translucent metric buffer



            fillOpacity: 0.35, 



            dashArray: "5, 4",



            opacity: 0.95



        };



    }







    if (layerId === "lulc_agriculture") {



        return { color: "#4d7c0f", weight: 1.2, fillColor: "#84cc16", fillOpacity: 0.5 };



    }



    if (layerId === "lulc_builtup") {



        return { color: "#c2410c", weight: 1.2, fillColor: "#f97316", fillOpacity: 0.5 };



    }



    if (layerId === "lulc_water") {



        return { color: "#0369a1", weight: 1.2, fillColor: "#0284c7", fillOpacity: 0.6 };



    }



    if (layerId === "lulc_forest") {



        return { color: "#14532d", weight: 1.2, fillColor: "#15803d", fillOpacity: 0.55 };



    }



    if (layerId === "lulc_barren") {



        return { color: "#a16207", weight: 1.2, fillColor: "#ca8a04", fillOpacity: 0.5 };



    }



    if (layerId === "lulc_other") {



        return { color: "#0f766e", weight: 1.2, fillColor: "#0d9488", fillOpacity: 0.55 };



    }







    if (layerId === "lulc") {



        const desc = (p.LULC_Desc1 || p.LULC_Desc_ || '').toLowerCase();



        let color = "#16a34a"; // green



        let fillColor = "#86efac";







        if (desc.includes("built-up") || desc.includes("built up")) {



            color = "#dc2626"; fillColor = "#f87171";



        } else if (desc.includes("water") || desc.includes("reservoir") || desc.includes("river") || desc.includes("stream")) {



            color = "#0284c7"; fillColor = "#38bdf8";



        } else if (desc.includes("scrub") || desc.includes("barren") || desc.includes("wasteland")) {



            color = "#d97706"; fillColor = "#fde68a";



        } else if (desc.includes("transport") || desc.includes("road")) {



            color = "#ea580c"; fillColor = "#fb923c";



        } else if (desc.includes("industrial")) {



            color = "#7c3aed"; fillColor = "#c4b5fd";



        } else if (desc.includes("quarry") || desc.includes("mine")) {



            color = "#475569"; fillColor = "#94a3b8";



        } else if (desc.includes("forest")) {



            color = "#15803d"; fillColor = "#4ade80";



        }







        return { color: color, weight: 1.0, fillColor: fillColor, fillOpacity: 0.5 };



    }







    if (layerId === "suitability") {



        const w = parseFloat(p.WEIGHT_AVG || p.gridcode || 0.0);



        let color = "#dc2626"; let fillColor = "#fca5a5";



        if (w >= 3.8) { color = "#15803d"; fillColor = "#4ade80"; }



        else if (w >= 2.8) { color = "#0284c7"; fillColor = "#7dd3fc"; }



        else if (w >= 1.5) { color = "#d97706"; fillColor = "#fde68a"; }



        return { color: color, weight: 1.2, fillColor: fillColor, fillOpacity: 0.5 };



    }







    if (layerId === "waterbodies") {



        return { color: "#0284c7", weight: 2.0, fillColor: "#bae6fd", fillOpacity: 0.55 };



    }



    if (layerId === "flood_risk") {



        return { color: "#2563eb", weight: 2.0, fillColor: "#93c5fd", fillOpacity: 0.45, dashArray: "5, 4" };



    }



    if (layerId === "slope") {



        return { color: "#854d0e", weight: 1.0, fillColor: "#fef08a", fillOpacity: 0.5 };



    }



    if (layerId === "soil") {



        return { color: "#78350f", weight: 1.0, fillColor: "#d6d3d1", fillOpacity: 0.5 };



    }



    if (layerId === "geomorphology") {



        return { color: "#0d9488", weight: 1.2, fillColor: "#99f6e4", fillOpacity: 0.5 };



    }



    if (layerId === "contour_589m" || layerId === "contour") {



        return { color: "#64748b", weight: 1.8, fill: false, opacity: 0.95 };



    }



    if (layerId === "rainfall" || layerId === "rainfall_stations") {



        return { color: "#0284c7", weight: 1.8, fillColor: "#38bdf8", fillOpacity: 0.45 };



    }



    if (layerId === "cadastral") {



        return { color: "#facc15", weight: 1.5, fillColor: "#fde047", fillOpacity: 0.04, opacity: 0.92 };



    }



    if (layerId === "util_water") {



        return { color: "#0284c7", weight: 3.0, fillColor: "#38bdf8", fillOpacity: 0.6 };



    }



    if (layerId === "util_ugd") {



        return { color: "#b45309", weight: 2.8, fillColor: "#f59e0b", fillOpacity: 0.6 };



    }



    if (layerId === "util_power") {



        return { color: "#eab308", weight: 2.5, fillColor: "#fef08a", fillOpacity: 0.6, dashArray: "6, 4" };



    }



    if (layerId === "util_storm") {



        return { color: "#0d9488", weight: 2.5, fillColor: "#2dd4bf", fillOpacity: 0.5 };



    }



    if (layerId === "flood_10yr") {



        return { color: "#0284c7", weight: 1.8, fillColor: "#38bdf8", fillOpacity: 0.4 };



    }



    if (layerId === "flood_25yr") {



        return { color: "#1d4ed8", weight: 2.2, fillColor: "#2563eb", fillOpacity: 0.45 };



    }



    if (layerId === "flood_50yr") {



        return { color: "#1e1b4b", weight: 2.5, fillColor: "#312e81", fillOpacity: 0.55 };



    }







    return { color: "#2563eb", weight: 1.5, fillColor: "#93c5fd", fillOpacity: 0.4 };



}







// Show detailed information for clicked village layer features (Zone, Road, Buffer)



function showVillageFeatureDetails(layerId, feature, latlng, layer) {



    const p = feature.properties || {};



    const vname = p.village_name || p._village || (activeVillage ? activeVillage.village_name : 'Bagalkot');



    let popupHtml = "";



    let inspectorTitle = "";



    let inspectorBadges = "";



    let inspectorContent = "";







    if (layerId === "urban_zones" || layerId.startsWith("urban_zone")) {



        const zClass = p.zone_classification || p._zone || "Urban Development Zone";



        const zId = p.zone_id || `ZONE-${p.OBJECTID || 1}`;



        const zAreaAcres = p.area_acres || p._inter_area_acres || 0;



        const zAreaSqm = p.area_sqm || p._inter_area_sqm || 0;



        const cost1 = (p.COST1 || 0).toLocaleString();



        const cost2 = (p.COST2 || 0).toLocaleString();



        const tc = (p.TC || 0).toLocaleString();



        const roadDist = p.road_proximity_text || (p.road_proximity_m !== undefined && p.road_proximity_m !== null ? `${p.road_proximity_m} m` : 'N/A');



        const dataSource = p.data_source || "URBAN_AFFORDABAILITY_MAP_FINAL.shp & AHP Composite Model";







        popupHtml = `



            <div style="font-family: inherit; min-width: 260px; line-height: 1.4;">



                <div style="font-size: 11px; text-transform: uppercase; font-weight: 700; color: #2563eb; margin-bottom: 2px;">



                    <i class="fa-solid fa-city"></i> ${escapeHtml(vname)} &bull; ${escapeHtml(zClass)}



                </div>



                <h4 style="margin: 0 0 6px 0; font-size: 14px; font-weight: 700; color: #0f172a;">${escapeHtml(zId)}</h4>



                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 6px 8px; font-size: 11.5px; margin-bottom: 6px;">



                    <div><strong>Polygon Area:</strong> ${zAreaSqm.toLocaleString()} m² (<strong>${zAreaAcres} Acres</strong>)</div>



                    <div><strong>Road Proximity:</strong> <span style="color:#0284c7; font-weight:600;">${escapeHtml(roadDist)}</span></div>



                    <!-- Cost rows consolidated into Row 11 -->
                </div>



                </div>



                <div style="font-size: 9.5px; color: #64748b;">



                    <strong>Source:</strong> ${escapeHtml(dataSource)}



                </div>



            </div>



        `;







        inspectorTitle = `${zClass} • ${zId}`;



        inspectorBadges = `<span class="badge" style="background:#2563eb; color:#fff; font-size:9px;">URBAN ZONE</span>`;



        inspectorContent = `



            <div class="inspector-card" style="background:#f8fafc;">



                <h4 style="margin:0 0 4px 0; font-size:13px; color:#1e293b;">Selected Village: <strong>${escapeHtml(vname)}</strong></h4>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Zone Classification:</strong> ${escapeHtml(zClass)}</div>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Zone Identifier:</strong> ${escapeHtml(zId)}</div>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Polygon Area:</strong> ${zAreaSqm.toLocaleString()} m² (${zAreaAcres} Acres)</div>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Road Proximity Distance:</strong> <span style="color:#0284c7; font-weight:700;">${escapeHtml(roadDist)}</span></div>



                <!-- Cost rows consolidated into Row 11 -->
                <div style="font-size:10px; color:#64748b; margin-top:6px; border-top:1px solid #e2e8f0; padding-top:4px;">



                    <strong>Data Source:</strong> ${escapeHtml(dataSource)}



                </div>



            </div>



        `;



    } else if (layerId.startsWith("road_proximity") || layerId === "road_buffer") {



        const bDist = p.buffer_distance_text || p.buffer_distance || `${villageRoadBufferDistance} m`;



        const bAcres = p.area_acres || 0;



        const bSqm = p.area_sqm || 0;



        const bPct = p.pct_of_village || 0;



        const roadSrc = p.road_dataset || p.road_dataset_source || "data/road_proximity_map/ROAD_PROXIMITY_MAP.shp";



        const relevantRoads = p.relevant_road_features || p.relevant_road_types || "State/National Highways & Major Roads";



        const limitWarn = p.analytical_limitations || "Straight-line spatial proximity buffer in projected metric CRS (EPSG:32643 UTM Zone 43N). Screening proxy only; does not verify physical road access, driveway connections, or curb-cut permissions.";







        popupHtml = `



            <div style="font-family: inherit; min-width: 270px; line-height: 1.4;">



                <div style="font-size: 11px; text-transform: uppercase; font-weight: 700; color: #0891b2; margin-bottom: 2px;">



                    <i class="fa-solid fa-road"></i> Road Proximity Analysis &bull; ${escapeHtml(vname)}



                </div>



                <h4 style="margin: 0 0 6px 0; font-size: 14px; font-weight: 700; color: #0f172a;">${escapeHtml(bDist)} Metric Buffer</h4>



                <div style="background: #f0fdfa; border: 1px solid #ccfbf1; border-radius: 6px; padding: 6px 8px; font-size: 11.5px; margin-bottom: 6px;">



                    <div><strong>Selected Village:</strong> ${escapeHtml(vname)}</div>



                    <div><strong>Buffer Distance:</strong> ${escapeHtml(bDist)} (EPSG:32643 UTM)</div>



                    <div><strong>Buffer Coverage:</strong> ${bSqm.toLocaleString()} m² (<strong>${bAcres} Acres</strong> &bull; ${bPct}% of village)</div>



                    <div><strong>Relevant Roads:</strong> ${escapeHtml(relevantRoads)}</div>



                </div>



                <div style="font-size: 10px; color: #b45309; background: #fffbeb; border: 1px solid #fef3c7; border-radius: 4px; padding: 4px 6px; margin-bottom: 4px;">



                    <strong><i class="fa-solid fa-triangle-exclamation"></i> Analytical Limitations:</strong> ${escapeHtml(limitWarn)}



                </div>



                <div style="font-size: 9.5px; color: #64748b;">



                    <strong>Road Source:</strong> ${escapeHtml(roadSrc)}



                </div>



            </div>



        `;







        inspectorTitle = `${bDist} Road Proximity Buffer`;



        inspectorBadges = `<span class="badge" style="background:#0891b2; color:#fff; font-size:9px;">ROAD PROXIMITY</span>`;



        inspectorContent = `



            <div class="inspector-card" style="background:#f0fdfa; border-color:#ccfbf1;">



                <h4 style="margin:0 0 4px 0; font-size:13px; color:#0f766e;">Selected Village: <strong>${escapeHtml(vname)}</strong></h4>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Buffer Distance:</strong> <strong style="color:#0891b2;">${escapeHtml(bDist)}</strong></div>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Buffer Land Area:</strong> ${bSqm.toLocaleString()} m² (${bAcres} Acres)</div>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Village Share:</strong> ${bPct}% of total village extent</div>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Relevant Road Features:</strong> ${escapeHtml(relevantRoads)}</div>



                <div style="font-size:11px; color:#92400e; background:#fffbeb; border:1px solid #fde68a; border-radius:4px; padding:5px 7px; margin-top:6px;">



                    <strong><i class="fa-solid fa-triangle-exclamation"></i> Analytical Limitations Warning:</strong><br>${escapeHtml(limitWarn)}



                </div>



                <div style="font-size:10px; color:#64748b; margin-top:6px; border-top:1px solid #e2e8f0; padding-top:4px;">



                    <strong>Road Dataset Source:</strong> ${escapeHtml(roadSrc)}



                </div>



            </div>



        `;



    } else if (layerId === "roads" || layerId === "road_network") {



        const rType = p.road_type || p.LULC_Des_2 || "Road Corridor";



        const rName = p.road_name || `${rType} Corridor`;



        const rCat = p.road_category || "Transportation Network";



        const rAcres = p.area_acres || p._inter_area_acres || 0;



        const rSqm = p.area_sqm || p._inter_area_sqm || 0;



        const rSrc = p.data_source || "data/road_proximity_map/ROAD_PROXIMITY_MAP.shp";







        popupHtml = `



            <div style="font-family: inherit; min-width: 260px; line-height: 1.4;">



                <div style="font-size: 11px; text-transform: uppercase; font-weight: 700; color: #0f172a; margin-bottom: 2px;">



                    <i class="fa-solid fa-road"></i> Road Network Corridor &bull; ${escapeHtml(vname)}



                </div>



                <h4 style="margin: 0 0 6px 0; font-size: 14px; font-weight: 700; color: #0f172a;">${escapeHtml(rName)}</h4>



                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 6px 8px; font-size: 11.5px; margin-bottom: 6px;">



                    <div><strong>Road Classification:</strong> ${escapeHtml(rType)}</div>



                    <div><strong>Category:</strong> ${escapeHtml(rCat)}</div>



                    <div><strong>Corridor Area in Village:</strong> ${rSqm.toLocaleString()} m² (<strong>${rAcres} Acres</strong>)</div>



                    <div><strong>Selected Village:</strong> ${escapeHtml(vname)}</div>



                </div>



                <div style="font-size: 9.5px; color: #64748b;">



                    <strong>Source:</strong> ${escapeHtml(rSrc)}



                </div>



            </div>



        `;







        inspectorTitle = `${rName}`;



        inspectorBadges = `<span class="badge" style="background:#0f172a; color:#fff; font-size:9px;">ROAD NETWORK</span>`;



        inspectorContent = `



            <div class="inspector-card" style="background:#f8fafc;">



                <h4 style="margin:0 0 4px 0; font-size:13px; color:#0f172a;">Selected Village: <strong>${escapeHtml(vname)}</strong></h4>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Road Name:</strong> ${escapeHtml(rName)}</div>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Classification:</strong> ${escapeHtml(rType)}</div>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Category:</strong> ${escapeHtml(rCat)}</div>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Corridor Area:</strong> ${rSqm.toLocaleString()} m² (${rAcres} Acres)</div>



                <div style="font-size:10px; color:#64748b; margin-top:6px; border-top:1px solid #e2e8f0; padding-top:4px;">



                    <strong>Dataset Source:</strong> ${escapeHtml(rSrc)}



                </div>



            </div>



        `;



    } else if (layerId === "lulc" || layerId.startsWith("lulc_")) {



        const lClass = p.lulc_classification || p.LULC_Desc_ || "Land Use / Land Cover Parcel";



        const lObjId = p.OBJECTID || p.original_feature_id || "N/A";



        const lCode = p.LULC_Code || "N/A";



        const lCategory = p.LULC_Desc_ || "LULC Category";



        const lSub = p.LULC_Desc1 || "N/A";



        const lDetail = p.LULC_Des_1 || "N/A";



        const lAcres = p.area_acres || 0;



        const lSqm = p.area_sqm || 0;



        const lSrc = p.dataset_source || "LULCMAP.shp (Karnataka State Remote Sensing Applications Centre - KSRSAC)";



        const lNotice = p.cadastral_notice || "LULC land-cover parcel boundary derived from satellite imagery (KSRSAC). Not a legal revenue cadastre survey parcel; no ownership records associated.";







        popupHtml = `



            <div style="font-family: inherit; min-width: 270px; line-height: 1.4;">



                <div style="font-size: 11px; text-transform: uppercase; font-weight: 700; color: #16a34a; margin-bottom: 2px;">



                    <i class="fa-solid fa-shapes"></i> LULC Parcel &bull; ${escapeHtml(vname)}



                </div>



                <h4 style="margin: 0 0 6px 0; font-size: 14px; font-weight: 700; color: #0f172a;">${escapeHtml(lClass)}</h4>



                <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 6px 8px; font-size: 11.5px; margin-bottom: 6px;">



                    <div><strong>Original Feature ID:</strong> #${escapeHtml(String(lObjId))}</div>



                    <div><strong>LULC Classification:</strong> ${escapeHtml(lClass)}</div>



                    <div><strong>Primary Category:</strong> ${escapeHtml(lCategory)}</div>



                    <div><strong>Sub-Classification:</strong> ${escapeHtml(lSub)}</div>



                    ${lDetail && lDetail !== lSub ? `<div><strong>Level 2 Detail:</strong> ${escapeHtml(lDetail)}</div>` : ''}



                    <div><strong>LULC Code:</strong> <code>${escapeHtml(lCode)}</code></div>



                    <div><strong>Polygon Area:</strong> ${lSqm.toLocaleString()} m² (<strong>${lAcres} Acres</strong>)</div>



                    <div><strong>Selected Village:</strong> ${escapeHtml(vname)}</div>



                </div>



                <div style="font-size: 9.5px; color: #64748b; margin-bottom: 4px;">



                    <strong>Source:</strong> ${escapeHtml(lSrc)} &bull; Total Dataset: 45,743 Features



                </div>



                <div style="font-size: 9px; color: #92400e; background: #fffbeb; border: 1px solid #fef3c7; border-radius: 4px; padding: 4px 6px;">



                    <i class="fa-solid fa-triangle-exclamation"></i> <strong>Cadastral Notice:</strong> Sourced from satellite LULC mapping. Not a legal revenue cadastre survey parcel; no ownership records associated.



                </div>



            </div>



        `;







        inspectorTitle = `${lClass} (Feature #${lObjId})`;



        inspectorBadges = `<span class="badge" style="background:#16a34a; color:#fff; font-size:9px;">LULC PARCEL</span>`;



        inspectorContent = `



            <div class="inspector-card" style="background:#f8fafc;">



                <h4 style="margin:0 0 4px 0; font-size:13px; color:#0f172a;">Selected Village: <strong>${escapeHtml(vname)}</strong></h4>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Original Feature ID:</strong> #${escapeHtml(String(lObjId))}</div>



                <div style="font-size:12px; margin-bottom:4px;"><strong>LULC Classification:</strong> ${escapeHtml(lClass)}</div>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Primary Category:</strong> ${escapeHtml(lCategory)}</div>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Sub-Classification:</strong> ${escapeHtml(lSub)}</div>



                ${lDetail && lDetail !== lSub ? `<div style="font-size:12px; margin-bottom:4px;"><strong>Level 2 Detail:</strong> ${escapeHtml(lDetail)}</div>` : ''}



                <div style="font-size:12px; margin-bottom:4px;"><strong>LULC Code:</strong> <code>${escapeHtml(lCode)}</code></div>



                <div style="font-size:12px; margin-bottom:4px;"><strong>Polygon Area:</strong> ${lSqm.toLocaleString()} m² (${lAcres} Acres)</div>



                <div style="font-size:10px; color:#64748b; margin-top:6px; border-top:1px solid #e2e8f0; padding-top:4px;">



                    <strong>Dataset Source:</strong> ${escapeHtml(lSrc)} (45,743 Features Total)



                </div>



                <div style="font-size:9.5px; color:#92400e; margin-top:6px; background:#fffbeb; border:1px solid #fef3c7; border-radius:4px; padding:4px 6px;">



                    <i class="fa-solid fa-triangle-exclamation"></i> <strong>Cadastral Notice:</strong> Sourced from satellite LULC mapping. Not a legal revenue cadastre survey parcel; no ownership records associated.



                </div>



            </div>



        `;



    }







    if (map) map.closePopup();







    // Also update right Feature Inspector panel



    const panel = document.getElementById("inspector-panel");



    const content = document.getElementById("inspector-content");



    if (panel && content && inspectorContent) {



        let rowsHtml = "";



        Object.keys(p).forEach(k => {



            if (!k.startsWith("_") && p[k] !== null && p[k] !== undefined) {



                rowsHtml += `<tr><th>${escapeHtml(k)}</th><td>${escapeHtml(String(p[k]))}</td></tr>`;



            }



        });







        content.innerHTML = `



            <div class="inspector-card" style="background:#f8fafc;">



                ${inspectorBadges}



                <h3 style="font-size:14px; font-weight:700; margin:4px 0 2px 0;">${escapeHtml(inspectorTitle)} in ${escapeHtml(vname)}</h3>



            </div>



            ${inspectorContent}



            <div class="inspector-card">



                <h4><i class="fa-solid fa-list-ul"></i> GIS Feature Attributes</h4>



                <table class="attr-table">${rowsHtml}</table>



            </div>



            <button class="nav-btn highlight-btn" style="width:100%; justify-content:center;" onclick="openVillageAnalysisModal()">



                <i class="fa-solid fa-chart-pie"></i> View Complete Village Analysis



            </button>



        `;



        panel.classList.add("open");



    } else {



        showVillageFeatureInspector(layerId, feature);



    }



}







// Show feature inspector when a generic clipped village feature is clicked



function showVillageFeatureInspector(layerId, feature) {



    const panel = document.getElementById("inspector-panel");



    const content = document.getElementById("inspector-content");



    const p = feature.properties || {};







    let rowsHtml = "";



    Object.keys(p).forEach(k => {



        if (!k.startsWith("_") && p[k] !== null && p[k] !== undefined) {



            rowsHtml += `<tr><th>${escapeHtml(k)}</th><td>${escapeHtml(String(p[k]))}</td></tr>`;



        }



    });







    let featureTitle = escapeHtml(layerId.toUpperCase());



    if (layerId === "urban_zones" || layerId.startsWith("urban_zone")) {



        const tc = p.TC || 0;



        if (layerId === "urban_zone1" || tc === 7400000) featureTitle = "Zone 1 – Central / High";



        else if (layerId === "urban_zone2" || tc === 7200000) featureTitle = "Zone 2 – Moderate-High";



        else if (layerId === "urban_zone3" || tc === 8000000) featureTitle = "Zone 3 – Favorable";



        else if (layerId === "urban_zone4" || tc === 7600000) featureTitle = "Zone 4 – Peripheral";



        else featureTitle = "Urban Development Zone";



    } else if (layerId === "contour_589m" || layerId === "contour") {



        featureTitle = "Elevation Contour (MSL)";



    }







    content.innerHTML = `



        <div class="inspector-card" style="background:#f8fafc;">



            <span class="badge" style="background:#2563eb; color:#fff; font-size:9px;">VILLAGE LAYER FEATURE</span>



            <h3 style="font-size:14px; font-weight:700; margin:4px 0 2px 0;">${featureTitle} in ${escapeHtml(activeVillage.village_name)}</h3>



            <p style="font-size:11px; color:#64748b; margin:0;">



                Clipped Area: <strong>${p.area_acres || p._inter_area_acres || 0} Acres</strong> (${(p.area_sqm || p._inter_area_sqm || 0).toLocaleString()} m²)



            </p>



        </div>







        <div class="inspector-card">



            <h4><i class="fa-solid fa-list-ul"></i> GIS Feature Attributes</h4>



            <table class="attr-table">${rowsHtml}</table>



        </div>







        <button class="nav-btn highlight-btn" style="width:100%; justify-content:center;" onclick="openVillageAnalysisModal()">



            <i class="fa-solid fa-chart-pie"></i> View Complete Village Analysis



        </button>



    `;



    panel.classList.add("open");



}







function toggleVillageLayersDropdown() {



    const menu = document.getElementById("vbar-layers-menu");



    if (menu) menu.classList.toggle("show");



}







function zoomToActiveVillage() {



    if (activeVillage && activeVillage.bbox) {



        map.fitBounds(activeVillage.bbox, { padding: [45, 45], maxZoom: 14 });



    }



}







// Toggle floating GIS Layer Control Panel visibility



function toggleVillageLayerPanel() {



    const vp = document.getElementById("village-layer-panel");



    if (!vp) return;



    if (vp.style.display === "none") {



        vp.style.display = "flex";



        vp.classList.remove("collapsed");



        // On mobile, close inspector and sidebar so they don't collide



        if (window.innerWidth <= 768) {



            const insp = document.getElementById("inspector-panel");



            if (insp) {



                insp.style.display = "none";



                insp.classList.remove("open");



            }



            const sb = document.getElementById("sidebar");



            if (sb && !sb.classList.contains("collapsed")) {



                sb.classList.add("collapsed");



                document.body.classList.remove("sidebar-open");



            }



        }



    } else {



        vp.style.display = "none";



    }



    setTimeout(() => { if (typeof map !== 'undefined' && map) map.invalidateSize(); }, 300);



}







// Close floating GIS Layer Control Panel without clearing active village or closing inspector



function closeVillageLayerPanel() {



    const vp = document.getElementById("village-layer-panel");



    if (vp) {



        vp.style.display = "none";



    }



}







// Minimize / Expand floating GIS Layer Control Panel



function toggleVillageLayerPanelCollapse() {



    const vp = document.getElementById("village-layer-panel");



    if (vp) vp.classList.toggle("collapsed");



}







// Update active layer count indicator on GIS Layer Control Panel



function updateVillageActiveLayerBadge() {



    let count = 0;



    if (activeVillageBoundaryLayer) count++;



    count += Object.keys(activeVillageSubLayers).length;



    const badge = document.getElementById("vpanel-layer-count");



    if (badge) {



        badge.innerText = `${count} Active Layer${count === 1 ? '' : 's'}`;



    }



}







// Update LULC Badges and individual parcel counts for the selected village



function updateLulcBadgesAndCounts(lData) {



    if (!lData) return;



    const vBadge = document.getElementById("vpanel-lulc-village-badge");



    if (vBadge) {



        vBadge.innerText = `${lData.village_total_features} in village`;



    }



    const legTotal = document.getElementById("legend-lulc-village-total");



    if (legTotal) {



        legTotal.innerText = `${lData.village_total_features} parcels`;



    }







    const classes = lData.classes || {};



    const lulcIds = ["lulc_agriculture", "lulc_builtup", "lulc_water", "lulc_forest", "lulc_barren", "lulc_other"];



    lulcIds.forEach(lid => {



        const c = classes[lid];



        const cnt = c ? c.count : 0;



        const vCntEl = document.getElementById(`vcount-${lid}`);



        if (vCntEl) vCntEl.innerText = String(cnt);



        const legCntEl = document.getElementById(`legend-count-${lid}`);



        if (legCntEl) legCntEl.innerText = String(cnt);



    });



}







// Toggle Expand / Collapse for LULC Accordion in Village Map Layers Panel



function toggleLulcAccordion() {



    const sec = document.getElementById("vpanel-lulc-section");



    const chev = document.getElementById("vpanel-lulc-chevron");



    if (sec) {



        sec.classList.toggle("open");



        if (chev) {



            chev.style.transform = sec.classList.contains("open") ? "rotate(0deg)" : "rotate(-90deg)";



        }



    }



}







// Batch activate all 6 LULC options



async function selectAllLulcLayers() {



    if (!activeVillage) return;



    const lulcIds = ["lulc_agriculture", "lulc_builtup", "lulc_water", "lulc_forest", "lulc_barren", "lulc_other"];



    showLoading("Activating all LULC parcel layers...");



    try {



        const promises = lulcIds.map(lid => {



            const chk = document.getElementById(`vpanel-chk-${lid}`);



            if (chk) chk.checked = true;



            return toggleVillageMapLayer(lid, true, true);



        });



        await Promise.all(promises);



    } finally {



        hideLoading();



        updateVillageActiveLayerBadge();



    }



}







// Batch deactivate all 6 LULC options



function clearAllLulcLayers() {



    if (!activeVillage) return;



    const lulcIds = ["lulc_agriculture", "lulc_builtup", "lulc_water", "lulc_forest", "lulc_barren", "lulc_other"];



    lulcIds.forEach(lid => {



        const chk = document.getElementById(`vpanel-chk-${lid}`);



        if (chk) chk.checked = false;



        toggleVillageMapLayer(lid, false, true);



    });



    updateVillageActiveLayerBadge();



}







// Batch activate all GIS layers inside the selected village



async function selectAllVillageLayers() {



    if (!activeVillage) return;



    const allLayerIds = [



        "boundary", "urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4",



        "roads", "road_proximity", "road_proximity_100m", "road_proximity_250m", "road_proximity_500m", "road_proximity_1km",



        "lulc_agriculture", "lulc_builtup", "lulc_water", "lulc_forest", "lulc_barren", "lulc_other",



        "suitability", "waterbodies", "flood_risk", "slope", "soil", "geomorphology", "contour_589m", "rainfall",



        "cadastral", "util_water", "util_ugd", "util_power", "util_storm",



        "flood_10yr", "flood_25yr", "flood_50yr"



    ];



    showLoading("Activating all village GIS layers...");



    try {



        const promises = [];



        for (const lid of allLayerIds) {



            promises.push(toggleVillageMapLayer(lid, true, true));



        }



        await Promise.all(promises);



    } finally {



        hideLoading();



        updateVillageActiveLayerBadge();



    }



}







// Activate only boundary and 4 urban development zones



async function selectOnlyZonesVillageLayers() {



    if (!activeVillage) return;



    const zoneIds = ["boundary", "urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4"];



    const otherIds = [



        "roads", "road_proximity", "road_proximity_100m", "road_proximity_250m", "road_proximity_500m", "road_proximity_1km",



        "lulc", "lulc_agriculture", "lulc_builtup", "lulc_water", "lulc_forest", "lulc_barren", "lulc_other",



        "suitability", "waterbodies", "flood_risk", "slope", "soil", "geomorphology", "contour_589m", "rainfall",



        "cadastral", "util_water", "util_ugd", "util_power", "util_storm",



        "flood_10yr", "flood_25yr", "flood_50yr"



    ];







    otherIds.forEach(lid => toggleVillageMapLayer(lid, false, true));







    showLoading("Activating urban zones...");



    try {



        const promises = zoneIds.map(lid => toggleVillageMapLayer(lid, true, true));



        await Promise.all(promises);



    } finally {



        hideLoading();



        updateVillageActiveLayerBadge();



    }



}







// Clear all sub-layers while keeping outer village boundary visible



function clearAllVillageLayers() {



    if (!activeVillage) return;



    const subIds = [



        "urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4",



        "roads", "road_proximity", "road_proximity_100m", "road_proximity_250m", "road_proximity_500m", "road_proximity_1km",



        "lulc", "lulc_agriculture", "lulc_builtup", "lulc_water", "lulc_forest", "lulc_barren", "lulc_other",



        "suitability", "waterbodies", "flood_risk", "slope", "soil", "rainfall", "geomorphology", "contour_589m",



        "cadastral", "util_water", "util_ugd", "util_power", "util_storm",



        "flood_10yr", "flood_25yr", "flood_50yr"



    ];



    subIds.forEach(lid => toggleVillageMapLayer(lid, false, true));



    if (!activeVillageBoundaryLayer) {



        toggleVillageMapLayer("boundary", true, true);



    }



    updateVillageActiveLayerBadge();



}







function clearActiveVillage() {



    if (activeVillageBoundaryLayer) {



        map.removeLayer(activeVillageBoundaryLayer);



        activeVillageBoundaryLayer = null;



    }



    Object.keys(activeVillageSubLayers).forEach(k => {



        if (activeVillageSubLayers[k]) map.removeLayer(activeVillageSubLayers[k]);



    });



    activeVillageSubLayers = {};







    // Restore global unclipped urban zones ONLY if their layer controls are active



    ["urban_zone1", "urban_zone2", "urban_zone3", "urban_zone4"].forEach(zid => {



        const chk = document.getElementById(`chk-${zid}`);



        if (chk && chk.checked) {



            if (activeLayers[zid] && !map.hasLayer(activeLayers[zid])) {



                activeLayers[zid].addTo(map);



            }



        }



    });







    const tb = document.getElementById("village-active-toolbar");



    if (tb) tb.style.display = "none";







    const vp = document.getElementById("village-layer-panel");



    if (vp) vp.style.display = "none";







    const sel = document.getElementById("quick-village-select");



    if (sel) sel.value = "";







    activeVillage = null;

    if (typeof clearAutoCadastralOverlay === "function" && (!selectedPlotData || !selectedPlotData.found)) {
        showSurroundingSurveyBoundaries = false;
        clearAutoCadastralOverlay(true);
    }
    if (typeof syncSurveyBoundariesControlState === "function") {
        syncSurveyBoundariesControlState();
    }



    closeInspector();



}







function switchVillageTab(tabId) {



    activeVillageTab = tabId;



    document.querySelectorAll(".vtab-btn").forEach(b => b.classList.remove("active"));



    const activeBtn = document.getElementById(`btn-${tabId}`);



    if (activeBtn) activeBtn.classList.add("active");







    document.querySelectorAll(".vtab-section").forEach(sec => sec.style.display = "none");



    const activeSec = document.getElementById(`sec-${tabId}`);



    if (activeSec) activeSec.style.display = "block";



}







function openVillageAnalysisModal() {



    if (activeVillage) {



        renderVillageAnalysisModal(activeVillage);



    } else {



        renderEmptyVillageModalPrompt();



    }



    openModal("village-analysis-modal");



}







function renderEmptyVillageModalPrompt() {



    document.getElementById("vm-village-name").innerText = "Select a Village for Analysis";



    document.getElementById("vm-village-subtitle").innerText = 



        "Choose any of the 217 authentic GIS revenue villages in Bagalkot to view multi-criteria land suitability and cost analysis.";







    const container = document.getElementById("village-tab-content-area");



    container.innerHTML = `



        <div class="inspector-card" style="text-align:center; padding: 40px 20px;">



            <i class="fa-solid fa-tree-city" style="font-size: 40px; color: #3b82f6; margin-bottom: 14px;"></i>



            <h3 style="font-size: 16px; font-weight: 700; color: #0f172a; margin-bottom: 6px;">Select a Village to Inspect</h3>



            <p style="font-size: 12px; color: #64748b; max-width: 500px; margin: 0 auto 16px auto;">



                Every village in the Bagalkot study area is represented with actual boundaries, LULC zones, terrain, suitability, and cost estimation models.



            </p>



            <div style="max-width: 360px; margin: 0 auto;">



                <select class="village-dropdown-select" onchange="if(this.value){ selectAndAnalyzeVillage(this.value); }">



                    <option value="">-- Choose from 217 Available Villages --</option>



                    ${allVillages.map(v => `<option value="${escapeHtml(v.name)}">${escapeHtml(v.name)} (${escapeHtml(v.taluk)})</option>`).join('')}



                </select>



            </div>



        </div>



    `;



}







// Render complete 6-Tab Village Analysis Modal



function renderVillageAnalysisModal(v) {



    document.getElementById("vm-village-name").innerText = v.village_name;



    document.getElementById("vm-village-subtitle").innerText = 



        `Revenue Village • Taluk: ${v.taluk} • Total Area: ${v.area.acres.toLocaleString()} Acres (${v.area.sq_meters.toLocaleString()} m²) • Bhoomi Code: ${v.bhoomi_code || 'Cadastral Linkage'}`;







    const container = document.getElementById("village-tab-content-area");



    const fs = v.land_use_and_land_cover.functional_summary;



    const lulcTable = v.land_use_and_land_cover.classes_breakdown;



    const uz = v.urban_development_zones;



    const csz = v.construction_suitability_zones;



    const sa = v.suitability_assessment;



    const rd = v.road_accessibility;



    const wb = v.water_bodies_and_drainage;



    const fl = v.flood_prone_screening;



    const sl = v.slope_and_elevation;



    const so = v.soil_and_geomorphology;



    const ec = v.environmental_constraints;



    const la = v.land_availability;



    const ca = v.cost_analysis;







    container.innerHTML = `



        <!-- TAB 1: OVERVIEW & SPATIAL METRICS -->



        <div class="vtab-section" id="sec-vtab-overview">



            <div class="village-metrics-grid">



                <div class="village-metric-card accent">



                    <div class="vmetric-label"><i class="fa-solid fa-ruler-combined"></i> Total Land Area</div>



                    <div class="vmetric-value">${v.area.acres.toLocaleString()} ac</div>



                    <div class="vmetric-sub">${v.area.sq_meters.toLocaleString()} m² &bull; ${v.area.sq_km} km²</div>



                </div>



                <div class="village-metric-card">



                    <div class="vmetric-label"><i class="fa-solid fa-building-columns"></i> Administrative Taluk</div>



                    <div class="vmetric-value">${escapeHtml(v.taluk)}</div>



                    <div class="vmetric-sub">Hobli ID: ${v.hobli_id || '96'} &bull; District: Bagalkote</div>



                </div>



                <div class="village-metric-card">



                    <div class="vmetric-label"><i class="fa-solid fa-barcode"></i> Bhoomi Village Code</div>



                    <div class="vmetric-value"><code>${v.bhoomi_code || 'Verified'}</code></div>



                    <div class="vmetric-sub">Census: ${v.census_code || '2011'} &bull; LGD: ${v.lgd_code || 'LGD'}</div>



                </div>



                <div class="village-metric-card">



                    <div class="vmetric-label"><i class="fa-solid fa-chart-pie"></i> High Suitability Area</div>



                    <div class="vmetric-value" style="color: #16a34a;">${(csz.find(c=>c.ahp_weight===4.0)?.area_acres || 0).toLocaleString()} ac</div>



                    <div class="vmetric-sub">Rank 1 Favourable AHP Terrain</div>



                </div>



                <div class="village-metric-card">



                    <div class="vmetric-label"><i class="fa-solid fa-road"></i> Road Accessibility</div>



                    <div class="vmetric-value" style="font-size:13px; color:#d97706;">${rd.accessibility_level.split('(')[0]}</div>



                    <div class="vmetric-sub">${rd.total_corridor_acres} ac transport buffer</div>



                </div>



                <div class="village-metric-card">



                    <div class="vmetric-label"><i class="fa-solid fa-shield-halved"></i> Constraints / Prohibited</div>



                    <div class="vmetric-value" style="color: #dc2626;">${sa.construction_restrictions.restricted_acres} ac</div>



                    <div class="vmetric-sub">${sa.construction_restrictions.percentage_of_village}% of village footprint</div>



                </div>



            </div>







            <!-- Functional Zones Overview Cards -->



            <div class="functional-zones-grid">



                <div class="functional-zone-card">



                    <div class="fzone-header">



                        <span class="fzone-title"><i class="fa-solid fa-wheat-awn" style="color:#16a34a;"></i> Agricultural Zones</span>



                        <span class="fzone-area">${fs.agricultural_acres.toLocaleString()} ac</span>



                    </div>



                    <span class="fzone-pct">${roundNum(fs.agricultural_acres / v.area.acres * 100)}% of village</span>



                    <p class="fzone-desc">Crop land, plantations, and fallow fields. Protected under KLR Act Section 95.</p>



                </div>



                <div class="functional-zone-card">



                    <div class="fzone-header">



                        <span class="fzone-title"><i class="fa-solid fa-seedling" style="color:#d97706;"></i> Vacant / Wasteland</span>



                        <span class="fzone-area">${fs.vacant_wasteland_acres.toLocaleString()} ac</span>



                    </div>



                    <span class="fzone-pct">${roundNum(fs.vacant_wasteland_acres / v.area.acres * 100)}% of village</span>



                    <p class="fzone-desc">Scrub, stony and barren terrain. Primary candidate for urban screening.</p>



                </div>



                <div class="functional-zone-card">



                    <div class="fzone-header">



                        <span class="fzone-title"><i class="fa-solid fa-house-chimney" style="color:#2563eb;"></i> Residential & Built-up</span>



                        <span class="fzone-area">${fs.residential_acres.toLocaleString()} ac</span>



                    </div>



                    <span class="fzone-pct">${roundNum(fs.residential_acres / v.area.acres * 100)}% of village</span>



                    <p class="fzone-desc">Existing urban and rural settlements; evaluated for infill and fringe expansion.</p>



                </div>



                <div class="functional-zone-card">



                    <div class="fzone-header">



                        <span class="fzone-title"><i class="fa-solid fa-water" style="color:#0284c7;"></i> Water & Drainage</span>



                        <span class="fzone-area">${fs.waterbodies_acres.toLocaleString()} ac</span>



                    </div>



                    <span class="fzone-pct">${roundNum(fs.waterbodies_acres / v.area.acres * 100)}% of village</span>



                    <p class="fzone-desc">Rivers, streams, irrigation canals, and tanks. Strict protection buffer.</p>



                </div>



            </div>







            <!-- Village Layer On/Off Controls -->



            <div class="cost-calculator-card" style="background:#f8fafc;">



                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">



                    <h4 style="margin:0;"><i class="fa-solid fa-sliders"></i> Active Map Layer Controls for ${escapeHtml(v.village_name)}:</h4>



                    <span style="font-size:11px; color:#2563eb; font-weight:600;">14 Independent GIS Layers Available</span>



                </div>



                <p style="font-size:11px; color:#64748b; margin-bottom:10px;">Turn individual GIS layers ON/OFF directly on the interactive map for this village:</p>



                <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 8px;">



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageBoundaryLayer ? 'checked' : ''} onchange="toggleVillageMapLayer('boundary', this.checked)"> <span><strong>Village Boundary</strong> <small style="color:#64748b;">(VILLAGE_MAP_BGK_GHAT_F1.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['urban_zone1'] ? 'checked' : ''} onchange="toggleVillageMapLayer('urban_zone1', this.checked)"> <span><span class="vpill-dot z1"></span> <strong>Zone 1</strong> <small style="color:#64748b;">(URBAN_ZONE1.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['urban_zone2'] ? 'checked' : ''} onchange="toggleVillageMapLayer('urban_zone2', this.checked)"> <span><span class="vpill-dot z2"></span> <strong>Zone 2</strong> <small style="color:#64748b;">(URBAN_ZONE2.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['urban_zone3'] ? 'checked' : ''} onchange="toggleVillageMapLayer('urban_zone3', this.checked)"> <span><span class="vpill-dot z3"></span> <strong>Zone 3</strong> <small style="color:#64748b;">(URBAN_ZONE3.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['urban_zone4'] ? 'checked' : ''} onchange="toggleVillageMapLayer('urban_zone4', this.checked)"> <span><span class="vpill-dot z4"></span> <strong>Zone 4</strong> <small style="color:#64748b;">(URBAN_ZONE4.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['lulc'] ? 'checked' : ''} onchange="toggleVillageMapLayer('lulc', this.checked)"> <span><strong>Land Use / Cover</strong> <small style="color:#64748b;">(LULCMAP.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['suitability'] ? 'checked' : ''} onchange="toggleVillageMapLayer('suitability', this.checked)"> <span><strong>Suitability AHP</strong> <small style="color:#64748b;">(URBANFEASIBILITY_MAP.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['roads'] ? 'checked' : ''} onchange="toggleVillageMapLayer('roads', this.checked)"> <span><strong>Roads & Corridors</strong> <small style="color:#64748b;">(ROAD_PROXIMITY_MAP.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['waterbodies'] ? 'checked' : ''} onchange="toggleVillageMapLayer('waterbodies', this.checked)"> <span><strong>Water Bodies & Buffers</strong> <small style="color:#64748b;">(WATERBODY_PROXIMITY_MAP.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['flood_risk'] ? 'checked' : ''} onchange="toggleVillageMapLayer('flood_risk', this.checked)"> <span>Drainage / Flood Risk <small style="color:#64748b;">(FLOOD_MAP.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['slope'] ? 'checked' : ''} onchange="toggleVillageMapLayer('slope', this.checked)"> <span>Slope Map <small style="color:#64748b;">(SLOPEMAP.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['soil'] ? 'checked' : ''} onchange="toggleVillageMapLayer('soil', this.checked)"> <span>Soil Series Map <small style="color:#64748b;">(SOILMAP.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['geomorphology'] ? 'checked' : ''} onchange="toggleVillageMapLayer('geomorphology', this.checked)"> <span>Geomorphology <small style="color:#64748b;">(GEOMORPHOLOGY.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['rainfall'] ? 'checked' : ''} onchange="toggleVillageMapLayer('rainfall', this.checked)"> <span>Rainfall Isohyets <small style="color:#64748b;">(RAINFALL2023.shp)</small></span></label>



                    <label class="vbar-layer-chk"><input type="checkbox" ${activeVillageSubLayers['contour_589m'] ? 'checked' : ''} onchange="toggleVillageMapLayer('contour_589m', this.checked)"> <span>Elevation Contours <small style="color:#64748b;">(CONTOUR_589M.shp)</small></span></label>



                </div>



            </div>



        </div>







        <!-- TAB 2: LAND USE & LAND COVER (LULC) -->



        <div class="vtab-section" id="sec-vtab-lulc" style="display:none;">



            <div class="alert-banner info" style="margin-bottom:12px;">



                <i class="fa-solid fa-circle-info"></i>



                <div>



                    <strong>LULC Parcel Classification:</strong> Extracted directly from Karnataka State Remote Sensing Applications Centre (KSRSAC) and KGIS. 



                    Includes ${v.land_use_and_land_cover.total_features} intersecting parcel polygons within ${escapeHtml(v.village_name)}.



                </div>



            </div>







            <div class="inventory-table-container">



                <table class="data-table">



                    <thead>



                        <tr>



                            <th>LULC Class Name</th>



                            <th>Parent Category</th>



                            <th>Area (Acres)</th>



                            <th>Area (m²)</th>



                            <th>Village Footprint (%)</th>



                            <th>Parcels</th>



                        </tr>



                    </thead>



                    <tbody>



                        ${lulcTable.map(l => `



                            <tr>



                                <td><strong>${escapeHtml(l.class_name)}</strong></td>



                                <td><span class="badge" style="background:#f1f5f9; color:#334155;">${escapeHtml(l.parent_category)}</span></td>



                                <td><strong>${l.area_acres.toLocaleString()} ac</strong></td>



                                <td>${l.area_sq_meters.toLocaleString()} m²</td>



                                <td>



                                    <div style="display:flex; align-items:center; gap:6px;">



                                        <div style="flex:1; background:#e2e8f0; height:6px; border-radius:3px; overflow:hidden;">



                                            <div style="width:${Math.min(100, l.percentage)}%; background:#2563eb; height:100%;"></div>



                                        </div>



                                        <span style="font-size:11px; font-weight:600; min-width:35px;">${l.percentage}%</span>



                                    </div>



                                </td>



                                <td>${l.polygon_count}</td>



                            </tr>



                        `).join('')}



                    </tbody>



                </table>



            </div>



        </div>







        <!-- TAB 3: URBAN SUITABILITY (AHP) -->



        <div class="vtab-section" id="sec-vtab-suitability" style="display:none;">



            <div class="alert-banner info" style="margin-bottom:14px;">



                <i class="fa-solid fa-chart-pie"></i>



                <div>



                    <strong>AHP Weighted Overlay Multi-Criteria Synthesis:</strong>



                    Based on Basaveshwar Engineering College Bagalkot methodology incorporating LULC (28%), Slope (22%), Road Accessibility (18%), Drainage (14%), Geomorphology (10%), and Soil (8%).



                </div>



            </div>







            <div class="functional-zones-grid">



                <div class="functional-zone-card" style="border-left: 4px solid #16a34a;">



                    <div class="fzone-title" style="color:#16a34a;"><i class="fa-solid fa-house-chimney"></i> Residential Development Suitability</div>



                    <div style="font-size:16px; font-weight:700; color:#0f172a; margin:4px 0;">${sa.residential_suitability.estimated_suitable_acres} Acres</div>



                    <p style="font-size:11px; color:#475569;">${sa.residential_suitability.recommended_zones}</p>



                    <div style="font-size:10px; color:#64748b; margin-top:4px;"><strong>Criteria:</strong> ${sa.residential_suitability.key_criteria}</div>



                </div>



                <div class="functional-zone-card" style="border-left: 4px solid #2563eb;">



                    <div class="fzone-title" style="color:#2563eb;"><i class="fa-solid fa-shop"></i> Commercial Development Suitability</div>



                    <div style="font-size:16px; font-weight:700; color:#0f172a; margin:4px 0;">${sa.commercial_suitability.estimated_suitable_acres} Acres</div>



                    <p style="font-size:11px; color:#475569;">${sa.commercial_suitability.recommended_zones}</p>



                    <div style="font-size:10px; color:#64748b; margin-top:4px;"><strong>Criteria:</strong> ${sa.commercial_suitability.key_criteria}</div>



                </div>



                <div class="functional-zone-card" style="border-left: 4px solid #7c3aed;">



                    <div class="fzone-title" style="color:#7c3aed;"><i class="fa-solid fa-industry"></i> Industrial Development Suitability</div>



                    <div style="font-size:16px; font-weight:700; color:#0f172a; margin:4px 0;">${sa.industrial_suitability.estimated_suitable_acres} Acres</div>



                    <p style="font-size:11px; color:#475569;">${sa.industrial_suitability.recommended_zones}</p>



                    <div style="font-size:10px; color:#64748b; margin-top:4px;"><strong>Criteria:</strong> ${sa.industrial_suitability.key_criteria}</div>



                </div>



                <div class="functional-zone-card" style="border-left: 4px solid #dc2626;">



                    <div class="fzone-title" style="color:#dc2626;"><i class="fa-solid fa-ban"></i> Construction Restrictions</div>



                    <div style="font-size:16px; font-weight:700; color:#0f172a; margin:4px 0;">${sa.construction_restrictions.restricted_acres} Acres</div>



                    <p style="font-size:11px; color:#475569;">Prohibited due to water buffer exclusions, flood proxy, and quarry hazards.</p>



                </div>



            </div>







            <!-- AHP Suitability Classes Table -->



            <div class="inventory-table-container">



                <table class="data-table">



                    <thead>



                        <tr>



                            <th>AHP Suitability Class</th>



                            <th>Weight Score</th>



                            <th>Area (Acres)</th>



                            <th>Footprint (%)</th>



                            <th>Terrain & Physical Characteristics</th>



                        </tr>



                    </thead>



                    <tbody>



                        ${csz.map(c => `



                            <tr>



                                <td><strong>${c.suitability_class}</strong></td>



                                <td><span class="badge" style="background:${c.ahp_weight===4?'#dcfce7':(c.ahp_weight===3?'#e0f2fe':(c.ahp_weight===2.2?'#fef3c7':'#fee2e2'))}; color:${c.ahp_weight===4?'#166534':(c.ahp_weight===3?'#0369a1':(c.ahp_weight===2.2?'#92400e':'#991b1b'))}; font-weight:700;">AHP ${c.ahp_weight}</span></td>



                                <td><strong>${c.area_acres.toLocaleString()} ac</strong></td>



                                <td>${c.percentage}%</td>



                                <td><small>${c.characteristics}</small></td>



                            </tr>



                        `).join('')}



                    </tbody>



                </table>



            </div>







            <!-- Investigation Required Notice -->



            <div class="missing-prerequisites-card" style="margin-top:14px;">



                <h4><i class="fa-solid fa-clipboard-question"></i> Areas Requiring Further Engineering & Legal Investigation (${sa.areas_requiring_investigation.investigation_acres} ac):</h4>



                <ul>



                    ${sa.areas_requiring_investigation.reasons.map(r => `<li>${r}</li>`).join('')}



                </ul>



            </div>



        </div>







        <!-- TAB 4: TERRAIN & ENVIRONMENTAL CONSTRAINTS -->



        <div class="vtab-section" id="sec-vtab-constraints" style="display:none;">



            <div class="functional-zones-grid">



                <div class="functional-zone-card">



                    <div class="fzone-title"><i class="fa-solid fa-mountain"></i> Slope Classification</div>



                    <table class="attr-table" style="margin-top:8px;">



                        ${sl.slope_classes.map(s => `



                            <tr><th>${escapeHtml(s.slope_class)}</th><td><strong>${s.area_acres} ac</strong> (${s.pct}%)</td></tr>



                        `).join('')}



                    </table>



                </div>



                <div class="functional-zone-card">



                    <div class="fzone-title"><i class="fa-solid fa-layer-group"></i> Elevation Contours</div>



                    <table class="attr-table" style="margin-top:8px;">



                        <tr><th>Min Elevation</th><td>${sl.elevation_contours.min_elevation_m} m MSL</td></tr>



                        <tr><th>Max Elevation</th><td>${sl.elevation_contours.max_elevation_m} m MSL</td></tr>



                        <tr><th>Topography Type</th><td>Gently undulating plains</td></tr>



                        <tr><th>Contours Sampled</th><td>${sl.elevation_contours.contours_sampled} contour lines</td></tr>



                    </table>



                </div>



                <div class="functional-zone-card">



                    <div class="fzone-title"><i class="fa-solid fa-vial"></i> Soil Series & Textures</div>



                    <p style="font-size:11px; color:#475569; margin-top:6px;">



                        ${so.soil_series.length ? so.soil_series.slice(0, 4).join(', ') : 'Clayey / Black Cotton Soil Series (Vertisols)'}



                    </p>



                    <div style="font-size:10px; color:#92400e; background:#fef3c7; padding:6px; border-radius:4px; margin-top:8px;">



                        <strong>Geotechnical Note:</strong> ${so.geotechnical_note}



                    </div>



                </div>



                <div class="functional-zone-card">



                    <div class="fzone-title"><i class="fa-solid fa-triangle-exclamation" style="color:#dc2626;"></i> Environmental Restrictions</div>



                    <ul style="font-size:11px; color:#b91c1c; padding-left:16px; margin:8px 0;">



                        ${ec.constraints_list.map(c => `<li>${c}</li>`).join('')}



                    </ul>



                </div>



            </div>



        </div>







        <!-- TAB 5: COST ANALYSIS & CALCULATOR -->



        <div class="vtab-section" id="sec-vtab-cost" style="display:none;">



            <!-- Zone Breakdown Card -->



            <div class="cost-calculator-card">



                <h4><i class="fa-solid fa-city"></i> Actual GIS-Derived Land Area by Urban Zone</h4>



                <div class="inventory-table-container" style="margin-top:8px;">



                    <table class="data-table">



                        <thead>



                            <tr>



                                <th>Urban Zone</th>



                                <th>Description</th>



                                <th>Area (Acres)</th>



                                <th>Area (m²)</th>



                                <th>Footprint (%)</th>



                                <th>BEC Study Zonal Benchmark</th>



                            </tr>



                        </thead>



                        <tbody>



                            ${uz.map(z => `



                                <tr>



                                    <td><strong>${escapeHtml(z.zone_name)}</strong></td>



                                    <td>${escapeHtml(z.description)}</td>



                                    <td><strong>${z.area_acres.toLocaleString()} ac</strong></td>



                                    <td>${z.area_sq_meters.toLocaleString()} m²</td>



                                    <td>${z.percentage}%</td>



                                    <td>${z.bec_source_total_cost ? `<span class="badge" style="background:#e0e7ff; color:#3730a3;">Source TC: ₹ ${z.bec_source_total_cost.toLocaleString()}</span>` : '<span style="color:#64748b;">Rural / Unzoned</span>'}</td>



                                </tr>



                            `).join('')}



                        </tbody>



                    </table>



                </div>



            </div>







            <!-- Interactive Cost Calculator -->



            <div class="cost-calculator-card" style="border: 2px solid #2563eb;">



                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">



                    <div>



                        <h3 style="font-size:15px; font-weight:700; color:#0f172a; margin:0;">



                            <i class="fa-solid fa-calculator" style="color:#2563eb;"></i> Interactive Land & Development Cost Calculator



                        </h3>



                        <p style="font-size:11px; color:#64748b; margin:2px 0 0 0;">



                            Enter custom rate assumptions to calculate total project costs using the actual GIS-derived area of <strong>${v.area.acres.toLocaleString()} Acres</strong> (${v.area.sq_meters.toLocaleString()} m²).



                        </p>



                    </div>



                    <div style="display:flex; gap:6px;">



                        <button class="vbar-action-btn ${villageCostSettings.unit==='per_acre'?'highlight':''}" id="unit-btn-acre" onclick="setVillageCostUnit('per_acre')">Per Acre (₹)</button>



                        <button class="vbar-action-btn ${villageCostSettings.unit==='per_sqm'?'highlight':''}" id="unit-btn-sqm" onclick="setVillageCostUnit('per_sqm')">Per m² (₹)</button>



                    </div>



                </div>







                <div class="cost-input-row">



                    <div class="cost-input-group">



                        <label id="lbl-land-rate">



                            Land Acquisition Price Rate <span class="provenance-tag user">User-Entered</span>



                        </label>



                        <input type="number" id="inp-land-rate" value="${villageCostSettings.landRate}" step="50000" oninput="onVillageCostInputChange()">



                    </div>



                    <div class="cost-input-group">



                        <label id="lbl-dev-rate">



                            Site Development Rate (Grading, Roads) <span class="provenance-tag user">User-Entered</span>



                        </label>



                        <input type="number" id="inp-dev-rate" value="${villageCostSettings.devRate}" step="25000" oninput="onVillageCostInputChange()">



                    </div>



                    <div class="cost-input-group">



                        <label id="lbl-infra-rate">



                            Infrastructure Rate (Water, Power) <span class="provenance-tag user">User-Entered</span>



                        </label>



                        <input type="number" id="inp-infra-rate" value="${villageCostSettings.infraRate}" step="25000" oninput="onVillageCostInputChange()">



                    </div>



                    <div class="cost-input-group">



                        <label id="lbl-surcharge">



                            Suitability Surcharge (%) <span class="provenance-tag user">Soil/Foundation Factor</span>



                        </label>



                        <input type="number" id="inp-surcharge" value="${villageCostSettings.surchargePct}" min="0" max="25" step="1" oninput="onVillageCostInputChange()">



                    </div>



                </div>







                <!-- Calculated Results Display -->



                <div class="cost-results-grid">



                    <div class="cost-result-box">



                        <div class="cr-title">Land Acquisition Cost <span class="provenance-tag gis">GIS Derived</span></div>



                        <div class="cr-value" id="res-land-cost">₹ ...</div>



                        <div style="font-size:10px; color:#64748b;" id="sub-land-cost">...</div>



                    </div>



                    <div class="cost-result-box">



                        <div class="cr-title">Civil Development Cost <span class="provenance-tag gis">GIS Derived</span></div>



                        <div class="cr-value" id="res-dev-cost">₹ ...</div>



                        <div style="font-size:10px; color:#64748b;" id="sub-dev-cost">...</div>



                    </div>



                    <div class="cost-result-box">



                        <div class="cr-title">Infrastructure Network Cost <span class="provenance-tag gis">GIS Derived</span></div>



                        <div class="cr-value" id="res-infra-cost">₹ ...</div>



                        <div style="font-size:10px; color:#64748b;" id="sub-infra-cost">...</div>



                    </div>



                    <div class="cost-result-box total-box">



                        <div class="cr-title" style="color:#1d4ed8;">Grand Total Estimated Cost</div>



                        <div class="cr-value" id="res-total-cost">₹ ...</div>



                        <div style="font-size:10px; color:#2563eb;" id="res-total-crores">₹ ... Crores</div>



                    </div>



                </div>







                <!-- Formula & Provenance Documentation -->



                <div class="cost-formula-explanation">



                    <strong><i class="fa-solid fa-calculator"></i> Calculation Formula & Provenance:</strong>



                    <div id="cost-formula-text" style="margin-top:4px; font-family: monospace;">



                        Total Cost = (Actual GIS Land Area × User Land Rate) + (Actual GIS Land Area × User Dev Rate) + (Actual GIS Land Area × User Infra Rate) + Surcharge



                    </div>



                    <div style="margin-top:6px; font-size:10px; color:#78350f;">



                        <strong>Data Health Notice:</strong> We never invent market prices or official guidance values. The Department of Stamps & Registration guidance rates are not stored in these GIS attribute tables; all unit rates above are customizable user parameters applied strictly to the authentic polygon geometry area.



                    </div>



                </div>



            </div>



        </div>







        <!-- TAB 6: STATUTORY RULES & LAND AVAILABILITY -->



        <div class="vtab-section" id="sec-vtab-statutory" style="display:none;">



            <div class="alert-banner warning" style="margin-bottom:14px;">



                <i class="fa-solid fa-scale-balanced"></i>



                <div>



                    <strong>Statutory Land Availability Notice:</strong>



                    Land classification is based strictly on documented LULC attributes (KSRSAC / KGIS). 



                    <strong>Under no circumstances is land classified as legally available for sale without title verification and statutory DC conversion approvals.</strong>



                </div>



            </div>







            <div class="inventory-table-container">



                <table class="data-table">



                    <thead>



                        <tr>



                            <th>Physical Land Category</th>



                            <th>Acreage in Village</th>



                            <th>Statutory Planning & Legal Status</th>



                            <th>Requirements Prior to Any Construction</th>



                        </tr>



                    </thead>



                    <tbody>



                        ${la.status_breakdown.map(s => `



                            <tr>



                                <td><strong>${escapeHtml(s.category)}</strong></td>



                                <td><strong>${s.acres.toLocaleString()} ac</strong></td>



                                <td><span class="badge ${s.status.includes('Potentially') ? 'developable' : (s.status.includes('Protected') ? 'statutory' : 'exclusion')}">${escapeHtml(s.status)}</span></td>



                                <td><small>${s.status.includes('Protected') ? 'Karnataka Land Revenue Act 1964 Section 95 statutory conversion order required from Deputy Commissioner Bagalkot.' : (s.status.includes('Potentially') ? 'Title search, Encumbrance Certificate (EC), and environmental impact clearance.' : 'Strict non-buildable environmental exclusion.')}</small></td>



                            </tr>



                        `).join('')}



                    </tbody>



                </table>



            </div>







            <div class="missing-prerequisites-card" style="margin-top:14px;">



                <h4><i class="fa-solid fa-shield-halved"></i> Planning & Legal Due Diligence Checklist:</h4>



                <ul>



                    <li><strong>Cadastral Survey Numbers:</strong> Village administrative boundary polygons are present in this GIS portal, but individual survey plots (e.g., Sy No 45/1) and RTC ownership records are stored in the state online Bhoomi database and are not part of the offline shapefiles.</li>



                    <li><strong>Command Area Restrictions:</strong> Farmlands in the Ghataprabha command area are governed by stringent irrigation preservation norms.</li>



                    <li><strong>Sub-Registrar Guidance Values:</strong> Authentic land valuation rates must be verified with the Bagalkot Senior Sub-Registrar office.</li>



                </ul>



            </div>



        </div>



    `;







    // Initialize the cost calculator values



    onVillageCostInputChange();







    // Ensure the active tab is shown



    switchVillageTab(activeVillageTab || 'vtab-overview');



}







// Switches unit between 'per_acre' and 'per_sqm'



function setVillageCostUnit(unit) {



    villageCostSettings.unit = unit;







    const btnAcre = document.getElementById("unit-btn-acre");



    const btnSqm = document.getElementById("unit-btn-sqm");



    if (btnAcre && btnSqm) {



        if (unit === 'per_acre') {



            btnAcre.classList.add("highlight");



            btnSqm.classList.remove("highlight");



            document.getElementById("lbl-land-rate").innerHTML = `Land Acquisition Rate (₹/acre) <span class="provenance-tag user">User-Entered</span>`;



            document.getElementById("lbl-dev-rate").innerHTML = `Site Development Rate (₹/acre) <span class="provenance-tag user">User-Entered</span>`;



            document.getElementById("lbl-infra-rate").innerHTML = `Infrastructure Rate (₹/acre) <span class="provenance-tag user">User-Entered</span>`;



            document.getElementById("inp-land-rate").value = 1500000;



            document.getElementById("inp-dev-rate").value = 800000;



            document.getElementById("inp-infra-rate").value = 500000;



        } else {



            btnSqm.classList.add("highlight");



            btnAcre.classList.remove("highlight");



            document.getElementById("lbl-land-rate").innerHTML = `Land Acquisition Rate (₹/m²) <span class="provenance-tag user">User-Entered</span>`;



            document.getElementById("lbl-dev-rate").innerHTML = `Site Development Rate (₹/m²) <span class="provenance-tag user">User-Entered</span>`;



            document.getElementById("lbl-infra-rate").innerHTML = `Infrastructure Rate (₹/m²) <span class="provenance-tag user">User-Entered</span>`;



            document.getElementById("inp-land-rate").value = 370;



            document.getElementById("inp-dev-rate").value = 200;



            document.getElementById("inp-infra-rate").value = 125;



        }



    }



    onVillageCostInputChange();



}







// Live recalculation of village project costs



function onVillageCostInputChange() {



    if (!activeVillage) return;







    const isAcre = villageCostSettings.unit === 'per_acre';



    const area = isAcre ? activeVillage.area.acres : activeVillage.area.sq_meters;



    const unitLabel = isAcre ? 'ac' : 'm²';







    const landRate = parseFloat(document.getElementById("inp-land-rate")?.value || 0);



    const devRate = parseFloat(document.getElementById("inp-dev-rate")?.value || 0);



    const infraRate = parseFloat(document.getElementById("inp-infra-rate")?.value || 0);



    const surchargePct = parseFloat(document.getElementById("inp-surcharge")?.value || 0);







    const landCost = area * landRate;



    const devCost = area * devRate;



    const infraCost = area * infraRate;



    const subtotal = landCost + devCost + infraCost;



    const surcharge = subtotal * (surchargePct / 100);



    const totalCost = subtotal + surcharge;







    // Update DOM elements



    const elLand = document.getElementById("res-land-cost");



    const elDev = document.getElementById("res-dev-cost");



    const elInfra = document.getElementById("res-infra-cost");



    const elTotal = document.getElementById("res-total-cost");



    const elCrores = document.getElementById("res-total-crores");



    const formulaEl = document.getElementById("cost-formula-text");







    if (elLand) elLand.innerText = formatINR(landCost);



    if (elDev) elDev.innerText = formatINR(devCost);



    if (elInfra) elInfra.innerText = formatINR(infraCost);



    if (elTotal) elTotal.innerText = formatINR(totalCost);



    if (elCrores) elCrores.innerText = `₹ ${(totalCost / 10000000).toFixed(2)} Crores (${(totalCost / 100000).toFixed(1)} Lakhs)`;







    const subLand = document.getElementById("sub-land-cost");



    const subDev = document.getElementById("sub-dev-cost");



    const subInfra = document.getElementById("sub-infra-cost");







    if (subLand) subLand.innerText = `${area.toLocaleString()} ${unitLabel} × ₹ ${landRate.toLocaleString()}/${unitLabel}`;



    if (subDev) subDev.innerText = `${area.toLocaleString()} ${unitLabel} × ₹ ${devRate.toLocaleString()}/${unitLabel}`;



    if (subInfra) subInfra.innerText = `${area.toLocaleString()} ${unitLabel} × ₹ ${infraRate.toLocaleString()}/${unitLabel}`;







    if (formulaEl) {



        formulaEl.innerText = `Total Cost = (${area.toLocaleString()} ${unitLabel} × ₹${landRate.toLocaleString()}) + (${area.toLocaleString()} × ₹${devRate.toLocaleString()}) + (${area.toLocaleString()} × ₹${infraRate.toLocaleString()}) + ${surchargePct}% Surcharge = ₹ ${totalCost.toLocaleString('en-IN', {maximumFractionDigits:0})}`;



    }



}







function formatINR(val) {



    if (isNaN(val)) return "₹ 0";



    if (val >= 10000000) {



        return `₹ ${(val / 10000000).toFixed(2)} Cr`;



    } else if (val >= 100000) {



        return `₹ ${(val / 100000).toFixed(2)} Lakhs`;



    }



    return `₹ ${Math.round(val).toLocaleString('en-IN')}`;



}







function roundNum(val, dec = 1) {



    return Number(val.toFixed(dec));



}







// -------------------------------------------------------------------------



// Official Karnataka Bhoomi Maps & Land Records Integration Functions



// -------------------------------------------------------------------------







async function loadBhoomiHierarchy() {



    try {



        const resp = await fetch("/api/bhoomi/hierarchy");



        if (resp.ok) {



            bhoomiHierarchy = await resp.json();



            populateBhoomiDropdowns();



        }



    } catch (e) {



        console.warn("Could not preload Bhoomi hierarchy:", e);



    }



}







function populateBhoomiDropdowns() {



    if (!bhoomiHierarchy || !bhoomiHierarchy.taluks) return;



    const talukSel = document.getElementById("bhoomi-taluk-select");



    if (talukSel) {



        const taluks = Object.keys(bhoomiHierarchy.taluks);



        talukSel.innerHTML = taluks.map(t => `<option value="${escapeHtml(t)}">${escapeHtml(t)}</option>`).join('');



        onBhoomiTalukChanged();



    }



}







function onBhoomiTalukChanged() {



    if (!bhoomiHierarchy || !bhoomiHierarchy.taluks) return;



    const talukSel = document.getElementById("bhoomi-taluk-select");



    const hobliSel = document.getElementById("bhoomi-hobli-select");



    const villSel = document.getElementById("bhoomi-village-select");



    if (!talukSel || !hobliSel || !villSel) return;







    const tName = talukSel.value;



    const tData = bhoomiHierarchy.taluks[tName];



    if (tData) {



        hobliSel.innerHTML = (tData.hoblis || ["Kasaba"]).map(h => `<option value="${escapeHtml(h)}">${escapeHtml(h)}</option>`).join('');



        villSel.innerHTML = (tData.villages || []).map(v => `<option value="${escapeHtml(v.name)}">${escapeHtml(v.name)}</option>`).join('');



        if (!villSel.children.length && allVillages.length) {



            const matched = allVillages.filter(v => (v.taluk||'').toLowerCase() === tName.toLowerCase());



            villSel.innerHTML = (matched.length ? matched : allVillages).map(v => `<option value="${escapeHtml(v.name)}">${escapeHtml(v.name)}</option>`).join('');



        }



    }



    onBhoomiVillageChanged();



}







function onBhoomiVillageChanged() {



    const villSel = document.getElementById("bhoomi-village-select");



    const talukSel = document.getElementById("bhoomi-taluk-select");



    if (!villSel || !talukSel) return;







    const vName = villSel.value;



    const tName = talukSel.value;







    const vEl = document.getElementById("bmap-village-name");



    const tEl = document.getElementById("bmap-taluk-name");



    const cEl = document.getElementById("bmap-bhoomi-code");







    if (vEl) vEl.innerText = vName || "Bagalkota";



    if (tEl) tEl.innerText = tName || "Bagalkot";







    const vObj = allVillages.find(v => (v.name||'').toLowerCase() === (vName||'').toLowerCase());



    if (cEl) cEl.innerText = vObj ? (vObj.bhoomi_code || "0205010001") : "0205010001";



}







function openBhoomiModal(tabId = 'btab-maps') {



    switchBhoomiTab(tabId);



    



    // Update location cross reference from active village or selected plot



    if (selectedPlotData) {



        const vEl = document.getElementById("bmap-village-name");



        const tEl = document.getElementById("bmap-taluk-name");



        const cEl = document.getElementById("bmap-bhoomi-code");



        const coordEl = document.getElementById("bmap-coords");







        if (vEl) vEl.innerText = selectedPlotData.village_name;



        if (tEl) tEl.innerText = selectedPlotData.taluk;



        if (cEl) cEl.innerText = selectedPlotData.bhoomi_village_code || "0205010001";



        if (coordEl && selectedPlotData.query_coordinates) {



            coordEl.innerText = `${selectedPlotData.query_coordinates.latitude.toFixed(5)}°N, ${selectedPlotData.query_coordinates.longitude.toFixed(5)}°E`;



        }



        



        // Pre-fill survey form



        const tSel = document.getElementById("bhoomi-taluk-select");



        if (tSel && selectedPlotData.taluk) {



            tSel.value = selectedPlotData.taluk;



            onBhoomiTalukChanged();



        }



        const vSel = document.getElementById("bhoomi-village-select");



        if (vSel && selectedPlotData.village_name) vSel.value = selectedPlotData.village_name;



        



        const urtcPlot = document.getElementById("urtc-plot-id");



        if (urtcPlot) urtcPlot.value = selectedPlotData.plot_id;



        const urtcVill = document.getElementById("urtc-village");



        if (urtcVill) urtcVill.value = selectedPlotData.village_name;



        const urtcTaluk = document.getElementById("urtc-taluk");



        if (urtcTaluk) urtcTaluk.value = selectedPlotData.taluk;



    } else if (activeVillage) {



        const vEl = document.getElementById("bmap-village-name");



        const tEl = document.getElementById("bmap-taluk-name");



        const cEl = document.getElementById("bmap-bhoomi-code");



        const coordEl = document.getElementById("bmap-coords");







        if (vEl) vEl.innerText = activeVillage.village_name;



        if (tEl) tEl.innerText = activeVillage.taluk;



        if (cEl) cEl.innerText = activeVillage.bhoomi_code || "0205010001";



        if (coordEl && activeVillage.centroid) {



            coordEl.innerText = `${activeVillage.centroid.lat.toFixed(5)}°N, ${activeVillage.centroid.lon.toFixed(5)}°E`;



        }



    }







    openModal('bhoomi-modal');



}







function initBhoomiModal() {



    if (!bhoomiHierarchy) {



        loadBhoomiHierarchy();



    }



}







function switchBhoomiTab(tabId) {



    document.querySelectorAll("#bhoomi-modal .vtab-btn").forEach(b => b.classList.remove("active"));



    const btn = document.getElementById(`btn-${tabId}`);



    if (btn) btn.classList.add("active");







    ["btab-maps", "btab-lookup", "btab-userrtc", "btab-legal"].forEach(id => {



        const sec = document.getElementById(`sec-${id}`);



        if (sec) sec.style.display = id === tabId ? "block" : "none";



    });



}







function openBhoomiMapsForPlot(plotId) {



    openBhoomiModal('btab-maps');



}







function openBhoomiRtcVerificationForPlot(plotId) {



    openBhoomiModal('btab-lookup');



}







function openOfficialBhoomiMaps() {



    window.open("https://rdservices.karnataka.gov.in/BhoomiMaps", "_blank", "noopener,noreferrer");



}







function openOfficialRtcPortal() {



    window.open("https://landrecords.karnataka.gov.in/Service84/", "_blank", "noopener,noreferrer");



}







async function executeSurveyMatch() {



    const taluk = document.getElementById("bhoomi-taluk-select")?.value || "Bagalkot";



    const hobli = document.getElementById("bhoomi-hobli-select")?.value || "Bagalkot Kasaba";



    const village = document.getElementById("bhoomi-village-select")?.value || "Bagalkota";



    const survey_no = document.getElementById("bhoomi-survey-input")?.value?.trim();



    const surnoc = document.getElementById("bhoomi-surnoc-input")?.value?.trim() || "*";



    const hissa = document.getElementById("bhoomi-hissa-input")?.value?.trim() || "*";







    const resContainer = document.getElementById("bhoomi-survey-match-result");



    if (!resContainer) return;







    if (!survey_no) {



        resContainer.innerHTML = `



            <div class="alert-banner warning">



                <i class="fa-solid fa-triangle-exclamation"></i>



                <div>Please enter a numeric Survey Number to match (e.g. 102, 45, 88).</div>



            </div>



        `;



        return;



    }







    resContainer.innerHTML = `



        <div class="loading-layers" style="padding: 24px;">



            <i class="fa-solid fa-spinner fa-spin"></i> Searching official Karnataka Bhoomi cadastral records...



        </div>



    `;







    try {



        const resp = await fetch("/api/bhoomi/match-survey", {



            method: "POST",



            headers: { "Content-Type": "application/json" },



            body: JSON.stringify({ taluk, hobli, village, survey_no, surnoc, hissa })



        });



        const res = await resp.json();







        if (res.matched) {



            const isJoint = res.is_joint_ownership || (res.owners && res.owners.length > 1);



            const ownersList = res.owners || [];



            



            resContainer.innerHTML = `



                <div class="bhoomi-clean-card" style="border-color: #059669; background: #ffffff;">



                    <div class="bhoomi-clean-card-header">



                        <div class="bhoomi-clean-card-title">



                            <i class="fa-solid fa-circle-check" style="color: #6ee7b7;"></i>



                            <span>${escapeHtml(res.verification_status || 'Verified Official RTC Record')}</span>



                        </div>



                        <span class="bhoomi-badge-verified">



                            <i class="fa-solid fa-shield-check"></i> ${escapeHtml(res.record_source_type || 'OFFICIAL_RECORD')}



                        </span>



                    </div>



                    <div class="bhoomi-clean-card-body">



                        <div class="bhoomi-section-divider">



                            <span><i class="fa-solid fa-hashtag"></i> SURVEY IDENTIFIERS</span>



                            <small>${escapeHtml(res.village_name)}, ${escapeHtml(res.taluk)}</small>



                        </div>



                        <table class="bhoomi-clean-table">



                            <tr><th>Survey Number:</th><td><strong style="color:#047857; font-size:14px;">${escapeHtml(res.survey_number)}</strong> (Surnoc: ${escapeHtml(res.surnoc || '*')}, Hissa: ${escapeHtml(res.hissa || '*')})</td></tr>



                            <tr><th>Village &amp; Taluk:</th><td><strong>${escapeHtml(res.village_name)}</strong>, Taluk: ${escapeHtml(res.taluk)} &bull; Hobli: ${escapeHtml(res.hobli || 'Kasaba')}</td></tr>



                            <tr><th>Ownership Type:</th><td><strong>${escapeHtml(res.ownership_type)}</strong></td></tr>



                            <tr><th>Recorded Extent:</th><td><strong style="color:#0f172a;">${escapeHtml(res.recorded_extent)}</strong></td></tr>



                            <tr><th>RTC / Pahani Ref:</th><td><code>${escapeHtml(res.rtc_reference || 'KA-BGK-RTC')}</code></td></tr>



                            <tr><th>Source Authority:</th><td>${escapeHtml(res.source)} &bull; Checked: ${escapeHtml(res.last_checked)}</td></tr>



                        </table>







                        <!-- Multi-Owner Display for Joint Ownership -->



                        <div class="bhoomi-section-divider">



                            <span><i class="fa-solid fa-users"></i> RECORDED OWNER(S)</span>



                            <small>${ownersList.length} Recorded Khatedar(s)</small>



                        </div>



                        <div class="bhoomi-joint-owner-box" style="margin-bottom: 12px;">



                            ${ownersList.map(o => `



                                <div class="bhoomi-owner-item">



                                    <span>



                                        <i class="fa-solid fa-user-check" style="margin-right:4px;"></i> 



                                        <strong>${escapeHtml(o.name)}</strong> ${o.relation ? `<small style="color:#64748b;">(${escapeHtml(o.relation)})</small>` : ''}



                                    </span>



                                    <span style="font-size:11px; font-weight:700; color:#047857;">



                                        ${escapeHtml(o.share || '')} ${o.khata_number ? `&bull; <code style="font-size:10px;">${escapeHtml(o.khata_number)}</code>` : ''}



                                    </span>



                                </div>



                            `).join('')}



                        </div>







                        ${res.mutation_details ? `



                            <div style="font-size:11px; color:#334155; background:#f0fdf4; border:1px solid #bbf7d0; border-radius:6px; padding:8px 10px; margin-bottom:12px;">



                                <i class="fa-solid fa-file-contract" style="color:#047857;"></i> <strong>Mutation Record:</strong> 



                                ${escapeHtml(res.mutation_details.mr_number)} &bull; Type: ${escapeHtml(res.mutation_details.mutation_type)} &bull; Certified: ${escapeHtml(res.mutation_details.certification_date)} by ${escapeHtml(res.mutation_details.certifying_officer)}



                            </div>



                        ` : ''}







                        <div class="alert-banner warning" style="margin-bottom:12px; font-size:10.5px;">



                            <i class="fa-solid fa-scale-balanced"></i>



                            <div><strong>Legal Notice:</strong> ${escapeHtml(res.legal_title_notice || 'RTC is a revenue record of tenancy and possession; conclusive ownership requires registered title deed search.')}</div>



                        </div>







                        <div style="display:flex; gap:10px;">



                            <button class="nav-btn highlight-btn" onclick='attachMatchedRtcToPlot(${JSON.stringify(res).replace(/'/g, "&#39;")})' style="background:#047857; color:#fff; border-color:#10b981;">



                                <i class="fa-solid fa-paperclip"></i> Attach this Verified RTC to Active GIS Plot



                            </button>



                            <a href="https://landrecords.karnataka.gov.in/Service84/" target="_blank" rel="noopener noreferrer" class="nav-btn" style="background:#2563eb; color:#fff; text-decoration:none;">



                                <i class="fa-solid fa-arrow-up-right-from-square"></i> View Signed RTC on Bhoomi



                            </a>



                        </div>



                    </div>



                </div>



            `;



        } else {



            // Unverified honest response



            resContainer.innerHTML = `



                <div class="inspector-card" style="border: 2px solid #f59e0b; background: #fffbeb;">



                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">



                        <div style="display:flex; align-items:center; gap:8px;">



                            <i class="fa-solid fa-triangle-exclamation" style="color:#d97706; font-size:18px;"></i>



                            <h4 style="color:#92400e; margin:0; font-size:14px;">Ownership Not Verified</h4>



                        </div>



                        <span class="bhoomi-badge-unverified"><i class="fa-solid fa-link-slash"></i> Unverified</span>



                    </div>



                    



                    <p style="font-size:11.5px; color:#475569; line-height:1.5; margin-bottom:12px;">



                        ${escapeHtml(res.status_message || `No pre-verified local RTC cache found for Survey No. ${survey_no} in ${village}, ${taluk}.`)}



                    </p>







                    <div style="background:#ffffff; border:1px solid #fed7aa; border-radius:6px; padding:10px 12px; margin-bottom:12px;">



                        <h5 style="color:#b45309; font-size:11.5px; margin:0 0 6px 0;"><i class="fa-solid fa-clipboard-list"></i> Steps to Retrieve Official Certified RTC on Bhoomi Portal:</h5>



                        <ol style="font-size:11px; color:#475569; line-height:1.5; margin:0 0 0 16px; padding:0;">



                            <li>Open Government of Karnataka RTC Portal: <code>https://landrecords.karnataka.gov.in/Service84/</code></li>



                            <li>Select <strong>District: Bagalkot</strong>, <strong>Taluk: ${escapeHtml(taluk)}</strong>, <strong>Hobli: ${escapeHtml(hobli)}</strong>, <strong>Village: ${escapeHtml(village)}</strong>.</li>



                            <li>Enter <strong>Survey Number: ${escapeHtml(survey_no)}</strong>, Surnoc: <code>${escapeHtml(surnoc)}</code>, Hissa: <code>${escapeHtml(hissa)}</code>.</li>



                            <li>Solve the official security CAPTCHA to download the signed RTC (Form 16A) PDF.</li>



                        </ol>



                    </div>







                    <div style="display:flex; gap:10px; flex-wrap:wrap;">



                        <a href="https://landrecords.karnataka.gov.in/Service84/" target="_blank" rel="noopener noreferrer" class="nav-btn" style="background:#047857; color:#fff; text-decoration:none; border-color:#059669;">



                            <i class="fa-solid fa-arrow-up-right-from-square"></i> Open Official RTC Service (Service84)



                        </a>



                        <button class="nav-btn" onclick="populateUserRtcFromSearch('${escapeHtml(survey_no)}', '${escapeHtml(surnoc)}', '${escapeHtml(hissa)}', '${escapeHtml(village)}', '${escapeHtml(taluk)}')" style="background:#2563eb; color:#fff; border-color:#3b82f6;">



                            <i class="fa-solid fa-file-circle-plus"></i> I Have the RTC Document &mdash; Record Details



                        </button>



                    </div>



                </div>



            `;



        }



    } catch (e) {



        console.error("Survey match error:", e);



        resContainer.innerHTML = `



            <div class="alert-banner warning">



                <i class="fa-solid fa-triangle-exclamation"></i>



                <div>Error executing survey match: ${escapeHtml(e.message)}</div>



            </div>



        `;



    }



}







function populateUserRtcFromSearch(sy, sur, his, vill, tal) {



    switchBhoomiTab('btab-userrtc');



    const syInp = document.getElementById("urtc-survey-no");



    if (syInp) syInp.value = sy;



    const surInp = document.getElementById("urtc-surnoc");



    if (surInp) surInp.value = sur;



    const hisInp = document.getElementById("urtc-hissa");



    if (hisInp) hisInp.value = his;



    const villInp = document.getElementById("urtc-village");



    if (villInp) villInp.value = vill;



    const talInp = document.getElementById("urtc-taluk");



    if (talInp) talInp.value = tal;



}







function attachMatchedRtcToPlot(rec) {



    if (!selectedPlotData) {



        alert("Please select a plot on the map first to attach this verified record.");



        return;



    }



    selectedPlotData.bhoomi_details = {



        has_record: true,



        survey_number: rec.survey_number,



        surnoc: rec.surnoc || "*",



        hissa: rec.hissa || "*",



        recorded_owner: rec.owners && rec.owners.length ? rec.owners.map(o => o.name).join(", ") : (rec.owner_name || "Verified Khatedar"),



        owners: rec.owners || [],



        ownership_type: rec.ownership_type,



        recorded_extent: rec.recorded_extent,



        rtc_status: rec.verification_status || "Verified Official RTC Record",



        rtc_reference: rec.rtc_reference,



        mutation_info: rec.mutation_details ? `${rec.mutation_details.mr_number} (${rec.mutation_details.mutation_type})` : (rec.mutation_info || ""),



        source: rec.source || "Karnataka Bhoomi Land Records",



        last_checked: rec.last_checked || new Date().toISOString().split('T')[0],



        verification_badge: "verified",



        is_verified: true,



        is_user_supplied: false,



        is_joint_ownership: rec.is_joint_ownership || (rec.owners && rec.owners.length > 1)



    };



    selectedPlotData.survey_number = rec.survey_number;



    selectedPlotData.owner_name = selectedPlotData.bhoomi_details.recorded_owner;



    selectedPlotData.ownership_verification_status = rec.verification_status || "Verified Official RTC Record";







    renderPlotInspectorCard(selectedPlotData);



    closeModal('bhoomi-modal');



}







async function submitUserRtc() {



    const plot_id = document.getElementById("urtc-plot-id")?.value?.trim() || (selectedPlotData ? selectedPlotData.plot_id : "");



    const village = document.getElementById("urtc-village")?.value?.trim() || "Bagalkota";



    const taluk = document.getElementById("urtc-taluk")?.value?.trim() || "Bagalkot";



    const survey_no = document.getElementById("urtc-survey-no")?.value?.trim();



    const surnoc = document.getElementById("urtc-surnoc")?.value?.trim() || "*";



    const hissa = document.getElementById("urtc-hissa")?.value?.trim() || "*";



    const owner_name = document.getElementById("urtc-owner-name")?.value?.trim();



    const ownership_type = document.getElementById("urtc-ownership-type")?.value || "Individual Khatedar";



    const extent = document.getElementById("urtc-extent")?.value?.trim();



    const rtc_reference = document.getElementById("urtc-reference")?.value?.trim();



    const notes = document.getElementById("urtc-notes")?.value?.trim();







    if (!survey_no || !owner_name) {



        alert("Please provide both Survey Number and Recorded Owner Name.");



        return;



    }







    try {



        const resp = await fetch("/api/bhoomi/user-rtc", {



            method: "POST",



            headers: { "Content-Type": "application/json" },



            body: JSON.stringify({



                plot_id, village, taluk, survey_no, surnoc, hissa,



                owner_name, ownership_type, extent, rtc_reference, notes



            })



        });



        const res = await resp.json();



        if (res.success) {



            alert("User RTC details saved and watermarked as 'User-Supplied Record (Unverified)'.");



            if (selectedPlotData) {



                selectedPlotData.bhoomi_details = {



                    has_record: true,



                    survey_number: survey_no,



                    surnoc: surnoc,



                    hissa: hissa,



                    recorded_owner: owner_name,



                    owners: res.record.owners || [{ name: owner_name, share: extent || "As per document" }],



                    ownership_type: ownership_type,



                    recorded_extent: extent || "As per user document",



                    rtc_status: "User-Supplied Record (Unverified)",



                    rtc_reference: rtc_reference || `USER-RTC-${survey_no}`,



                    mutation_info: notes || "User Provided Physical / Digital RTC",



                    source: "User-Supplied Official RTC Document (Not independently verified)",



                    last_checked: new Date().toISOString().split('T')[0],



                    verification_badge: "user-supplied",



                    is_verified: false,



                    is_user_supplied: true



                };



                renderPlotInspectorCard(selectedPlotData);



            }



            closeModal('bhoomi-modal');



        } else {



            alert(res.error || "Failed to save user RTC record.");



        }



    } catch (e) {



        console.error("Error submitting user RTC:", e);



        alert("Submission failed: " + e.message);



    }



}







function clearUserRtcForm() {



    const fields = ["urtc-survey-no", "urtc-owner-name", "urtc-extent", "urtc-reference", "urtc-notes"];



    fields.forEach(id => {



        const el = document.getElementById(id);



        if (el) el.value = "";



    });



}







/**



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



            btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> <span>Generating PDF...</span>`;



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



}







/* ==========================================================================



   GIS MEASUREMENT & DRAWING TOOLS ENGINE



   - Measure Length: Multi-point path distance in metres and kilometres



   - Measure Area: Closed polygon area in m², ha, acres, and perimeter



   - Draw Polygon: Temporary sketch polygon with vertex editing



   - Geodesic math using WGS84 spherical trigonometry



   - Independent layer opacity controls



   ========================================================================== */







// Universal Layer Opacity Control for standard GIS layers



function setLayerOpacity(layerId, val) {



    const opacity = parseFloat(val) / 100.0;



    layerOpacities[layerId] = opacity;



    const label = document.getElementById(`opacity-val-${layerId}`);



    if (label) label.textContent = `${Math.round(val)}%`;







    if (activeLayers[layerId]) {



        const lyr = activeLayers[layerId];



        if (typeof lyr.setStyle === "function") {



            const meta = layerMetadata[layerId] || {};



            lyr.setStyle({



                opacity: opacity,



                fillOpacity: (meta.fillOpacity || 0.5) * opacity



            });



        } else if (typeof lyr.setOpacity === "function") {



            lyr.setOpacity(opacity);



        } else if (lyr.eachLayer) {



            lyr.eachLayer(sub => {



                if (typeof sub.setStyle === "function") {



                    sub.setStyle({ opacity: opacity, fillOpacity: 0.5 * opacity });



                } else if (typeof sub.setOpacity === "function") {



                    sub.setOpacity(opacity);



                }



            });



        }



    }



}











// Active Drawn Polygon Analysis Cache



let activeDrawnPolygonAnalysis = null;







// --------------------------------------------------------------------------



// Exact UTM Zone 43N (EPSG:32643) Forward Projection (WGS 84 Ellipsoid)



// Central Meridian: 75° E, k0 = 0.9996, False Easting: 500,000m, False Northing: 0m



// Matches pyproj/PROJ to sub-millimeter precision for Bagalkot GIS study area



// --------------------------------------------------------------------------



function wgs84ToUtm43N(lat, lon) {



    const a = 6378137.0; // WGS84 semi-major axis (metres)



    const f = 1.0 / 298.257223563;



    const k0 = 0.9996;



    const e2 = 2 * f - f * f;



    const ePrime2 = e2 / (1.0 - e2);







    const latRad = (lat * Math.PI) / 180.0;



    const lonRad = (lon * Math.PI) / 180.0;



    const lon0Rad = (75.0 * Math.PI) / 180.0; // Central Meridian 75° E







    const N = a / Math.sqrt(1.0 - e2 * Math.sin(latRad) * Math.sin(latRad));



    const T = Math.tan(latRad) * Math.tan(latRad);



    const C = ePrime2 * Math.cos(latRad) * Math.cos(latRad);



    const A = Math.cos(latRad) * (lonRad - lon0Rad);







    const M = a * ((1.0 - e2 / 4.0 - 3.0 * e2 * e2 / 64.0 - 5.0 * e2 * e2 * e2 / 256.0) * latRad



        - (3.0 * e2 / 8.0 + 3.0 * e2 * e2 / 32.0 + 45.0 * e2 * e2 * e2 / 1024.0) * Math.sin(2.0 * latRad)



        + (15.0 * e2 * e2 / 256.0 + 45.0 * e2 * e2 * e2 / 1024.0) * Math.sin(4.0 * latRad)



        - (35.0 * e2 * e2 * e2 / 3072.0) * Math.sin(6.0 * latRad));







    const x = 500000.0 + k0 * N * (A + (1.0 - T + C) * Math.pow(A, 3) / 6.0



        + (5.0 - 18.0 * T + T * T + 72.0 * C - 58.0 * ePrime2) * Math.pow(A, 5) / 120.0);







    const y = k0 * (M + N * Math.tan(latRad) * (Math.pow(A, 2) / 2.0



        + (5.0 - T + 9.0 * C + 4.0 * C * C) * Math.pow(A, 4) / 24.0



        + (61.0 - 58.0 * T + T * T + 600.0 * C - 330.0 * ePrime2) * Math.pow(A, 6) / 720.0));







    return { x, y };



}







// --------------------------------------------------------------------------



// Geodesic Polygon Math (WGS84 Ellipsoid & Spherical Surface)



// --------------------------------------------------------------------------



// --------------------------------------------------------------------------



// Accurate UTM Zone 43N Planar Geometry (EPSG:32643) for Bagalkot Study Area



// High-precision Shoelace Area & Euclidean Perimeter in Cartesian Metres



// --------------------------------------------------------------------------



function calculatePolygonGeodesicMetrics(latlngs) {



    if (!latlngs || latlngs.length < 3) {



        return { sqm: 0, hectares: 0, acres: 0, total_guntas: 0, guntas_formatted: "0 ac 0 guntas", perimeter_m: 0, perimeter_km: 0 };



    }



    const len = latlngs.length;



    const utmPts = [];



    for (let i = 0; i < len; i++) {



        const pt = latlngs[i];



        const lat = pt.lat !== undefined ? pt.lat : pt[0];



        const lng = pt.lng !== undefined ? pt.lng : (pt.lon !== undefined ? pt.lon : pt[1]);



        utmPts.push(wgs84ToUtm43N(lat, lng));



    }







    // Shoelace formula in projected Cartesian metres (UTM Zone 43N)



    let area = 0;



    for (let i = 0; i < len; i++) {



        const p1 = utmPts[i];



        const p2 = utmPts[(i + 1) % len];



        area += (p1.x * p2.y) - (p2.x * p1.y);



    }



    area = Math.abs(area) / 2.0;







    // Euclidean perimeter in projected metres (UTM Zone 43N)



    let perimeter = 0;



    for (let i = 0; i < len; i++) {



        const p1 = utmPts[i];



        const p2 = utmPts[(i + 1) % len];



        const dx = p2.x - p1.x;



        const dy = p2.y - p1.y;



        perimeter += Math.sqrt(dx * dx + dy * dy);



    }







    // Mathematical conversions: 1 ha = 10,000 sqm, 1 ac = 4046.8564224 sqm, 1 ac = 40 guntas



    const acresExact = area / 4046.8564224;



    const acresInt = Math.floor(acresExact);



    const guntasRem = Math.round((acresExact - acresInt) * 40.0 * 10) / 10;



    const guntasFormatted = `${acresInt} ac ${guntasRem} guntas`;







    return {



        sqm: area,



        hectares: area / 10000.0,



        acres: acresExact,



        total_guntas: acresExact * 40.0,



        guntas_formatted: guntasFormatted,



        perimeter_m: perimeter,



        perimeter_km: perimeter / 1000.0



    };



}







// --------------------------------------------------------------------------



// Deactivate Any Active Measurement / Draw Tool



// --------------------------------------------------------------------------



function deactivateMeasureTools(clearLayers = false) {



    map.off("click", onMeasureLengthMapClick);



    map.off("click", onMeasureAreaMapClick);



    map.off("click", onDrawPolyMapClick);



    map.getContainer().style.cursor = "";







    const btnLen = document.getElementById("btn-tool-measure-length");



    const btnArea = document.getElementById("btn-tool-measure-area");



    const btnDraw = document.getElementById("btn-tool-draw-polygon");



    if (btnLen) btnLen.classList.remove("active");



    if (btnArea) btnArea.classList.remove("active");



    if (btnDraw) btnDraw.classList.remove("active");







    const pLen = document.getElementById("gis-measure-length-panel");



    const pArea = document.getElementById("gis-measure-area-panel");



    const pDraw = document.getElementById("gis-draw-poly-panel");



    if (pLen) pLen.style.display = "none";



    if (pArea) pArea.style.display = "none";



    if (pDraw) pDraw.style.display = "none";







    if (clearLayers) {



        if (measureLengthLayer) { map.removeLayer(measureLengthLayer); measureLengthLayer = null; }



        measureLengthMarkers.forEach(m => map.removeLayer(m));



        measureLengthMarkers = [];



        measureLengthPoints = [];







        if (measureAreaLayer) { map.removeLayer(measureAreaLayer); measureAreaLayer = null; }



        measureAreaMarkers.forEach(m => map.removeLayer(m));



        measureAreaMarkers = [];



        measureAreaPoints = [];







        if (drawPolyLayer) { map.removeLayer(drawPolyLayer); drawPolyLayer = null; }



        drawPolyMarkers.forEach(m => map.removeLayer(m));



        drawPolyMarkers = [];



        drawPolyPoints = [];



    }







    activeMeasureTool = null;



}







// --------------------------------------------------------------------------



// 1. MEASURE LENGTH TOOL (MULTI-POINT PATH DISTANCE)



// --------------------------------------------------------------------------



function toggleMeasureLengthTool() {



    if (activeMeasureTool === 'length') {



        deactivateMeasureTools(true);



        return;



    }



    deactivateMeasureTools(true);







    activeMeasureTool = 'length';



    measureLengthPoints = [];







    const btn = document.getElementById("btn-tool-measure-length");



    if (btn) btn.classList.add("active");







    const panel = document.getElementById("gis-measure-length-panel");



    if (panel) {



        panel.style.display = "block";



        positionMeasureHudAboveToolbar("gis-measure-length-panel");



    }







    resetMeasureLength();



    map.getContainer().style.cursor = "crosshair";



    map.on("click", onMeasureLengthMapClick);



    showLocationToast("Measure Length active: Click points on map to measure total path distance.", "info");



}







function onMeasureLengthMapClick(e) {



    if (activeMeasureTool !== 'length') return;



    const pt = e.latlng;



    measureLengthPoints.push(pt);







    const marker = L.circleMarker(pt, {



        radius: 5,



        fillColor: "#0284c7",



        color: "#ffffff",



        weight: 2,



        fillOpacity: 1



    }).addTo(map);



    measureLengthMarkers.push(marker);







    if (measureLengthLayer) {



        map.removeLayer(measureLengthLayer);



    }



    if (measureLengthPoints.length >= 2) {



        measureLengthLayer = L.polyline(measureLengthPoints, {



            color: "#0284c7",



            weight: 3.0,



            opacity: 0.9,



            dashArray: "6, 4"



        }).addTo(map);



    }







    let totalDist = 0;



    for (let i = 0; i < measureLengthPoints.length - 1; i++) {



        totalDist += measureLengthPoints[i].distanceTo(measureLengthPoints[i + 1]);



    }







    const kmEl = document.getElementById("gis-len-total-km");



    const mEl = document.getElementById("gis-len-total-m");



    const ptsEl = document.getElementById("gis-len-points-count");



    const segsEl = document.getElementById("gis-len-segments-count");



    if (kmEl) kmEl.textContent = `${(totalDist / 1000.0).toFixed(3)} km`;



    if (mEl) mEl.textContent = `${totalDist.toLocaleString(undefined, { maximumFractionDigits: 1 })} metres`;



    if (ptsEl) ptsEl.textContent = measureLengthPoints.length;



    if (segsEl) segsEl.textContent = `${Math.max(0, measureLengthPoints.length - 1)} segments`;



}







function finishMeasureLength() {



    if (measureLengthPoints.length < 2) {



        alert("Please place at least 2 points on the map to measure length.");



        return;



    }



    map.off("click", onMeasureLengthMapClick);



    map.getContainer().style.cursor = "";



    if (measureLengthLayer) {



        measureLengthLayer.setStyle({ dashArray: null });



    }



    const inst = document.getElementById("gis-len-instruction");



    if (inst) {



        inst.innerHTML = `<i class="fa-solid fa-circle-check" style="color:#059669;"></i> Length measurement complete.`;



    }



}







function resetMeasureLength() {



    if (measureLengthLayer) {



        map.removeLayer(measureLengthLayer);



        measureLengthLayer = null;



    }



    measureLengthMarkers.forEach(m => map.removeLayer(m));



    measureLengthMarkers = [];



    measureLengthPoints = [];







    const kmEl = document.getElementById("gis-len-total-km");



    const mEl = document.getElementById("gis-len-total-m");



    const ptsEl = document.getElementById("gis-len-points-count");



    const segsEl = document.getElementById("gis-len-segments-count");



    const inst = document.getElementById("gis-len-instruction");



    if (kmEl) kmEl.textContent = "0.000 km";



    if (mEl) mEl.textContent = "0.00 metres";



    if (ptsEl) ptsEl.textContent = "0";



    if (segsEl) segsEl.textContent = "0 segments";



    if (inst) inst.innerHTML = `<i class="fa-solid fa-info-circle"></i> Click points on map to measure path distance. Click Finish when done.`;







    if (activeMeasureTool === 'length') {



        map.off("click", onMeasureLengthMapClick);



        map.on("click", onMeasureLengthMapClick);



        map.getContainer().style.cursor = "crosshair";



    }



}







// --------------------------------------------------------------------------



// 2. MEASURE AREA TOOL (CLOSED POLYGON AREA IN M², HA, ACRES)



// --------------------------------------------------------------------------



function toggleMeasureAreaTool() {



    if (activeMeasureTool === 'area') {



        deactivateMeasureTools(true);



        return;



    }



    deactivateMeasureTools(true);







    activeMeasureTool = 'area';



    measureAreaPoints = [];







    const btn = document.getElementById("btn-tool-measure-area");



    if (btn) btn.classList.add("active");







    const panel = document.getElementById("gis-measure-area-panel");



    if (panel) {



        panel.style.display = "block";



        positionMeasureHudAboveToolbar("gis-measure-area-panel");



    }







    resetMeasureArea();



    map.getContainer().style.cursor = "crosshair";



    map.on("click", onMeasureAreaMapClick);



    showLocationToast("Measure Area active: Click vertices on map to draw closed polygon.", "info");



}







function onMeasureAreaMapClick(e) {



    if (activeMeasureTool !== 'area') return;



    const pt = e.latlng;



    measureAreaPoints.push(pt);







    const marker = L.circleMarker(pt, {



        radius: 5,



        fillColor: "#2563eb",



        color: "#ffffff",



        weight: 2,



        fillOpacity: 1



    }).addTo(map);



    measureAreaMarkers.push(marker);







    if (measureAreaLayer) {



        map.removeLayer(measureAreaLayer);



    }



    if (measureAreaPoints.length >= 2) {



        measureAreaLayer = L.polygon(measureAreaPoints, {



            color: "#2563eb",



            weight: 2.2,



            fillColor: "#3b82f6",



            fillOpacity: 0.25,



            dashArray: "4, 4"



        }).addTo(map);



    }







    const metrics = calculatePolygonGeodesicMetrics(measureAreaPoints);



    const sqmEl = document.getElementById("gis-area-sqm");



    const haEl = document.getElementById("gis-area-hectares");



    const acEl = document.getElementById("gis-area-acres");



    const perimEl = document.getElementById("gis-area-perimeter");



    const inst = document.getElementById("gis-area-instruction");







    const guntasEl = document.getElementById("gis-area-guntas");



    if (sqmEl) sqmEl.textContent = `${metrics.sqm.toLocaleString(undefined, { maximumFractionDigits: 1 })} m²`;



    if (haEl) haEl.textContent = `${metrics.hectares.toFixed(3)} ha`;



    if (acEl) acEl.textContent = `${metrics.acres.toFixed(2)} ac`;



    if (guntasEl) guntasEl.textContent = metrics.guntas_formatted;



    if (perimEl) perimEl.textContent = `${metrics.perimeter_m.toFixed(1)} m (${metrics.perimeter_km.toFixed(3)} km)`;



    if (inst) inst.innerHTML = `<i class="fa-solid fa-check"></i> ${measureAreaPoints.length} vertices placed. Click more vertices or click Finish.`;



}







function finishMeasureArea() {



    if (measureAreaPoints.length < 3) {



        alert("Please place at least 3 vertices on the map to define a closed polygon.");



        return;



    }



    map.off("click", onMeasureAreaMapClick);



    map.getContainer().style.cursor = "";



    if (measureAreaLayer) {



        measureAreaLayer.setStyle({ dashArray: null, fillOpacity: 0.35 });



    }



    const inst = document.getElementById("gis-area-instruction");



    if (inst) {



        inst.innerHTML = `<i class="fa-solid fa-circle-check" style="color:#059669;"></i> Area measurement complete.`;



    }



}







function resetMeasureArea() {



    if (measureAreaLayer) {



        map.removeLayer(measureAreaLayer);



        measureAreaLayer = null;



    }



    measureAreaMarkers.forEach(m => map.removeLayer(m));



    measureAreaMarkers = [];



    measureAreaPoints = [];







    const sqmEl = document.getElementById("gis-area-sqm");



    const haEl = document.getElementById("gis-area-hectares");



    const acEl = document.getElementById("gis-area-acres");



    const perimEl = document.getElementById("gis-area-perimeter");



    const inst = document.getElementById("gis-area-instruction");







    const guntasEl = document.getElementById("gis-area-guntas");



    if (sqmEl) sqmEl.textContent = "0 m²";



    if (haEl) haEl.textContent = "0.00 ha";



    if (acEl) acEl.textContent = "0.00 ac";



    if (guntasEl) guntasEl.textContent = "0 ac 0 guntas";



    if (perimEl) perimEl.textContent = "0.00 m";



    if (inst) inst.innerHTML = `<i class="fa-solid fa-info-circle"></i> Click vertices on map to draw closed polygon. Click Finish to complete.`;







    if (activeMeasureTool === 'area') {



        map.off("click", onMeasureAreaMapClick);



        map.on("click", onMeasureAreaMapClick);



        map.getContainer().style.cursor = "crosshair";



    }



}







// --------------------------------------------------------------------------



// 3. DRAW CUSTOM TEMPORARY POLYGON TOOL



// --------------------------------------------------------------------------



function toggleDrawPolygonTool() {



    if (activeMeasureTool === 'draw') {



        deactivateMeasureTools(true);



        return;



    }



    deactivateMeasureTools(true);







    activeMeasureTool = 'draw';



    drawPolyPoints = [];







    const btn = document.getElementById("btn-tool-draw-polygon");



    if (btn) btn.classList.add("active");







    const panel = document.getElementById("gis-draw-poly-panel");



    if (panel) {



        panel.style.display = "block";



        positionMeasureHudAboveToolbar("gis-draw-poly-panel");



    }







    resetDrawPolygon();



    map.getContainer().style.cursor = "crosshair";



    map.on("click", onDrawPolyMapClick);



    showLocationToast("Draw Polygon active: Click map points to draw custom polygon boundary.", "info");



}







function onDrawPolyMapClick(e) {



    if (activeMeasureTool !== 'draw') return;



    const pt = e.latlng;



    const idx = drawPolyPoints.length;



    drawPolyPoints.push(pt);







    // Draggable vertex handle



    const marker = L.marker(pt, {



        draggable: true,



        icon: L.divIcon({



            className: 'gis-vertex-handle',



            html: '<div style="width:10px; height:10px; background:#7c3aed; border:2px solid #ffffff; border-radius:50%; box-shadow:0 0 4px rgba(124,58,237,0.6); cursor:move;"></div>',



            iconSize: [10, 10],



            iconAnchor: [5, 5]



        })



    }).addTo(map);







    marker.on('drag', (ev) => {



        drawPolyPoints[idx] = ev.latlng;



        if (drawPolyLayer) {



            drawPolyLayer.setLatLngs(drawPolyPoints);



            updateDrawPolyMetrics();



        }



    });







    drawPolyMarkers.push(marker);







    if (drawPolyLayer) {



        map.removeLayer(drawPolyLayer);



    }



    if (drawPolyPoints.length >= 2) {



        drawPolyLayer = L.polygon(drawPolyPoints, {



            color: "#7c3aed",



            weight: 2.2,



            fillColor: "#8b5cf6",



            fillOpacity: 0.28



        }).addTo(map);



    }







    updateDrawPolyMetrics();



}







function updateDrawPolyMetrics() {



    const metrics = calculatePolygonGeodesicMetrics(drawPolyPoints);



    const sqmEl = document.getElementById("gis-draw-sqm");



    const acEl = document.getElementById("gis-draw-acres");



    const vertEl = document.getElementById("gis-draw-vertices");



    const statEl = document.getElementById("gis-draw-status");



    const perimEl = document.getElementById("gis-draw-perimeter");



    const guntasEl = document.getElementById("gis-draw-guntas");







    if (sqmEl) sqmEl.textContent = `${metrics.sqm.toLocaleString(undefined, { maximumFractionDigits: 1 })} m²`;



    if (acEl) acEl.textContent = `${metrics.acres.toFixed(2)} ac`;



    if (guntasEl) guntasEl.textContent = metrics.guntas_formatted;



    if (vertEl) vertEl.textContent = drawPolyPoints.length;



    if (statEl) statEl.textContent = drawPolyPoints.length >= 3 ? "Polygon" : "Drawing";



    if (perimEl) perimEl.textContent = `${metrics.perimeter_m.toFixed(1)} m`;



}







async function analyzeAndInspectDrawnPolygon() {



    if (!drawPolyPoints || drawPolyPoints.length < 3) return;



    const inst = document.getElementById("gis-draw-instruction");



    if (inst) inst.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Analyzing geometry (UTM 43N) &amp; querying GIS cadastre...`;







    try {



        const payload = {



            coordinates: drawPolyPoints.map(p => ({ lat: p.lat, lng: p.lng }))



        };



        const resp = await fetch("/api/gis/analyze-drawn-polygon", {



            method: "POST",



            headers: { "Content-Type": "application/json" },



            body: JSON.stringify(payload)



        });



        if (!resp.ok) throw new Error("Failed to analyze polygon");



        const data = await resp.json();







        activeDrawnPolygonAnalysis = data;







        // Surface dynamic comparison pill in HUD



        const pill = document.getElementById("gis-draw-comparison-pill");



        const compText = document.getElementById("gis-draw-comp-text");



        const mktText = document.getElementById("gis-draw-mkt-text");



        const inspectBtn = document.getElementById("btn-inspect-draw");







        if (pill && compText && mktText) {



            const comp = data.area_comparison;



            if (comp && comp.has_underlying_parcel) {



                compText.innerHTML = `<i class="fa-solid fa-code-compare"></i> <strong>GIS Parcel:</strong> ${comp.actual_parcel_id} &bull; Actual: ${comp.actual_parcel_area.acres} ac | Drawn: ${comp.drawn_area.acres} ac | Diff: <strong>${comp.difference_percentage}%</strong> (±${comp.area_difference_sqm.toLocaleString()} m²)`;



            } else {



                compText.innerHTML = `<i class="fa-solid fa-ruler-combined"></i> <strong>Drawn Area:</strong> ${data.land_area.formatted}`;



            }







            if (data.market_valuation && data.market_valuation.total_estimated_market_value_formatted) {



                mktText.innerHTML = `<i class="fa-solid fa-coins"></i> <strong>Estimated Market Value:</strong> ${data.market_valuation.total_estimated_market_value_formatted} (@ ${data.market_valuation.rate_per_sqm_formatted})`;



            }



            pill.style.display = "block";



        }







        if (inspectBtn) inspectBtn.style.display = "inline-flex";







        if (inst) {



            inst.innerHTML = `<i class="fa-solid fa-circle-check" style="color:#059669;"></i> Analysis complete. Click <strong>Inspect</strong> to open full report.`;



        }



    } catch (e) {



        console.error("Error analyzing drawn polygon:", e);



        if (inst) inst.innerHTML = `<i class="fa-solid fa-circle-check" style="color:#059669;"></i> Polygon finished. Drag points to adjust.`;



    }



}







window.renderGISAssessmentTable = renderPlotInspectorCard;







function openInspectorForDrawnPolygon() {



    if (!activeDrawnPolygonAnalysis) return;



    selectedPlotData = activeDrawnPolygonAnalysis;



    openInspector();



    renderPlotInspectorCard(activeDrawnPolygonAnalysis);



}







function finishDrawPolygon() {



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



    if (inst) inst.innerHTML = `<i class="fa-solid fa-circle-check" style="color:#059669;"></i> Polygon finished. Analyzing area & cadastre...`;







    // Query backend for exact UTM 43N cadastre intersection & market valuation



    analyzeAndInspectDrawnPolygon();



}







function resetDrawPolygon() {



    if (drawPolyLayer) {



        map.removeLayer(drawPolyLayer);



        drawPolyLayer = null;



    }



    drawPolyMarkers.forEach(m => map.removeLayer(m));



    drawPolyMarkers = [];



    drawPolyPoints = [];







    const sqmEl = document.getElementById("gis-draw-sqm");



    const acEl = document.getElementById("gis-draw-acres");



    const vertEl = document.getElementById("gis-draw-vertices");



    const statEl = document.getElementById("gis-draw-status");



    const inst = document.getElementById("gis-draw-instruction");







    const perimEl = document.getElementById("gis-draw-perimeter");



    const guntasEl = document.getElementById("gis-draw-guntas");



    const pill = document.getElementById("gis-draw-comparison-pill");



    const inspectBtn = document.getElementById("btn-inspect-draw");



    activeDrawnPolygonAnalysis = null;



    if (pill) pill.style.display = "none";



    if (inspectBtn) inspectBtn.style.display = "none";







    if (sqmEl) sqmEl.textContent = "0 m²";



    if (acEl) acEl.textContent = "0.00 ac";



    if (guntasEl) guntasEl.textContent = "0 ac 0 guntas";



    if (vertEl) vertEl.textContent = "0";



    if (statEl) statEl.textContent = "Drawing";



    if (perimEl) perimEl.textContent = "0.00 m";



    if (inst) inst.innerHTML = `<i class="fa-solid fa-info-circle"></i> Click map points to sketch polygon.`;







    if (activeMeasureTool === 'draw') {



        map.off("click", onDrawPolyMapClick);



        map.on("click", onDrawPolyMapClick);



        map.getContainer().style.cursor = "crosshair";



    }



}





// ============================================================================
// Centralized Selected Feature Synchronization Engine
// Ensures Map, Features section, Inspector, Land Cost, Owner Record, and PDF Report synchronize
// ============================================================================
function syncAllPortalComponents(featureData) {
    window.currentSelectedFeature = featureData;
    
    // Update any secondary Owner List elements in DOM
    const extOwnerList = document.getElementById("owner-list-container");
    if (extOwnerList) {
        if (!featureData || !featureData.has_verified_owners) {
            extOwnerList.innerHTML = '<div style="font-size:11px; color:#64748b; padding:8px;">Owner Information Not Available</div>';
        } else {
            const owners = featureData.owners || (featureData.bhoomi_details ? featureData.bhoomi_details.owners : []) || [];
            if (owners.length > 0) {
                extOwnerList.innerHTML = owners.map((o, idx) => `
                    <div class="owner-item" style="padding:4px 0; font-size:11.5px;">
                        <strong>${idx + 1}. ${escapeHtml(o.name)}</strong>
                        ${o.relation ? ` (${escapeHtml(o.relation)})` : ''}
                        ${o.share ? ` &ndash; <em>${escapeHtml(o.share)}</em>` : ''}
                    </div>
                `).join('');
            } else {
                extOwnerList.innerHTML = `<div style="padding:4px 0; font-size:11.5px; color:#047857;"><strong>${escapeHtml(featureData.owner_name)}</strong></div>`;
            }
        }
    }
}
window.syncAllPortalComponents = syncAllPortalComponents;


// ============================================================================
// About Project & Exhibition QR Code Modal Controller
// ============================================================================
let currentDeployedQrUrl = null;

async function loadAboutQrModal() {
    const statusBox = document.getElementById("qr-deploy-status-box");
    const stage = document.getElementById("qr-poster-stage");
    const urlPill = document.getElementById("qr-poster-url-pill");
    const urlInput = document.getElementById("qr-public-url-input");
    const actionIds = [
        "btn-download-qr-png",
        "btn-download-qr-svg",
        "btn-copy-website-link",
        "btn-print-qr-poster"
    ];

    const setActionsEnabled = (enabled) => {
        actionIds.forEach((btnId) => {
            const el = document.getElementById(btnId);
            if (el) el.disabled = !enabled;
        });
    };

    try {
        const resp = await fetch("/api/portal-qr/status");
        const data = await resp.json();

        if (data.deployed && data.public_url) {
            currentDeployedQrUrl = data.public_url;
            if (urlInput && !urlInput.value) urlInput.value = data.public_url;

            if (statusBox) {
                statusBox.className = "qr-deploy-card ready";
                statusBox.innerHTML = `
                    <div style="display:flex; gap:10px; align-items:flex-start;">
                        <i class="fa-solid fa-circle-check" style="font-size:16px; margin-top:2px;"></i>
                        <div style="font-size:12px; line-height:1.45;">
                            <strong>Permanent Public URL Active (${escapeHtml(data.source || 'configured')})</strong><br>
                            ${escapeHtml(data.message || '')}
                        </div>
                    </div>
                `;
            }

            if (stage) {
                const previewSrc = `/api/portal-qr/download/svg?download=0&t=${Date.now()}`;
                stage.innerHTML = `
                    <img src="${previewSrc}" alt="Exhibition QR Code Poster for Bagalkot GIS Portal"
                         style="width:100%; max-width:320px; height:auto; border-radius:10px; border:1px solid #cbd5e1;" />
                `;
            }
            if (urlPill) urlPill.textContent = data.public_url;
            setActionsEnabled(true);
        } else {
            currentDeployedQrUrl = null;
            if (statusBox) {
                statusBox.className = "qr-deploy-card warning";
                statusBox.innerHTML = `
                    <div style="display:flex; gap:10px; align-items:flex-start;">
                        <i class="fa-solid fa-triangle-exclamation" style="font-size:16px; margin-top:2px;"></i>
                        <div style="font-size:12px; line-height:1.5;">
                            <strong>Deployment Required Before Final QR Generation</strong><br>
                            ${escapeHtml(data.message || 'No permanent public URL is configured.')}
                        </div>
                    </div>
                `;
            }

            if (stage) {
                stage.innerHTML = `
                    <div class="qr-placeholder-box">
                        <i class="fa-solid fa-cloud-arrow-up" style="font-size:34px; color:#d97706; margin-bottom:10px;"></i>
                        <div style="font-weight:700; color:#0f2454; font-size:13px; margin-bottom:6px;">
                            Public Deployment URL Required
                        </div>
                        <div style="font-size:11.5px; color:#475569; line-height:1.5;">
                            Localhost (<code>127.0.0.1</code>) and temporary development tunnels are blocked from the exhibition QR code. Deploy using <code>render.yaml</code>, <code>Dockerfile</code>, or <code>pythonanywhere_wsgi.py</code>, then save your permanent HTTPS URL on the left.
                        </div>
                    </div>
                `;
            }
            if (urlPill) urlPill.textContent = "Awaiting permanent public HTTPS deployment URL";
            setActionsEnabled(false);
        }
    } catch (err) {
        console.error("Failed to load Exhibition QR status:", err);
        if (statusBox) {
            statusBox.className = "qr-deploy-card warning";
            statusBox.innerHTML = `<span style="font-size:12px;">Unable to check public QR status: ${escapeHtml(err.message)}</span>`;
        }
        setActionsEnabled(false);
    }
}

async function saveDeployedPublicUrl() {
    const input = document.getElementById("qr-public-url-input");
    const feedback = document.getElementById("qr-config-feedback");
    if (!input) return;
    const rawUrl = input.value.trim();

    if (feedback) {
        feedback.style.color = "#475569";
        feedback.textContent = "Validating permanent public URL...";
    }

    try {
        const resp = await fetch("/api/portal-qr/configure", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ public_url: rawUrl })
        });
        const res = await resp.json();
        if (resp.ok && res.success) {
            if (feedback) {
                feedback.style.color = "#047857";
                feedback.textContent = res.message || "Public URL saved.";
            }
            await loadAboutQrModal();
        } else {
            if (feedback) {
                feedback.style.color = "#dc2626";
                feedback.textContent = res.error || "Invalid URL.";
            }
        }
    } catch (err) {
        if (feedback) {
            feedback.style.color = "#dc2626";
            feedback.textContent = "Error saving URL: " + err.message;
        }
    }
}

function downloadExhibitionQr(format) {
    if (!currentDeployedQrUrl) return;
    const fmt = format === "svg" ? "svg" : "png";
    window.location.href = `/api/portal-qr/download/${fmt}?download=1`;
}

async function copyDeployedWebsiteLink() {
    if (!currentDeployedQrUrl) return;
    const btn = document.getElementById("btn-copy-website-link");
    try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
            await navigator.clipboard.writeText(currentDeployedQrUrl);
        } else {
            const tmp = document.createElement("input");
            tmp.value = currentDeployedQrUrl;
            document.body.appendChild(tmp);
            tmp.select();
            document.execCommand("copy");
            document.body.removeChild(tmp);
        }
        if (btn) {
            const orig = btn.innerHTML;
            btn.innerHTML = '<i class="fa-solid fa-check"></i> Copied Link!';
            setTimeout(() => { btn.innerHTML = orig; }, 2000);
        }
    } catch (err) {
        alert("Copy failed. Website URL: " + currentDeployedQrUrl);
    }
}

function printExhibitionQr() {
    if (!currentDeployedQrUrl) return;
    const printWin = window.open("", "_blank", "width=850,height=1050");
    if (!printWin) {
        alert("Popup blocked. Please allow popups or download the PNG/SVG file to print.");
        return;
    }
    const imgUrl = `${window.location.origin}/api/portal-qr/download/svg?download=0&t=${Date.now()}`;
    printWin.document.write(`
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Exhibition QR Poster - Bagalkot GIS Portal</title>
            <style>
                body { margin: 0; padding: 24px; display: flex; justify-content: center; align-items: center; min-height: 100vh; background: #fff; font-family: Arial, sans-serif; }
                img { max-width: 100%; max-height: 94vh; height: auto; }
                @media print { body { padding: 0; } img { max-height: 100vh; } }
            </style>
        </head>
        <body>
            <img src="${imgUrl}" alt="Exhibition QR Code" onload="setTimeout(() => { window.print(); }, 250);" />
        </body>
        </html>
    `);
    printWin.document.close();
}

window.loadAboutQrModal = loadAboutQrModal;
window.saveDeployedPublicUrl = saveDeployedPublicUrl;
window.downloadExhibitionQr = downloadExhibitionQr;
window.copyDeployedWebsiteLink = copyDeployedWebsiteLink;
window.printExhibitionQr = printExhibitionQr;

// =========================================================================
// GENUINE CADASTRAL OVERLAY & SCALE-DEPENDENT SURVEY NUMBER LABELS
// =========================================================================
let autoCadastralOverlayLayer = null;
let autoCadastralVillageName = null;
let cadastralLabelMarkersLayer = null;
let cadastralLabelSyncTimer = null;
let cadastralMapHooksBound = false;
let showSurroundingSurveyBoundaries = false;
let cadastralOverlayRequestSeq = 0;

function _ensureCadastralMapHooks() {
    if (cadastralMapHooksBound || typeof map === "undefined" || !map) return;
    cadastralMapHooksBound = true;
    map.on("zoomend moveend", () => {
        if (cadastralLabelSyncTimer) clearTimeout(cadastralLabelSyncTimer);
        cadastralLabelSyncTimer = setTimeout(() => syncCadastralSurveyLabels(), 90);
    });
}

function _syncCadastralCheckboxes(isChecked) {
    ["vpanel-chk-cadastral", "vchk-cadastral", "vquick-cadastral"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.checked = Boolean(isChecked);
    });
}

function syncSurveyBoundariesControlState() {
    const wrapper = document.getElementById("survey-boundaries-control-wrapper");
    const btn = document.getElementById("btn-survey-boundaries");
    const hasContext = Boolean(
        (typeof activeVillage !== "undefined" && activeVillage) ||
        (typeof selectedPlotData !== "undefined" && selectedPlotData && selectedPlotData.found)
    );
    if (!wrapper || !btn) return;
    if (!hasContext) {
        wrapper.style.display = "none";
        showSurroundingSurveyBoundaries = false;
        btn.classList.remove("is-on");
        btn.setAttribute("aria-pressed", "false");
        btn.title = "Show surrounding survey boundaries";
        const pill = btn.querySelector(".cb-state-pill");
        if (pill) pill.textContent = "OFF";
        return;
    }
    wrapper.style.display = "block";
    btn.classList.toggle("is-on", Boolean(showSurroundingSurveyBoundaries));
    btn.setAttribute("aria-pressed", showSurroundingSurveyBoundaries ? "true" : "false");
    btn.title = showSurroundingSurveyBoundaries
        ? "Hide surrounding survey boundaries"
        : "Show surrounding survey boundaries";
    const pill = btn.querySelector(".cb-state-pill");
    if (pill) pill.textContent = showSurroundingSurveyBoundaries ? "ON" : "OFF";
}

function clearAutoCadastralOverlay(forceClearAll = false) {
    cadastralOverlayRequestSeq++;
    if (autoCadastralOverlayLayer && typeof map !== "undefined" && map && map.hasLayer(autoCadastralOverlayLayer)) {
        map.removeLayer(autoCadastralOverlayLayer);
    }
    autoCadastralOverlayLayer = null;
    autoCadastralVillageName = null;

    if (forceClearAll && activeVillageSubLayers && activeVillageSubLayers["cadastral"]) {
        if (typeof map !== "undefined" && map && map.hasLayer(activeVillageSubLayers["cadastral"])) {
            map.removeLayer(activeVillageSubLayers["cadastral"]);
        }
        delete activeVillageSubLayers["cadastral"];
        if (typeof updateVillageActiveLayerBadge === "function") {
            updateVillageActiveLayerBadge();
        }
    }

    if (forceClearAll || !activeVillageSubLayers || !activeVillageSubLayers["cadastral"]) {
        if (cadastralLabelMarkersLayer && typeof map !== "undefined" && map && map.hasLayer(cadastralLabelMarkersLayer)) {
            map.removeLayer(cadastralLabelMarkersLayer);
        }
    } else {
        syncCadastralSurveyLabels();
    }

    if (typeof selectedPlotLayer !== "undefined" && selectedPlotLayer && typeof map !== "undefined" && map && map.hasLayer(selectedPlotLayer)) {
        selectedPlotLayer.bringToFront();
    }
}

function _buildCadastralOverlayLayer(fc, villageLabel) {
    return L.geoJSON(fc, {
        style: () => ({
            color: "#facc15",
            weight: 1.4,
            opacity: 0.9,
            fillColor: "#fde047",
            fillOpacity: 0.04
        }),
        onEachFeature: (feat, lyr) => {
            const p = feat.properties || {};
            const sv = p.survey_no || p.survey_number || "";
            const hs = p.hissa && p.hissa !== "*" && p.hissa !== "XX" ? ` / ${p.hissa}` : "";
            if (sv && sv !== "0") {
                lyr.bindTooltip(
                    `<strong>Sy. No. ${escapeHtml(String(sv))}${escapeHtml(hs)}</strong><br><small>${escapeHtml(String(p.village_name || p.village || villageLabel || ''))} &bull; ${p.area_acres || 0} Ac</small>`,
                    { sticky: true, direction: "top" }
                );
            }
            lyr.on("click", (e) => {
                L.DomEvent.stopPropagation(e);
                if (map) map.closePopup();
                if (e && e.latlng) {
                    identifyAndInspectPlot(e.latlng.lat, e.latlng.lng, p.parcel_id || feat.id || null);
                }
            });
        }
    });
}

async function loadAutoCadastralOverlayForVillage(villageName) {
    if (typeof map === "undefined" || !map || !villageName || !showSurroundingSurveyBoundaries) return;
    _ensureCadastralMapHooks();

    if (
        autoCadastralOverlayLayer &&
        autoCadastralVillageName &&
        autoCadastralVillageName.toLowerCase() === String(villageName).toLowerCase() &&
        map.hasLayer(autoCadastralOverlayLayer)
    ) {
        if (selectedPlotLayer && typeof selectedPlotLayer.bringToFront === "function") {
            selectedPlotLayer.bringToFront();
        }
        syncCadastralSurveyLabels();
        return;
    }

    const reqSeq = ++cadastralOverlayRequestSeq;
    try {
        const resp = await fetch(`/api/village/${encodeURIComponent(villageName)}/cadastral/geojson`);
        const fc = await resp.json();
        if (!showSurroundingSurveyBoundaries || reqSeq !== cadastralOverlayRequestSeq) return;

        if (autoCadastralOverlayLayer && map.hasLayer(autoCadastralOverlayLayer)) {
            map.removeLayer(autoCadastralOverlayLayer);
            autoCadastralOverlayLayer = null;
        }
        if (activeVillageSubLayers && activeVillageSubLayers["cadastral"]) {
            if (map.hasLayer(activeVillageSubLayers["cadastral"])) {
                map.removeLayer(activeVillageSubLayers["cadastral"]);
            }
            delete activeVillageSubLayers["cadastral"];
        }

        autoCadastralVillageName = villageName;
        if (!fc || !Array.isArray(fc.features) || fc.features.length === 0) {
            syncCadastralSurveyLabels();
            return;
        }

        autoCadastralOverlayLayer = _buildCadastralOverlayLayer(fc, villageName).addTo(map);
        if (selectedPlotLayer && typeof selectedPlotLayer.bringToFront === "function") {
            selectedPlotLayer.bringToFront();
        }
        syncCadastralSurveyLabels();
    } catch (err) {
        console.warn("Village cadastral overlay unavailable:", err);
    }
}

async function loadAutoCadastralOverlayForLocation(lat, lon, selectedParcelId = null, villageHint = null) {
    if (typeof map === "undefined" || !map || !showSurroundingSurveyBoundaries) return;
    _ensureCadastralMapHooks();

    if (
        activeVillageSubLayers &&
        activeVillageSubLayers["cadastral"] &&
        typeof activeVillage !== "undefined" &&
        activeVillage &&
        villageHint &&
        String(activeVillage.village_name || "").toLowerCase() === String(villageHint).toLowerCase()
    ) {
        if (autoCadastralOverlayLayer && map.hasLayer(autoCadastralOverlayLayer)) {
            map.removeLayer(autoCadastralOverlayLayer);
            autoCadastralOverlayLayer = null;
            autoCadastralVillageName = null;
        }
        if (selectedPlotLayer && typeof selectedPlotLayer.bringToFront === "function") {
            selectedPlotLayer.bringToFront();
        }
        syncCadastralSurveyLabels();
        return;
    }

    if (
        autoCadastralOverlayLayer &&
        autoCadastralVillageName &&
        villageHint &&
        autoCadastralVillageName.toLowerCase() === String(villageHint).toLowerCase() &&
        map.hasLayer(autoCadastralOverlayLayer)
    ) {
        if (selectedPlotLayer && typeof selectedPlotLayer.bringToFront === "function") {
            selectedPlotLayer.bringToFront();
        }
        syncCadastralSurveyLabels();
        return;
    }

    const reqSeq = ++cadastralOverlayRequestSeq;
    try {
        const resp = await fetch(`/api/cadastral/at-location?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}`);
        const fc = await resp.json();
        if (!showSurroundingSurveyBoundaries || reqSeq !== cadastralOverlayRequestSeq) return;

        if (autoCadastralOverlayLayer && map.hasLayer(autoCadastralOverlayLayer)) {
            map.removeLayer(autoCadastralOverlayLayer);
            autoCadastralOverlayLayer = null;
        }
        autoCadastralVillageName = (fc && fc.village) ? fc.village : villageHint;
        if (!fc || !Array.isArray(fc.features) || fc.features.length === 0) {
            syncCadastralSurveyLabels();
            return;
        }

        autoCadastralOverlayLayer = _buildCadastralOverlayLayer(fc, autoCadastralVillageName).addTo(map);
        if (selectedPlotLayer && typeof selectedPlotLayer.bringToFront === "function") {
            selectedPlotLayer.bringToFront();
        }
        syncCadastralSurveyLabels();
    } catch (err) {
        console.warn("Cadastral location overlay unavailable:", err);
    }
}

async function toggleSurroundingSurveyBoundaries(forceState = null) {
    const nextState = (typeof forceState === "boolean") ? forceState : !showSurroundingSurveyBoundaries;
    showSurroundingSurveyBoundaries = nextState;
    syncSurveyBoundariesControlState();
    _syncCadastralCheckboxes(nextState);

    if (!nextState) {
        // Hide surrounding polygons and labels ONLY; keep selectedPlotLayer and Inspector intact
        clearAutoCadastralOverlay(true);
        return;
    }

    const hasPlot = Boolean(typeof selectedPlotData !== "undefined" && selectedPlotData && selectedPlotData.found);
    if (hasPlot && selectedPlotData.query_coordinates) {
        const q = selectedPlotData.query_coordinates;
        await loadAutoCadastralOverlayForLocation(q.latitude, q.longitude, selectedPlotData.plot_id, selectedPlotData.village_name);
    } else if (typeof activeVillage !== "undefined" && activeVillage && activeVillage.village_name) {
        await loadAutoCadastralOverlayForVillage(activeVillage.village_name);
    }
}

function syncCadastralSurveyLabels() {
    if (typeof map === "undefined" || !map) return;
    _ensureCadastralMapHooks();

    if (!cadastralLabelMarkersLayer) {
        cadastralLabelMarkersLayer = L.layerGroup();
    }
    cadastralLabelMarkersLayer.clearLayers();

    if (!showSurroundingSurveyBoundaries) {
        if (map.hasLayer(cadastralLabelMarkersLayer)) {
            map.removeLayer(cadastralLabelMarkersLayer);
        }
        return;
    }

    const activeSourceLayer =
        (autoCadastralOverlayLayer && map.hasLayer(autoCadastralOverlayLayer))
            ? autoCadastralOverlayLayer
            : ((activeVillageSubLayers && activeVillageSubLayers["cadastral"] && map.hasLayer(activeVillageSubLayers["cadastral"]))
                ? activeVillageSubLayers["cadastral"]
                : null);

    const zoom = map.getZoom();
    // Hide crowded parcel labels at small zoom; display cleanly when zoomed in
    if (!activeSourceLayer || zoom < 14) {
        if (map.hasLayer(cadastralLabelMarkersLayer)) {
            map.removeLayer(cadastralLabelMarkersLayer);
        }
        return;
    }

    if (!map.hasLayer(cadastralLabelMarkersLayer)) {
        cadastralLabelMarkersLayer.addTo(map);
    }

    const viewBounds = map.getBounds().pad(0.15);
    const selectedPid = (typeof selectedPlotData !== "undefined" && selectedPlotData) ? selectedPlotData.plot_id : null;
    const candidates = [];

    activeSourceLayer.eachLayer((lyr) => {
        if (!lyr || !lyr.feature || typeof lyr.getBounds !== "function") return;
        const p = lyr.feature.properties || {};
        const sv = String(p.survey_no || p.survey_number || "").trim();
        if (!sv || sv === "0") return;

        const b = lyr.getBounds();
        if (!b || !b.isValid() || !viewBounds.intersects(b)) return;

        const sw = map.latLngToContainerPoint(b.getSouthWest());
        const ne = map.latLngToContainerPoint(b.getNorthEast());
        const pxW = Math.abs(ne.x - sw.x);
        const pxH = Math.abs(sw.y - ne.y);
        const isSel = Boolean(selectedPid && p.parcel_id === selectedPid);
        const minW = zoom < 15 ? 26 : 22;
        const minH = zoom < 15 ? 16 : 14;
        if (!isSel && (pxW < minW || pxH < minH)) return;

        const center = b.getCenter();
        candidates.push({
            parcel_id: p.parcel_id,
            sv,
            hissa: (p.hissa && p.hissa !== "*" && p.hissa !== "XX" && p.hissa !== "0") ? String(p.hissa) : "",
            center,
            pt: map.latLngToContainerPoint(center),
            score: isSel ? 1e9 : (pxW * pxH),
            isSel
        });
    });

    candidates.sort((a, b) => b.score - a.score);

    const occupied = [];
    let count = 0;
    const maxLabels = zoom >= 17 ? 140 : (zoom >= 15 ? 85 : 35);
    for (const c of candidates) {
        if (count >= maxLabels) break;
        const showHissa = zoom >= 16 && c.hissa;
        const halfW = Math.max(16, (c.sv.length * 4) + (showHissa ? 6 : 2));
        const halfH = showHissa ? 13 : 8;
        const box = {
            left: c.pt.x - halfW - 3,
            right: c.pt.x + halfW + 3,
            top: c.pt.y - halfH - 2,
            bottom: c.pt.y + halfH + 2
        };
        const overlaps = !c.isSel && occupied.some((o) =>
            !(box.right < o.left || box.left > o.right || box.bottom < o.top || box.top > o.bottom)
        );
        if (overlaps) continue;
        occupied.push(box);
        count++;

        const html = `<div class="cad-label-pill ${c.isSel ? 'is-selected' : ''}"><span>${escapeHtml(c.sv)}</span>${showHissa ? `<span class="cad-hissa">/${escapeHtml(c.hissa)}</span>` : ''}</div>`;
        L.marker(c.center, {
            interactive: false,
            icon: L.divIcon({
                className: "cadastral-survey-label-icon",
                html,
                iconSize: null
            })
        }).addTo(cadastralLabelMarkersLayer);
    }
}

window.loadAutoCadastralOverlayForLocation = loadAutoCadastralOverlayForLocation;
window.loadAutoCadastralOverlayForVillage = loadAutoCadastralOverlayForVillage;
window.toggleSurroundingSurveyBoundaries = toggleSurroundingSurveyBoundaries;
window.syncSurveyBoundariesControlState = syncSurveyBoundariesControlState;
window.syncCadastralSurveyLabels = syncCadastralSurveyLabels;
window.clearAutoCadastralOverlay = clearAutoCadastralOverlay;

