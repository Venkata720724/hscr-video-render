"""Helpers for shots with Mixamo's own characters (mixamo_people.py + mx_anim.py):
 * load a dressed person,
 * plan their animation from the shot (walk up and stop, stand, kneel, sit) with native clips,
 * find a clear place to stand at a handwheel (wheel straight in front, nothing in the way, clear way in),
 * find a camera that sees the face, the hands, the wheel and the whole body (nothing in front of the person).
Everything here measures the scene; nothing is guessed."""
import bpy, bmesh, math, os, glob, mathutils
from mathutils.bvhtree import BVHTree
V = mathutils.Vector
MX = os.environ.get("MX_DIR", "/home/claude/mx")
FOLDER = {"remy": "Remy", "megan": "Megan", "joe": "Joe", "leonard": "Leonard", "kate": "Kate"}
_TREES = None


def clips_dir(preset):
    f = FOLDER.get(preset.split("-")[0], preset)
    for d in (os.path.join(MX, "characters", f), os.path.join(MX, f.lower() + "_src")):
        if os.path.isdir(d): return d
    raise FileNotFoundError(f"no clip folder for {preset}")


def clip(preset, name):
    """Clip file by name, any letter case ("Standing Idle" finds "standing Idle.fbx")."""
    d = clips_dir(preset); want = name.lower().replace(".fbx", "")
    for p in glob.glob(os.path.join(d, "*.fbx")) + glob.glob(os.path.join(d, "*.mxclip.json")):
        b = os.path.basename(p); stem = b[:-4] if b.lower().endswith(".fbx") else b[:-len(".mxclip.json")]
        if stem.lower() == want: return stem + ".fbx"
    raise FileNotFoundError(f"{name} not downloaded for {preset} (in {d})")


def load_person(preset, sc):
    path = os.path.join(MX, preset + ".blend")
    with bpy.data.libraries.load(path) as (src, dst): dst.objects = list(src.objects)
    rig = None
    for o in dst.objects:
        sc.collection.objects.link(o)
        if o.type == "ARMATURE": rig = o
    return rig


def trees(skip=()):
    global _TREES
    if _TREES is None:
        dg = bpy.context.evaluated_depsgraph_get(); _TREES = []
        for o in bpy.data.objects:
            if o.type != "MESH" or not o.visible_get() or max(o.dimensions) > 60 or o.name.startswith(("ik_", "rot_", "pole_")): continue
            try:
                ev = o.evaluated_get(dg); me = ev.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
                _TREES.append((BVHTree.FromBMesh(bm), o.name)); bm.free(); ev.to_mesh_clear()
            except Exception: pass
    return [(t, n) for t, n in _TREES if not n.startswith(tuple(skip))]


def blocked(p, r=0.24, zs=(0.35, 0.6, 0.9, 1.25, 1.6), skip=()):
    for z in zs:
        q = V((p.x, p.y, z))
        for t, nm in trees(skip):
            if t.find_nearest(q, r)[0] is not None: return nm
    return None


def path_clear(p, d, L, skip=()):
    for k in range(1, int(L / 0.25) + 1):
        if blocked(p - d * (0.25 * k), 0.3, (0.4, 0.9, 1.4), skip): return False
    return True


def stand_for_wheel(C, WR, pre, approach=3.0, prefer=None, axis=None):
    """Stand point round a handwheel: 0.21 m behind the rim (elbows bent), clear of everything, with a clear straight way in.
    Returns (stand point, facing unit vector)."""
    best = None
    cands = []
    if axis is not None and abs(axis.z) < 0.7:          # wheel faces sideways (horizontal stem): stand in front of the wheel face
        ah = V((axis.x, axis.y, 0)).normalized()
        for sgn in (1, -1):
            for d in (0.34, 0.38, 0.42, 0.48, 0.55):
                for off in (0.0, 0.08, -0.08):
                    cands.append((V((C.x, C.y, 0)) + ah * sgn * d + V((-ah.y, ah.x, 0)) * off, -ah * sgn))
    else:
        for deg in range(0, 360, 10):
            u = V((math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0)); cands.append((V((C.x, C.y, 0)) + u * (WR + 0.21), -u))
    for p, f in cands:
        u = -f
        if blocked(p, 0.2, (0.4, 0.9, 1.3, 1.6), (pre,)): continue
        if approach and not path_clear(p, -u, approach, (pre,)): continue
        score = 0 if prefer is None else (u.angle(V(prefer).to_3d().normalized()) if V(prefer).length else 0)
        if best is None or score < best[0]: best = (score, p, -u)
    if not best: raise SystemExit(f"no clear place to stand at {pre}")
    return best[1], best[2]


def sight(cam, tgt, dg):
    d = tgt - cam; L = d.length
    hit, *_ = bpy.context.scene.ray_cast(dg, cam, d.normalized(), distance=max(0.0, L - 0.12))
    return not hit


def find_camera(stand, face, must=(), body=True, body_pts=None, rels=range(-120, 121, 10), dists=(1.8, 2.1, 2.5, 2.9, 3.4), hgts=(1.4, 1.55, 1.7),
                want_rel=50, want_dist=2.3):
    """Camera that sees the face, every point in `must` and >=90% of a grid over the body; nothing in front of the person."""
    hid = [o for o in bpy.data.objects if o.parent and o.parent.type == "ARMATURE" and not o.hide_viewport]   # people never block the view of themselves
    for o in hid: o.hide_viewport = True
    bpy.context.view_layer.update()
    try: return _find_camera(stand, face, must, body, rels, dists, hgts, want_rel, want_dist, body_pts)
    finally:
        for o in hid: o.hide_viewport = False
        bpy.context.view_layer.update()


