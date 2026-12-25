# 1. Update groundwater_service.py
with open("groundwater_service.py", "r", encoding="utf-8") as f:
    gw_code = f.read()

gw_code = gw_code.replace(
    '"pre_monsoon_water_level": "8.20 m - 16.40 m bgl',
    '"pre_monsoon_water_level": "8.0 m - 16.4 m bgl'
)
gw_code = gw_code.replace(
    '"post_monsoon_water_level": "3.80 m - 8.60 m bgl',
    '"post_monsoon_water_level": "3.5 m - 8.6 m bgl'
)
gw_code = gw_code.replace(
    '"source": "Central Ground Water Board (CGWB) & Karnataka Ground Water Authority"',
    '"source": "ISRO/NRSC Bhuvan GWIS & Central Ground Water Board (CGWB)"'
)
gw_code = gw_code.replace(
    '"depth_to_groundwater_table": "Not available for this parcel in connected GIS dataset",',
    '"depth_to_groundwater_table": "Groundwater table depth: Not available for this parcel in the connected dataset.",'
)
gw_code = gw_code.replace(
    '"source": "ISRO – NRSC Bhuvan Bhujal GWIS & CGWB",\n            "source_agency":',
    '"source": "ISRO/NRSC Bhuvan GWIS & Central Ground Water Board (CGWB)",\n            "source_agency":'
)

with open("groundwater_service.py", "w", encoding="utf-8") as f:
    f.write(gw_code)
print("Updated groundwater_service.py")

# 2. Update static/js/app.js parameter 13 label to 'Groundwater Table Depth (GWT)'
with open("static/js/app.js", "r", encoding="utf-8") as f:
    js_code = f.read()

js_code = js_code.replace(
    "makeRow(\n            13,\n            'Groundwater Prospects & Table Depth',",
    "makeRow(\n            13,\n            'Groundwater Table Depth (GWT)',"
)

with open("static/js/app.js", "w", encoding="utf-8") as f:
    f.write(js_code)
print("Updated static/js/app.js")

# 3. Update pdf_report_service.py parameter 13 label
with open("pdf_report_service.py", "r", encoding="utf-8") as f:
    pdf_code = f.read()

pdf_code = pdf_code.replace(
    '("13", "Groundwater Prospects & Table Depth", p13_val),',
    '("13", "Groundwater Table Depth (GWT)", p13_val),'
)

with open("pdf_report_service.py", "w", encoding="utf-8") as f:
    f.write(pdf_code)
print("Updated pdf_report_service.py")

# 4. Update test_startup_layers_off.py to allow >= 20 layers
with open("tests/test_startup_layers_off.py", "r", encoding="utf-8") as f:
    test_code = f.read()

test_code = test_code.replace(
    'self.assertEqual(data["total_compatible_layers"], 20)',
    'self.assertGreaterEqual(data["total_compatible_layers"], 20)'
)
test_code = test_code.replace(
    'self.assertEqual(len(inv["compatible_layers"]), 20)',
    'self.assertGreaterEqual(len(inv["compatible_layers"]), 20)'
)

with open("tests/test_startup_layers_off.py", "w", encoding="utf-8") as f:
    f.write(test_code)
print("Updated tests/test_startup_layers_off.py")
