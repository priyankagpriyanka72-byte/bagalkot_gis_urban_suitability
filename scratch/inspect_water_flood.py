import shapefile

sf1 = shapefile.Reader("data/waterbody_proximity/WATERBODY_PROXIMITY_MAP.shp")
print("waterbody_proximity count:", len(sf1.shapes()))
for rec in sf1.records():
    print(dict(zip([f[0] for f in sf1.fields[1:]], rec)))

sf2 = shapefile.Reader("data/flood_risk_map/FLOOD_MAP.shp")
print("flood_risk_map count:", len(sf2.shapes()))
for rec in sf2.records():
    print(dict(zip([f[0] for f in sf2.fields[1:]], rec)))
