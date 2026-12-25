with open("scratch/bhoomi_map_viewer.html", "r", encoding="utf-8") as f:
    text = f.read()

for fn in ["FnloadSelectedSurveyNoDataMap", "FnGetinfoViewer", "FnGetSurveyNoinfoViewer", "GetMutStatusfrmMap"]:
    pos = text.find(fn)
    if pos != -1:
        print(f"\n================ {fn} ================")
        print(text[max(0, pos - 100): min(len(text), pos + 1400)])
