with open("static/js/app.js", "rb") as f:
    b = f.read()

target = b"        }).addTo(map);\r\n\r\n        selectedPlotLayer.bringToFront();"
replacement = b"        }).addTo(map);\r\n        window.selectedPlotLayer = selectedPlotLayer;\r\n\r\n        selectedPlotLayer.bringToFront();"
if target in b:
    b = b.replace(target, replacement, 1)
    with open("static/js/app.js", "wb") as f:
        f.write(b)
    print("REPLACED SUCCESSFULLY")
else:
    print("TARGET NOT FOUND")
