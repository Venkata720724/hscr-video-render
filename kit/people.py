"""HSCR people: MPFB2 (MakeHuman Plugin For Blender, CC0 bodies) + Mixamo-named rig with finger bones + garments made here
(coverall or shirt and trousers, hi-vis vest, hard hat with the HSCR logo, safety glasses, gloves, work boots or shoes, lab coat).
   blender -b --factory-startup -P people.py -- <preset> <out.blend>        presets: see PRESETS below
Needs: the MPFB extension installed (bl_ext.user_default.mpfb) and the MakeHuman eye asset (env MH_DATA, default ./mh_data)."""
import bpy, bmesh, addon_utils, sys, os, importlib, math, mathutils, random
V = mathutils.Vector
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
PRESET_NAME = ARGS[0] if ARGS else "operator-male-ppe"
OUT = ARGS[1] if len(ARGS) > 1 else f"/tmp/{PRESET_NAME}.blend"
KIT = os.path.dirname(os.path.abspath(__file__))
NAVY, WHITE, GREY = (0.022, 0.032, 0.075), (0.80, 0.80, 0.76), (0.16, 0.16, 0.17)
PRESETS = {
  # body: MakeHuman macros; top/bottom: garment colours (same = coverall); hat: hard hat colour or None; vest: colour or None
  "operator-male-ppe":   dict(body=dict(gender=1.0, age=0.5, muscle=0.6, weight=0.55, height=0.5, african=0.34, asian=0.36, caucasian=0.30),
                              skin=(0.235, 0.125, 0.078), top=NAVY, bottom=NAVY, hat=WHITE, vest=(0.85, 0.22, 0.02), glasses=True, gloves=True, feet="boot", hair="crop", tape=True),
  "operator-female-ppe": dict(body=dict(gender=0.0, age=0.45, muscle=0.5, weight=0.5, height=0.55, african=0.3, asian=0.4, caucasian=0.3),
                              skin=(0.26, 0.145, 0.09), top=NAVY, bottom=NAVY, hat=WHITE, vest=(0.85, 0.22, 0.02), glasses=True, gloves=True, feet="boot", hair="bun", tape=True),
  "engineer-male-site":  dict(body=dict(gender=1.0, age=0.6, muscle=0.5, weight=0.6, height=0.55, african=0.3, asian=0.45, caucasian=0.25),
                              skin=(0.25, 0.14, 0.088), top=(0.32, 0.45, 0.62), bottom=(0.06, 0.07, 0.09), hat=(0.08, 0.20, 0.55), vest=(0.55, 0.75, 0.02), glasses=True, gloves=False, feet="boot", hair="crop", tape=False),
  "hse-officer-male":    dict(body=dict(gender=1.0, age=0.65, muscle=0.55, weight=0.6, height=0.5, african=0.35, asian=0.4, caucasian=0.25),
                              skin=(0.22, 0.115, 0.072), top=(0.78, 0.78, 0.76), bottom=NAVY, hat=(0.10, 0.45, 0.12), vest=(0.55, 0.75, 0.02), glasses=True, gloves=False, feet="boot", hair="crop", tape=False),
  "engineer-male-office": dict(body=dict(gender=1.0, age=0.55, muscle=0.45, weight=0.6, height=0.55, african=0.3, asian=0.45, caucasian=0.25),
                              skin=(0.25, 0.14, 0.088), top=(0.50, 0.62, 0.78), bottom=GREY, hat=None, vest=None, glasses=False, gloves=False, feet="shoe", hair="crop", tape=False),
  "dcs-operator-female": dict(body=dict(gender=0.0, age=0.4, muscle=0.45, weight=0.5, height=0.62, african=0.3, asian=0.45, caucasian=0.25),
                              skin=(0.27, 0.15, 0.095), top=NAVY, bottom=(0.05, 0.05, 0.06), hat=None, vest=None, glasses=False, gloves=False, feet="shoe", hair="bun", tape=False),
  "lab-chemist-female":  dict(body=dict(gender=0.0, age=0.5, muscle=0.45, weight=0.5, height=0.5, african=0.3, asian=0.45, caucasian=0.25),
                              skin=(0.26, 0.145, 0.09), top=(0.45, 0.30, 0.40), bottom=(0.06, 0.06, 0.08), hat=None, vest=None, glasses=True, gloves=False, feet="shoe", hair="bun", tape=False, coat=True),
}
# indoor variants (meetings, reviews): the same people without hard hat, vest, glasses and boots
PRESETS["engineer-male-meeting"] = dict(PRESETS["engineer-male-site"], hat=None, vest=None, glasses=False, feet="shoe")
PRESETS["hse-officer-meeting"] = dict(PRESETS["hse-officer-male"], hat=None, vest=None, glasses=False, feet="shoe")
PRESETS["engineer-female-office"] = dict(PRESETS["dcs-operator-female"], top=(0.72, 0.74, 0.78), bottom=(0.12, 0.13, 0.16),
                                         body=dict(PRESETS["dcs-operator-female"]["body"], age=0.55, height=0.5, weight=0.55))
PR = PRESETS[PRESET_NAME]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
def imp(p, k): return getattr(importlib.import_module("bl_ext.user_default.mpfb." + p), k)
HS = imp("services.humanservice", "HumanService"); TS = imp("services.targetservice", "TargetService")
HOP = imp("entities.objectproperties", "HumanObjectProperties")
h = HS.create_human()
for k, v in dict(proportions=0.6, **PR["body"]).items():
    HOP.set_value(k, v, entity_reference=h)
TS.reapply_macro_details(h)
rig = HS.add_builtin_rig(h, "mixamo")
D = os.environ.get("MH_DATA", os.path.join(KIT, "mh_data")).rstrip("/") + "/"
eyes = HS.add_mhclo_asset(D + "eyes/high-poly/high-poly.mhclo", h, asset_type="Eyes", material_type="PROCEDURAL_EYES")
bpy.context.view_layer.update()

