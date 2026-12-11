# -*- coding: utf-8 -*-
"""Mapa 3D del Eje Cafetero para la página de la asociación.

Uso:
  blender -b -P tools/mapa-3d.py

Requiere .tmp-colombia.geo.json (GeoJSON de departamentos de Colombia) en la raíz
del proyecto. Genera assets/map/mapa-eje-cafetero.png con fondo transparente.
"""
import bpy
import json
import math
import os
from mathutils.geometry import tessellate_polygon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, "tools", "colombia-departamentos.geojson")
OUT = os.path.join(ROOT, "assets", "map")
os.makedirs(OUT, exist_ok=True)

TARGETS = ("CALDAS", "RISARALDA", "QUINDIO")

with open(GEO, encoding="utf-8") as fh:
    data = json.load(fh)

features = []
for feat in data["features"]:
    props = feat["properties"]
    name = (props.get("NOMBRE_DPT") or props.get("name") or "").upper()
    if name in TARGETS:
        features.append((name, feat["geometry"]))

print("Departamentos:", [f[0] for f in features])

rings = {}


def collect(geom):
    out = []
    if geom["type"] == "Polygon":
        out.append(geom["coordinates"][0])
    elif geom["type"] == "MultiPolygon":
        for poly in geom["coordinates"]:
            out.append(poly[0])
    return out


for name, geom in features:
    rings[name] = collect(geom)

allpts = [p for rs in rings.values() for r in rs for p in r]
lons = [p[0] for p in allpts]
lats = [p[1] for p in allpts]
lon0 = (min(lons) + max(lons)) / 2
lat0 = (min(lats) + max(lats)) / 2
coslat = math.cos(math.radians(lat0))

pts_xy = [((lon - lon0) * coslat, lat - lat0) for lon, lat in allpts]
max_radius = max((p[0] ** 2 + p[1] ** 2) ** 0.5 for p in pts_xy)
ORTHO = 2.4
scale = 1.05 / max_radius


def to_world(lon, lat):
    return ((lon - lon0) * coslat * scale, (lat - lat0) * scale)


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


gold = material("Oro", (0.83, 0.60, 0.17), metallic=1.0, roughness=0.28)
base_mat = material("Base", (0.004, 0.007, 0.005), metallic=0.0, roughness=0.95)

terrain = bpy.data.materials.new("Terreno")
terrain.use_nodes = True
nt = terrain.node_tree
bsdf = nt.nodes.get("Principled BSDF")
bsdf.inputs["Roughness"].default_value = 0.72
bsdf.inputs["Metallic"].default_value = 0.0

