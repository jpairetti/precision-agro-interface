import os

import ee
from dotenv import load_dotenv


def gee_initialize():
    load_dotenv()
    project = os.getenv('GEE_PROJECT')
    if not project:
        raise ValueError("GEE_PROJECT no está definido en el entorno")
    try:
        ee.Initialize(project=project)
        print("GEE inicializado.")
    except Exception:
        print("Sin credenciales guardadas — iniciando autenticación OAuth")
        ee.Authenticate()
        ee.Initialize(project=project)
        print("GEE inicializado tras autenticación.")
