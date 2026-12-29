"""Test shot: Remy (native Mixamo + HSCR PPE) walks up to P-1A, stops in front of the suction valve and opens it.
python3 mx_test.py -- OUTDIR [res_w res_h samples step]"""
import sys, os, math
KIT = os.environ.get("HSCR_KIT", "/home/claude/kit/hscr_video_kit"); MX = os.environ.get("MX_DIR", "/home/claude/mx"); sys.path.insert(0, KIT); os.chdir(KIT)
a = sys.argv[sys.argv.index("--") + 1:]; OUT = a[0]; RW, RH, SAM, STEP = (int(a[1]), int(a[2]), int(a[3]), int(a[4])) if len(a) > 4 else (640, 360, 10, 1)
sys.argv = ["x", "--", "--out", OUT, "--assets", os.environ.get("HSCR_ASSETS", "assets_kit"), "--mode", "final", "--cpu", "--samples", str(SAM)]
import hscr_lib as H, importlib, bpy, mathutils, people_anim as PA, mx_anim as MA
V = mathutils.Vector
FPS = 30; SECS = 10.0
sc = H.setup(SECS, fps=FPS, res=(RW, RH)); sc.frame_step = STEP
Mt = H.M(); importlib.import_module("plants.generic.world").build(Mt, "day")

# --- the valve and where the operator stands (rule 16: handwheel at 0.98 m -> standing, elbows bent)
rim, pre, C, ax, WR = PA.find_wheel(H.where("P-1A.suction_valve"))
print(f"[test] handwheel {pre} centre z={C.z:.2f} m, radius {WR:.3f} m, axis {tuple(round(x, 2) for x in ax)}")
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get()
statics = [o for o in bpy.data.objects if o.type == "MESH" and o.visible_get() and not o.name.startswith(pre.rsplit("_", 1)[0]) and max(o.dimensions) < 60]
trees = []
import bmesh
for o in statics:
    try:
        ev = o.evaluated_get(dg); me = ev.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
        trees.append((BVHTree.FromBMesh(bm), o.name)); bm.free(); ev.to_mesh_clear()
    except Exception: pass
WHY = []
def blocked(p, r=0.24, zs=(0.35, 0.6, 0.9, 1.25, 1.6)):
    for z in zs:
        q = V((p.x, p.y, z))
        for t, nm in trees:
            hit = t.find_nearest(q, r)
            if hit[0] is not None: WHY.append(nm); return True
    return False
def path_clear(p, d, L):
    for k in range(1, int(L / 0.25) + 1):
        if blocked(p - d * (0.25 * k), 0.3, (0.4, 0.9, 1.4)): return False
    return True
best = None
for deg in range(0, 360, 10):          # stand around the wheel; the operator faces the stem
    u = V((math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0))
    p = V((C.x, C.y, 0)) + u * (WR + 0.21)
    if blocked(p, 0.2, (0.4, 0.9, 1.3, 1.6)): continue
    d = -u                              # facing direction
    if not path_clear(p, d, 3.2): continue
    score = abs(deg - 0)                # prefer approaching along the walkway (+X side)
    if best is None or score < best[0]: best = (score, deg, p, d)
if not best:
    for deg in range(0, 360, 30):
        u = V((math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0)); p = V((C.x, C.y, 0)) + u * (WR + 0.21)
        WHY.clear(); b1 = blocked(p, 0.2, (0.4, 0.9, 1.3, 1.6)); w1 = list(WHY); WHY.clear(); pc = path_clear(p, -u, 3.2); print("[test] probe", deg, b1, w1, pc, WHY[-1:])
    raise SystemExit("no clear stand point")
_, DEG, STAND, FACE = best
FACE_YAW = math.degrees(math.atan2(FACE.y, FACE.x)) + 90
print(f"[test] stand at {DEG} deg round the wheel, facing yaw {FACE_YAW:.0f}")
# camera: searched, not guessed. Clear lines of sight to the face, both hands on the rim and the wheel; seen from the front side.
def sight(cam, tgt):
    d = tgt - cam; L = d.length; hit, loc, *_ = sc.ray_cast(dg, cam, d.normalized(), distance=L - 0.12)
    return not hit
