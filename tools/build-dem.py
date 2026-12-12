# -*- coding: utf-8 -*-
"""Construye un modelo digital de elevación (DEM) del Eje Cafetero.

Descarga teselas Terrarium (AWS Open Data) y las muestrea en una rejilla
equirectangular (lon/lat) que luego usa tools/mapa-3d.py como textura de
desplazamiento en Blender.

Uso:
  python tools/build-dem.py
"""
import io
import json
import math
import os
import sys
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, "tools", "colombia-departamentos.geojson")
CACHE = os.path.join(ROOT, "tools", ".dem-cache")
OUT = os.path.join(ROOT, "tools", "dem-eje-cafetero.png")

TARGETS = ("CALDAS", "RISARALDA", "QUINDIO")
ZOOM = 11
GRID = 2400
MAX_ELEV = 5500.0

os.makedirs(CACHE, exist_ok=True)

with io.open(GEO, encoding="utf-8") as fh:
    data = json.load(fh)

pts = []
for feat in data["features"]:
    props = feat["properties"]
    name = (props.get("NOMBRE_DPT") or props.get("name") or "").upper()
    if name not in TARGETS:
        continue
    geom = feat["geometry"]
    polys = [geom["coordinates"][0]] if geom["type"] == "Polygon" else [p[0] for p in geom["coordinates"]]
    for ring in polys:
        pts.extend(ring)

lons = [p[0] for p in pts]
lats = [p[1] for p in pts]
pad_lon = (max(lons) - min(lons)) * 0.02
pad_lat = (max(lats) - min(lats)) * 0.02
lon_min, lon_max = min(lons) - pad_lon, max(lons) + pad_lon
lat_min, lat_max = min(lats) - pad_lat, max(lats) + pad_lat
print("bbox lon %.4f..%.4f  lat %.4f..%.4f" % (lon_min, lon_max, lat_min, lat_max))


def tile_xy(lon, lat, z):
    n = 2.0 ** z
    x = (lon + 180.0) / 360.0 * n
    lat_r = math.radians(lat)
    y = (1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n
    return x, y


x0f, y0f = tile_xy(lon_min, lat_max, ZOOM)
x1f, y1f = tile_xy(lon_max, lat_min, ZOOM)
x0, x1 = int(math.floor(x0f)), int(math.floor(x1f))
y0, y1 = int(math.floor(y0f)), int(math.floor(y1f))
count = (x1 - x0 + 1) * (y1 - y0 + 1)
print("teselas z%d: x %d..%d  y %d..%d  (%d)" % (ZOOM, x0, x1, y0, y1, count))

tiles = {}
for tx in range(x0, x1 + 1):
    for ty in range(y0, y1 + 1):
        path = os.path.join(CACHE, "%d_%d_%d.png" % (ZOOM, tx, ty))
        if not os.path.exists(path) or os.path.getsize(path) < 1000:
            url = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png" % (ZOOM, tx, ty)
            try:
                with urllib.request.urlopen(url, timeout=60) as resp:
                    payload = resp.read()
                with open(path, "wb") as fh:
                    fh.write(payload)
            except Exception as exc:  # noqa: BLE001
                print("  fallo %s: %s" % (url, exc))
                continue
        tiles[(tx, ty)] = Image.open(path).convert("RGB")

print("teselas listas:", len(tiles))

out = Image.new("I;16", (GRID, GRID))
px = out.load()
z = float(ZOOM)
n = 2.0 ** ZOOM

for j in range(GRID):
    lat = lat_min + (lat_max - lat_min) * (j + 0.5) / GRID
    lat_r = math.radians(lat)
    gy = (1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n * 256.0
    ty = int(gy // 256)
    fy = gy - ty * 256.0
    for i in range(GRID):
        lon = lon_min + (lon_max - lon_min) * (i + 0.5) / GRID
        gx = (lon + 180.0) / 360.0 * n * 256.0
        tx = int(gx // 256)
        fx = gx - tx * 256.0
        img = tiles.get((tx, ty))
        if img is None:
            continue
        r, g, b = img.getpixel((min(255, int(fx)), min(255, int(fy))))
        elev = (r * 256.0 + g + b / 256.0) - 32768.0
        elev = max(0.0, elev)
        px[i, j] = int(round(min(1.0, elev / MAX_ELEV) * 65535))

out.save(OUT)
print("guardado", OUT, os.path.getsize(OUT))

small = out.resize((600, 600))
vals = [v for v in small.getdata()]
print("elevación normalizada min %.3f max %.3f" % (min(vals) / 65535.0, max(vals) / 65535.0))
