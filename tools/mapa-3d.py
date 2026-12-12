# -*- coding: utf-8 -*-
"""Mapa 3D del Eje Cafetero para la página de la asociación.

Uso:
  blender -b -P tools/mapa-3d.py

Requiere:
  tools/colombia-departamentos.geojson   (límites departamentales)
  tools/dem-eje-cafetero.png             (DEM normalizado, ver tools/build-dem.py)

Genera assets/map/mapa-eje-cafetero.png con fondo transparente.
"""
import bpy
import json
import math
import os
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, "tools", "colombia-departamentos.geojson")
DEM_PNG = os.path.join(ROOT, "tools", "dem-eje-cafetero.png")
OUT = os.path.join(ROOT, "assets", "map")
os.makedirs(OUT, exist_ok=True)

TARGETS = ("CALDAS", "RISARALDA", "QUINDIO")
ORTHO = 2.4
DEM_MAX = 5500.0
VERT = 0.000082          # unidades de mundo por metro de altura
GRID = 760               # celdas por lado del terreno
BORDER_LIFT = 0.010

LON_MIN, LON_MAX = -76.3937, -74.6147
LAT_MIN, LAT_MAX = 4.1033, 5.7951

t0 = time.time()

# ---------------- DEM ----------------
dem_img = bpy.data.images.load(DEM_PNG)
W, H = dem_img.size
buf = np.empty(W * H * 4, dtype=np.float32)
dem_img.pixels.foreach_get(buf)
DEM = buf.reshape(H, W, 4)[:, :, 0]
print("DEM %dx%d  min %.3f max %.3f" % (W, H, DEM.min(), DEM.max()))
bpy.data.images.remove(dem_img)


def sample_dem(u, v):
    x = np.clip(u, 0.0, 1.0) * (W - 1)
    y = (1.0 - np.clip(v, 0.0, 1.0)) * (H - 1)
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    x1 = np.minimum(x0 + 1, W - 1)
    y1 = np.minimum(y0 + 1, H - 1)
    fx = x - x0
    fy = y - y0
    top = DEM[y0, x0] * (1 - fx) + DEM[y0, x1] * fx
    bot = DEM[y1, x0] * (1 - fx) + DEM[y1, x1] * fx
    return top * (1 - fy) + bot * fy


with open(GEO, encoding="utf-8") as fh:
    data = json.load(fh)

features = []
for feat in data["features"]:
    props = feat["properties"]
    name = (props.get("NOMBRE_DPT") or props.get("name") or "").upper()
    if name in TARGETS:
        features.append((name, feat["geometry"]))

print("Departamentos:", [f[0] for f in features])


def collect(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"][0]]
    return [poly[0] for poly in geom["coordinates"]]


rings = {name: collect(geom) for name, geom in features}

allpts = [p for rs in rings.values() for r in rs for p in r]
lons = [p[0] for p in allpts]
lats = [p[1] for p in allpts]
lon0 = (min(lons) + max(lons)) / 2
lat0 = (min(lats) + max(lats)) / 2
coslat = math.cos(math.radians(lat0))

max_radius = max((((lon - lon0) * coslat) ** 2 + (lat - lat0) ** 2) ** 0.5 for lon, lat in allpts)
scale = 1.12 / max_radius


MED = 0.70  # el medallón ocupa el 70% del encuadre; el resto es para las trazas


def to_world(lon, lat):
    return ((lon - lon0) * coslat * scale * MED, (lat - lat0) * scale * MED)


def uv_of(lon, lat):
    return (
        (lon - LON_MIN) / (LON_MAX - LON_MIN),
        (lat - LAT_MIN) / (LAT_MAX - LAT_MIN),
    )


def elevation(lon, lat):
    u, v = uv_of(lon, lat)
    return float(sample_dem(np.array([u]), np.array([v]))[0]) * DEM_MAX


def poly_area(poly):
    a = 0.0
    for i in range(len(poly) - 1):
        x1, y1 = poly[i]
        x2, y2 = poly[i + 1]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2


def centroid(poly):
    a = cx = cy = 0.0
    for i in range(len(poly) - 1):
        x1, y1 = poly[i]
        x2, y2 = poly[i + 1]
        cross = x1 * y2 - x2 * y1
        a += cross
        cx += (x1 + x2) * cross
        cy += (y1 + y2) * cross
    if abs(a) < 1e-9:
        n = len(poly)
        return (sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n)
    return (cx / (3 * a), cy / (3 * a))


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, color, metallic=0.0, roughness=0.8):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


