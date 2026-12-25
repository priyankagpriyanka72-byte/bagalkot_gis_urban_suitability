import re

with open("scratch/bhoomi_maps_raw.html", "r", encoding="utf-8") as f:
    text = f.read()

forms = re.findall(r'<form[^>]*>(.*?)</form>', text, re.S)
print("Forms found:", len(forms))
for i, f in enumerate(forms):
    print(f"--- Form {i+1} ---")
    print(f[:400])

selects = re.findall(r'<select[^>]*id=["\']([^"\']+)["\']', text)
print("\nSelect dropdowns:", selects)

scripts_inline = re.findall(r'<script(?![^>]*src)[^>]*>(.*?)</script>', text, re.S)
print("\nInline scripts:", len(scripts_inline))
for i, s in enumerate(scripts_inline):
    print(f"\n--- Inline script {i+1} (len {len(s)}) ---")
    for line in s.splitlines():
        if any(w in line.lower() for w in ["url", "ajax", "fetch", "map", "district", "taluk", "village", "survey", "bhoomi", "kgis"]):
            print("  ", line.strip()[:140])
