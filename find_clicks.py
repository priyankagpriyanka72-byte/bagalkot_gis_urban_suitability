with open("static/js/app.js", "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    l = line.strip()
    if 'map.on("click"' in l or "map.on('click'" in l or 'map.on("dblclick"' in l or 'on("click"' in l or "on('click'" in l:
        print(f"{i+1}: {l[:120]}")
