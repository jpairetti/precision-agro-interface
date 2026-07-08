import json
import os
import struct
import webbrowser

import matplotlib.pyplot as plt
import numpy as np

from .config import HARVEST_SHP, OUTPUT_DIR


def leer_dbf(path):
    with open(path, 'rb') as f:
        header      = f.read(32)
        num_records = struct.unpack_from('<I', header, 4)[0]
        header_size = struct.unpack_from('<H', header, 8)[0]
        record_size = struct.unpack_from('<H', header, 10)[0]

        fields = []
        f.seek(32)
        while True:
            field_data = f.read(32)
            if field_data[0] == 0x0D:
                break
            name   = field_data[:11].replace(b'\x00', b'').decode('ascii', errors='replace')
            ftype  = chr(field_data[11])
            length = field_data[16]
            fields.append((name, ftype, length))

        records = []
        f.seek(header_size)
        for _ in range(num_records):
            rec = f.read(record_size)
            if not rec:
                break
            row    = {}
            offset = 1
            for name, ftype, length in fields:
                val = rec[offset:offset+length].decode('ascii', errors='replace').strip()
                try:
                    row[name] = float(val)
                except ValueError:
                    row[name] = val
                offset += length
            records.append(row)
    return fields, records


def leer_shp(path):
    puntos = []
    with open(path, 'rb') as f:
        f.seek(100)
        while True:
            rec_header = f.read(8)
            if len(rec_header) < 8:
                break
            content_length = struct.unpack_from('>I', rec_header, 4)[0] * 2
            content        = f.read(content_length)
            if len(content) < 4:
                break
            shape_type = struct.unpack_from('<I', content, 0)[0]
            if shape_type == 1:
                x = struct.unpack_from('<d', content, 4)[0]
                y = struct.unpack_from('<d', content, 12)[0]
                puntos.append((x, y))
            else:
                break
    return puntos


def cargar_datos(shp_base=HARVEST_SHP):
    print('Leyendo datos de cosecha...')
    fields, records = leer_dbf(shp_base + '.dbf')
    puntos          = leer_shp(shp_base + '.shp')
    print(f'Puntos cargados: {len(puntos)}  |  Atributos: {len(fields)}')

    datos = []
    for rec, (lon, lat) in zip(records, puntos):
        rend = rec.get('VRYIELDMAS', 0)
        if rend > 0:
            datos.append({
                'lon':         lon,
                'lat':         lat,
                'rendimiento': rend,
                'humedad':     rec.get('Moisture',    0),
                'elevacion':   rec.get('Elevation',   0),
                'velocidad':   rec.get('VEHICLSPEED', 0),
                'tiempo':      rec.get('Time',        ''),
            })

    rends = [d['rendimiento'] for d in datos]
    print(f'Puntos con rendimiento válido: {len(datos)}')
    print(f'Rendimiento medio: {np.mean(rends):.3f} t/ha')
    print(f'Rendimiento máx:   {np.max(rends):.3f} t/ha')
    print(f'Rendimiento mín:   {np.min(rends):.3f} t/ha')
    return datos


def plot_mapa(datos, output_path):
    lons  = [d['lon']         for d in datos]
    lats  = [d['lat']         for d in datos]
    rends = [d['rendimiento'] for d in datos]

    fig, axes = plt.subplots(1, 2, figsize=(16, 7))

    sc = axes[0].scatter(lons, lats, c=rends, cmap='RdYlGn', s=1, alpha=0.7,
                         vmin=np.percentile(rends, 5),
                         vmax=np.percentile(rends, 95))
    plt.colorbar(sc, ax=axes[0], label='Rendimiento (t/ha)')
    axes[0].set_title('Mapa de rendimiento — Trigo Durum 2025')
    axes[0].set_xlabel('Longitud')
    axes[0].set_ylabel('Latitud')
    axes[0].set_aspect('equal')

    axes[1].hist(rends, bins=50, color='#2D6A2D', alpha=0.8, edgecolor='white')
    axes[1].axvline(np.mean(rends), color='red', linestyle='--',
                    label=f'Media: {np.mean(rends):.2f} t/ha')
    axes[1].set_xlabel('Rendimiento (t/ha)')
    axes[1].set_ylabel('Frecuencia')
    axes[1].set_title('Distribución de rendimiento')
    axes[1].legend()

    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()
    print(f'Guardado como {output_path}')


def build_html_map(datos, output_path):
    lons  = [d['lon']         for d in datos]
    lats  = [d['lat']         for d in datos]
    rends = [d['rendimiento'] for d in datos]

    rend_min = np.percentile(rends, 5)
    rend_max = np.percentile(rends, 95)
    cmap     = plt.cm.RdYlGn

    def color_hex(valor):
        norm    = max(0, min(1, (valor - rend_min) / (rend_max - rend_min)))
        r, g, b, _ = cmap(norm)
        return f'#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}'

    sample    = datos[::5]
    puntos_js = [
        {
            'lat':   d['lat'],
            'lon':   d['lon'],
            'color': color_hex(d['rendimiento']),
            'rend':  round(d['rendimiento'], 2),
            'hum':   round(d['humedad'],     1),
            'elev':  round(d['elevacion'],   1),
        }
        for d in sample
    ]

    centro_lat = np.mean(lats)
    centro_lon = np.mean(lons)

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Mapa de rendimiento</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
  body {{ margin: 0; }}
  #map {{ height: 100vh; }}
  .info {{ padding: 8px 12px; background: white; border-radius: 6px; box-shadow: 0 1px 5px rgba(0,0,0,0.3); font-family: sans-serif; font-size: 13px; }}
</style>
</head>
<body>
<div id="map"></div>
<script>
const map = L.map('map').setView([{centro_lat}, {centro_lon}], 14);
L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
  attribution: '© OpenStreetMap'
}}).addTo(map);

const puntos = {json.dumps(puntos_js)};
puntos.forEach(p => {{
  L.circleMarker([p.lat, p.lon], {{
    radius: 4, color: p.color, fillColor: p.color, fillOpacity: 0.85, weight: 0
  }}).bindPopup(`
    <b>Rendimiento:</b> ${{p.rend}} t/ha<br>
    <b>Humedad:</b> ${{p.hum}}%<br>
    <b>Elevación:</b> ${{p.elev}} m
  `).addTo(map);
}});

const legend = L.control({{position: 'bottomright'}});
legend.onAdd = () => {{
  const div = L.DomUtil.create('div', 'info');
  div.innerHTML = '<b>Rendimiento (t/ha)</b><br>' +
    '<span style="color:#d73027">■</span> Bajo ({rend_min:.1f})<br>' +
    '<span style="color:#fee08b">■</span> Medio<br>' +
    '<span style="color:#1a9850">■</span> Alto ({rend_max:.1f})';
  return div;
}};
legend.addTo(map);
</script>
</body>
</html>"""

    with open(output_path, 'w') as f:
        f.write(html)
    print(f'Mapa HTML guardado en {output_path}')


def run():
    datos = cargar_datos()
    plot_mapa(datos, os.path.join(OUTPUT_DIR, 'mapa_rendimiento.png'))

    html_path = os.path.join(OUTPUT_DIR, 'mapa_rendimiento.html')
    build_html_map(datos, html_path)
    webbrowser.open(f'file://{os.path.abspath(html_path)}')
    print('Mapa interactivo abierto en el navegador')


if __name__ == '__main__':
    run()
