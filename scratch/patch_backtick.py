app_js_path = r"C:\Users\VAISHNAVI\.gemini\antigravity\scratch\bagalkot_gis_urban_suitability\static\js\app.js"
with open(app_js_path, "r", encoding="utf-8") as f:
    text = f.read()

# Replace the unclosed part
bad = "        </div>\n    ;\n}\n\nfunction clearSelectedPlot"
good = "        </div>\n    `;\n}\n\nfunction clearSelectedPlot"

if bad in text:
    text = text.replace(bad, good, 1)
    print("Replaced successfully!")
else:
    print("Could not find 'bad' string!")
    # Let's inspect around clearSelectedPlot
    idx = text.find("function clearSelectedPlot")
    print("Surrounding:", repr(text[idx-40:idx+40]))

with open(app_js_path, "w", encoding="utf-8") as f:
    f.write(text)
