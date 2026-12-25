import sys

with open("static/js/app.js", "r", encoding="utf-8") as f:
    content = f.read()

# Normalize to LF
norm_content = content.replace("\r\n", "\n")

old_bad = """                } else if (layerId === "groundwater_prospects" || layerId === "gw_prospects") {
            const res = await fetch("/api/layer/groundwater_prospects/geojson");
            if (!res.ok) throw new Error("Could not load groundwater prospects");
            fc = await res.json();
        } else if (layerId === "contour_589m" || layerId === "contour") {"""

new_good = """                } else if (layerId === "groundwater_prospects" || layerId === "gw_prospects") {
                    title = `Groundwater Prospect: ${p.prospect_category || p.category || 'Hydrogeological Zone'}`;
                    sub = `Potential: <strong>${p.potential || p.prospect_category || 'N/A'}</strong> &bull; Yield: <strong>${p.yield_range || p.estimated_yield_range_lpm || '50-120 LPM'}</strong><br>Unit: ${p.unit_name || p.unit_code || 'RGNDWM'} &bull; Recharge: ${p.recharge_structures || 'Check dams'}`;
                } else if (layerId === "contour_589m" || layerId === "contour") {"""

assert old_bad in norm_content, "Target old_bad not found in app.js!"
norm_content = norm_content.replace(old_bad, new_good, 1)

old_toggle = """        } else if (layerId === "flood_50yr") {
            url = `/api/flood/scenario/flood_50yr/geojson`;
        }"""

new_toggle = """        } else if (layerId === "flood_50yr") {
            url = `/api/flood/scenario/flood_50yr/geojson`;
        } else if (layerId === "groundwater_prospects" || layerId === "gw_prospects") {
            url = `/api/layer/groundwater_prospects/geojson`;
        }"""

assert old_toggle in norm_content, "Target old_toggle not found in app.js!"
norm_content = norm_content.replace(old_toggle, new_toggle, 1)

with open("static/js/app.js", "w", encoding="utf-8", newline="\r\n") as f:
    f.write(norm_content.replace("\n", "\r\n"))

print("SUCCESS: static/js/app.js patched cleanly and validated!")
