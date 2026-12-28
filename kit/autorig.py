"""Give a static (unrigged) character a skeleton automatically, so the Mixamo animations can play on it.
The joints are found from the mesh itself: horizontal slices of the body are split into connected parts (two legs,
the torso, two hanging arms), and the centre lines of those parts give the hip, knee, ankle, shoulder, elbow and wrist.
Skin weights come from the distance of every vertex to every bone, blended between the two nearest bones.
Bone names follow Mixamo, so hscr_lib.animate() retargets any Mixamo clip onto the character.

  python3 autorig.py -- --in character.glb --out character-autorig.fbx [--check still.png]
"""
import sys, math, os
import bpy, mathutils
import numpy as np
from scipy import ndimage

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = {a[i][2:]: a[i + 1] for i in range(0, len(a) - 1, 2)}
SRC, OUT = opt["in"], opt["out"]
V = mathutils.Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
(bpy.ops.import_scene.fbx if SRC.lower().endswith(".fbx") else bpy.ops.import_scene.gltf)(filepath=SRC)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
for o in bpy.data.objects:                       # bake every import transform into the meshes
    o.select_set(o.type == "MESH")
bpy.context.view_layer.objects.active = meshes[0]
for o in meshes:
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in [o for o in bpy.data.objects if o.type != "MESH"]: bpy.data.objects.remove(o, do_unlink=True)
if len(meshes) > 1:
    bpy.ops.object.join()
body = bpy.context.view_layer.objects.active
body.name = "Body"

P = np.array([v.co[:] for v in body.data.vertices])
z0, z1 = P[:, 2].min(), P[:, 2].max(); H = z1 - z0
P[:, 2] -= z0; P[:, 0] -= np.median(P[:, 0]); P[:, 1] -= np.median(P[:, 1])
for v, p in zip(body.data.vertices, P): v.co = p
cell = 0.012

def parts(zlo, zhi):
    """connected parts of the body between two heights: list of (centre xy, count, xy points)"""
    S = P[(P[:, 2] >= zlo) & (P[:, 2] < zhi)][:, :2]
    if len(S) < 20: return []
    mn = S.min(0); ij = ((S - mn) / cell).astype(int); g = np.zeros(ij.max(0) + 1, bool); g[ij[:, 0], ij[:, 1]] = True
    g = np.pad(g, 4); g = ndimage.binary_fill_holes(ndimage.binary_closing(g, iterations=3)); lab, n = ndimage.label(g); lab = lab[4:-4, 4:-4]
    out = []
    for k in range(1, n + 1):
        m = lab[ij[:, 0], ij[:, 1]] == k
        if m.sum() > 15: out.append((S[m].mean(0), int(m.sum()), S[m]))
    return sorted(out, key=lambda t: -t[1])

band = 0.01 * H
def at(z): return parts(z - band, z + band)

# ---- legs: the two largest parts in the lower body, character's left is +X (it faces -Y)
def legs(z):
    pp = [p for p in at(z) if p[1] > 30][:2]
    if len(pp) < 2: return None
    pp.sort(key=lambda p: p[0][0]); return pp[1][0], pp[0][0]          # left (+x), right (-x)
J = {}
for name, f in (("knee", 0.28), ("ankle", 0.055), ("thigh", 0.42)):
    r = legs(f * H)
    if r is None: raise SystemExit(f"autorig: cannot find two legs at {f}H")
    J["L" + name], J["R" + name] = [V((c[0], c[1], f * H)) for c in r]
hipz = 0.52 * H
for s in "LR":                                   # hip joint: continue the thigh line up to hip height
    t, k = J[s + "thigh"], J[s + "knee"]; d = (t - k).normalized(); J[s + "hip"] = t + d * ((hipz - t.z) / max(1e-6, d.z))
    J[s + "hip"].x = math.copysign(max(abs(J[s + "hip"].x), 0.045 * H), 1 if s == "L" else -1)
    foot = P[(P[:, 2] < 0.035 * H) & ((P[:, 0] > 0) == (s == "L"))]
    toe = foot[np.argmin(foot[:, 1])]; J[s + "toe"] = V((toe[0], toe[1], 0.02 * H))
    J[s + "ball"] = J[s + "ankle"].lerp(J[s + "toe"], 0.6); J[s + "ball"].z = 0.025 * H

# ---- torso and head: centre of the part nearest the middle at each height
def torso(z):
    pp = at(z)
    return min(pp, key=lambda p: abs(p[0][0]) - 0.0001 * p[1])[0] if pp else np.array([0.0, 0.0])
for name, f in (("hips", 0.53), ("spine", 0.60), ("spine1", 0.68), ("spine2", 0.76), ("neck", 0.845), ("head", 0.875)):
    c = torso(f * H); J[name] = V((0.0, c[1], f * H))
J["headtop"] = V((0, J["head"].y, H))
for s in "LR":                                   # leg tops sit on the pelvis
    J[s + "hip"].y = J["hips"].y * 0.5 + J[s + "hip"].y * 0.5

