"""Clash check for HSCR scenes: finds objects that pass through each other (hard clashes), people walking or reaching
through equipment, and cameras inside geometry.

    blender -b -P clash.py -- --set plant [--plant generic] [--out report.json]     static check of one set
    from clash import check_scene;  check_scene(frames=[1, 20, ...], people=[rigs], camera=cam)   inside render_shot

A clash is reported when one object's surface reaches more than TOL (2 cm) inside another closed object, and the two
are not parts of the same assembly (same name prefix: "P-1A_casing" and "P-1A_HVs_hw_rim" belong together).
Pipes that end inside a nozzle, flanges on pipes, things standing on the floor and the like are shallower than TOL."""
import bpy, bmesh, sys, os, json, math, mathutils
from mathutils.bvhtree import BVHTree
V = mathutils.Vector
TOL = 0.02
SKIP_WORDS = ("ground", "floor", "paving", "grass", "sky", "road", "_label", "cam", "decal", "logo", "glass", "lens", "hair", "_wire")

def group_of(name):
    n = name.split(".")[0]
    for sep in ("_",):
        if sep in n: return n.split(sep)[0]
    return n

class Body:
    def __init__(self, o, dg):
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); bmesh.ops.triangulate(bm, faces=bm.faces[:])
        self.name = o.name; self.obj = o; self.group = group_of(o.name)
        self.verts = [v.co.copy() for v in bm.verts]
        self.closed = all(e.is_manifold for e in bm.edges) if bm.edges else False
        self.bvh = BVHTree.FromBMesh(bm) if bm.faces else None
        if self.verts:
            xs = [v.x for v in self.verts]; ys = [v.y for v in self.verts]; zs = [v.z for v in self.verts]
            self.lo = V((min(xs), min(ys), min(zs))); self.hi = V((max(xs), max(ys), max(zs)))
        else: self.lo = self.hi = V()
        self.flat = min((self.hi - self.lo)[:]) < 0.012
        bm.free(); ev.to_mesh_clear()
    def _par(self, p, d):
        o = p.copy(); n = 0
        for _ in range(64):
            hit = self.bvh.ray_cast(o, d, 1000.0)
            if hit[0] is None: break
            n += 1; o = hit[0] + d * 1e-5
        return n % 2 == 1
    def inside(self, p):
        """Point inside this body: majority of three crossing counts (x, y, z rays), so open shells (a vessel shell
        without its heads, a pipe without end caps) still count their inside. Thin sheets (signs, plates) never contain."""
        if not self.bvh or self.flat: return False
        if self.closed: return self._par(p, V((0.0137, 0.0211, 1.0)).normalized())
        votes = sum(self._par(p, d) for d in (V((1.0, 0.0123, 0.0071)).normalized(), V((0.0119, 1.0, 0.0057)).normalized(), V((0.0137, 0.0211, 1.0)).normalized()))
        return votes >= 2
    def depth(self, p):
        loc = self.bvh.find_nearest(p)[0]; return (loc - p).length if loc is not None else 0.0

def bodies(objs=None, dg=None):
    for o in (objs or bpy.context.scene.objects):          # bevelled curves (pipes, rails): close their ends for the check
        if o.type == "CURVE" and o.data.bevel_depth > 0 and not o.data.use_fill_caps: o.data.use_fill_caps = True; o["_caps"] = 1
    dg = dg or bpy.context.evaluated_depsgraph_get(); out = []
    for o in (objs or bpy.context.scene.objects):
        if o.type not in ("MESH", "CURVE") or o.hide_render or not o.visible_get(): continue
        if any(w in o.name.lower() for w in SKIP_WORDS): continue
        b = Body(o, dg)
        if b.bvh and b.verts: out.append(b)
    return out

def _aabb(a, b, pad=0.0):
    return all(a.lo[i] - pad <= b.hi[i] and b.lo[i] - pad <= a.hi[i] for i in range(3))

def pair_depth(a, b, limit=600):
    """How far a reaches into b and b into a (m), using a's vertices inside the overlap box (sampled)."""
    lo = V((max(a.lo[i], b.lo[i]) for i in range(3))); hi = V((min(a.hi[i], b.hi[i]) for i in range(3)))
    best = (0.0, None)
    for x, y in ((a, b), (b, a)):
        pts = [p for p in x.verts if all(lo[i] - 1e-4 <= p[i] <= hi[i] + 1e-4 for i in range(3))]
        if len(pts) > limit: step = len(pts) / limit; pts = [pts[int(i * step)] for i in range(limit)]
        for p in pts:
            if y.inside(p):
                d = y.depth(p)
                if d > best[0]: best = (d, p)
    return best

import re
def default_allow(a, b):
    """Joints that are meant to be there: a pump pair sharing one suction or discharge header, and lines through a
    column skirt where a sleeve is fitted (listed by the builder)."""
    na, nb = a.name.split(".")[0], b.name.split(".")[0]
    m1 = re.match(r"^(P-\d+)[AB]_(suct|disch)(_hdr)?$", na); m2 = re.match(r"^(P-\d+)[AB]_(suct|disch)(_hdr)?$", nb)
    if m1 and m2 and m1.groups()[:2] == m2.groups()[:2]: return True
    pre = lambda n: n.split(".")[0].split("_")[0]
    if {pre(na), pre(nb)} in ({"peg", "string"}, {"far", "plot"}): return True      # survey strings tied to pegs; ground pieces
    try:
        import hscr_lib as H
        for x, y in H.STATE.get("allow", []):
            if {x, y} == {na, nb}: return True
    except Exception: pass
    return False

