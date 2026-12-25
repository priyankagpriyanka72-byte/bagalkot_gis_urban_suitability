with open("static/js/app.js", "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    l = line.strip()
    if any(k in l for k in ["bindPopup", "openPopup", "L.popup", "openPlotPopup", "Bagalkot", "inspectFeature"]):
        if any(k in l for k in ["bindPopup", "L.popup", "openPlotPopup", "openPopup", "popup"]):
            print(f"{i+1}: {l[:120]}")