# ---------- bake the shape keys into the body (keeps vertex groups) ----------
bpy.context.view_layer.objects.active = h
for o in bpy.context.selected_objects: o.select_set(False)
h.select_set(True)
if h.data.shape_keys:
    sk = h.shape_key_add(name="mix", from_mix=True)
    for kb in list(h.data.shape_keys.key_blocks):
        if kb.name != "mix": h.shape_key_remove(kb)
    h.shape_key_remove(h.data.shape_keys.key_blocks["mix"])
for m in list(h.modifiers):
    if m.type == "MASK" or "helper" in m.name.lower(): h.modifiers.remove(m)
me = h.data; mw = h.matrix_world
B = {b.name.split(":")[-1]: b for b in rig.data.bones}
def bh(n): return rig.matrix_world @ B[n].head_local
def bt(n): return rig.matrix_world @ B[n].tail_local
gi = {g.name: g.index for g in h.vertex_groups}
def ingroup(v, name, w=0.5): return any(g.group == gi[name] and g.weight > w for g in v.groups)

# delete all helper geometry from the body except tights (used for the coverall), keep a copy for garments
helpers = [n for n in gi if n.startswith("helper-")]
src = h.copy(); src.data = h.data.copy(); bpy.context.collection.objects.link(src); src.name = "garment_src"
bm = bmesh.new(); bm.from_mesh(me); dl = bm.verts.layers.deform.active
bad = [v for v in bm.verts if any(gi[n] in v[dl] and v[dl][gi[n]] > 0.5 for n in helpers + ["JointCubes"])]
bmesh.ops.delete(bm, geom=bad, context="VERTS"); bm.to_mesh(me); bm.free()
me.update()

# ---------- skin: colour attribute layers (lips, brows, stubble) + matte skin shader ----------
ev = [eyes.matrix_world @ v.co for v in eyes.data.vertices]
le = sum((p for p in ev if p.x > 0), V()) / len([p for p in ev if p.x > 0]); re_ = sum((p for p in ev if p.x <= 0), V()) / len([p for p in ev if p.x <= 0])
eyec = (le + re_) / 2; eyeR = (le - re_).length / 2
head_up = (bt("Head") - bh("Head")).normalized() if False else V((0, 0, 1))
fwd = V((0, -1, 0))
attr = me.color_attributes.new("skinmask", "FLOAT_COLOR", "POINT")
gl = {g.name: g.index for g in h.vertex_groups}
for v in me.vertices:
    p = mw @ v.co; r = g = b = 0.0
    if any(gg.group == gl.get("lips") and gg.weight > 0.3 for gg in v.groups): r = 1.0
    for e in ():                   # (painted brows replaced by real brow geometry on the brow ridge, below)
        d = p - e
        if d.y < -0.005:
            u = abs(d.x) ; z = d.z - 0.030 - 0.010 * math.cos(min(1.0, abs(d.x) / 0.03) * math.pi / 2) + 0.008 * (abs(d.x) / 0.03)
            if u < 0.034 and abs(z) < 0.0075: g = max(g, (1 - abs(z) / 0.0075) ** 0.7 * (1 - (u / 0.034) ** 3))
    d = p - eyec              # stubble shadow: jaw, chin, upper lip
    if PR['body']['gender'] > 0.5 and d.y < 0 and -0.115 < d.z < -0.035 and abs(d.x) < 0.06 and r < 0.5:
        b = min(1, ((-0.035 - d.z) / 0.02)) * min(1, (0.06 - abs(d.x)) / 0.015) * 0.6
    attr.data[v.index].color = (r, g, b, 1)
import bmesh as _bm
_b = _bm.new(); _b.from_mesh(me); _b.verts.ensure_lookup_table()
cols = [list(attr.data[i].color) for i in range(len(me.vertices))]
for _ in range(3):
    new = []
    for v in _b.verts:
        nb = [e.other_vert(v).index for e in v.link_edges]
        c = cols[v.index]; g = (c[1] * 2 + sum(cols[j][1] for j in nb)) / (2 + len(nb)); bb = (c[2] * 2 + sum(cols[j][2] for j in nb)) / (2 + len(nb))
        new.append([c[0], g, bb, 1])
    cols = new