gold = material("Oro", (0.90, 0.68, 0.25), metallic=1.0, roughness=0.22)
gold_flat = material("Oro_plano", (0.92, 0.72, 0.30), metallic=0.55, roughness=0.34)
gold_dark = material("Oro_oscuro", (0.34, 0.24, 0.09), metallic=0.7, roughness=0.42)

# ---------------- Terreno: elevación + pendiente + ruido ----------------
terrain = bpy.data.materials.new("Terreno")
terrain.use_nodes = True
nt = terrain.node_tree
nodes, links = nt.nodes, nt.links
bsdf = nodes.get("Principled BSDF")
bsdf.inputs["Roughness"].default_value = 0.8
bsdf.inputs["Metallic"].default_value = 0.0

geom = nodes.new("ShaderNodeNewGeometry")
sep_z = nodes.new("ShaderNodeSeparateXYZ")
links.new(geom.outputs["Position"], sep_z.inputs["Vector"])

elev_map = nodes.new("ShaderNodeMapRange")
elev_map.inputs["From Min"].default_value = 0.0
elev_map.inputs["From Max"].default_value = DEM_MAX * VERT
links.new(sep_z.outputs["Z"], elev_map.inputs["Value"])

ramp = nodes.new("ShaderNodeValToRGB")
cr = ramp.color_ramp
cr.interpolation = "EASE"

cr.elements[0].position = 0.0
cr.elements[0].color = (0.008, 0.026, 0.014, 1.0)
cr.elements[1].position = 0.16
cr.elements[1].color = (0.030, 0.115, 0.048, 1.0)


def stop(pos, color):
    el = cr.elements.new(pos)
    el.color = (*color, 1.0)


stop(0.30, (0.070, 0.215, 0.085))   # cafetal
stop(0.44, (0.095, 0.255, 0.100))   # ladera media
stop(0.56, (0.125, 0.285, 0.115))   # bosque alto
stop(0.68, (0.195, 0.275, 0.130))   # páramo
stop(0.78, (0.300, 0.270, 0.175))   # roca
stop(0.87, (0.460, 0.440, 0.380))   # roca clara
stop(0.92, (0.780, 0.785, 0.770))   # nieve
links.new(elev_map.outputs["Result"], ramp.inputs["Fac"])

sep_n = nodes.new("ShaderNodeSeparateXYZ")
links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
slope = nodes.new("ShaderNodeMapRange")
slope.inputs["From Min"].default_value = 0.80
slope.inputs["From Max"].default_value = 0.38
slope.inputs["To Min"].default_value = 0.0
slope.inputs["To Max"].default_value = 1.0
slope.clamp = True
links.new(sep_n.outputs["Z"], slope.inputs["Value"])

rock_col = nodes.new("ShaderNodeRGB")
rock_col.outputs[0].default_value = (0.088, 0.085, 0.062, 1.0)
mix_slope = nodes.new("ShaderNodeMixRGB")
mix_slope.blend_type = "MIX"
links.new(slope.outputs["Result"], mix_slope.inputs["Fac"])
links.new(ramp.outputs["Color"], mix_slope.inputs["Color1"])
links.new(rock_col.outputs[0], mix_slope.inputs["Color2"])

coord = nodes.new("ShaderNodeTexCoord")
n1 = nodes.new("ShaderNodeTexNoise")
n1.inputs["Scale"].default_value = 16.0
n1.inputs["Detail"].default_value = 6.0
n1.inputs["Roughness"].default_value = 0.55
links.new(coord.outputs["Object"], n1.inputs["Vector"])

