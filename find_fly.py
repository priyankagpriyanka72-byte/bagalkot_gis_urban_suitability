with open("static/js/app.js", "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if "flyToLocation" in line:
        print(f"Line {i+1}: {line.strip()}")