_b.free()
for i, c in enumerate(cols): attr.data[i].color = (c[0], min(1.0, c[1] * 1.3), c[2], 1)
def skin_mat():
    m = bpy.data.materials.new("skin"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    P = N["Principled BSDF"]
    A = N.new("ShaderNodeAttribute"); A.attribute_name = "skinmask"; S = N.new("ShaderNodeSeparateColor"); L.new(A.outputs[0], S.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 180; nz.inputs["Detail"].default_value = 6
    tone = N.new("ShaderNodeMix"); tone.data_type = "RGBA"; tone.inputs[6].default_value = (*PR["skin"], 1); tone.inputs[7].default_value = (*[c * 1.15 for c in PR["skin"]], 1)
    L.new(nz.outputs[0], tone.inputs[0])
    lip = N.new("ShaderNodeMix"); lip.data_type = "RGBA"; L.new(S.outputs[0], lip.inputs[0]); L.new(tone.outputs[2], lip.inputs[6]); lip.inputs[7].default_value = (0.16, 0.065, 0.05, 1)
    stb = N.new("ShaderNodeMix"); stb.data_type = "RGBA"; L.new(S.outputs[2], stb.inputs[0]); L.new(lip.outputs[2], stb.inputs[6]); stb.inputs[7].default_value = (0.10, 0.065, 0.05, 1)
    brw = N.new("ShaderNodeMix"); brw.data_type = "RGBA"; L.new(S.outputs[1], brw.inputs[0]); L.new(stb.outputs[2], brw.inputs[6]); brw.inputs[7].default_value = (0.018, 0.012, 0.009, 1)
    L.new(brw.outputs[2], P.inputs["Base Color"])
    P.inputs["Roughness"].default_value = 0.52
    P.inputs["Subsurface Weight"].default_value = 0.18; P.inputs["Subsurface Radius"].default_value = (0.9, 0.35, 0.2)
    P.inputs["Subsurface Scale"].default_value = 0.004
    P.inputs["Specular IOR Level"].default_value = 0.35
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08; bp.inputs["Distance"].default_value = 0.0004
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 900; L.new(n2.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], P.inputs["Normal"])
    return m
me.materials.clear(); me.materials.append(skin_mat())
# eyes: brown iris
em = eyes.data.materials[0]
for n in em.node_tree.nodes:
    if n.type == "GROUP" and "IrisMajorColor" in n.inputs:
        n.inputs["IrisMajorColor"].default_value = (0.09, 0.045, 0.02, 1); n.inputs["IrisMinorColor"].default_value = (0.035, 0.018, 0.008, 1)
        n.inputs["EyeWhiteColor"].default_value = (0.75, 0.72, 0.68, 1)

# ---------- materials for garments ----------
def cloth(name, col, rough=0.85, scale=420, bumpk=0.25):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; P = N["Principled BSDF"]
    P.inputs["Base Color"].default_value = (*col, 1); P.inputs["Roughness"].default_value = rough
    P.inputs["Specular IOR Level"].default_value = 0.25; P.inputs["Sheen Weight"].default_value = 0.08
    w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.inputs["Scale"].default_value = scale; w.inputs["Distortion"].default_value = 2
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 12; nz.inputs["Detail"].default_value = 3
    mx = N.new("ShaderNodeMath"); mx.operation = "ADD"; L.new(w.outputs[1], mx.inputs[0]); L.new(nz.outputs[0], mx.inputs[1])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bumpk; bp.inputs["Distance"].default_value = 0.002
    L.new(mx.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], P.inputs["Normal"])
    cv = N.new("ShaderNodeMix"); cv.data_type = "RGBA"; cv.inputs[6].default_value = (*[c * 0.85 for c in col], 1); cv.inputs[7].default_value = (*col, 1)
    L.new(nz.outputs[0], cv.inputs[0]); L.new(cv.outputs[2], P.inputs["Base Color"])
    return m
