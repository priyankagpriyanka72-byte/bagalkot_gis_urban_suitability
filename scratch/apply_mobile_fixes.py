import os
import re

css_path = r"C:\Users\VAISHNAVI\.gemini\antigravity\scratch\bagalkot_gis_urban_suitability\static\css\style.css"
js_path = r"C:\Users\VAISHNAVI\.gemini\antigravity\scratch\bagalkot_gis_urban_suitability\static\js\app.js"

with open(css_path, "r", encoding="utf-8") as f:
    css = f.read()

# 1. Fix .app-header.collapsed to display: none !important
if ".app-header.collapsed {" in css:
    old_header_collapsed = """.app-header.collapsed {
    transform: translateY(-100%);
    pointer-events: none;
    box-shadow: none;
}"""
    new_header_collapsed = """.app-header.collapsed {
    transform: translateY(-100%);
    pointer-events: none;
    box-shadow: none;
    display: none !important;
}"""
    css = css.replace(old_header_collapsed, new_header_collapsed)

# 2. Add Mobile Backdrop and Bottom Sheet Handle Bar CSS if not present
extra_components = """
/* ==========================================================================
   Mobile Off-Canvas Backdrop & Bottom Sheet Handle Bar
   ========================================================================== */
.sidebar-backdrop {
    display: none;
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: rgba(15, 23, 42, 0.5);
    backdrop-filter: blur(4px);
    -webkit-backdrop-filter: blur(4px);
    z-index: 1999;
    opacity: 0;
    transition: opacity 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    pointer-events: none;
}

body.sidebar-open .sidebar-backdrop {
    display: block;
    opacity: 1;
    pointer-events: auto;
}

.bottom-sheet-handle-bar {
    display: none;
    width: 44px;
    height: 4.5px;
    border-radius: 3px;
    background: #cbd5e1;
    margin: 8px auto 4px auto;
    cursor: grab;
    flex-shrink: 0;
}
"""

if ".sidebar-backdrop" not in css:
    # Append after .sidebar block
    css = css.replace("/* Main Workspace (Full Viewport) */", extra_components + "\n/* Main Workspace (Full Viewport) */")

# 3. Replace the media query block around lines 4380-4485
# Find start of @media (max-width: 768px) { ... } before Apple Liquid Glass
target_start = "@media (max-width: 768px) {\n    .map-top-left-toolbar {"
if target_start not in css:
    target_start = "@media (max-width: 768px) {\r\n    .map-top-left-toolbar {"

target_end = "/* ========================================================\n   Apple Liquid Glass: Mobile Touch & Accessibility"
if target_end not in css:
    target_end = "/* ========================================================\r\n   Apple Liquid Glass: Mobile Touch & Accessibility"

idx_start = css.find(target_start)
idx_end = css.find(target_end)

