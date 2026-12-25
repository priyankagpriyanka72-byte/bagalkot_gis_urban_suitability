with open("scratch/bhoomi_map_viewer.html", "r", encoding="utf-8") as f:
    text = f.read()

for ep in ["/BhoomiMaps/Default/GetHobli", "/BhoomiMaps/Default/GetVillage", "/BhoomiMaps/Default/GetSurnoc", "/BhoomiMaps/Default/GetHissa"]:
    pos = text.find(ep)
    while pos != -1:
        print(f"=== {ep} ===")
        print(text[max(0, pos - 150): min(len(text), pos + 300)])
        pos = text.find(ep, pos + 30)