def plain(name, col, rough=0.5, metal=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; P = m.node_tree.nodes["Principled BSDF"]
    P.inputs["Base Color"].default_value = (*col, 1); P.inputs["Roughness"].default_value = rough; P.inputs["Metallic"].default_value = metal
    return m
M_cov = cloth("garment_top", PR["top"]); M_bot = cloth("garment_bottom", PR["bottom"]); M_belt = plain("belt", (0.02, 0.015, 0.012), 0.5)
M_tape = plain("retro_tape", (0.55, 0.56, 0.55), 0.35, 0.6)
M_vest = cloth("vest_hivis", PR["vest"] or (0.85, 0.22, 0.02), 0.8, 900, 0.15)
M_boot = plain("boot_leather", (0.05, 0.035, 0.025) if PR["feet"] == "boot" else (0.012, 0.011, 0.011), 0.55 if PR["feet"] == "boot" else 0.35)
M_sole = plain("boot_sole", (0.02, 0.02, 0.02), 0.9)
M_glove = cloth("glove", (0.62, 0.5, 0.3), 0.9, 700, 0.3)
M_hat = plain("hardhat", PR["hat"] or WHITE, 0.38)
M_glass = bpy.data.materials.new("glass_lens"); M_glass.use_nodes = True
Pg = M_glass.node_tree.nodes["Principled BSDF"]; Pg.inputs["Transmission Weight"].default_value = 1; Pg.inputs["Roughness"].default_value = 0.05
Pg.inputs["Base Color"].default_value = (0.85, 0.88, 0.9, 1)
M_frame = plain("glass_frame", (0.02, 0.02, 0.025), 0.4)
M_hair = cloth("hair", (0.012, 0.009, 0.007), 0.6, 1500, 0.6)

# ---------- garment helpers ----------
def extract(name, keep, push, smooth=2, mat=None, solid=0.0025, subsurf=1, cuts=()):
    """New object from the garment source verts where keep(world_pos, vert) is True, pushed out along normals."""
    o = src.copy(); o.data = src.data.copy(); o.name = name; bpy.context.collection.objects.link(o)
    o.modifiers.clear()
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    dl = bm.verts.layers.deform.active
    def gw(v, n): return v[dl].get(gi[n], 0.0) if n in gi else 0.0
    kill = [v for v in bm.verts if not keep(mw @ v.co, v, gw)]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    mi = mw.inverted_safe(); n3 = mi.to_3x3()
    for c in cuts:          # clean straight garment edges: cut along planes, drop the outer side (only inside the cut's region)
        pc, pn = c[0], c[1]; reg = c[2] if len(c) > 2 else (lambda p: True)
        fs = [f for f in bm.faces if reg(mw @ f.calc_center_median())]
        vs = list({v for f in fs for v in f.verts}); es = list({e for f in fs for e in f.edges})
        bmesh.ops.bisect_plane(bm, geom=vs + es + fs, dist=1e-5,
                               plane_co=mi @ V(pc), plane_no=(n3 @ V(pn)).normalized(), clear_outer=True)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.normal_update()
    for v in bm.verts:
        p = mw @ v.co; v.co += v.normal * (push(p) if callable(push) else push) / mw.to_scale()[0]
    inner = [v for v in bm.verts if not v.is_boundary]
    for _ in range(smooth): bmesh.ops.smooth_vert(bm, verts=inner, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(o.data); bm.free()
    o.data.materials.clear(); mat and o.data.materials.append(mat)
    if solid: s = o.modifiers.new("solid", "SOLIDIFY"); s.thickness = solid / mw.to_scale()[0]; s.offset = 1
    if subsurf: ss = o.modifiers.new("sub", "SUBSURF"); ss.levels = ss.render_levels = subsurf
    a = o.modifiers.new("Armature", "ARMATURE"); a.object = rig
    if name == "gloves": a.use_deform_preserve_volume = True
    o.parent = h.parent if h.parent else rig
    o.matrix_world = mw
    for p in o.data.polygons: p.use_smooth = True
    return o

wristL, wristR = bh("LeftHand"), bh("RightHand")
elbL = bh("LeftForeArm"); elbR = bh("RightForeArm")
ankle = bh("LeftFoot").z; neck = bh("Neck")
def arm_t(p, side):        # position along forearm, 1 = wrist
    e, w = (elbL, wristL) if side == "L" else (elbR, wristR)
    ax = w - e; return (p - e).dot(ax) / ax.length_squared
def side(p): return "L" if p.x > 0 else "R"
def in_arm(p): return p.z > 0.7 and abs(p.x) > (0.17 if p.z > 1.05 else 0.25)
def beyond_wrist(p, cut=0.97): return in_arm(p) and arm_t(p, side(p)) > cut
SHOE = PR['feet'] == 'shoe'
boot_top = ankle + (0.035 if SHOE else 0.12)
cov_bottom = ankle + (-0.005 if SHOE else 0.03)

# coverall: tights helper, from boot top to neck, to the wrist
def cov_keep(p, v, gw):
    return gw(v, "helper-tights") > 0.5 and p.z > cov_bottom - 0.05 and not beyond_wrist(p, 1.02)
def wrist_cut(sd, t):
    e, w = (elbL, wristL) if sd == "L" else (elbR, wristR)
    return (e.lerp(w, t), (w - e).normalized(), lambda p, sd=sd: in_arm(p) and side(p) == sd)
cov_cuts = [((0, 0, cov_bottom), (0, 0, -1), lambda p: p.z < 0.6), wrist_cut("L", 0.95), wrist_cut("R", 0.95), (neck + V((0, 0, 0.012)), (0, -0.45, 1), lambda p: p.z > neck.z - 0.12 and not in_arm(p))]
def cov_push(p):
    if in_arm(p): return 0.012 - 0.006 * max(0.0, min(1.0, (arm_t(p, side(p)) - 0.75) / 0.18))
    if p.z < 0.95: return 0.016 + 0.010 * max(0, (0.6 - p.z) / 0.6) + 0.010 * max(0, (0.25 - p.z) / 0.15)
    return 0.010
cov = extract("coverall", cov_keep, cov_push, 3, M_cov, 0.003, cuts=cov_cuts)
# hide body under the coverall/boots/gloves with a mask group
hid = h.vertex_groups.new(name="covered")
def _hand(v): return sum(g.weight for g in v.groups if h.vertex_groups[g.group].name.startswith(("mixamorig:LeftHand", "mixamorig:RightHand")))
CN = V((0, -0.45, 1)).normalized(); CP = neck + V((0, 0, 0.012))
idx = [v.index for v in me.vertices if ((mw @ v.co) - CP).dot(CN) < -0.03 and (PR["gloves"] or not (in_arm(mw @ v.co) and (arm_t(mw @ v.co, side(mw @ v.co)) > 0.93 or _hand(v) > 0.5)))]
hid.add(idx, 1.0, "REPLACE")
mk = h.modifiers.new("hide_covered", "MASK"); mk.vertex_group = "covered"; mk.invert_vertex_group = True
# move mask before armature not needed (mask is topology only)

# gloves: hand surface beyond the wrist (finger bones drive them)
def glove_keep(p, v, gw):
    return gw(v, "body") > 0.5 and beyond_wrist(p, 0.86)
def handw(v, gw): return sum(gw(v, n) for n in gi if n.startswith("mixamorig:LeftHand") or n.startswith("mixamorig:RightHand"))
glove = None if not PR["gloves"] else extract("gloves", lambda p, v, gw: (gw(v, "helper-tights") < 0.5 and gw(v, "HelperGeometry") < 0.5 and in_arm(p) and (arm_t(p, side(p)) > 0.86 or handw(v, gw) > 0.6) and (gw(v, "body") > 0.3 or gw(v, "fingernails") > 0.1)) or False, 0.0026, 1, M_glove, 0.0)
# boots: lofted work boots (foot part along the foot, shaft around the ankle, thick sole), weighted to leg/foot/toe bones
def build_boot(sd):
    pre = "Left" if sd == "L" else "Right"
    A = bh(pre + "Foot"); T = bh(pre + "ToeBase")
    fd = V((T.x - A.x, T.y - A.y, 0)).normalized(); lat = V((-fd.y, fd.x, 0))
    pts = [mw @ v.co for v in me.vertices if (mw @ v.co).z < A.z + 0.03 and ((mw @ v.co).x > 0) == (sd == "L") and (mw @ v.co).z < 0.3]
    pr = [((p - A).dot(fd), (p - A).dot(lat), p.z) for p in pts]
    s0, s1 = min(q[0] for q in pr) - 0.012, max(q[0] for q in pr) + 0.016
    bm = bmesh.new(); NS, NR = 22, 20; rings = []
    for i in range(NS + 1):
        sv = s0 + (s1 - s0) * i / NS
        band = [q for q in pr if abs(q[0] - sv) < (s1 - s0) / NS * 1.2] or [(sv, 0, 0.03)]
        l0, l1 = min(q[1] for q in band), max(q[1] for q in band); ztop = max(q[2] for q in band)
        f = i / NS
        hw = (l1 - l0) / 2 + 0.011; lc = (l0 + l1) / 2
        zt = max(ztop + 0.012, 0.055 if f > 0.75 else 0.06)
        if f > 0.82: zt = 0.03 + (zt - 0.03) * max(0.0, math.cos((f - 0.82) / 0.18 * math.pi / 2)) ** 0.6   # rounded toe cap
        if i == 0 or i == NS: hw *= 0.55
        ring = []
        for k in range(NR):
            t = 2 * math.pi * k / NR; c, sn = math.cos(t), math.sin(t)
            x = lc + hw * (abs(c) ** 0.5) * (1 if c >= 0 else -1)
            z = 0.012 + (zt - 0.012) * (0.5 + 0.5 * (abs(sn) ** 0.45) * (1 if sn >= 0 else -1))
            ring.append(bm.verts.new(A + fd * sv + lat * x + V((0, 0, z - A.z))))
        rings.append(ring)
    for i in range(NS):
        for k in range(NR): bm.faces.new((rings[i][k], rings[i][(k + 1) % NR], rings[i + 1][(k + 1) % NR], rings[i + 1][k]))
    for r in (rings[0], rings[-1]): bm.faces.new(r if r is rings[-1] else r[::-1])
    # shaft
    leg = [mw @ v.co for v in me.vertices if A.z - 0.02 < (mw @ v.co).z < boot_top + 0.06 and ((mw @ v.co).x > 0) == (sd == "L") and abs((mw @ v.co).x) < 0.2]
    sh = []
    NZ = 8
    for j in range(NZ + 1):
        z = A.z - 0.03 + (boot_top + 0.03 - (A.z - 0.03)) * j / NZ
        band = [p for p in leg if abs(p.z - z) < 0.02] or leg
        cx = (min(p.x for p in band) + max(p.x for p in band)) / 2; cy = (min(p.y for p in band) + max(p.y for p in band)) / 2
        rx = (max(p.x for p in band) - min(p.x for p in band)) / 2 + 0.010; ry = (max(p.y for p in band) - min(p.y for p in band)) / 2 + 0.010
        sh.append([bm.verts.new(V((cx + rx * math.cos(2 * math.pi * k / NR), cy + ry * math.sin(2 * math.pi * k / NR), z))) for k in range(NR)])
    for j in range(NZ):
        for k in range(NR): bm.faces.new((sh[j][k], sh[j][(k + 1) % NR], sh[j + 1][(k + 1) % NR], sh[j + 1][k]))
    # sole: slab under the foot outline
    out = [(A + fd * (s0 + (s1 - s0) * i / NS)) for i in range(NS + 1)]
    sole_top, sole_bot = [], []
    for i in range(NS + 1):
        band = [q for q in pr if abs(q[0] - (s0 + (s1 - s0) * i / NS)) < (s1 - s0) / NS * 1.2] or [(0, 0, 0)]
        l0, l1 = min(q[1] for q in band) - 0.014, max(q[1] for q in band) + 0.014
        if i == 0 or i == NS: l0, l1 = l0 * 0.6 + l1 * 0.4 - 0.004, l1 * 0.6 + l0 * 0.4 + 0.004
        for z, lst in ((0.016, sole_top), (0.0, sole_bot)):
            lst.append((bm.verts.new(out[i] + lat * l0 + V((0, 0, z - A.z))), bm.verts.new(out[i] + lat * l1 + V((0, 0, z - A.z)))))
    nsole0 = len(bm.faces)
    for i in range(NS):
        for lst in (sole_top, sole_bot):
            bm.faces.new((lst[i][0], lst[i][1], lst[i + 1][1], lst[i + 1][0]))
        for side_ in (0, 1):
            bm.faces.new((sole_top[i][side_], sole_top[i + 1][side_], sole_bot[i + 1][side_], sole_bot[i][side_]))
    for i in (0, NS): bm.faces.new((sole_top[i][0], sole_top[i][1], sole_bot[i][1], sole_bot[i][0]))
    nsole1 = len(bm.faces)
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new("boot_" + sd); bm.to_mesh(mesh); bm.free()
    o = bpy.data.objects.new("boot_" + sd, mesh); bpy.context.collection.objects.link(o)
    o.data.materials.append(M_boot); o.data.materials.append(M_sole)
    for p in o.data.polygons:
        p.use_smooth = True
        if nsole0 <= p.index < nsole1: p.material_index = 1; p.use_smooth = False
    # weights: leg / foot / toe by position along the foot
    gL, gF, gT = (o.vertex_groups.new(name="mixamorig:" + pre + n) for n in ("Leg", "Foot", "ToeBase"))
    tprj = (T - A).dot(fd)
    for v in o.data.vertices:
        p = v.co; sv = (p - A).dot(fd)
        wleg = max(0, min(1, (p.z - (A.z + 0.01)) / 0.05)); wtoe = max(0, min(1, (sv - tprj + 0.01) / 0.03)) * (1 - wleg)
        wf = max(0, 1 - wleg - wtoe)
        for g, w in ((gL, wleg), (gF, wf), (gT, wtoe)):
            if w > 0: g.add([v.index], w, "REPLACE")
    sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = sub.render_levels = 1
    a = o.modifiers.new("Armature", "ARMATURE"); a.object = rig; o.parent = rig
    return o
boot = [build_boot("L"), build_boot("R")]
# hair: scalp cap, very short crop
FEM = PR["body"]["gender"] < 0.5
def hair_keep(p, v, gw):
    if gw(v, "ears") > 0.2 or (gw(v, "body") < 0.5 and gw(v, "scalp") < 0.3): return False
    if gw(v, "scalp") > 0.3: return True
    if p.z < neck.z + 0.05: return False
    # hairline: high on the forehead, lower over the temples, down to the nape at the back
    return (p.z - le.z) > (0.075 if not FEM else 0.07) - 1.15 * (p.y - eyec.y) - (0.0 if p.y < eyec.y + 0.05 else 0.02)
hair = extract("hair", hair_keep,
               0.008 if FEM else 0.0065, 2, M_hair, 0.0, 1)


# ---------- rigid PPE on the head bone ----------
hb = rig.data.bones["mixamorig:Head"]
def parent_head(o):
    o.parent = rig; o.parent_type = "BONE"; o.parent_bone = "mixamorig:Head"
    o.matrix_parent_inverse = (rig.matrix_world @ mathutils.Matrix.Translation(hb.tail_local - hb.head_local) @ hb.matrix_local).inverted() if False else (rig.matrix_world @ hb.matrix_local @ mathutils.Matrix.Translation((0, hb.length, 0))).inverted()
zs = [(mw @ v.co) for v in me.vertices if any(g.group == gl["scalp"] for g in v.groups)]
top = max(p.z for p in zs); cx = sum(p.x for p in zs) / len(zs); cy = sum(p.y for p in zs) / len(zs)
headw = max(p.x for p in zs) - min(p.x for p in zs)
# hard hat: shell + brim + ridge, sits on the head (bottom at brow level)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1)
hat = bpy.context.object; hat.name = "hardhat"
bmh = bmesh.new(); bmh.from_mesh(hat.data)
bmesh.ops.delete(bmh, geom=[v for v in bmh.verts if v.co.z < -0.02], context="VERTS"); bmh.to_mesh(hat.data); bmh.free()
R = 0.112
hat.scale = (R * 0.95, R * 1.16, R * 0.93); hat.location = (cx, cy + 0.002, top - 0.068)
s = hat.modifiers.new("s", "SOLIDIFY"); s.thickness = 0.03; s.offset = 1
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1, depth=0.006)
brim = bpy.context.object; brim.name = "hat_brim"; brim.scale = (R * 1.02, R * 1.24, 1)
brim.location = (cx, cy - 0.012, top - 0.072)
bpy.ops.mesh.primitive_cube_add(size=1); rid = bpy.context.object; rid.name = "hat_ridge"
rid.scale = (0.018, R * 2.1, 0.012); rid.location = (cx, cy + 0.008, top - 0.072 + R * 0.93 + 0.004)
bv = rid.modifiers.new("b", "BEVEL"); bv.width = 0.005; bv.segments = 3
bpy.data.objects.remove(rid, do_unlink=True)
for o in (hat, brim):
    o.data.materials.append(M_hat)
    for p in o.data.polygons: p.use_smooth = True
    parent_head(o)
LOGO = os.path.join(KIT, "assets_kit", "logo", "hscr_badge.png")
def logo_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; Pn = N["Principled BSDF"]
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(LOGO); t.extension = "CLIP"
    L.new(t.outputs["Color"], Pn.inputs["Base Color"]); L.new(t.outputs["Alpha"], Pn.inputs["Alpha"]); Pn.inputs["Roughness"].default_value = 0.45
    try: m.blend_method = "HASHED"
    except Exception: pass
    return m
if PR["hat"]:          # HSCR badge on the front of the hard hat, wrapped onto the shell
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=8, size=1)
    dec = bpy.context.object; dec.name = "hat_logo"; dec.rotation_euler = (math.radians(80), 0, 0)
    dec.scale = (0.042, 0.042, 1); dec.location = (cx, cy + 0.008 - R * 1.12 - 0.01, top - 0.072 + R * 0.42)
    sw = dec.modifiers.new("wrap", "SHRINKWRAP"); sw.target = hat; sw.wrap_method = "PROJECT"; sw.use_negative_direction = True; sw.use_positive_direction = True; sw.offset = 0.0012
    dec.data.materials.append(logo_mat("hat_logo")); parent_head(dec)
