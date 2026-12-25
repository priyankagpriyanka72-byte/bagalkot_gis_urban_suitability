with open("scratch/bhoomi_map_viewer.html", "r", encoding="utf-8") as f:
    text = f.read()

pos = text.find("function FnGetVlgSurveyBound()")
if pos != -1:
    print(text[pos: pos + 2500])
