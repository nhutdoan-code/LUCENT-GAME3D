"""Tao ban nhe cho game tu bong hoa da duyet. Khong luu gi vao file .blend goc.

blender --background --disable-autoexec FILE.blend --python export_flower.py -- THU_MUC_RA

Ket qua:
  dandelion_flower.lmesh   luoi + mau dinh, menu Unity "Lucent > M3" se doc
  so_sanh_1_goc.png        render bong hoa goc
  so_sanh_2_game.png       render ban nhe, cung camera va anh sang
  bao_cao.txt
"""
import array
import os
import re
import struct
import sys
import time

import bpy

OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
T0 = time.time()

# Ten vat the -> so tam giac con lai cho moi vat the.
BUDGET = [
    (r"^Floret_\d+_open$", 460),
    (r"^Floret_\d+_opening$", 260),
    (r"^Floret_\d+_bud$", 160),
    (r"^Bract_(Inner|Outer)_\d+$", 160),
    (r"^Styles_All$", 16000),
    (r"^(Receptacle|Column_Pappus_Tubes)$", 188),
]
# Khong mang sang game: long nhuy va phan hoa qua nho de thay tu cho nguoi choi dung,
# con cuong se dung moi o buoc sau.
SKIP = r"^(StyleHairs_All|Pollen_All|Scape_Stub|Backdrop_Meadow|Ground_Meadow)$"
COLOR = "game_color"
report = []


def log(text):
    report.append(text)
    print("LUCENT %5.0fs  %s" % (time.time() - T0, text), flush=True)


def tri_count(mesh):
    return sum(len(p.vertices) - 2 for p in mesh.polygons)


def render(name):
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