else:
    for o in (hat, brim): bpy.data.objects.remove(o, do_unlink=True)
if PR["hair"] in ("bun", "pony"):     # hair gathered at the back of the head
    back = V((cx, cy + 0.085, top - 0.085))
    if PR["hair"] == "bun":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.038, location=back + V((0, 0.012, 0.01))); bn = bpy.context.object; bn.scale = (1.0, 0.8, 0.85)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.026, radius2=0.012, depth=0.20, location=back + V((0, 0.03, -0.09))); bn = bpy.context.object
        bn.rotation_euler = (math.radians(-18), 0, 0)
        ss = bn.modifiers.new("s", "SUBSURF"); ss.levels = ss.render_levels = 1
    bn.name = "hair_" + PR["hair"]; bn.data.materials.append(M_hair)
    for p in bn.data.polygons: p.use_smooth = True
    parent_head(bn)
# ---------- eyebrows: tapered hair ribbons lying on the brow ridge, shaped like real brows ----------
from mathutils.bvhtree import BVHTree
_dg = bpy.context.evaluated_depsgraph_get(); _he = h.evaluated_get(_dg); _bvh = BVHTree.FromObject(_he, _dg); _mwi = h.matrix_world.inverted()
M_brow = bpy.data.materials.new("brow"); M_brow.use_nodes = True
_bp = M_brow.node_tree.nodes["Principled BSDF"]; _bp.inputs["Base Color"].default_value = (0.032, 0.022, 0.016, 1); _bp.inputs["Roughness"].default_value = 0.85
_bp.inputs["Specular IOR Level"].default_value = 0.2
bm_b = bmesh.new(); N_ = 16
for e in (le, re_):
    s = 1 if e.x > eyec.x else -1; rows = []
    for k in range(N_ + 1):
        t = k / N_
        x = e.x + s * (-0.016 + 0.043 * t)                                   # from above the inner corner to past the outer corner
        z = e.z + 0.0175 + 0.0075 * math.sin(math.pi * min(1.0, t / 0.62) / 2) - 0.0055 * max(0.0, t - 0.62) / 0.38   # arch peaks two-thirds out
        o_ = _mwi @ V((x, e.y - 0.25, z)); hit = _bvh.ray_cast(o_, V((0, 1, 0)), 0.5)
        if hit[0] is None: continue
        pw = h.matrix_world @ hit[0]; n = (h.matrix_world.to_3x3() @ hit[1]).normalized()
        w = (0.0045 if PR['body']['gender'] < 0.5 else 0.0056) * (1 - t) ** 0.6 * (0.6 if t < 0.08 else 1) + 0.0013      # thick at the head of the brow, tapering to the tail
        up = (V((0, 0, 1)) - n * n.z).normalized()
        c = pw + n * 0.0009
        rows.append([bm_b.verts.new(c + up * w * 0.45), bm_b.verts.new(c - up * w * 0.55)])
    for a, b in zip(rows, rows[1:]): bm_b.faces.new((a[0], a[1], b[1], b[0]))
