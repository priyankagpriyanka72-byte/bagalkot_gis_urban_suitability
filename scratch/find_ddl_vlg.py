with open("scratch/bhoomi_map_viewer.html", "r", encoding="utf-8") as f:
    text = f.read()

pos = text.find("ddl_Village_M")
while pos != -1:
    line_start = text.rfind("\n", 0, pos)
    line_end = text.find("\n", pos)
    print("LINE:", text[line_start:line_end].strip()[:150])
    pos = text.find("ddl_Village_M", pos + 30)
