"""Dress a rigged character for plant work, keeping its skeleton: a coverall made from its own skinned body (so it
moves with every animation), reflective tape bands, gloves, a hard hat and safety glasses fixed to the head bone.

  python3 dress.py -- --in female-mechanic-rigged.fbx --out operator-female-ppe-rigged.fbx
                      [--coverall 0.09,0.14,0.27] [--helmet 0.92,0.92,0.9] [--keep_shirt 0]
"""
import sys, math
import bpy, bmesh, mathutils
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = {a[i][2:]: a[i + 1] for i in range(0, len(a) - 1, 2)}
col = lambda s, d: tuple(float(x) for x in opt.get(s, d).split(","))
COV, HAT = col("coverall", "0.05,0.08,0.17"), col("helmet", "0.92,0.92,0.90")
TOP = col("top", ",".join(map(str, COV))); SPLIT = float(opt.get("split", "0.52"))     # upper garment colour above SPLIT x height
HAS_HAT, HAS_TAPE, HAS_GLASSES = opt.get("hat", "1") == "1", opt.get("tape", "1") == "1", opt.get("glasses", "1") == "1"
GLOVES = opt.get("gloves", "0.55,0.45,0.12"); VEST = opt.get("vest", "")
V = mathutils.Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=opt["in"], automatic_bone_orientation=False)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
body = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
for o in bpy.data.objects: o.animation_data_clear() if o.animation_data else None
for pb in arm.pose.bones: pb.matrix_basis = mathutils.Matrix()
bpy.context.view_layer.update()

def mat(name, c, rough=0.8, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit
    return m

mw = body.matrix_world
Pw = np.array([(mw @ v.co)[:] for v in body.data.vertices]); zmin, zmax = Pw[:, 2].min(), Pw[:, 2].max(); H = zmax - zmin
gname = {g.index: g.name for g in body.vertex_groups}
def dominant(v):
    gs = [(g.weight, gname[g.group]) for g in v.groups]
    return max(gs)[1] if gs else ""
DOM = [dominant(v) for v in body.data.vertices]
HEAD = {"Head", "headfront", "head_end", "neck"}; HANDS = {"LeftHand", "RightHand"}; FEET = {"LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"}

def shell(name, keep, offset, material, smooth=8):
    """a copy of the skinned body, only the vertices whose main bone is in keep, pushed out along the normals"""
    o = body.copy(); o.data = body.data.copy(); o.name = name; bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i, d in enumerate(DOM) if not keep(d, i)], context="VERTS")
    bm.to_mesh(o.data); bm.free()
    o.data.materials.clear(); o.data.materials.append(material)
    for m in list(o.modifiers): o.modifiers.remove(m)
    mask = o.vertex_groups.new(name="_smooth"); gi = {g.index: g.name for g in o.vertex_groups}
    for v in o.data.vertices:
        gs = [(g.weight, gi[g.group]) for g in v.groups if gi[g.group] != "_smooth"]
        top = max(gs)[1] if gs else ""
        if top not in ("LeftShoulder", "RightShoulder", "LeftArm", "RightArm", "neck", "Spine02"): mask.add([v.index], 1.0, "REPLACE")
    sm = o.modifiers.new("smooth", "SMOOTH"); sm.factor = 0.5; sm.iterations = smooth; sm.vertex_group = "_smooth"   # fabric, not the scan's folds
    dp = o.modifiers.new("push", "DISPLACE"); dp.strength = offset; dp.mid_level = 0.0
    am = o.modifiers.new("Armature", "ARMATURE"); am.object = arm
    return o

loc_h = max(body.dimensions)                     # displacement works in the mesh's own units
torso_z = lambda i: Pw[i, 2] < zmin + 0.84 * H
cov = shell("Coverall", lambda d, i: d not in HEAD | HANDS | FEET and torso_z(i), 0.002 * loc_h, mat("coverall", COV, 0.85), smooth=3)
# reflective tape: two bands round the chest and back, one round each upper arm, two round each lower leg
tape = mat("reflective_tape", (0.78, 0.78, 0.74), 0.35, 0.3, 0.15); cov.data.materials.append(tape)
bands = [(0.705, 0.725, None), (0.745, 0.765, None), (0.235, 0.255, "Leg"), (0.285, 0.305, "Leg"), (0.66, 0.68, "Arm")]
cmw = cov.matrix_world; cdom = None
gname_c = {g.index: g.name for g in cov.vertex_groups}
for p in cov.data.polygons:
    zc = (cmw @ p.center).z; f = (zc - zmin) / H
    vs = [cov.data.vertices[k] for k in p.vertices]
    names = {max(((g.weight, gname_c[g.group]) for g in v.groups), default=(0, ""))[1] for v in vs}
    for lo, hi, part in bands:
        if not lo <= f <= hi: continue
        arms = any(n in ("LeftArm", "RightArm", "LeftForeArm", "RightForeArm", "LeftShoulder", "RightShoulder") for n in names)
        ok = (part is None and not arms) or (part == "Leg" and any(n in ("LeftLeg", "RightLeg") for n in names)) or (part == "Arm" and any(n in ("LeftArm", "RightArm") for n in names))
        if ok: p.material_index = 1
