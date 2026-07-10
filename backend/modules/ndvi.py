from audioop import add
import json
import os

import ee

from .auth import gee_initialize
from config import OUTPUT_DIR, VIS_NDVI
from .gee import get_lote, get_lote_geojson, get_collection, get_ndvi, mask_clouds, get_ndvi, add_ndvi


def ndvi_timeline(geo_path: str, date_start: str, date_end: str) -> tuple[bool, dict | str]:
    success, lote = get_lote(geo_path)
    
    if not success:
        return False, lote
    
    col_masked   = get_collection(lote, date_start, date_end).map(mask_clouds)
    
    n           = col_masked.size().getInfo()
    images_list = col_masked.toList(n)

    layers     = []
    seen_dates = set()

    for i in range(n):
        img      = ee.Image(images_list.get(i))
        date_str = img.date().format('YYYY-MM-dd').getInfo()
        
        if date_str in seen_dates:
            continue
        seen_dates.add(date_str)

        img_ndvi     = add_ndvi(img)
        ndvi         = get_ndvi(img_ndvi)
        
        map_id   = ndvi.clip(lote).getMapId(VIS_NDVI)
        tile_url = map_id['tile_fetcher'].url_format
        layers.append({'date': date_str, 'url': tile_url})

    layers.sort(key=lambda x: x['date'])

    centroid     = lote.centroid(maxError=1).coordinates().getInfo()
    lon_c, lat_c = centroid[0], centroid[1]

    return True, {
        'centroid':     [lat_c, lon_c],
        'dates':        [l['date'] for l in layers],
        'tile_urls':    [l['url']  for l in layers],
        'lote_geojson': get_lote_geojson(geo_path)[1]
    }
    

def run(geo_path: str, date_start: str, date_end: str):
    gee_initialize()
    success, result = ndvi_timeline(geo_path, date_start, date_end)

    if not success:
        print(f"ERROR: {result}")
        return
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(os.path.join(OUTPUT_DIR, 'ndvi_timeline.json'), 'w') as f:
        json.dump(result, f)

