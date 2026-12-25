with open("scratch/bhoomi_map_viewer.html", "r", encoding="utf-8") as f:
    text = f.read()

import re
matches = [m.start() for m in re.finditer(r"FnGetVlgSurveyBound\(", text)]
for idx in matches:
    print("-------------------------------------------------")
    print(text[max(0, idx - 400): min(len(text), idx + 300)])
