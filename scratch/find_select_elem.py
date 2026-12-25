with open("scratch/bhoomi_map_viewer.html", "r", encoding="utf-8") as f:
    text = f.read()

pos = text.find('id="ddl_Village_M"')
if pos == -1:
    pos = text.find("id='ddl_Village_M'")
if pos != -1:
    print(text[max(0, pos - 200): min(len(text), pos + 300)])
else:
    print("Not found in bhoomi_map_viewer.html, checking bhoomi_maps_raw.html...")
    with open("scratch/bhoomi_maps_raw.html", "r", encoding="utf-8") as f2:
        t2 = f2.read()
        p2 = t2.find("ddl_Village_M")
        if p2 != -1:
            print(t2[max(0, p2 - 200): min(len(t2), p2 + 300)])
        else:
            print("Not found in raw either")