me_b = bpy.data.meshes.new("brows"); bm_b.to_mesh(me_b); bm_b.free()
brows = bpy.data.objects.new("brows", me_b); bpy.context.collection.objects.link(brows); me_b.materials.append(M_brow)
for pg in me_b.polygons: pg.use_smooth = True
_sb = brows.modifiers.new("s", "SOLIDIFY"); _sb.thickness = 0.0007; _sb.offset = 1
parent_head(brows)
GLASSES = PR['glasses']
# safety glasses: one curved wrap-around shield, black top bar and temple arms (curves)
def gl_pt(th, z, rr=0.078):
    c = eyec + V((0, 0.048, 0)); return c + V((math.sin(th) * rr, -math.cos(th) * rr, z))
me_l = bpy.data.meshes.new("lens"); bml = bmesh.new(); NU, NV = 48, 10; rows = []
for j in range(NV + 1):
    row = []
    for i in range(NU + 1):
        th = math.radians(-78 + 156 * i / NU)
        zb = -0.021 + 0.011 * math.exp(-(math.degrees(th) / 11) ** 2) + 0.004 * (abs(math.degrees(th)) / 78) ** 2
        zt = 0.018 - 0.003 * (abs(math.degrees(th)) / 78) ** 2
        z = zb + (zt - zb) * j / NV
        row.append(bml.verts.new(gl_pt(th, z, 0.078 + 0.002 * math.sin(math.pi * j / NV))))
    rows.append(row)
