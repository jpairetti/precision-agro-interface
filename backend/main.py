from datetime import date
import os

from modules.ndvi import run
from config import _INPUT_DATA

def main():
    geo_input = input(f"Ingresá el nombre del archivo GeoJSON': ").strip()
    if not geo_input:
        print("syntax error")
        
    geo_path = os.path.join(_INPUT_DATA, geo_input)
    
    date_start = input("Ingresá fecha de inicio (YYYY-MM-DD):").strip()    
    date_end = input("Ingresá fecha de fin (YYYY-MM-DD): ").strip()

    if not date_end or not date_start:
        print("Syntax error")
    
    try:
        run(
            geo_path=geo_path,
            date_start=date_start,
            date_end=date_end
        )
    except Exception as e:
        print(f"\n Ocurrió un error inesperado al correr el script")

if __name__ == "__main__":
    main()
