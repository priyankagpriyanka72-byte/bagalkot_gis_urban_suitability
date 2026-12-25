with open("scratch/bhoomi_map_viewer.html", "r", encoding="utf-8") as f:
    txt = f.read()

for marker in ["function FnloadSelectedSurveyNoDataMap", "function FnOnSurveyGetSurnoc", "function GetMutStatusfrmMap"]:
    pos = txt.find(marker)
    print(f"=== {marker} ===")
    if pos != -1:
        print(txt[pos:pos+1500])
    else:
        print("NOT FOUND")
