import json

with open("scratch/muchakhandi_bhoomi_survey.json", "r", encoding="utf-8") as f:
    data = json.load(f)

print("Total parcels in Muchakhandi:", len(data))
print("\nFirst parcel keys:", list(data[0].keys()))
print("First parcel data:", {k: v for k, v in data[0].items() if k != "PolyPointlist"})
print("First parcel points count:", len(data[0]["PolyPointlist"]))

# Collect all survey numbers in Muchakhandi
survey_nos = set()
for p in data:
    s = p.get("SurveyNo")
    if s:
        survey_nos.add(str(s))

print(f"\nUnique survey numbers count: {len(survey_nos)}")
print("Sample survey numbers:", sorted(list(survey_nos), key=lambda x: int(x) if x.isdigit() else 99999)[:20])
