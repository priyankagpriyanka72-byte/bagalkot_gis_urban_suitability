with open("static/js/app.js", "r", encoding="utf-8") as f:
    text = f.read()

target = "async function toggleVillageMapLayer(layerId, isChecked, suppressLoading = false) {\n\n    if (!activeVillage) return;"

replacement = """async function toggleVillageMapLayer(layerId, isChecked, suppressLoading = false) {
    if (!activeVillage) {
        if (typeof allVillages !== "undefined" && allVillages && allVillages.length > 0) {
            activeVillage = allVillages[0];
        } else if (layerId !== "groundwater_prospects" && layerId !== "gw_prospects" && !layerId.startsWith("util_") && !layerId.startsWith("flood_")) {
            return;
        }
    }"""

norm_text = text.replace("\r\n", "\n")
assert target in norm_text, "Target toggleVillageMapLayer not found!"
norm_text = norm_text.replace(target, replacement, 1)

with open("static/js/app.js", "w", encoding="utf-8", newline="\r\n") as f:
    f.write(norm_text.replace("\n", "\r\n"))

print("Updated toggleVillageMapLayer fallback successfully!")
