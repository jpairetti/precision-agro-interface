import os

CLOUD_PCT_THRESHOLD = 20

# Paleta Oficial de Sentinel Hub (Documentación Copernicus)
PALETTE_NDVI = [
    '#0c0c0c',  # NDVI < -0.5 (Agua profunda / Nubes)
    '#eaeaea',  # -0.5 a 0.0 (Suelo estéril / Piedra)
    '#ccc682',  # 0.0 a 0.1 (Suelo seco / Poca vegetación)
    '#91bf51',  # 0.1 a 0.2 (Arbustos o pastizal bajo)
    '#70a33f',  # 0.2 a 0.3 
    '#4f892d',  # 0.3 a 0.4 
    '#306d1c',  # 0.4 a 0.5 
    '#0f540a',  # 0.5 a 0.6 (Bosque o cultivo avanzado)
    '#004400'   # 0.6 a 1.0 (Selva / Máximo desarrollo)
]

VIS_NDVI = {'min': 0.0, 'max': 0.9, 'palette': PALETTE_NDVI}

_BASE       = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_BASE_DATA  = os.path.join(_BASE, 'data')
_INPUT_DATA = os.path.join(_BASE_DATA, 'fields')
OUTPUT_DIR  = os.path.join(_BASE, 'output', 'fields', 'test_field')

