with open("static/js/app.js", "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if "function renderPlotInspectorCard(" in line:
        print(f"Line {i+1}: {line.strip()}")
        for j in range(i, min(i+80, len(lines))):
            print(f"{j+1}: {lines[j].strip()}")
        break
