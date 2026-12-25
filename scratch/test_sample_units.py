import shapefile
from pyproj import Transformer, CRS
from shapely.geometry import shape, Point

with open('data/geomorphology_map/GEOMORPHOLOGY.prj', 'r') as f:
    crs_poly = CRS.from_wkt(f.read().strip())

t_from_poly = Transformer.from_crs(crs_poly, 'EPSG:4326', always_xy=True)

sf = shapefile.Reader('data/geomorphology_map/GEOMORPHOLOGY.shp')
records = [r.as_dict() for r in sf.records()]
shapes = [shape(s.__geo_interface__) for s in sf.shapes()]

print("Sample centers of different units:")
seen = set()
for sh, rec in zip(shapes, records):
    dxf = rec['DXF_TEXT']
    if dxf not in seen:
        seen.add(dxf)
        c = sh.centroid
        lon, lat = t_from_poly.transform(c.x, c.y)
        print(f"Unit: {dxf:10s} ({rec['GU_CODE']}) | {rec['DISCR_L2'][:40]} | Lat: {lat:.4f}, Lon: {lon:.4f}")