def _find_camera(stand, face, must, body, rels, dists, hgts, want_rel, want_dist, body_pts=None):
    dg = bpy.context.evaluated_depsgraph_get(); side = V((-face.y, face.x, 0))
    if body_pts:                     # the person's own joints at mid-shot: face = head, body = every main joint
        face_pt = max(body_pts, key=lambda q: q.z) + V((0, 0, -0.02)); grid = list(body_pts)
    else:
        face_pt = stand + V((0, 0, 1.62)); grid = [stand + side * (0.1 * i) + V((0, 0, 0.3 + 0.2 * j)) for i in range(-2, 3) for j in range(8)]
    best = None
    for rel in rels:
        for dist in dists:
            for h in hgts:
                ang = math.atan2(face.y, face.x) + math.radians(rel)
                c = stand + V((math.cos(ang), math.sin(ang), 0)) * dist + V((0, 0, h))
                if blocked(c, 0.35, (c.z,)): continue
                if not sight(c, face_pt, dg) or not all(sight(c, V(m), dg) for m in must): continue
                vis = sum(sight(c, g, dg) for g in grid) / len(grid) if body else 1
                if vis < (0.95 if body_pts else 0.9): continue
                score = abs(abs(rel) - want_rel) + abs(dist - want_dist) * 12 + (1 - vis) * 200
                if best is None or score < best[0]: best = (score, c, rel, dist, h)
    if not best: raise SystemExit("no clear camera position for this shot")
    print(f"[mx] camera {best[2]} deg from the person's facing, {best[3]} m, {best[4]} m high")
    return best[1]


def plan(rig, preset, spec, secs, fps, stand, face):
    """Animation from the shot spec: walk_to (straight walk, natural stop exactly on the stand point), kneel, or stand."""
    import mx_anim as MA
    yaw = math.degrees(math.atan2(face.y, face.x)) + 90
    n = int(secs * fps) + 2; cd = clips_dir(preset); kind = spec.get("anim", "")
    if "kneel" in kind.lower():
        down = clip(preset, "Kneeling Down"); hold = clip(preset, "Kneeling"); fd = MA.load(os.path.join(cd, down))["f1"]
        segs = [dict(clip=down, frames=min(n, fd), at=(stand.x, stand.y), yaw=yaw), dict(clip=hold, frames=max(2, n - fd), loop=True)]
        MA.bake(rig, segs, fps, cd); return
    if spec.get("sit"):                       # seated at a console: the clip as authored, hips set on the seat
        c_ = clip(preset, kind or "Sitting Idle")
        MA.bake(rig, [dict(clip=c_, frames=n, loop=not spec.get("clip_start"), start=spec.get("clip_start", 0), at=(stand.x, stand.y), yaw=yaw)], fps, cd)
        seat = bpy.data.objects.get(spec["sit"] + "_seat")
        if seat:
            sc = bpy.context.scene; sc.frame_set(1); bpy.context.view_layer.update()
            hz = (rig.matrix_world @ rig.pose.bones["mixamorig:Hips"].head).z
            top = max((seat.matrix_world @ V(c)).z for c in seat.bound_box)
            dz = (top + 0.14) - hz
            fc = [f for f in _fcurves(rig) if f.data_path == "location" and f.array_index == 2]
            for f in fc:
                for kp in f.keyframe_points: kp.co.y += dz; kp.handle_left.y += dz; kp.handle_right.y += dz
            print(f"[mx] seated: hips moved {dz * 100:+.0f} cm onto the seat")
        return
    idle = clip(preset, "Standing Idle")
    if spec.get("walk_from"):
        start_pt = V(spec["walk_from"]).to_3d(); start_pt.z = 0
        dist = (stand - start_pt).length
        walk = clip(preset, "Walking"); stop = clip(preset, "Stop Walking")
        Dw = MA.load(os.path.join(cd, walk)); Ds = MA.load(os.path.join(cd, stop))
        k = 1.0
        stride = (Dw["frames"][Dw["f1"]][1] - Dw["frames"][Dw["f0"]][1]).length
        stopd = (Ds["frames"][Ds["f1"]][1] - Ds["frames"][Ds["f0"]][1]).length
        hips_rest = (rig.matrix_world @ rig.data.bones["mixamorig:Hips"].head_local).z - rig.matrix_world.translation.z
        k = hips_rest / Dw["rest_h"]; stride *= k; stopd *= k
        cyc = Dw["f1"] - Dw["f0"]; fw = max(0, int(round((dist - stopd) / stride * cyc)))
        fs = Ds["f1"] - Ds["f0"]
        segs = [dict(clip=walk, frames=max(1, fw), loop=True, yaw=yaw), dict(clip=stop, frames=fs), dict(clip=idle, frames=max(2, n - fw - fs), loop=True)]
        if fw == 0: segs = segs[1:]; segs[0]["yaw"] = yaw
        start = stand - face * (fw / cyc * stride + stopd)
        for _ in range(3):
            segs[0]["at"] = (start.x, start.y); endp, _, _ = MA.bake(rig, segs, fps, cd)
            err = stand - endp; start += err
            if err.length < 0.01: break
        print(f"[mx] walk {fw} frames + stop, stand error {err.length * 1000:.0f} mm")
        return
    c_ = clip(preset, kind) if kind and "idle" not in kind.lower() else idle
    MA.bake(rig, [dict(clip=c_, frames=n, loop=not spec.get("clip_start"), start=spec.get("clip_start", 0), at=(stand.x, stand.y), yaw=yaw)], fps, cd)


def _fcurves(rig):
    act = rig.animation_data.action
    try:
        if act.fcurves: return list(act.fcurves)
    except Exception: pass
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags: out.extend(cb.fcurves)
    return out
