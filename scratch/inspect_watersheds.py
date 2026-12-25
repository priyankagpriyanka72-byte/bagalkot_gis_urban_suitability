import shapefile

sf = shapefile.Reader("data/subwatersheds/WATERSHED_RAINFALL_2026.shp")
print("subwatersheds count:", len(sf.shapes()))
for rec in sf.records():
    print(dict(zip([f[0] for f in sf.fields[1:]], rec)))
