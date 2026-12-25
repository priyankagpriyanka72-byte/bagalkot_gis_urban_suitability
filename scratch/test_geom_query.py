import shapefile
from pyproj import Transformer, CRS
from shapely.geometry import shape, Point

with open('data/geomorphology_map/GEOMORPHOLOGY.prj', 'r') as f:
    crs_poly = CRS.from_wkt(f.read().strip())

t_to_poly = Transformer.from_crs('EPSG:4326', crs_poly, always_xy=True)

test_coords = [
    ('Bagalkot Core', 16.1818, 75.6961),
    ('Navanagar', 16.1620, 75.6550),
    ('Vidyagiri', 16.1750, 75.6700),
    ('Muchakhandi', 16.1550, 75.7200),
    ('Gaddanakeri', 16.1950, 75.6350),
    ('Muranala', 16.1400, 75.6800)
]

sf = shapefile.Reader('data/geomorphology_map/GEOMORPHOLOGY.shp')
records = [r.as_dict() for r in sf.records()]
shapes = [shape(s.__geo_interface__) for s in sf.shapes()]

for name, lat, lon in test_coords:
    px, py = t_to_poly.transform(lon, lat)
    pt = Point(px, py)
    found = False
    for idx, (sh, rec) in enumerate(zip(shapes, records)):
        if sh.contains(pt) or sh.distance(pt) < 50.0:
            print(f"{name} ({lat}, {lon}) -> {rec['DXF_TEXT']} | {rec['GU_CODE']} | {rec['DISCR_L1']} | {rec['DISCR_L2']}")
            found = True
            break
    if not found:
        print(f"{name} ({lat}, {lon}) -> NOT FOUND")
