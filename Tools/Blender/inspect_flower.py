"""Doc file .blend va ghi bao cao. Chi doc, khong luu gi vao file .blend.

blender --background --disable-autoexec FILE.blend --python inspect_flower.py -- report.txt
"""
import os
import re
import sys
from collections import defaultdict

import bpy
from mathutils import Vector

out_path = sys.argv[sys.argv.index("--") + 1]
lines = []


def log(text=""):
    lines.append(str(text))


def triangles(mesh):
    return sum(len(p.vertices) - 2 for p in mesh.polygons)


scene = bpy.context.scene
depsgraph = bpy.context.evaluated_depsgraph_get()

log("FILE %s  %.1f MB" % (os.path.basename(bpy.data.filepath), os.path.getsize(bpy.data.filepath) / 1e6))
log("BLENDER %s  saved with %s" % (bpy.app.version_string, ".".join(map(str, bpy.data.version))))
log("UNIT %s scale=%g  ENGINE %s" % (scene.unit_settings.system, scene.unit_settings.scale_length, scene.render.engine))

log("\n== COLLECTIONS ==")
for c in bpy.data.collections:
    log("%s: %d objects, hide_render=%s" % (c.name, len(c.objects), c.hide_render))

log("\n== OBJECT GROUPS (evaluated geometry) ==")
groups = defaultdict(list)
for obj in scene.objects:
    if obj.type not in {"MESH", "CURVE", "SURFACE", "META", "FONT", "CURVES"}:
        log("other: %s type=%s" % (obj.name, obj.type))
        continue
    key = re.sub(r"[\d.]+", "#", obj.name)
    groups[(key, obj.type, obj.hide_render)].append(obj)

total = 0
for (key, kind, hidden), objs in sorted(groups.items(), key=lambda kv: str(kv[0])):
    tris = []
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for obj in objs:
        ev = obj.evaluated_get(depsgraph)
        try:
            mesh = ev.to_mesh()
        except RuntimeError:
            mesh = None
        if mesh is None:
            continue
        tris.append(triangles(mesh))
        for v in mesh.vertices:
            p = ev.matrix_world @ v.co
            for i in range(3):
                lo[i], hi[i] = min(lo[i], p[i]), max(hi[i], p[i])
        ev.to_mesh_clear()
    if not hidden:
        total += sum(tris)
    first = objs[0]
    mats = sorted({s.material.name for o in objs for s in o.material_slots if s.material})
    log("%s  type=%s count=%d hidden=%s" % (key, kind, len(objs), hidden))
    if tris:
        log("   tris total=%d min=%d max=%d" % (sum(tris), min(tris), max(tris)))
        if hi.x >= lo.x:
            log("   bbox min=(%.5f, %.5f, %.5f) max=(%.5f, %.5f, %.5f)" % (*lo, *hi))
    log("   example=%s scale=(%g, %g, %g) modifiers=%s" % (
        first.name, *first.scale, [m.type for m in first.modifiers]))
    log("   materials=%s" % mats)
    if first.type == "MESH":
        d = first.data
        log("   uv=%s  colors=%s  shapekeys=%s" % (
            [u.name for u in d.uv_layers], [a.name for a in d.color_attributes], bool(d.shape_keys)))
log("TOTAL visible tris (without instances): %d" % total)

instances = sum(1 for i in depsgraph.object_instances if i.is_instance)
log("INSTANCES: %d" % instances)

log("\n== MATERIALS ==")
for mat in bpy.data.materials:
    log("%s users=%d" % (mat.name, mat.users))
    if not mat.node_tree:
        continue
    log("   nodes=%s" % sorted({n.bl_idname.replace("ShaderNode", "") for n in mat.node_tree.nodes}))
    for n in mat.node_tree.nodes:
        if n.bl_idname == "ShaderNodeBsdfPrincipled":
            for name in ("Base Color", "Roughness", "Alpha", "Subsurface Weight", "Transmission Weight"):
                s = n.inputs.get(name)
                if s is None:
                    continue
                value = s.default_value
                value = "%.3f" % value if isinstance(value, float) else [round(x, 3) for x in value]
                log("   %s = %s%s" % (name, value, " (linked)" if s.is_linked else ""))
        elif n.bl_idname == "ShaderNodeAttribute":
            log("   attribute: %s" % n.attribute_name)
        elif n.bl_idname == "ShaderNodeValToRGB":
            log("   ramp: %s" % [(round(e.position, 2), [round(x, 3) for x in e.color[:3]]) for e in n.color_ramp.elements])

log("\n== IMAGES ==")
for img in bpy.data.images:
    log("%s %dx%d packed=%s path=%s" % (img.name, img.size[0], img.size[1], bool(img.packed_file), img.filepath))

with open(out_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("LUCENT_REPORT_OK", out_path)
