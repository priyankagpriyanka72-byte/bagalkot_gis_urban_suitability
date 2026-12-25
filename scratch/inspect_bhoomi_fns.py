import re

with open("scratch/bhoomi_map_viewer.html", "r", encoding="utf-8") as f:
    text = f.read()

# Search for the function definitions
for fn_name in ["GetVlgSurveyBoundaryonLGD", "FnVlgSurveyNoData", "FnGetVillageHisaaBoundary", "GetDistrict", "GetTaluk", "GetHobli", "GetVillage"]:
    pos = text.find(fn_name)
    if pos != -1:
        start = max(0, pos - 200)
        end = min(len(text), pos + 1000)
        print(f"\n==================== {fn_name} ====================")
        print(text[start:end])
