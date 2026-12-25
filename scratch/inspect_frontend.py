import os, sys, re

with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# Find layer manager or accordion or sidebar
print("--- HTML Layer Section ---")
for match in re.finditer(r'<div[^>]+id="([^"]*layer[^"]*)"', html, re.I):
    print("Layer element ID:", match.group(1))

with open("static/js/app.js", "r", encoding="utf-8") as f:
    js = f.read()

print("--- JS Layer / Basemap Functions ---")
funcs = re.findall(r'function\s+([a-zA-Z0-9_]*layer[a-zA-Z0-9_]*|[a-zA-Z0-9_]*basemap[a-zA-Z0-9_]*)\s*\(', js, re.I)
print("Matching functions:", set(funcs))
