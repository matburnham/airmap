"""Small GDAL/OGR <-> shapely helpers for building chart layers."""
from pathlib import Path

from osgeo import gdal, ogr, osr
from shapely import wkb
from shapely.geometry import box

gdal.UseExceptions()
ogr.UseExceptions()

GTYPE = {"Point": ogr.wkbMultiPoint, "Line": ogr.wkbMultiLineString,
         "Polygon": ogr.wkbMultiPolygon}
FTYPE = {str: ogr.OFTString, int: ogr.OFTInteger, float: ogr.OFTReal, bool: ogr.OFTInteger}


def read(path, layer, bbox=None, where=None, fields=None, sql=None):
    """Yield (attrs dict, shapely geometry) for features intersecting bbox (layer CRS)."""
    ds = ogr.Open(str(path))
    lyr = ds.ExecuteSQL(sql) if sql else ds.GetLayerByName(layer)
    if lyr is None:
        raise KeyError(f"{path}: no layer {layer}")
    if bbox and not sql:
        lyr.SetSpatialFilterRect(*bbox)
    if where and not sql:
        lyr.SetAttributeFilter(where)
    defn = lyr.GetLayerDefn()
    names = [defn.GetFieldDefn(i).GetName() for i in range(defn.GetFieldCount())]
    clip = box(*bbox) if bbox else None
    for f in lyr:
        g = f.GetGeometryRef()
        if g is None:
            continue
        geom = wkb.loads(bytes(g.ExportToIsoWkb()))
        if clip is not None:
            if not geom.intersects(clip):
                continue
        attrs = {n: f.GetField(n) for n in (fields or names)}
        yield attrs, geom
    if sql:
        ds.ReleaseResultSet(lyr)


def write(path, layer, kind, srs, rows, schema):
    """Write [(attrs, geom)] to a GeoPackage layer (multi-geometries), replacing it."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    drv = ogr.GetDriverByName("GPKG")
    ds = drv.Open(str(path), 1) if path.exists() else drv.CreateDataSource(str(path))
    if ds.GetLayerByName(layer) is not None:
        ds.DeleteLayer(layer)
    sr = osr.SpatialReference()
    if isinstance(srs, int):
        sr.ImportFromEPSG(srs)
    else:
        sr.SetFromUserInput(srs)
    sr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    lyr = ds.CreateLayer(layer, sr, GTYPE[kind], ["SPATIAL_INDEX=YES"])
    for name, typ in schema.items():
        lyr.CreateField(ogr.FieldDefn(name, FTYPE[typ]))
    defn = lyr.GetLayerDefn()
    lyr.StartTransaction()
    n = 0
    for attrs, geom in rows:
        if geom is None or geom.is_empty:
            continue
        g = ogr.CreateGeometryFromWkb(geom.wkb)
        g = ogr.ForceTo(g, GTYPE[kind])
        f = ogr.Feature(defn)
        for k, v in attrs.items():
            if k in schema and v is not None:
                f.SetField(k, int(v) if isinstance(v, bool) else v)
        f.SetGeometry(g)
        lyr.CreateFeature(f)
        n += 1
    lyr.CommitTransaction()
    ds = None
    return n