def static_clashes(bs, tol=TOL, allow=default_allow):
    res = []; bs = sorted(bs, key=lambda b: b.lo.x)
    for i, a in enumerate(bs):
        for b in bs[i + 1:]:
            if b.lo.x > a.hi.x: break
            if a.group == b.group or not _aabb(a, b) or allow(a, b): continue
            if not a.bvh.overlap(b.bvh):
                # no surface crossing: only a clash if one sits wholly inside the other
                if not (b.inside(a.verts[0]) or a.inside(b.verts[0])): continue
            d, p = pair_depth(a, b)
            if d > tol: res.append(dict(a=a.name, b=b.name, depth_mm=round(d * 1000), at=[round(c, 2) for c in p]))
    return res

def moving_clashes(people, env, frames, tol=0.03, contact=()):
    """People (armatures) against the scene, frame by frame. contact: object names a person may touch (handwheel)."""
    sc = bpy.context.scene; res = []
    for fr in frames:
        sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get()
        for rig in people:
            parts = [o for o in bpy.data.objects if o.parent == rig and o.type == "MESH" and not any(w in o.name.lower() for w in ("hair", "glass", "lens", "logo"))]
            pb = [Body(o, dg) for o in parts]; pb = [b for b in pb if b.bvh]
            for b in pb:
                for e in env:
                    if e.name in contact or not _aabb(b, e, 0.01): continue
                    if not b.bvh.overlap(e.bvh): continue
                    # person vertices inside the object
                    lo = V((max(b.lo[i], e.lo[i]) for i in range(3))); hi = V((min(b.hi[i], e.hi[i]) for i in range(3)))
                    pts = [p for p in b.verts if all(lo[i] <= p[i] <= hi[i] for i in range(3))][::3][:300]
                    dmax = max([e.depth(p) for p in pts if e.inside(p)] or [0.0])
                    if dmax > tol: res.append(dict(frame=fr, person=rig.get("hscr_mpfb", rig.name), part=b.name, object=e.name, depth_mm=round(dmax * 1000)))
            # feet through the floor
            for nm in ("mixamorig:LeftToeBase", "mixamorig:RightToeBase", "mixamorig:LeftFoot", "mixamorig:RightFoot"):
                if nm in rig.pose.bones:
                    z = (rig.matrix_world @ rig.pose.bones[nm].head).z
                    if z < -0.03: res.append(dict(frame=fr, person=rig.get("hscr_mpfb", rig.name), part=nm, object="floor", depth_mm=round(-z * 1000)))
    return res

def camera_clashes(cam, env, frames):
    sc = bpy.context.scene; res = []
    for fr in frames:
        sc.frame_set(fr); p = cam.matrix_world.translation.copy()
        for e in env:
            if all(e.lo[i] - 0.15 <= p[i] <= e.hi[i] + 0.15 for i in range(3)):
                d = e.depth(p)
                if e.inside(p) or d < 0.12: res.append(dict(frame=fr, object=e.name, gap_mm=round(d * 1000), inside=e.inside(p)))
    return res

def dedupe(items, keys):
    seen = {}; out = []
    for it in items:
        k = tuple(it[k_] for k_ in keys)
        if k in seen: continue
        seen[k] = 1; out.append(it)
    return out

if __name__ == "__main__" and "--" in sys.argv:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import importlib, hscr_lib as H, sets as S
    a = sys.argv[sys.argv.index("--") + 1:]; opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    H.STATE["assets"] = opt("--assets", "assets"); H.setup(2, fps=24, res=(640, 360)); Mt = H.M()
    st = opt("--set", "plant"); plant = opt("--plant", "generic"); H.STATE["plant"] = plant
    if st == "plant": importlib.import_module(f"plants.{plant}.world").build(Mt, "day")
    elif st == "site_plot": S.build_site_plot(Mt, "day")
    else: S.COMMON_SETS[st](Mt)
    bs = bodies(); r = static_clashes(bs)
    # open pipe ends: every pipe must end on a nozzle, valve or another pipe (within 2 cm)
    gaps = []
    for nm, a0, a1, od in H.STATE.get("pipes", []):
        for end in (V(a0), V(a1)):
            near = min(((b.bvh.find_nearest(end)[0] - end).length for b in bs if b.name.split(".")[0] != nm and b.bvh and all(b.lo[i] - 0.3 <= end[i] <= b.hi[i] + 0.3 for i in range(3)) and b.bvh.find_nearest(end)[0] is not None), default=9)
            if near > od / 2 + 0.03: gaps.append(dict(pipe=nm, end=[round(c_, 2) for c_ in end], gap_mm=round((near - od / 2) * 1000)))
    for g in gaps: r.append(dict(a=g["pipe"], b="(open end)", depth_mm=g["gap_mm"], at=g["end"]))
    r.sort(key=lambda x: -x["depth_mm"])
    out = opt("--out", f"/tmp/clash_{st}_{plant}.json"); json.dump(dict(set=st, plant=plant, objects=len(bs), clashes=r), open(out, "w"), indent=1)
    print(f"[clash] {st}/{plant}: {len(bs)} objects checked, {len(r)} clashes -> {out}")
    for x in r[:40]: print("  ", x)