def emit_base_color(mat):
    """Doi vat lieu (chi trong bo nho) de phat ra dung mau goc, phuc vu viec nuong mau."""
    tree = mat.node_tree
    bsdf = next((n for n in tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    out = next((n for n in tree.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output), None)
    if bsdf is None or out is None:
        raise RuntimeError("Vat lieu %s khong co Principled hoac Output" % mat.name)
    emit = tree.nodes.new("ShaderNodeEmission")
    base = bsdf.inputs["Base Color"]
    if base.is_linked:
        tree.links.new(base.links[0].from_socket, emit.inputs["Color"])
    else:
        emit.inputs["Color"].default_value = base.default_value
    tree.links.new(emit.outputs[0], out.inputs["Surface"])


def select_only(obj):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def bake_to_vertices(obj, kind):
    mesh = obj.data
    if COLOR not in mesh.color_attributes:
        mesh.color_attributes.new(COLOR, "FLOAT_COLOR", "POINT")
    mesh.color_attributes.active_color = mesh.color_attributes[COLOR]
    select_only(obj)
    bpy.ops.object.bake(type=kind, target="VERTEX_COLORS")


scene = bpy.context.scene
bpy.context.preferences.edit.use_global_undo = False
scene.render.engine = "CYCLES"
scene.render.resolution_x = scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.cycles.samples = 64
if scene.camera is None:
    scene.camera = bpy.data.objects.get("Cam_full")

parts = []
for obj in scene.objects:
    if obj.type != "MESH" or re.match(SKIP, obj.name):
        continue
    target = next((n for pattern, n in BUDGET if re.match(pattern, obj.name)), None)
    if target is None:
        log("BO QUA vat the la: %s" % obj.name)
        continue
    parts.append((obj, target))
if not parts:
    raise SystemExit("Khong tim thay bo phan nao cua bong hoa")
log("%d bo phan" % len(parts))

log("Render bong hoa goc")
render("so_sanh_1_goc.png")

# --- Nuong mau tren luoi goc roi giam luoi ---
hidden_before = {o.name: o.hide_render for o in scene.objects}
for obj in scene.objects:
    obj.hide_render = True
for mat in {s.material for o, _ in parts for s in o.material_slots if s.material}:
    emit_base_color(mat)
scene.cycles.samples = 1

verts, tris, colors = [], [], []
high_total = 0
for index, (obj, target) in enumerate(parts):
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    before = tri_count(obj.data)
    high_total += before
    obj.hide_render = False
    bake_to_vertices(obj, "EMIT")
    obj.hide_render = True

    if before > target:
        mod = obj.modifiers.new("game_decimate", "DECIMATE")
        mod.ratio = target / before
        mod.use_collapse_triangulate = True
    depsgraph = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(depsgraph)
    low = ev.to_mesh()
    low.calc_loop_triangles()
    offset = len(verts)
    world = obj.matrix_world.copy()
    verts.extend((world @ v.co)[:] for v in low.vertices)
    colors.extend(tuple(c.color)[:3] for c in low.color_attributes[COLOR].data)
    flip = world.determinant() < 0
    for t in low.loop_triangles:
        a, b, c = (offset + i for i in t.vertices)
        tris.append((a, c, b) if flip else (a, b, c))
    ev.to_mesh_clear()
    # Xong thi bo khoi bo nho (file .blend khong doi), neu khong moi vong sau cham dan.
    done_mesh = obj.data
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(done_mesh)
    if index % 25 == 0:
        log("Nuong mau va giam luoi %d/%d" % (index + 1, len(parts)))

# --- Ghep thanh mot luoi, nuong bong khuat (AO) ---
mesh = bpy.data.meshes.new("DandelionFlowerGame")
mesh.from_pydata(verts, [], tris)
mesh.validate()
mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
mesh.update()
if len(mesh.vertices) != len(colors):
    raise RuntimeError("So dinh thay doi sau khi ghep luoi")
game = bpy.data.objects.new("DandelionFlowerGame", mesh)
scene.collection.objects.link(game)
if scene.world is None:
    scene.world = bpy.data.worlds.new("World")
scene.world.light_settings.distance = 0.004
scene.cycles.samples = 64
log("Nuong bong khuat")
bake_to_vertices(game, "AO")
ao = [c.color[0] for c in mesh.color_attributes[COLOR].data]
for i, c in enumerate(mesh.color_attributes[COLOR].data):
    c.color = (*colors[i], 1.0)

# --- Render ban nhe cung goc may ---
mat = bpy.data.materials.new("GamePreview")
mat.use_nodes = True
nodes, links = mat.node_tree.nodes, mat.node_tree.links
bsdf = next(n for n in nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
out = next(n for n in nodes if n.bl_idname == "ShaderNodeOutputMaterial")
attr = nodes.new("ShaderNodeAttribute")
attr.attribute_name = COLOR
trans = nodes.new("ShaderNodeBsdfTranslucent")
mix = nodes.new("ShaderNodeMixShader")
mix.inputs[0].default_value = 0.3
bsdf.inputs["Roughness"].default_value = 0.5
links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
links.new(attr.outputs["Color"], trans.inputs["Color"])
links.new(bsdf.outputs[0], mix.inputs[1])
links.new(trans.outputs[0], mix.inputs[2])
links.new(mix.outputs[0], out.inputs["Surface"])
mesh.materials.append(mat)
for name, value in hidden_before.items():
    if name in scene.objects:
        scene.objects[name].hide_render = value
for obj in scene.objects:
    if obj.type == "MESH" and obj != game and obj.name not in {"Backdrop_Meadow", "Ground_Meadow", "Scape_Stub"}:
        obj.hide_render = True
scene.cycles.samples = 64
log("Render ban nhe")
render("so_sanh_2_game.png")


# --- Ghi file cho Unity: Y huong len, he truc tay trai, mau sRGB 8 bit, AO o kenh alpha ---
def to_srgb8(x):
    x = min(max(x, 0.0), 1.0)
    x = 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    return int(x * 255 + 0.5)


pos, nor, col, idx = array.array("f"), array.array("f"), array.array("B"), array.array("i")
for i, v in enumerate(mesh.vertices):
    pos.extend((v.co.x, v.co.z, v.co.y))
    nor.extend((v.normal.x, v.normal.z, v.normal.y))
    col.extend((*(to_srgb8(x) for x in colors[i]), int(min(max(ao[i], 0.0), 1.0) * 255 + 0.5)))
for p in mesh.polygons:
    a, b, c = p.vertices
    idx.extend((a, c, b))
path = os.path.join(OUT, "dandelion_flower.lmesh")
with open(path, "wb") as f:
    f.write(b"LMSH" + struct.pack("<iii", 1, len(mesh.vertices), len(idx)))
    for data in (pos, nor, col, idx):
        f.write(data.tobytes())

ys = pos[1::3]
log("Tam giac: goc %d -> game %d" % (high_total, len(idx) // 3))
log("Dinh: %d  cao tu %.4f den %.4f m" % (len(mesh.vertices), min(ys), max(ys)))
log("Mau trung binh (sRGB): %s  AO trung binh %.2f" % (
    [round(sum(col[k::4]) / len(mesh.vertices)) for k in range(3)], sum(ao) / len(ao)))
log("File: %.1f MB" % (os.path.getsize(path) / 1e6))
with open(os.path.join(OUT, "bao_cao.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(report) + "\n")
print("LUCENT_EXPORT_OK", OUT)