for j in range(NV):
    for i in range(NU): bml.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
bml.to_mesh(me_l); bml.free()
lens = bpy.data.objects.new("glasses_lens", me_l); bpy.context.collection.objects.link(lens)
sl = lens.modifiers.new("s", "SOLIDIFY"); sl.thickness = 0.0018
lens.data.materials.append(M_glass)
for p in lens.data.polygons: p.use_smooth = True
def tube(name, pts, r):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for k, q in enumerate(pts): sp.points[k].co = (*q, 1)
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); cu.materials.append(M_frame); return o
topbar = tube("glasses_frame", [gl_pt(math.radians(-80 + 160 * i / 40), 0.019 - 0.003 * ((i - 20) / 20) ** 2, 0.0795) for i in range(41)], 0.0028)
arms = []
for sx in (-1, 1):
    p0 = gl_pt(math.radians(80 * sx), 0.016, 0.0795)
    pts = [p0 + V((sx * 0.004 * k / 10, 0.10 * k / 10, -0.004 * k / 10)) for k in range(11)]
    pts.append(pts[-1] + V((-sx * 0.004, 0.012, -0.012)))
    arms.append(tube("glasses_arm", pts, 0.0022))
for o in [lens, topbar] + arms:
    if GLASSES: parent_head(o)
    else: bpy.data.objects.remove(o, do_unlink=True)

# hi-vis vest over the coverall torso, with two silver tape bands
torso_lo, torso_hi = bh("Hips").z - 0.02, neck.z - 0.07
shL, shR = bh("LeftArm"), bh("RightArm")
def vest_keep(p, v, gw):
    return gw(v, "helper-tights") > 0.5 and torso_lo - 0.05 < p.z < neck.z + 0.02 and abs(p.x) < abs(shL.x) + 0.04
vcut = [((0, 0, torso_lo), (0, 0, -1)), ((shL.x - 0.055, 0, shL.z), (1, 0, 0.35)), ((shR.x + 0.055, 0, shR.z), (-1, 0, 0.35)),
        (neck + V((0, 0, -0.035)), (0, -0.3, 1)),
        (neck + V((0, -0.05, -0.20)), (0.75, -0.25, 0.6)), (neck + V((0, -0.05, -0.20)), (-0.75, -0.25, 0.6))]
vcut = [c for c in vcut]
def vest_keep2(p, v, gw): return vest_keep(p, v, gw)
vest = extract("vest", vest_keep2, 0.021, 3, M_vest, 0.002, cuts=vcut[:4]) if PR["vest"] else None
# tape: bands of the vest at two heights (separate faces assigned tape material)
def band_split(o, zs):
    bm = bmesh.new(); bm.from_mesh(o.data); mi = mw.inverted_safe()
    for z in zs:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=mi @ V((0, 0, z)), plane_no=(0, 0, 1))
    bm.to_mesh(o.data); bm.free()
