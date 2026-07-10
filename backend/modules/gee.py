import json
import os

import ee

from config import CLOUD_PCT_THRESHOLD


def _is_geojson(path):
    return (path.endswith('.json') or path.endswith('.geojson')) and os.path.exists(path)


def _read_geojson_features(path):
    with open(path) as f:
        data = json.load(f)
    return data['features'] if data['type'] == 'FeatureCollection' else [data]


def get_lote(geo_path: str,) -> tuple[bool, str | ee.Geometry]:
    if  not _is_geojson(geo_path):
        return  False, f"File not found or unsupported file format: '{geo_path}'"

    features = _read_geojson_features(geo_path)

    if len(features) == 1:
        return True, ee.Geometry(features[0]['geometry'])

    polygons = []
    for feat in features:
        geo = feat['geometry']
        if geo['type'] == 'Polygon':
            polygons.append(geo['coordinates'])
        elif geo['type'] == 'MultiPolygon':
            polygons.extend(geo['coordinates'])
    return True, ee.Geometry.MultiPolygon(polygons)


def get_lote_geojson(geo_path: str) -> tuple[bool, str | dict]:

    if not _is_geojson(geo_path):
        return False, f"File not found or unsupported format: '{geo_path}'"

    features = _read_geojson_features(geo_path)

    if len(features) == 1:
        return True, features[0]

    return True, {'type': 'FeatureCollection', 'features': features}



def get_collection(lote: ee.Geometry, date_start: str, date_end: str,
                   cloud_pct=CLOUD_PCT_THRESHOLD) -> ee.ImageCollection:

    return (
        ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
        .filterBounds(lote)
        .filterDate(date_start, date_end)
        .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', cloud_pct))
    )


def add_ndvi(img: ee.Image) -> ee.Image:
    ndvi = img.normalizedDifference(['B8', 'B4']).rename('NDVI')
    return img.addBands(ndvi)

def get_ndvi(img: ee.Image):
    return img.select('NDVI')

def mask_clouds(image):
    scl = image.select('SCL')
    return image.updateMask(
        scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10))
    )