# the body under the coverall is removed, so nothing from the original clothes can show through; the coverall is a copy
# of exactly those vertices, so its edges at the neck, wrists and ankles meet the remaining body without a gap
keep_body = [not (d not in HEAD | HANDS | FEET and torso_z(i)) for i, d in enumerate(DOM)]
bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(keep_body[v.index] for v in f.verts)], context="FACES_ONLY")
bm.to_mesh(body.data); bm.free()
if TOP != COV or VEST:
    cov.data.materials.append(mat("top", TOP, 0.85)); ti = len(cov.data.materials) - 1
    if VEST: cov.data.materials.append(mat("vest", col("vest", VEST), 0.6, 0.0, 0.05)); vi = len(cov.data.materials) - 1
    for p in cov.data.polygons:
        if p.material_index == 1: continue
        f = ((cmw @ p.center).z - zmin) / H
        names = {max(((g.weight, gname_c[g.group]) for g in cov.data.vertices[k].groups), default=(0, ""))[1] for k in p.vertices}
        armish = any(n in ("LeftArm", "RightArm", "LeftForeArm", "RightForeArm") for n in names)
        if f >= SPLIT: p.material_index = ti
        if VEST and 0.52 <= f <= 0.80 and not armish: p.material_index = vi
if not HAS_TAPE:
    for p in cov.data.polygons:
        if p.material_index == 1: p.material_index = (ti if (((cmw @ p.center).z - zmin) / H) >= SPLIT and (TOP != COV or VEST) else 0)
gl = shell("Gloves", lambda d, i: d in HANDS, 0.004 * loc_h, mat("gloves", col("gloves", GLOVES), 0.9), smooth=4) if GLOVES != "none" else None

# hard hat and glasses on the head bone
hv = np.array([Pw[i] for i, d in enumerate(DOM) if d in HEAD and Pw[i, 2] > zmin + 0.90 * H])
top = hv[:, 2].max(); cx, cy = hv[:, 0].mean(), hv[:, 1].mean(); r = 0.55 * max(np.ptp(hv[:, 0]), np.ptp(hv[:, 1]))
hb = arm.data.bones["Head"]; fwd_b = arm.data.bones.get("headfront")
fwd = ((arm.matrix_world @ fwd_b.tail_local) - (arm.matrix_world @ hb.head_local)) if fwd_b else V((0, -1, 0)); fwd.z = 0; fwd = fwd.normalized() if fwd.length else V((0, -1, 0))
bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 1.14, segments=40, ring_count=20, location=(cx, cy, top - 0.64 * r))
hat = bpy.context.active_object; hat.name = "HardHat"; hat.scale = (1.0, 1.12, 0.92)
bm = bmesh.new(); bm.from_mesh(hat.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.05 * r], context="VERTS"); bm.to_mesh(hat.data); bm.free()
hat.data.materials.append(mat("hardhat", HAT, 0.4))
bpy.ops.mesh.primitive_cylinder_add(radius=r * 1.18, depth=0.012 * H, location=(cx + fwd.x * 0.25 * r, cy + fwd.y * 0.25 * r, top - 0.68 * r))
brim = bpy.context.active_object; brim.name = "HatBrim"; brim.scale = (1.0, 1.15, 1.0); brim.data.materials.append(hat.data.materials[0])
ey = top - 0.072 * H                              # eye level
front = hv[np.argmax(hv @ np.array([fwd.x, fwd.y, 0]))]
bpy.ops.mesh.primitive_cube_add(size=1, location=(cx + fwd.x * (abs((front[:2] - [cx, cy]) @ [fwd.x, fwd.y]) + 0.004 * H), cy + fwd.y * (abs((front[:2] - [cx, cy]) @ [fwd.x, fwd.y]) + 0.004 * H), ey))
gs = bpy.context.active_object; gs.name = "SafetyGlasses"; gs.scale = (0.11 * H * abs(fwd.y) + 0.006 * H * abs(fwd.x), 0.11 * H * abs(fwd.x) + 0.006 * H * abs(fwd.y), 0.022 * H)
gs.data.materials.append(mat("glasses", (0.35, 0.4, 0.42), 0.08, 0.0))
for o in [o for o, k in ((hat, HAS_HAT), (brim, HAS_HAT), (gs, HAS_GLASSES)) if not k]: bpy.data.objects.remove(o, do_unlink=True)
for o in [o for o, k in ((hat, HAS_HAT), (brim, HAS_HAT), (gs, HAS_GLASSES)) if k]:
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE"); arm.data.bones.active = hb; bpy.ops.object.parent_set(type="BONE", keep_transform=True); bpy.ops.object.mode_set(mode="OBJECT")

# bake the smoothing and push into the shells (FBX keeps only the armature deform), then export
for o in [x for x in (cov, gl) if x]:
    bpy.context.view_layer.objects.active = o
    for n in ("smooth", "push"): bpy.ops.object.modifier_apply(modifier=n)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.fbx(filepath=opt["out"], use_selection=True, add_leaf_bones=False, path_mode="COPY", embed_textures=True, bake_anim=False)
print("dress: wrote", opt["out"], "height", round(H, 3), "coverall faces", len(cov.data.polygons))
