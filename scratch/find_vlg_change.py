with open("scratch/bhoomi_map_viewer.html", "r", encoding="utf-8") as f:
    text = f.read()

pos = text.find("ddl_Village_M")
while pos != -1:
    print("---------------------------------")
    print(text[max(0, pos - 100): min(len(text), pos + 400)])
    pos = text.find("ddl_Village_M", pos + 30)
