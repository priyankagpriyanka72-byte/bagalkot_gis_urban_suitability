css_path = r"C:\Users\VAISHNAVI\.gemini\antigravity\scratch\bagalkot_gis_urban_suitability\static\css\style.css"

with open(css_path, "r", encoding="utf-8") as f:
    css = f.read()

norm_css = css.replace("\r\n", "\n")

# Replace vbar-center and z-indexes
old_vbar_center = """    .vbar-center {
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
    }"""

new_vbar_center = """    .vbar-center {
        display: flex;
        flex-direction: row;
        flex-wrap: wrap;
        gap: 6px;
        align-items: center;
        width: 100%;
    }
    .vbar-zones-toggles {
        display: flex;
        gap: 6px;
        overflow-x: auto;
        padding-bottom: 2px;
        -webkit-overflow-scrolling: touch;
        width: 100%;
        scrollbar-width: none;
    }
    .vbar-zones-toggles::-webkit-scrollbar {
        display: none;
    }
    .vbar-action-btn {
        height: 34px;
        min-height: 34px;
        font-size: 11px;
        padding: 0 10px;
        border-radius: 17px;
        flex: 1 1 auto;
        white-space: nowrap;
    }
    .vbar-layers-dropdown {
        flex: 1 1 auto;
    }
    .vbar-layers-trigger {
        height: 34px;
        min-height: 34px;
        padding: 0 10px;
        font-size: 11px;
        border-radius: 17px;
        width: 100%;
        justify-content: center;
    }"""

if old_vbar_center in norm_css:
    norm_css = norm_css.replace(old_vbar_center, new_vbar_center)
    print("Updated vbar-center layout in CSS successfully")
else:
    print("Warning: old_vbar_center not found in CSS")

# Ensure inspector z-index is 1300
old_insp_z = "z-index: 1200 !important;"
new_insp_z = "z-index: 1300 !important;"
norm_css = norm_css.replace(old_insp_z, new_insp_z)

with open(css_path, "w", encoding="utf-8") as f:
    f.write(norm_css)

print("Saved style.css successfully")