if idx_start != -1 and idx_end != -1:
    print(f"Found responsive block from {idx_start} to {idx_end}")
    
    new_responsive_block = """/* ==========================================================================
   BAGALKOT GIS PORTAL - ENHANCED MOBILE RESPONSIVE ENGINE (320px - 768px)
   ========================================================================== */
@media (max-width: 768px) {
    /* 1. Header Responsive Overrides */
    .app-header:not(.collapsed) {
        height: auto !important;
        max-height: 85vh;
        overflow-y: auto;
        -webkit-overflow-scrolling: touch;
        flex-direction: column;
        align-items: stretch;
        padding: 14px 16px;
        z-index: 2500;
    }
    .app-header .header-left {
        width: 100%;
        margin-bottom: 12px;
    }
    .app-header .header-right {
        width: 100%;
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
    }
    .app-header .header-right .nav-btn {
        flex: 1 1 calc(50% - 6px);
        justify-content: center;
        padding: 8px 10px;
        font-size: 11.5px;
        min-height: 40px;
    }

    /* 2. Sidebar Off-Canvas Slide-Out Drawer */
    .sidebar {
        position: fixed !important;
        top: 0 !important;
        left: 0 !important;
        bottom: 0 !important;
        width: min(340px, 86vw) !important;
        max-width: 86vw !important;
        height: 100% !important;
        z-index: 2000 !important;
        box-shadow: 4px 0 32px rgba(0, 0, 0, 0.35) !important;
        transform: translateX(0);
        transition: transform 0.35s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }
    .sidebar.collapsed {
        transform: translateX(-100%) !important;
        pointer-events: none !important;
        box-shadow: none !important;
    }
    .sidebar-header {
        padding: 12px 16px;
    }
    .sidebar-header .icon-btn {
        width: 40px;
        height: 40px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 18px;
        border-radius: 8px;
    }
    .sidebar .search-box {
        padding: 10px 14px;
    }
    .sidebar .search-input-wrapper {
        height: 42px;
    }
    .sidebar .village-dropdown-select {
        height: 42px;
    }

    /* 3. Top-Left Floating Toolbar (Map Layers & My Location) */
    .map-top-left-toolbar {
        top: 10px;
        left: 10px;
        gap: 8px;
        z-index: 1000;
    }
    .map-floating-layers-btn,
    .my-location-btn {
        height: 40px;
        min-height: 40px;
        padding: 0 12px;
        font-size: 12px;
        border-radius: 20px;
        display: inline-flex;
        align-items: center;
        gap: 6px;
    }

    /* 4. Top-Right Quick Tools */
    .map-quick-tools {
        top: 10px;
        right: 10px;
        gap: 6px;
        z-index: 1000;
        display: flex;
        align-items: center;
    }
    /* Hide duplicate My Location in quick tools on mobile */
    #btn-quick-my-location {
        display: none !important;
    }
    .tool-btn {
        width: 40px;
        height: 40px;
        min-width: 40px;
        min-height: 40px;
        font-size: 14px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
    }

    /* 5. Top Map GIS Search Bar */
    .map-search-container {
        top: 58px;
        width: calc(100% - 20px);
        left: 10px;
        right: 10px;
        transform: none;
        max-width: none;
        z-index: 1000;
        padding: 0;
    }
    .map-search-bar {
        height: 44px;
        padding: 4px 6px 4px 14px;
        border-radius: 22px;
    }
    .map-search-input {
        font-size: 13.5px;
    }
    .map-search-input::placeholder {
        font-size: 12px;
    }
    .map-search-submit-btn {
        height: 36px;
        padding: 0 12px;
        font-size: 12px;
        font-weight: 600;
        border-radius: 18px;
    }
    .map-search-autocomplete {
        top: 48px;
        max-height: 220px;
        border-radius: 14px;
        z-index: 1002;
    }

    /* 6. Active Village Toolbar */
    .village-active-toolbar {
        top: 110px;
        left: 10px;
        right: 10px;
        transform: none;
        width: calc(100% - 20px);
        max-width: none;
        flex-direction: column;
        align-items: stretch;
        padding: 8px 12px;
        gap: 8px;
        border-radius: 14px;
        z-index: 999;
    }
    .vbar-left {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
        width: 100%;
    }
    .vbar-center {
        display: flex;
        flex-direction: column;
        gap: 6px;
        width: 100%;
    }
    .vbar-zones-toggles {
        display: flex;
        gap: 6px;
        overflow-x: auto;
        padding-bottom: 2px;
        -webkit-overflow-scrolling: touch;
        width: 100%;
    }
    .vbar-action-btn {
        height: 36px;
        min-height: 36px;
        font-size: 11px;
        padding: 0 10px;
        border-radius: 18px;
    }

    /* 7. Bottom Sheet Drag Handle */
    .bottom-sheet-handle-bar {
        display: block !important;
    }

    /* 8. Feature & Site Inspector as Bottom Sheet */
    .inspector-panel {
        position: fixed !important;
        top: auto !important;
        bottom: 0 !important;
        left: 0 !important;
        right: 0 !important;
        width: 100% !important;
        max-width: 100% !important;
        max-height: 58vh !important;
        border-radius: 20px 20px 0 0 !important;
        border: 1px solid rgba(203, 213, 225, 0.85) !important;
        border-bottom: none !important;
        box-shadow: 0 -10px 32px rgba(15, 23, 42, 0.22) !important;
        z-index: 1200 !important;
        background: #ffffff !important;
        backdrop-filter: blur(20px) !important;
        -webkit-backdrop-filter: blur(20px) !important;
        display: none;
        flex-direction: column;
        transition: max-height 0.3s cubic-bezier(0.16, 1, 0.3, 1), transform 0.3s ease !important;
    }
    .inspector-panel.open {
        display: flex !important;
    }
    /* Peek / Minimized Mode */
    .inspector-panel.collapsed {
        max-height: 54px !important;
        overflow: hidden !important;
    }
    .inspector-panel.collapsed .inspector-content,
    .inspector-panel.collapsed .inspector-footer {
        display: none !important;
    }
    /* Expanded Mode */
    .inspector-panel.expanded {
        max-height: 86vh !important;
    }
    .inspector-header {
        padding: 6px 14px 8px 14px;
        flex-shrink: 0;
    }
    .inspector-header h3 {
        font-size: 13px;
    }
    .inspector-header-actions button {
        min-width: 34px;
        min-height: 34px;
    }
    .inspector-content {
        padding: 10px 14px;
        overflow-y: auto;
        -webkit-overflow-scrolling: touch;
        flex: 1 1 auto;
        overscroll-behavior: contain;
    }
    .inspector-footer {
        padding: 10px 14px;
        flex-shrink: 0;
        background: #f8fafc;
        border-top: 1px solid #e2e8f0;
    }
    .btn-download-inspector-pdf {
        min-height: 42px;
        font-size: 13px;
        font-weight: 600;
        border-radius: 12px;
    }

    /* 9. Selected Village Map Layers Panel as Bottom Sheet */
    .village-layer-panel {
        position: fixed !important;
        top: auto !important;
        bottom: 0 !important;
        left: 0 !important;
        right: 0 !important;
        width: 100% !important;
        max-width: 100% !important;
        max-height: 60vh !important;
        border-radius: 20px 20px 0 0 !important;
        border: 1px solid rgba(203, 213, 225, 0.85) !important;
        border-bottom: none !important;
        box-shadow: 0 -10px 32px rgba(15, 23, 42, 0.22) !important;
        z-index: 1250 !important;
        background: #ffffff !important;
        backdrop-filter: blur(20px) !important;
        margin: 0 !important;
        display: none;
        flex-direction: column;
    }
    .village-layer-panel.collapsed {
        max-height: 54px !important;
        overflow: hidden !important;
    }
    .village-layer-panel.collapsed .vpanel-content {
        display: none !important;
    }
    .vpanel-header {
        padding: 6px 14px 8px 14px;
    }
    .vpanel-btn-icon {
        min-width: 34px;
        min-height: 34px;
    }
    .vpanel-content {
        padding: 10px 14px;
        overflow-y: auto;
        -webkit-overflow-scrolling: touch;
        max-height: calc(60vh - 54px);
    }

    /* 10. Bottom-Center Floating Toolbar (Length, Area, Polygon) */
    .map-bottom-center-toolbar {
        bottom: 16px;
        left: 50%;
        transform: translateX(-50%);
        z-index: 1040;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 6px;
        padding: 6px 10px;
        border-radius: 26px;
        max-width: calc(100vw - 24px);
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.22);
    }
    .map-bottom-center-toolbar .tool-btn-map {
        height: 38px;
        min-height: 38px;
        padding: 0 12px;
        font-size: 11.5px;
        font-weight: 600;
        border-radius: 19px;
        display: inline-flex;
        align-items: center;
        gap: 6px;
    }

    /* 11. Floating Legend Button - Positioned safely above bottom toolbar */
    .map-floating-legend-btn {
        bottom: 68px;
        right: 12px;
        height: 38px;
        min-height: 38px;
        padding: 0 12px;
        border-radius: 19px;
        font-size: 12px;
        z-index: 1030;
    }
    .urban-zones-floating-legend {
        bottom: 112px;
        right: 12px;
        width: min(230px, calc(100vw - 32px));
        z-index: 1035;
    }

    /* 12. Leaflet Zoom Control - Vertically Centered on Right */
    .leaflet-top.leaflet-right {
        top: 50% !important;
        transform: translateY(-50%) !important;
        right: 12px !important;
        z-index: 950 !important;
    }
    .leaflet-control-zoom {
        gap: 8px !important;
    }
    .leaflet-bar a,
    .leaflet-control-zoom a {
        width: 38px !important;
        height: 38px !important;
        line-height: 38px !important;
        font-size: 16px !important;
        border-radius: 10px !important;
    }

    /* 13. Map Scale Bar - Clean bottom left */
    .leaflet-bottom.leaflet-left {
        bottom: 2px !important;
        left: 6px !important;
        z-index: 800 !important;
    }
    .leaflet-control-scale {
        margin: 0 !important;
        font-size: 9px !important;
        line-height: 1.1 !important;
    }

    /* 14. Hide Coordinates HUD on mobile to prevent bottom map obstruction */
    .map-coords-hud {
        display: none !important;
    }
}

/* ==========================================================================
   Narrow Mobile Viewports (<= 520px)
   ========================================================================== */
@media (max-width: 520px) {
    .map-top-left-toolbar {
        gap: 6px;
    }
    .map-floating-layers-btn span,
    .my-location-btn span {
        display: none;
    }
    .map-floating-layers-btn,
    .my-location-btn {
        width: 40px;
        height: 40px;
        padding: 0;
        justify-content: center;
        border-radius: 50%;
    }
    .map-search-submit-btn span {
        display: none;
    }
    .map-search-submit-btn {
        width: 36px;
        padding: 0;
        justify-content: center;
    }
}

/* ==========================================================================
   Compact Phone Viewports (<= 480px)
   ========================================================================== */
@media (max-width: 480px) {
    .map-bottom-center-toolbar .tool-btn-map {
        padding: 0 9px;
        font-size: 11px;
    }
    .map-bottom-center-toolbar .tool-btn-map span {
        font-size: 10.5px;
    }
}

/* ==========================================================================
   Small Mobile Viewports (<= 375px like iPhone SE)
   ========================================================================== */
@media (max-width: 375px) {
    .map-bottom-center-toolbar {
        padding: 4px 6px;
        gap: 4px;
    }
    .map-bottom-center-toolbar .tool-btn-map {
        padding: 0 7px;
        font-size: 10px;
    }
    .map-bottom-center-toolbar .tool-btn-map i {
        font-size: 11px;
    }
}
\n"""
    css = css[:idx_start] + new_responsive_block + css[idx_end:]