best_cam = None
sd_ = V((-FACE.y, FACE.x, 0))
u0 = V((1, 0, 0)) if abs(ax.z) > 0.7 else ax.cross(V((0, 0, 1))).normalized(); v0 = ax.cross(u0).normalized()
rim = [C + (u0 * math.cos(k * math.pi / 4) + v0 * math.sin(k * math.pi / 4)) * WR for k in range(8)]
face = STAND + V((0, 0, 1.62)); hands = [C + (STAND - C).normalized() * WR + V((0, 0, 0.04)) + sd_ * s_ * 0.08 for s_ in (-1, 1)]
grid = [STAND + sd_ * (0.1 * i) + V((0, 0, 0.3 + 0.2 * j)) for i in range(-2, 3) for j in range(8)]
for rel in range(-120, 121, 10):                       # angle from the operator's facing direction (0 = straight in front)
    for dist in (1.7, 2.0, 2.4, 2.8, 3.3):
        for hgt in (1.35, 1.55, 1.75):
            ang = math.atan2(FACE.y, FACE.x) + math.radians(rel)
            cam = STAND + V((math.cos(ang), math.sin(ang), 0)) * dist + V((0, 0, hgt))
            if blocked(cam, 0.35, (cam.z,)): continue
            if not sight(cam, face) or not all(sight(cam, h_) for h_ in hands): continue
            near_rim = [p for p in rim if (p - cam).length <= (C - cam).length + 0.02]
            if not all(sight(cam, p) for p in near_rim): continue
            body = sum(sight(cam, t) for t in grid) / len(grid)
            if body < 0.85: continue
            score = abs(abs(rel) - 50) + abs(dist - 2.2) * 12 + (1 - body) * 200
            if best_cam is None or score < best_cam[0]: best_cam = (score, rel, dist, hgt, cam)
assert best_cam, "no clear camera position"
_, REL, DIST, HGT, CAM = best_cam
print(f"[test] camera {REL} deg from the facing, {DIST} m, {HGT} m high")
look_end = (C + STAND + V((0, 0, 0.98))) * 0.5 + V((0, 0, 0.12))
appr = STAND - FACE * 1.8 + V((0, 0, 1.2))
H.camera_path([dict(t=0, pos=tuple(CAM + V((0, 0, 0.05))), look=tuple(appr), lens=28),
               dict(t=4.2, pos=tuple(CAM), look=tuple(look_end), lens=34),
               dict(t=10, pos=tuple(CAM + (look_end - CAM).normalized() * 0.15), look=tuple(look_end), lens=35)])
# --- fill light for the pump bay: the structure above shades the valve; a soft overhead fill like an overcast sky
fl = bpy.data.lights.new("bay_fill", "AREA"); fl.shape = "DISK"; fl.size = 4.0; fl.energy = 450; fl.color = (1.0, 0.98, 0.95)
flo = bpy.data.objects.new("bay_fill", fl); sc.collection.objects.link(flo); flo.location = (C.x, C.y, 3.2)
# fill light done
# --- the operator
with bpy.data.libraries.load(os.path.join(MX, "remy_op.blend")) as (src, dst): dst.objects = list(src.objects)
rig = None
for o in dst.objects:
    sc.collection.objects.link(o)
    if o.type == "ARMATURE": rig = o
CLIPS = os.path.join(MX, "remy_src")
F_WALK, F_STOP = 31, 91
segs = [dict(clip="Walking.fbx", frames=F_WALK, loop=True, yaw=FACE_YAW), dict(clip="Stop Walking.fbx", frames=F_STOP),
        dict(clip="standing Idle.fbx", frames=int(SECS * FPS) - F_WALK - F_STOP + 2, loop=True)]
start = STAND - FACE * 2.9
for it in range(3):                                # place the start so the stop lands exactly on the stand point
    segs[0]["at"] = (start.x, start.y)
    endp, endyaw, n = MA.bake(rig, segs, FPS, CLIPS)
    err = STAND - endp; print(f"[test] stand error {err.length * 1000:.0f} mm"); start += err
    if err.length < 0.01: break
