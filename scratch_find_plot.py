from village_service import VillageService
from gis_service import GISService
import shapefile
from shapely.geometry import shape
from pyproj import Transformer, CRS

vs = VillageService()
v_poly, _ = vs.get_village_polygon_utm('muchakhandi')
print('Muchakhandi polygon found:', v_poly is not None)

with shapefile.Reader('data/lulc_map/LULCMAP.shp') as sf:
    for i, sr in enumerate(sf.shapeRecords()):
        geom = shape(sr.shape.__geo_interface__)
        if abs(geom.area - 22704.03) < 100 or abs(geom.area / 4046.8564224 - 5.61) < 0.05:
            if v_poly and v_poly.intersects(geom):
                center = geom.centroid
                t = Transformer.from_crs(CRS.from_epsg(32643), CRS.from_epsg(4326), always_xy=True)
                lon, lat = t.transform(center.x, center.y)
                rec = sr.record.as_dict()
                print(f"Muchakhandi Plot: idx={i}, ObjID={rec.get('OBJECTID')}, Area={geom.area:.2f} m2 ({geom.area/4046.8564224:.2f} ac), lat={lat:.6f}, lon={lon:.6f}, Rec={rec}")
