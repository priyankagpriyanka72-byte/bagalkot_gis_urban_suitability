with open("scratch/bhoomi_map_viewer.html", "r", encoding="utf-8") as f:
    text = f.read()

import re

# find all occurrences of FnVlgSurveyNoData
matches = [m.start() for m in re.finditer("FnVlgSurveyNoData", text)]
for idx in matches:
    print("-------------------------------------------------")
    print(text[max(0, idx - 500): min(len(text), idx + 500)])
