import shapefile, json

sf = shapefile.Reader("data/study_area_villages/STUDY_AREA_VILLAGES.shp")
print("study_area_villages count:", len(sf.shapes()))
for rec in sf.records()[:5]:
    print(dict(zip([f[0] for f in sf.fields[1:]], rec)))

sf2 = shapefile.Reader("data/bagalkot_villages/VILLAGE_MAP_BGK_GHAT_F1.shp")
print("bagalkot_villages count:", len(sf2.shapes()))
for rec in sf2.records()[:5]:
    print(dict(zip([f[0] for f in sf2.fields[1:]], rec)))
