with open("static/js/app.js", "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if "function openInspector(" in line or "function closeInspector(" in line:
        for j in range(i, min(i+25, len(lines))):
            print(f"{j+1}: {lines[j].strip()}")
