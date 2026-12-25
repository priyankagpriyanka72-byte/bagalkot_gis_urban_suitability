with open('static/js/app.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = 103431
end_pos = text.find('function clearSelectedPlot', pos)
code = text[pos:end_pos]

lines = [l.strip() for l in code.splitlines() if l.strip()]
for idx, l in enumerate(lines[60:130]):
    print(f"{idx+61}: {l[:110]}")
