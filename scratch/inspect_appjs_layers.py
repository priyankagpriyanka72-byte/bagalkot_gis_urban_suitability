with open("static/js/app.js", "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if "basemapLayers" in line or "function renderLayerAccordion" in line or "function toggleLayer" in line or "function changeBasemap" in line:
        print(f"Line {i+1}: {line.strip()[:100]}")