# --- hands on the rim: turn the wheel open from 4.6 s to 9.6 s
if os.environ.get("HANDDBG"):
    W = rig.matrix_world
    for p_ in ("Left", "Right"):
        m1 = rig.data.bones["mixamorig:" + p_ + "HandMiddle1"]; m3 = rig.data.bones["mixamorig:" + p_ + "HandMiddle3"]; hb = rig.data.bones["mixamorig:" + p_ + "Hand"]
        print("[test] rest", p_, "hand y", tuple(round(x, 2) for x in (W.to_3x3() @ hb.matrix_local.to_3x3() @ V((0, 1, 0)))), "curl dir", tuple(round(x, 2) for x in ((W @ m3.tail_local) - (W @ m1.head_local)).normalized()))
PA.turn_valve(rig, C, 4.6, 9.6, FPS, open_=True)

# --- camera: eye level, medium shot from the walkway side; one slow move from the approach to the valve
sc.frame_set(1)
# people clash check: every 5th frame, body/PPE vertices closer than 5 mm to plant geometry (the handwheel is touched on purpose)
if os.environ.get("CLASH"):
    parts = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig or (o.parent and o.parent.parent == rig)]
    parts = [o for o in bpy.data.objects if o.type == "MESH" and (o.parent == rig)]
    worst = {}
    for fr in range(1, sc.frame_end + 1, 5):
        sc.frame_set(fr); dg2 = bpy.context.evaluated_depsgraph_get()
        for o in parts:
            ev = o.evaluated_get(dg2); me = ev.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(ev.matrix_world)
            pt = BVHTree.FromBMesh(bm); bm.free(); ev.to_mesh_clear()
            for t, nm in trees:
                if nm.startswith(pre.rsplit("_", 1)[0]): continue
                if pt.overlap(t): worst.setdefault((nm, o.name), []).append(fr)
    print("[test] CLASHES:", {k: (len(v), v[0], v[-1]) for k, v in worst.items()} or "none")
    raise SystemExit
if os.environ.get("ARMDBG"):
    def bw(n): return rig.matrix_world @ rig.pose.bones["mixamorig:" + n].head
    for fr in range(150, 280, 12):
        sc.frame_set(fr); bpy.context.view_layer.update()
        hipL, hipR = bw("LeftUpLeg"), bw("RightUpLeg"); fwd = (hipL - hipR).cross(V((0, 0, 1))).normalized()
        if fwd.dot(V((C.x, C.y, 0)) - V((bw("Hips").x, bw("Hips").y, 0))) < 0: fwd = -fwd
        tw = (V((C.x, C.y, 0)) - V((bw("Hips").x, bw("Hips").y, 0))).normalized()
        ang = math.degrees(math.atan2(fwd.cross(tw).z, fwd.dot(tw)))
        out = []
        for sd, sg in (("Left", 1), ("Right", -1)):
            sh, el, wr = bw(sd + "Arm"), bw(sd + "ForeArm"), bw(sd + "Hand")
            lat = (hipL - hipR).normalized() * sg                         # outward for this side
            mid = (sh + wr) / 2
            sp = bw("Spine1"); rel = el - sp; side_d = rel.dot(lat); front_d = rel.dot(fwd)
            out.append(f"{sd}: elbow out {((el - mid).dot(lat)) * 100:.0f} cm, beside spine {side_d * 100:.0f} cm, in front {front_d * 100:.0f} cm")
        print(f"[test] fr {fr}: wheel is {ang:.0f} deg off the body's front; " + "; ".join(out))
    raise SystemExit
if os.environ.get("HANDDBG"):
    sc.frame_set(200); cam = H.STATE["cam"]; cam.animation_data_clear()
    for o in cam.constraints: cam.constraints.remove(o)
    tgt_ = C + V((0, 0, 0.05)); sc.render.resolution_x = sc.render.resolution_y = 500
    for nm, off in (("top", V((0.01, 0.01, 0.9))), ("side", (STAND - C).normalized().cross(V((0, 0, 1))) * 0.8 + V((0, 0, 0.25))), ("front", (C - STAND).normalized() * 0.8 + V((0, 0, 0.3)))):
        cam.location = tgt_ + off; cam.rotation_euler = (tgt_ - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 35
        sc.render.filepath = f"/tmp/hand_{nm}.jpg"; bpy.ops.render.render(write_still=True)
    raise SystemExit
if os.environ.get("F0"): sc.frame_start = int(os.environ["F0"]); sc.frame_end = int(os.environ["F1"])
sc.render.use_overwrite = True; sc.render.use_placeholder = False
bpy.ops.render.render(animation=True)
