import shapefile

sf = shapefile.Reader("data/geomorphology_map/GEOMORPHOLOGY.shp")
print("geomorphology count:", len(sf.shapes()))
classes = set()
for rec in sf.records():
    d = dict(zip([f[0] for f in sf.fields[1:]], rec))
    classes.add((d.get('DISCR_L1'), d.get('DISCR_L2'), d.get('GU_CODE')))

print("Geomorphology classes:")
for c in sorted(classes):
    print(" ", c)
