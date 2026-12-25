with open("templates/index.html", "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if "style.css" in line or "app.js" in line:
        print(f"Line {i+1}: {line.strip()}")