# ---- arms: from the shoulder, follow the part on that side down while it is separate from the torso
w = at(0.80 * H)
xs = np.concatenate([p[2][:, 0] for p in w]) if w else np.array([-0.12 * H, 0.12 * H])
for s, sg in (("L", 1), ("R", -1)):
    sx = sg * max(0.085 * H, 0.78 * (xs.max() if sg > 0 else -xs.min()))
    J[s + "shoulder"] = V((sx, J["spine2"].y, 0.815 * H)); J[s + "clav"] = V((sg * 0.02 * H, J["spine2"].y, 0.80 * H))
    path = [J[s + "shoulder"]]; z = 0.74 * H; last = path[0]
    while z > 0.30 * H:
        cand = [p for p in at(z) if sg * p[0][0] > 0.05 * H and p[1] < 4000]
        if not cand: break
        c = min(cand, key=lambda p: (V((p[0][0], p[0][1], z)) - last).length)[0]
        q = V((c[0], c[1], z))
        if (q - last).length > 0.12 * H: break
        path.append(q); last = q; z -= 0.012 * H
    def along(dist):
        d = 0.0
        for i in range(1, len(path)):
            seg = (path[i] - path[i - 1]).length
            if d + seg >= dist: return path[i - 1].lerp(path[i], (dist - d) / max(seg, 1e-6))
            d += seg
        return None
    up, fo, hd = 0.186 * H, 0.146 * H, 0.10 * H
    el, wr, he = along(up), along(up + fo), along(up + fo + hd)
    if el is None or wr is None:                 # arm not separate (holding something in front): use a bent-arm template
        el = J[s + "shoulder"] + V((sg * 0.02 * H, -0.03 * H, -up)); wr = el + V((-sg * 0.02 * H, -0.11 * H, 0.03 * H)); he = wr + V((0, -0.06 * H, 0))
        print(f"autorig: {s} arm not separate below the shoulder; bent-arm template used")
    elif he is None: he = wr + (wr - el).normalized() * hd
    J[s + "elbow"], J[s + "wrist"], J[s + "hand"] = el, wr, he

# ---- armature with Mixamo bone names
arm_d = bpy.data.armatures.new("Armature"); arm = bpy.data.objects.new("Armature", arm_d); bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
def bone(n, a_, b_, parent=None, conn=False):
    e = arm_d.edit_bones.new(n); e.head, e.tail = a_, b_
    if parent: e.parent = arm_d.edit_bones[parent]; e.use_connect = conn
    return e
bone("Hips", J["hips"], J["spine"]); bone("Spine", J["spine"], J["spine1"], "Hips", True); bone("Spine1", J["spine1"], J["spine2"], "Spine", True)
bone("Spine2", J["spine2"], J["neck"], "Spine1", True); bone("Neck", J["neck"], J["head"], "Spine2", True); bone("Head", J["head"], J["headtop"], "Neck", True)
for s, side in (("L", "Left"), ("R", "Right")):
    bone(side + "Shoulder", J[s + "clav"], J[s + "shoulder"], "Spine2"); bone(side + "Arm", J[s + "shoulder"], J[s + "elbow"], side + "Shoulder", True)
    bone(side + "ForeArm", J[s + "elbow"], J[s + "wrist"], side + "Arm", True); bone(side + "Hand", J[s + "wrist"], J[s + "hand"], side + "ForeArm", True)
    bone(side + "UpLeg", J[s + "hip"], J[s + "knee"], "Hips"); bone(side + "Leg", J[s + "knee"], J[s + "ankle"], side + "UpLeg", True)
    bone(side + "Foot", J[s + "ankle"], J[s + "ball"], side + "Leg", True); bone(side + "ToeBase", J[s + "ball"], J[s + "toe"], side + "Foot", True)
segs = [(e.name, np.array(e.head[:]), np.array(e.tail[:])) for e in arm_d.edit_bones]
bpy.ops.object.mode_set(mode="OBJECT")

# ---- skin weights: distance to each bone segment, blended over the two nearest; side bones only take their own side
D = []
for n, h, t in segs:
    ab = t - h; u = np.clip(((P - h) @ ab) / max(ab @ ab, 1e-9), 0, 1); d = np.linalg.norm(P - (h + u[:, None] * ab), axis=1)
    if n.startswith("Left"): d = np.where(P[:, 0] < -0.01 * H, d + 1.0, d)
    if n.startswith("Right"): d = np.where(P[:, 0] > 0.01 * H, d + 1.0, d)
    D.append(d)
D = np.array(D); order = np.argsort(D, axis=0)
d1 = np.take_along_axis(D, order[:1], 0)[0]; d2 = np.take_along_axis(D, order[1:2], 0)[0]
w1 = 1 / np.maximum(d1, 1e-4) ** 4; w2 = 1 / np.maximum(d2, 1e-4) ** 4; w2 = np.where(d2 > 1.8 * d1, 0, w2); s_ = w1 + w2
for k, (n, _, _) in enumerate(segs): body.vertex_groups.new(name=n)
vg = body.vertex_groups
for i in range(len(P)):
    vg[int(order[0, i])].add([i], float(w1[i] / s_[i]), "REPLACE")
    if w2[i] > 0: vg[int(order[1, i])].add([i], float(w2[i] / s_[i]), "REPLACE")
body.parent = arm; m = body.modifiers.new("Armature", "ARMATURE"); m.object = arm

bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, add_leaf_bones=False, path_mode="COPY", embed_textures=True, bake_anim=False)
print("autorig: wrote", OUT, "height", round(H, 2), "verts", len(P))
for k in ("Lelbow", "Lwrist", "Lknee", "Lankle", "Lshoulder"): print("  ", k, [round(x, 3) for x in J[k]])