TZ = (torso_lo + 0.13, torso_lo + 0.25)
WAIST = bh("Hips").z + 0.05
TWO = tuple(PR["top"]) != tuple(PR["bottom"])
if vest:
    band_split(vest, [z + d for z in TZ for d in (-0.022, 0.022)])
    for p in vest.data.polygons: p.use_smooth = True
    vest.data.materials.append(M_tape)
    for poly in vest.data.polygons:
        z = (mw @ poly.center).z
        if abs(z - (torso_lo + 0.13)) < 0.022 or abs(z - (torso_lo + 0.25)) < 0.022: poly.material_index = 1
    # HSCR badge on the back, mapped from the rest position (moves with the vest)
    ra = vest.data.attributes.new("rest", "FLOAT_VECTOR", "POINT")
    for v in vest.data.vertices: ra.data[v.index].vector = mw @ v.co
    m = M_vest; N = m.node_tree.nodes; L = m.node_tree.links; Pn = N["Principled BSDF"]
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "rest"; sep = N.new("ShaderNodeSeparateXYZ"); L.new(at.outputs["Vector"], sep.inputs[0])
    zc = torso_hi - 0.09; sz = 0.11
    u = N.new("ShaderNodeMath"); u.operation = "MULTIPLY_ADD"; L.new(sep.outputs[0], u.inputs[0]); u.inputs[1].default_value = -1 / sz; u.inputs[2].default_value = 0.5
    w = N.new("ShaderNodeMath"); w.operation = "MULTIPLY_ADD"; L.new(sep.outputs[2], w.inputs[0]); w.inputs[1].default_value = 1 / sz; w.inputs[2].default_value = 0.5 - zc / sz
    cv = N.new("ShaderNodeCombineXYZ"); L.new(u.outputs[0], cv.inputs[0]); L.new(w.outputs[0], cv.inputs[1])
    ti = N.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(LOGO); ti.extension = "CLIP"; L.new(cv.outputs[0], ti.inputs[0])
    backm = N.new("ShaderNodeMath"); backm.operation = "GREATER_THAN"; L.new(sep.outputs[1], backm.inputs[0]); backm.inputs[1].default_value = cy + 0.02
    fac = N.new("ShaderNodeMath"); fac.operation = "MULTIPLY"; L.new(ti.outputs["Alpha"], fac.inputs[0]); L.new(backm.outputs[0], fac.inputs[1])
    old = Pn.inputs["Base Color"].links[0].from_socket
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(fac.outputs[0], mx.inputs[0]); L.new(old, mx.inputs[6]); L.new(ti.outputs["Color"], mx.inputs[7]); L.new(mx.outputs[2], Pn.inputs["Base Color"])
cuts_z = [WAIST - 0.012, WAIST + 0.012, WAIST + 0.035] if TWO else []
if PR["tape"]: cuts_z += [0.40 - 0.018, 0.40 + 0.018]
band_split(cov, cuts_z)
for p in cov.data.polygons: p.use_smooth = True
cov.data.materials.append(M_tape); cov.data.materials.append(M_bot); cov.data.materials.append(M_belt)
for poly in cov.data.polygons:
    c = mw @ poly.center
    if PR["tape"] and abs(c.z - 0.40) < 0.018 and not in_arm(c): poly.material_index = 1
    elif TWO and not in_arm(c) and c.z < WAIST - 0.012: poly.material_index = 2
    elif TWO and not in_arm(c) and c.z < WAIST + 0.012: poly.material_index = 3
# lab coat: white, over the shirt and trousers, to the knee
if PR.get("coat"):
    M_coat = cloth("lab_coat", (0.82, 0.83, 0.82), 0.8, 500, 0.12)
    coat = extract("lab_coat", lambda p, v, gw: (gw(v, "helper-tights") > 0.5 and p.z > WAIST - 0.10 and not beyond_wrist(p, 1.02)),
                   lambda p: 0.018 if in_arm(p) else (0.024 if p.z > WAIST - 0.06 else 0.004), 3, M_coat, 0.003,
                   cuts=[wrist_cut("L", 0.90), wrist_cut("R", 0.90), (neck + V((0, 0, -0.01)), (0, -0.6, 1), lambda p: p.z > neck.z - 0.15 and not in_arm(p))])
    # skirt of the coat: a lofted tube from the waist to the knee round both legs, weighted like the nearest body point
    from mathutils.kdtree import KDTree
    body_pts = [(mw @ v.co, v) for v in me.vertices if (mw @ v.co).z < WAIST + 0.1 and not in_arm(mw @ v.co)]
    kd = KDTree(len(body_pts))
    for i, (p, v) in enumerate(body_pts): kd.insert(p, i)
    kd.balance()
    bm = bmesh.new(); NR, NZ = 40, 10; rings = []; z0, z1 = WAIST - 0.06, 0.50
    for j in range(NZ + 1):
        z = z0 + (z1 - z0) * j / NZ
        band = [p for p, v in body_pts if abs(p.z - z) < 0.03] or [p for p, v in body_pts]
        cxs = (min(p.x for p in band) + max(p.x for p in band)) / 2; cys = (min(p.y for p in band) + max(p.y for p in band)) / 2
        rx = (max(p.x for p in band) - min(p.x for p in band)) / 2 + 0.03 + 0.03 * j / NZ; ry = (max(p.y for p in band) - min(p.y for p in band)) / 2 + 0.035 + 0.02 * j / NZ
        rings.append([bm.verts.new(V((cxs + rx * math.cos(2 * math.pi * k / NR), cys + ry * math.sin(2 * math.pi * k / NR), z))) for k in range(NR)])
    for j in range(NZ):
        for k in range(NR): bm.faces.new((rings[j][k], rings[j][(k + 1) % NR], rings[j + 1][(k + 1) % NR], rings[j + 1][k]))
    sk_me = bpy.data.meshes.new("coat_skirt"); bm.to_mesh(sk_me); bm.free()
    sko = bpy.data.objects.new("coat_skirt", sk_me); bpy.context.collection.objects.link(sko); sk_me.materials.append(M_coat)
    for v in sk_me.vertices:
        acc = {}
        for (p, i, d) in kd.find_n(v.co, 8):
            bv = body_pts[i][1]
            for g in bv.groups:
                n = h.vertex_groups[g.group].name
                if n.startswith("mixamorig:"): acc[n] = acc.get(n, 0) + g.weight / (d + 0.01)
        tot = sum(acc.values()) or 1
        for n, w in acc.items():
            gg = sko.vertex_groups.get(n) or sko.vertex_groups.new(name=n); gg.add([v.index], w / tot, "REPLACE")
    for p in sk_me.polygons: p.use_smooth = True
    so = sko.modifiers.new("solid", "SOLIDIFY"); so.thickness = 0.003; so.offset = 1
    ss = sko.modifiers.new("sub", "SUBSURF"); ss.levels = ss.render_levels = 1
    am = sko.modifiers.new("Armature", "ARMATURE"); am.object = rig; sko.parent = rig
bpy.data.objects.remove(src, do_unlink=True)
for im in bpy.data.images:
    if im.filepath and not im.packed_file:
        try: im.pack()
        except Exception as e: print('pack failed', im.name, e)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", PRESET_NAME, OUT, "height", round(max((mw @ v.co).z for v in me.vertices), 3))
