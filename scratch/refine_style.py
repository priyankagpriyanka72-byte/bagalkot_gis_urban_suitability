css_path = r"C:\Users\VAISHNAVI\.gemini\antigravity\scratch\bagalkot_gis_urban_suitability\static\css\style.css"

with open(css_path, "r", encoding="utf-8") as f:
    css = f.read()

# Replace .map-quick-tools and measurement label prefix rules in style.css
old_tl_tools = """.map-top-left-toolbar {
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
    }"""

new_tl_tools = """/* Compact measurement button labels on mobile */
    .lbl-measure-prefix,
    .lbl-draw-prefix {
        display: none !important;
    }

    /* 3. Top-Left Floating Toolbar (Map Layers & My Location) */
    .map-top-left-toolbar {
        top: 10px;
        left: 10px;
        gap: 6px;
        z-index: 1010;
        display: flex;
        align-items: center;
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
        flex-shrink: 0;
    }

    /* 4. Top-Right Quick Tools Scrollable Floating Dock */
    .map-quick-tools {
        top: 10px;
        right: 10px;
        left: auto;
        gap: 5px;
        z-index: 1005;
        display: flex;
        align-items: center;
        max-width: calc(100vw - 110px);
        overflow-x: auto;
        overflow-y: hidden;
        -webkit-overflow-scrolling: touch;
        padding: 2px 4px;
        scrollbar-width: none;
    }
    .map-quick-tools::-webkit-scrollbar {
        display: none;
    }
    /* Hide duplicate My Location in quick tools on mobile */
    #btn-quick-my-location {
        display: none !important;
    }
    .tool-btn {
        width: 38px;
        height: 38px;
        min-width: 38px;
        min-height: 38px;
        font-size: 13.5px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }"""

norm_css = css.replace("\r\n", "\n")
norm_old = old_tl_tools.replace("\r\n", "\n")

if norm_old in norm_css:
    norm_css = norm_css.replace(norm_old, new_tl_tools)
    css = norm_css
    print("Updated top left toolbar and quick tools successfully")
else:
    print("Warning: old_tl_tools block not matched!")

with open(css_path, "w", encoding="utf-8") as f:
    f.write(css)

print("Saved updated style.css")
