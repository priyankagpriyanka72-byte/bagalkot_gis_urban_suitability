with open("scratch/bhoomi_map_viewer.html", "r", encoding="utf-8") as f:
    text = f.read()

pos = text.find("function FnStartsVlgSearch")
if pos != -1:
    print(text[pos: pos + 1500])
else:
    print("Not found")
