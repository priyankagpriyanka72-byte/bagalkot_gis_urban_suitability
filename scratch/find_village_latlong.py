with open("scratch/bhoomi_map_viewer.html", "r", encoding="utf-8") as f:
    text = f.read()

pos = text.find("function Fn_VillageOnLatLong")
if pos != -1:
    print(text[pos: pos + 1500])
else:
    print("Not found")

pos2 = text.find("function Fn_VillageOnCode")
if pos2 != -1:
    print("\n--- Fn_VillageOnCode ---")
    print(text[pos2: pos2 + 1500])