# 4. Master Plot Table and Engineering Tables Responsive Card Styling
table_responsive_css = """
/* ==========================================================================
   Mobile-Responsive Engineering Tables & Property Records (<= 640px)
   ========================================================================== */
.plot-master-table {
    table-layout: fixed;
    width: 100%;
}
.plot-master-table th {
    width: 38%;
    word-break: break-word;
}
.plot-master-table td {
    width: 62%;
    word-break: break-word;
    overflow-wrap: anywhere;
}

@media (max-width: 640px) {
    .plot-inspector-main-card {
        padding: 10px 12px;
    }
    .plot-card-title {
        font-size: 15px;
    }
    .plot-master-table th {
        font-size: 11px;
        padding: 6px 8px;
    }
    .plot-master-table td {
        font-size: 11px;
        padding: 6px 8px;
    }

    /* Responsive Engineering Parameter Cards - Zero Horizontal Scrolling */
    .eng-table-wrapper {
        border: none;
        background: transparent;
        box-shadow: none;
        overflow-x: visible;
        margin: 4px 0 8px 0;
    }

    .eng-table {
        min-width: 100% !important;
        width: 100% !important;
        display: block !important;
        border-collapse: separate;
        border-spacing: 0 8px;
    }

    .eng-table thead {
        display: none !important;
    }

    .eng-table tbody {
        display: flex !important;
        flex-direction: column !important;
        gap: 8px !important;
    }

    .eng-table tr {
        display: flex !important;
        flex-direction: column !important;
        padding: 10px 12px !important;
        background: #ffffff !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 8px !important;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04) !important;
        gap: 5px !important;
    }

    .eng-table tr:hover {
        background: #ffffff !important;
    }

    .eng-table td {
        padding: 0 !important;
        border: none !important;
        width: 100% !important;
    }

    .eng-table td.col-param {
        font-size: 11.5px !important;
        font-weight: 700 !important;
        color: #0f172a !important;
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
    }

    .eng-table td.col-val {
        font-size: 11.5px !important;
        font-weight: 600 !important;
        color: #1e3a8a !important;
        line-height: 1.45 !important;
        word-break: break-word !important;
        overflow-wrap: anywhere !important;
    }

    .eng-table td.col-unit {
        display: inline-block !important;
        width: auto !important;
    }

    .eng-table td.col-status {
        display: inline-block !important;
        width: auto !important;
    }

    .eng-table td.col-source {
        font-size: 10px !important;
        color: #64748b !important;
        border-top: 1px dashed #f1f5f9 !important;
        padding-top: 4px !important;
        margin-top: 2px !important;
    }

    .bhoomi-7section-card {
        border-radius: 10px;
    }
    .bhoomi-7section-header {
        padding: 10px 12px;
    }
    .bhoomi-7section-title {
        font-size: 12px;
    }
    .inspector-accordion-header {
        padding: 9px 12px;
    }
    .accordion-title-group {
        font-size: 12px;
    }
    .inspector-accordion-body {
        padding: 10px 12px;
    }
}
"""

if "Mobile-Responsive Engineering Tables & Property Records" not in css:
    css += "\n" + table_responsive_css

with open(css_path, "w", encoding="utf-8") as f:
    f.write(css)

print("Updated style.css successfully!")