geo_node = nt.nodes.new("ShaderNodeNewGeometry")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
mapr = nt.nodes.new("ShaderNodeMapRange")
mapr.inputs["From Min"].default_value = 0.0
mapr.inputs["From Max"].default_value = 0.34
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.008, 0.018, 0.008, 1)
ramp.color_ramp.elements[1].position = 0.45
ramp.color_ramp.elements[1].color = (0.05, 0.12, 0.03, 1)
el = ramp.color_ramp.elements.new(0.78)
el.color = (0.14, 0.25, 0.06, 1)
el2 = ramp.color_ramp.elements.new(1.0)
el2.color = (0.32, 0.36, 0.13, 1)
nt.links.new(geo_node.outputs["Position"], sep.inputs["Vector"])
nt.links.new(sep.outputs["Z"], mapr.inputs["Value"])
nt.links.new(mapr.outputs["Result"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

objects = []
for name, polys in rings.items():
    verts = []
    faces = []
    for ring in polys:
        start = len(verts)
        ring_xy = [to_world(lon, lat) for lon, lat in ring]
        if ring_xy[0] == ring_xy[-1]:
            ring_xy = ring_xy[:-1]
        verts.extend([(x, y, 0.0) for x, y in ring_xy])
        poly3 = [(x, y, 0.0) for x, y in ring_xy]
        for tri in tessellate_polygon([poly3]):
            faces.append(tuple(start + i for i in tri))

    mesh = bpy.data.meshes.new("Malla_" + name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("Depto_" + name, mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(terrain)
    objects.append(obj)

    curve = bpy.data.curves.new("Borde_" + name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.0095
    curve.bevel_resolution = 3
    for ring in polys:
        ring_xy = [to_world(lon, lat) for lon, lat in ring]
        spl = curve.splines.new("POLY")
        spl.points.add(len(ring_xy) - 1)
        for i, (x, y) in enumerate(ring_xy):
            spl.points[i].co = (x, y, 0.17, 1.0)
    cobj = bpy.data.objects.new("Borde_" + name, curve)
    scene.collection.objects.link(cobj)
    cobj.data.materials.append(gold)

    remesh = obj.modifiers.new("Remesh", "REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = 0.012
    remesh.use_smooth_shade = True

    tex = bpy.data.textures.new("Ruido_" + name, type="CLOUDS")
    tex.noise_scale = 0.55
    tex.noise_depth = 2
    disp = obj.modifiers.new("Displace", "DISPLACE")
    disp.texture = tex
    disp.texture_coords = "GLOBAL"
    disp.strength = 0.45
    disp.direction = "Z"
    disp.mid_level = 0.35

    tex2 = bpy.data.textures.new("Ridges_" + name, type="VORONOI")
    tex2.noise_scale = 0.14
    
    disp2 = obj.modifiers.new("Displace2", "DISPLACE")
    disp2.texture = tex2
    disp2.texture_coords = "GLOBAL"
    disp2.strength = 0.16
    disp2.direction = "Z"

bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=1.17, depth=0.14, location=(0, 0, -0.08))
base = bpy.context.active_object
base.data.materials.append(base_mat)

bpy.ops.mesh.primitive_torus_add(major_radius=1.155, minor_radius=0.011, major_segments=200, minor_segments=12, location=(0, 0, 0.0))
rim = bpy.context.active_object
rim.data.materials.append(gold)

bpy.ops.mesh.primitive_torus_add(major_radius=1.09, minor_radius=0.0045, major_segments=200, minor_segments=8, location=(0, 0, 0.012))
rim2 = bpy.context.active_object
rim2.data.materials.append(gold)

cam_data = bpy.data.cameras.new("Cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = ORTHO
cam = bpy.data.objects.new("Cam", cam_data)
cam.location = (0, 0, 6)
cam.rotation_euler = (0, 0, 0)
scene.collection.objects.link(cam)
scene.camera = cam

sun_data = bpy.data.lights.new("Sol", "SUN")
sun_data.energy = 4.0
sun_data.angle = math.radians(8)
sun = bpy.data.objects.new("Sol", sun_data)
sun.rotation_euler = (math.radians(22), math.radians(4), math.radians(28))
scene.collection.objects.link(sun)

area_data = bpy.data.lights.new("Relleno", "AREA")
area_data.energy = 220
area_data.size = 4
area = bpy.data.objects.new("Relleno", area_data)
area.location = (0, -2.5, 3)
area.rotation_euler = (math.radians(45), 0, 0)
scene.collection.objects.link(area)

world = bpy.data.worlds.new("Mundo")
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.02, 0.03, 0.02, 1)
bg.inputs[1].default_value = 0.16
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
try:
    scene.eevee.use_gtao = True
except AttributeError:
    pass

scene.render.resolution_x = 2200
scene.render.resolution_y = 2200
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = os.path.join(OUT, "mapa-eje-cafetero.png")
if scene.render.engine == "CYCLES":
    scene.cycles.samples = 48
else:
    try:
        scene.eevee.taa_render_samples = 64
    except AttributeError:
        pass

bpy.ops.render.render(write_still=True)

labels = {}
for name, polys in rings.items():
    main = max(polys, key=poly_area)
    cx, cy = centroid([to_world(lon, lat) for lon, lat in main])
    labels[name] = {
        "x": round((cx / ORTHO + 0.5) * 100, 2),
        "y": round((0.5 - cy / ORTHO) * 100, 2),
    }
print("LABELS", json.dumps(labels, ensure_ascii=False))
print("DONE")