n1_map = nodes.new("ShaderNodeMapRange")
n1_map.inputs["From Min"].default_value = 0.25
n1_map.inputs["From Max"].default_value = 0.75
n1_map.inputs["To Min"].default_value = 0.88
n1_map.inputs["To Max"].default_value = 1.14
links.new(n1.outputs["Fac"], n1_map.inputs["Value"])

mix_noise = nodes.new("ShaderNodeMixRGB")
mix_noise.blend_type = "MULTIPLY"
mix_noise.inputs["Fac"].default_value = 0.5
links.new(mix_slope.outputs["Color"], mix_noise.inputs["Color1"])
links.new(n1_map.outputs["Result"], mix_noise.inputs["Color2"])
links.new(mix_noise.outputs["Color"], bsdf.inputs["Base Color"])

n2 = nodes.new("ShaderNodeTexNoise")
n2.inputs["Scale"].default_value = 65.0
n2.inputs["Detail"].default_value = 5.0
links.new(coord.outputs["Object"], n2.inputs["Vector"])
bump = nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.22
bump.inputs["Distance"].default_value = 0.01
links.new(n2.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# ---------------- Malla del terreno con máscara ----------------
HALF = 1.19
n = GRID + 1
xs = np.linspace(-HALF, HALF, n)
ys = np.linspace(-HALF, HALF, n)
X, Y = np.meshgrid(xs, ys)

lon_grid = lon0 + X / (coslat * scale)
lat_grid = lat0 + Y / scale
u_grid = (lon_grid - LON_MIN) / (LON_MAX - LON_MIN)
v_grid = (lat_grid - LAT_MIN) / (LAT_MAX - LAT_MIN)
Z = sample_dem(u_grid, v_grid) * DEM_MAX * VERT

# micro-variación para romper la suavidad bilineal
jit = (np.sin(X * 127.1 + Y * 311.7) * 43758.5453) % 1.0
Z = Z + (jit - 0.5) * 0.0016

print("máscara...")
mask = np.zeros(X.shape, dtype=bool)
for polys in rings.values():
    for ring in polys:
        pts = np.array([to_world(lon, lat) for lon, lat in ring], dtype=np.float64)
        x1, y1 = pts[:-1, 0], pts[:-1, 1]
        x2, y2 = pts[1:, 0], pts[1:, 1]
        for a, b, c, d in zip(x1, y1, x2, y2):
            if b == d:
                continue
            cond = (b > Y) != (d > Y)
            if not cond.any():
                continue
            xint = (c - a) * (Y - b) / (d - b) + a
            mask ^= cond & (X < xint)

print("  dentro: %d de %d" % (mask.sum(), mask.size))

cell = mask[:-1, :-1] & mask[1:, :-1] & mask[:-1, 1:] & mask[1:, 1:]
cells = np.argwhere(cell)
print("  celdas: %d" % len(cells))

quad_v = np.stack([
    cells[:, 0] * n + cells[:, 1],
    cells[:, 0] * n + cells[:, 1] + 1,
    (cells[:, 0] + 1) * n + cells[:, 1] + 1,
    (cells[:, 0] + 1) * n + cells[:, 1],
], axis=1)

used = np.unique(quad_v)
remap = np.full(n * n, -1, dtype=np.int64)
remap[used] = np.arange(len(used))

verts = np.stack([X.ravel()[used], Y.ravel()[used], Z.ravel()[used]], axis=1)
faces = remap[quad_v]

mesh = bpy.data.meshes.new("Terreno")
mesh.from_pydata(verts.tolist(), [], faces.tolist())
mesh.validate()
mesh.update()
for poly in mesh.polygons:
    poly.use_smooth = True

obj = bpy.data.objects.new("Terreno", mesh)
scene.collection.objects.link(obj)
obj.data.materials.append(terrain)
print("  malla: %d verts %d caras (%.1fs)" % (len(mesh.vertices), len(mesh.polygons), time.time() - t0))

# ---------------- Bordes dorados sobre el relieve ----------------
labels = {}
for name, polys in rings.items():
    curve = bpy.data.curves.new("Borde_" + name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.0085
    curve.bevel_resolution = 3
    for ring in polys:
        spl = curve.splines.new("POLY")
        spl.points.add(len(ring) - 1)
        for i, (lon, lat) in enumerate(ring):
            x, y = to_world(lon, lat)
            spl.points[i].co = (x, y, elevation(lon, lat) * VERT + BORDER_LIFT, 1.0)
    cobj = bpy.data.objects.new("Borde_" + name, curve)
    scene.collection.objects.link(cobj)
    cobj.data.materials.append(gold)

    main = max(polys, key=poly_area)
    cx, cy = centroid([to_world(lon, lat) for lon, lat in main])
    labels[name] = {
        "x": round((cx / ORTHO + 0.5) * 100, 2),
        "y": round((0.5 - cy / ORTHO) * 100, 2),
    }

# ---------------- Anillos ----------------
R_OUT, R_IN = 0.862, 0.824


def add_mesh(name, verts, faces, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    if mat:
        ob.data.materials.append(mat)
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    return ob


def ring_band(name, r_in, r_out, z, segments=240, mat=None, arc=None):
    verts, faces = [], []
    a0, a1 = (0.0, 2 * math.pi) if arc is None else arc
    n = max(3, int(segments * (a1 - a0) / (2 * math.pi)))
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        ca, sa = math.cos(a), math.sin(a)
        verts.append((r_in * ca, r_in * sa, z))
        verts.append((r_out * ca, r_out * sa, z))
    for i in range(n):
        a = i * 2
        faces.append((a, a + 1, a + 3, a + 2))
    return add_mesh(name, verts, faces, mat)


def tick_ring(name, r0, r1, z, count=96, width=0.0035, mat=None):
    verts, faces = [], []
    for i in range(count):
        a = 2 * math.pi * i / count
        ca, sa = math.cos(a), math.sin(a)
        nx, ny = -sa * width, ca * width
        idx = len(verts)
        verts += [
            (r0 * ca - nx, r0 * sa - ny, z),
            (r0 * ca + nx, r0 * sa + ny, z),
            (r1 * ca + nx, r1 * sa + ny, z),
            (r1 * ca - nx, r1 * sa - ny, z),
        ]
        faces.append((idx, idx + 1, idx + 2, idx + 3))
    return add_mesh(name, verts, faces, mat)


ring_band("Anillo", R_IN, R_OUT, 0.014, mat=gold_flat)
ring_band("Anillo_linea", 0.872, 0.876, 0.010, segments=240, mat=gold_flat)
tick_ring("Anillo_marcas", 0.800, 0.818, 0.012, count=96, width=0.0028, mat=gold_flat)
for k in range(4):
    start = math.pi / 2 * k + 0.09
    ring_band("Arco_%d" % k, 0.834, 0.852, 0.020, segments=240, mat=gold_dark, arc=(start, start + math.pi / 2 - 0.18))


# ---------------- Trazas de circuito (PCB) ----------------
smd_mat = material("SMD", (0.030, 0.034, 0.028), metallic=0.25, roughness=0.45)


def trace(points, width=0.0055, z=0.009):
    curve = bpy.data.curves.new("Traza", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = width / 2.0
    curve.bevel_resolution = 2
    spl = curve.splines.new("POLY")
    spl.points.add(len(points) - 1)
    for i, (x, y) in enumerate(points):
        spl.points[i].co = (x, y, z, 1.0)
    ob = bpy.data.objects.new("Traza", curve)
    scene.collection.objects.link(ob)
    ob.data.materials.append(gold)
    return ob


def pad(x, y, r=0.0135, z=0.009, mat=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=r, depth=0.005, location=(x, y, z))
    ob = bpy.context.active_object
    ob.data.materials.append(mat or gold_flat)
    return ob


def via(x, y, r=0.0125, z=0.009):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.0032, major_segments=28, minor_segments=8, location=(x, y, z))
    ob = bpy.context.active_object
    ob.data.materials.append(gold_flat)
    return ob


def smd(x, y, angle=0.0, w=0.054, h=0.024, z=0.007):
    ca, sa = math.cos(angle), math.sin(angle)

    def quad(cx, cy, hw, hh, dz, mat):
        pts = []
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            px, py = cx + sx * hw, cy + sy * hh
            pts.append((x + px * ca - py * sa, y + px * sa + py * ca, z + dz))
        add_mesh("SMD", pts, [(0, 1, 2, 3)], mat)

    quad(0, 0, w * 0.5, h * 0.5, 0.0, smd_mat)
    for sign in (-1, 1):
        quad(sign * (w * 0.5 - h * 0.30), 0, h * 0.30, h * 0.5 + 0.002, 0.002, gold_flat)


def polar(r, off, ca, sa):
    return (r * ca - off * sa, r * sa + off * ca)


def fan_out(angle, n=7, center=0.0, r0=0.906, r1=1.140, s0=0.027, s1=0.058, width=0.0055):
    ca, sa = math.cos(angle), math.sin(angle)
    for i in range(n):
        k = i - (n - 1) / 2.0
        off0 = center + k * s0
        off1 = center + k * s1
        d = off1 - off0
        rj = 0.948
        pts = [
            polar(r0 - 0.008, off0, ca, sa),
            polar(rj, off0, ca, sa),
            polar(rj + abs(d), off1, ca, sa),
            polar(r1, off1, ca, sa),
        ]
        trace(pts, width=width)
        px, py = polar(r0 - 0.012, off0, ca, sa)
        pad(px, py, r=0.0085)
        x, y = polar(r1 + 0.016, off1, ca, sa)
        if i % 4 == 3:
            smd(x, y, angle=angle + math.pi / 2)
        elif i % 2 == 0:
            via(x, y, r=0.0125)
        else:
            pad(x, y, r=0.0140)


fan_out(math.pi / 2)                                   # norte
fan_out(0.0)                                           # oriente
fan_out(math.pi)                                       # occidente
fan_out(math.pi * 1.5, n=3, center=-0.190)             # sur izquierda
fan_out(math.pi * 1.5, n=3, center=0.190)              # sur derecha

# buses de potencia: pareja de pistas gruesas en los cuatro ejes
for k in range(4):
    a = math.pi / 2 * k
    ca, sa = math.cos(a), math.sin(a)
    for side in (-1, 1):
        off = side * 0.238
        trace([polar(0.900, off, ca, sa), polar(0.966, off, ca, sa), polar(1.150, off, ca, sa)], width=0.013)
        x, y = polar(1.162, off, ca, sa)
        pad(x, y, r=0.019)

# componentes junto a los buses de cada eje
for k in range(4):
    a = math.pi / 2 * k
    ca, sa = math.cos(a), math.sin(a)
    for side in (-1, 1):
        off = side * 0.238
        for step in (0.972, 1.030):
            x, y = polar(step, off + side * 0.030, ca, sa)
            smd(x, y, angle=a, w=0.040, h=0.020)
        x, y = polar(1.090, off - side * 0.028, ca, sa)
        via(x, y, r=0.011)


# ---------------- Campo de trazas para todo el panel ----------------
near_count = len(scene.objects)

FIELD_X = 2.4   # medio ancho del campo en unidades de mundo
FIELD_Y = 1.68  # medio alto


def field_banda(sign, vertical=True):
    for i in range(-5, 6):
        u = i * 0.30 if vertical else i * 0.28
        jog = 0.055 if i % 2 == 0 else -0.055
        if vertical:
            x = u
            y0, y1 = 1.16 * sign, 1.62 * sign
            pts = [(x, y0), (x, y0 + 0.10 * sign), (x + jog, y0 + (0.10 + abs(jog)) * sign), (x + jog, y1)]
        else:
            y = u
            x0, x1 = 1.16 * sign, 2.30 * sign
            pts = [(x0, y), (x0 + 0.10 * sign, y), (x0 + (0.10 + abs(jog)) * sign, y + jog), (x1, y + jog)]
        trace(pts, width=0.005)
        pad(pts[-1][0], pts[-1][1], r=0.0105)
        via(pts[0][0], pts[0][1], r=0.0095)


field_banda(1)
field_banda(-1)
field_banda(1, vertical=False)
field_banda(-1, vertical=False)

# diagonales y racimos de pads en las esquinas
for sx in (-1, 1):
    for sy in (-1, 1):
        a = (1.20 * sx, 1.22 * sy)
        b = (1.70 * sx, 1.56 * sy)
        trace([a, (b[0] - 0.18 * sx, b[1]), b], width=0.006)
        pad(b[0], b[1], r=0.012)
        for k in range(3):
            cx = sx * (1.92 + 0.070 * k)
            cy = sy * (0.98 + 0.070 * k)
            pad(cx, cy, r=0.0075)
        via(sx * 1.55, sy * 1.50, r=0.010)
        smd(sx * 1.98, sy * 0.60, angle=0.0 if sx > 0 else math.pi, w=0.050, h=0.022)

# buses de borde
for sign in (-1, 1):
    trace([(sign * 1.30, 1.60), (sign * 2.30, 1.60)], width=0.012)
    trace([(sign * 1.30, -1.60), (sign * 2.30, -1.60)], width=0.012)
    trace([(2.34, sign * 1.16), (2.34, sign * 1.56)], width=0.012)
    trace([(-2.34, sign * 1.16), (-2.34, sign * 1.56)], width=0.012)

far_objects = [ob for ob in scene.objects][near_count:]

# ---------------- Cámara y luces ----------------
cam_data = bpy.data.cameras.new("Cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = ORTHO
cam = bpy.data.objects.new("Cam", cam_data)
cam.location = (0, 0, 6)
cam.rotation_euler = (0, 0, 0)
scene.collection.objects.link(cam)
scene.camera = cam

sun_data = bpy.data.lights.new("Sol", "SUN")
sun_data.energy = 5.8
sun_data.angle = math.radians(4)
sun_data.color = (1.0, 0.96, 0.88)
sun = bpy.data.objects.new("Sol", sun_data)
sun.rotation_euler = (math.radians(48), math.radians(-6), math.radians(40))
scene.collection.objects.link(sun)
sun.data.use_shadow = False

area_data = bpy.data.lights.new("Relleno", "AREA")
area_data.energy = 90
area_data.size = 5.0
area_data.color = (0.70, 0.85, 0.78)
area = bpy.data.objects.new("Relleno", area_data)
area.location = (1.8, 1.8, 2.4)
area.rotation_euler = (math.radians(35), 0, math.radians(140))
scene.collection.objects.link(area)

world = bpy.data.worlds.new("Mundo")
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.015, 0.025, 0.018, 1)
bg.inputs[1].default_value = 0.44
scene.world = world

for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
    try:
        scene.render.engine = engine
        break
    except TypeError:
        continue
print("Engine:", scene.render.engine)
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"

for attr, value in (("use_gtao", True), ("use_raytracing", True), ("use_shadows", True), ("taa_render_samples", 64)):
    try:
        setattr(scene.eevee, attr, value)
    except (AttributeError, TypeError):
        pass

scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"

scene.render.resolution_x = 2200
scene.render.resolution_y = 2200
scene.render.filepath = os.path.join(OUT, "mapa-eje-cafetero.png")
print("render medallón...")
bpy.ops.render.render(write_still=True)

# segundo encuadre: campo de trazas que cubre todo el panel
for ob in scene.objects:
    if ob not in far_objects and ob.type not in {"LIGHT", "CAMERA"}:
        ob.hide_render = True

cam_data.ortho_scale = 4.8
scene.render.resolution_x = 2400
scene.render.resolution_y = 1680
scene.render.filepath = os.path.join(OUT, "trazas-panel.png")
print("render campo de trazas...")
bpy.ops.render.render(write_still=True)

print("LABELS", json.dumps(labels, ensure_ascii=False))
print("DONE en %.1fs" % (time.time() - t0))
