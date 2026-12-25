js_path = r"C:\Users\VAISHNAVI\.gemini\antigravity\scratch\bagalkot_gis_urban_suitability\static\js\app.js"

with open(js_path, "r", encoding="utf-8") as f:
    js = f.read()

# 1. Update openInspector in app.js
old_open_insp = """function openInspector() {
    const panel = document.getElementById("inspector-panel");
    if (!panel) return;
    panel.style.display = "flex";
    panel.classList.add("open");
    panel.classList.remove("collapsed");
    // On mobile, close sidebar if open
    if (window.innerWidth <= 768) {
        const sb = document.getElementById("sidebar");
        if (sb && !sb.classList.contains("collapsed")) {
            sb.classList.add("collapsed");
            document.body.classList.remove("sidebar-open");
        }
    }
    setTimeout(() => { if (typeof map !== 'undefined' && map) map.invalidateSize(); }, 300);
}"""

new_open_insp = """function openInspector() {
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
}"""

# 2. Update toggleVillageLayerPanel in app.js
old_vpanel = """function toggleVillageLayerPanel() {
    const vp = document.getElementById("village-layer-panel");
    if (!vp) return;
    if (vp.style.display === "none") {
        vp.style.display = "flex";
        vp.classList.remove("collapsed");
    } else {
        vp.style.display = "none";
    }
}"""

new_vpanel = """function toggleVillageLayerPanel() {
    const vp = document.getElementById("village-layer-panel");
    if (!vp) return;
    if (vp.style.display === "none") {
        vp.style.display = "flex";
        vp.classList.remove("collapsed");
        // On mobile, minimize inspector so it doesn't collide
        if (window.innerWidth <= 768) {
            const insp = document.getElementById("inspector-panel");
            if (insp && insp.classList.contains("open")) {
                insp.classList.add("collapsed");
            }
        }
    } else {
        vp.style.display = "none";
    }
    setTimeout(() => { if (typeof map !== 'undefined' && map) map.invalidateSize(); }, 300);
}"""

norm_js = js.replace("\r\n", "\n")
if old_open_insp in norm_js:
    norm_js = norm_js.replace(old_open_insp, new_open_insp)
    print("Updated openInspector successfully")
else:
    print("Warning: old_open_insp not found")

if old_vpanel in norm_js:
    norm_js = norm_js.replace(old_vpanel, new_vpanel)
    print("Updated toggleVillageLayerPanel successfully")
else:
    print("Warning: old_vpanel not found")

with open(js_path, "w", encoding="utf-8") as f:
    f.write(norm_js)

print("Saved app.js successfully!")
