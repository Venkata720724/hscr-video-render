"""People for HSCR videos: MPFB characters (people.py) placed in a shot, Mixamo clips retargeted onto them, walking with the
supporting foot locked to the ground (no skating), and turning a valve handwheel with both hands held on the rim by IK.

Used by hscr_lib.character / animate / walk (old character file names map to the new presets below)."""
import bpy, os, sys, math, subprocess, mathutils
V = mathutils.Vector; Q = mathutils.Quaternion; Mx = mathutils.Matrix
KIT = os.path.dirname(os.path.abspath(__file__))

# old file names used in the shot files -> people.py presets
MAP = {
    "construction-worker-rigged.fbx": "operator-male-ppe", "mechanic-rigged.fbx": "operator-male-ppe", "operator-male-ppe-rigged.fbx": "operator-male-ppe",
    "female-mechanic-rigged.fbx": "operator-female-ppe", "operator-female-ppe-rigged.fbx": "operator-female-ppe",
    "engineer-male-site-rigged.fbx": "engineer-male-site", "field_technician_with_tablet.zip": "engineer-male-site",
    "hse-officer-male-rigged.fbx": "hse-officer-male", "nuclear_report_engineer.zip": "hse-officer-male",
    "engineer-male-office-rigged.fbx": "engineer-male-office", "dcs-operator-female-rigged.fbx": "dcs-operator-female",
    "lab-chemist-female-rigged.fbx": "lab-chemist-female",
}
GROUPS = {"surveyors-team.zip": ["engineer-male-site", "hse-officer-male", "operator-female-ppe"]}
PRESETS = {"operator-male-ppe", "operator-female-ppe", "engineer-male-site", "hse-officer-male", "engineer-male-office", "dcs-operator-female", "lab-chemist-female",
           "engineer-male-meeting", "hse-officer-meeting", "engineer-female-office"}

def preset_for(name):
    n = os.path.basename(name).replace("mpfb:", "")
    return n if n in PRESETS else MAP.get(n)

def cache_dir():
    d = os.environ.get("HSCR_PEOPLE_CACHE", os.path.join(KIT, "people_cache")); os.makedirs(d, exist_ok=True); return d

def build(preset):
    """Build (once) the preset's .blend in a separate Blender process; returns its path."""
    out = os.path.join(cache_dir(), preset + ".blend")
    if os.path.exists(out): return out
    exe = bpy.app.binary_path if bpy.app.binary_path and os.path.basename(bpy.app.binary_path).startswith("blender") else sys.executable
    cmd = [exe, "-b", "--factory-startup", "-P", os.path.join(KIT, "people.py"), "--", preset, out] if exe != sys.executable else [exe, os.path.join(KIT, "people.py"), "--", preset, out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if not os.path.exists(out): raise RuntimeError("people.py failed for " + preset + ":\n" + (r.stdout or "")[-1500:] + (r.stderr or "")[-1500:])
    return out

def place(preset, loc, yaw_deg=0):
    """Append the preset's objects into the scene; returns the armature, standing at loc facing yaw (0 = facing -Y)."""
    path = build(preset)
    with bpy.data.libraries.load(path) as (src, dst): dst.objects = list(src.objects)
    rig = None
    for o in dst.objects:
        if o is None: continue
        bpy.context.scene.collection.objects.link(o)
        if o.type == "ARMATURE": rig = o
    rig["hscr_mpfb"] = preset
    rig.location = V(loc); rig.rotation_euler = (0, 0, math.radians(yaw_deg))
    for pb in rig.pose.bones: pb.rotation_mode = "QUATERNION"
    bpy.context.view_layer.update(); return rig

# ---------------------------------------------------------------------------------------------------- retargeting
def _b(n): return "mixamorig:" + n
def load_clip(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False)
    new = [o for o in bpy.data.objects if o not in before]; src = next(o for o in new if o.type == "ARMATURE")
    for o in new:
        if o is not src: bpy.data.objects.remove(o, do_unlink=True)
    return src

class Retarget:
    """Per-frame world rotations of every matching bone, from a Mixamo clip, for one character (any facing)."""
    def __init__(self, rig, clip_path):
        self.rig = rig; self.src = load_clip(clip_path); s = self.src; sc = bpy.context.scene
        self.f0, self.f1 = [int(x) for x in s.animation_data.action.frame_range]
        self.names = [p.name.split(":")[-1] for p in rig.pose.bones if p.name.startswith("mixamorig:")]
        self.order = sorted(self.names, key=lambda n: len(rig.pose.bones[_b(n)].parent_recursive))
        self.rest_s = {p.name.split(":")[-1]: (s.matrix_world @ s.data.bones[p.name].matrix_local).to_quaternion() for p in s.pose.bones}
        self.hips = next(p.name for p in s.pose.bones if p.name.endswith("Hips"))
        sc.frame_set(self.f0); h0 = s.matrix_world @ s.pose.bones[self.hips].head
        sc.frame_set(self.f1); h1 = s.matrix_world @ s.pose.bones[self.hips].head
        self.h0 = h0.copy(); self.stride = h0.y - h1.y                       # forward (-Y) distance per cycle, source units
        rh = (rig.matrix_world @ rig.data.bones[_b("Hips")].head_local).z - rig.matrix_world.translation.z
        self.k = rh / max(1e-3, h0.z)                                         # source -> character scale
    def sample(self, ts):
        """Character-independent world rotations (in the character's own rest frame) at source frame ts."""
        sc = bpy.context.scene; s = self.src; sc.frame_set(int(ts), subframe=ts - int(ts)); bpy.context.view_layer.update()
        S = {p.name.split(":")[-1]: s.matrix_world @ p.matrix for p in s.pose.bones}; out = {}
        rig = self.rig; R0 = rig.matrix_world.to_quaternion()
        for n in self.order:
            if n not in S: continue
            ms = S[n]; qs = ms.to_quaternion(); rs = self.rest_s[n]
            rt = R0 @ (rig.data.bones[_b(n)].matrix_local.to_quaternion())
            if n == "Hips" or any(k in n for k in ("Spine", "Neck", "Head")):
                out[n] = R0 @ (qs @ rs.inverted()) @ R0.inverted() @ rt
            else:
                sd = R0 @ (ms.to_3x3() @ V((0, 1, 0))).normalized(); rd = (rt.to_matrix() @ V((0, 1, 0))).normalized()
                out[n] = rd.rotation_difference(sd) @ rt
        return out, (S["Hips"].translation - self.h0)
    def apply(self, rots, fr):
        rig = self.rig; armq = rig.matrix_world.to_quaternion(); PB = rig.pose.bones
        for n in self.order:
            if n not in rots: continue
            pb = PB[_b(n)]; pb.matrix = Mx.LocRotScale(pb.matrix.to_translation(), armq.inverted() @ rots[n], V((1, 1, 1)))
            bpy.context.view_layer.update(); pb.keyframe_insert("rotation_quaternion", frame=fr)
    def done(self): bpy.data.objects.remove(self.src, do_unlink=True)

def _mods(on, store=[]):
    if not on:
        store.clear(); store += [(o, m) for o in bpy.data.objects if o.type == "MESH" for m in o.modifiers if m.show_viewport]
        for o, m in store: m.show_viewport = False
    else:
        for o, m in store: m.show_viewport = True

def play(rig, clip_path, fr0, fr1, speed=1.0, loop=True, fps=24):
    """Bake a clip (in place) on the character from frame fr0 to fr1."""
    _mods(False); R = Retarget(rig, clip_path); n = R.f1 - R.f0
    for fr in range(fr0, fr1 + 1):
        t = (fr - fr0) * 30.0 / fps * speed
        ts = R.f0 + (t % n if loop else min(n, t))
        rots, _ = R.sample(ts); R.apply(rots, fr)
    R.done(); _mods(True)

def walk(rig, route, clip_path, fr0, fr1, fps=24):
    """Walk along route (floor points) between fr0 and fr1: the clip speed is chosen so the steps cover the route, and the
    root is moved so the supporting foot never slides."""
    route = [V((p[0], p[1], 0)) for p in route]; L = sum((route[i + 1] - route[i]).length for i in range(len(route) - 1))
    _mods(False); R = Retarget(rig, clip_path); n = R.f1 - R.f0
    natural = R.stride * R.k / (n / 30.0)                                  # m/s at clip speed
    speed = max(0.65, min(1.45, L / max(1e-3, natural * (fr1 - fr0) / fps)))
    if not 0.66 < L / max(1e-3, natural * (fr1 - fr0) / fps) < 1.44: print(f"[hscr] walk: route {L:.1f} m does not fit the shot at a natural pace; the person stops short or the route is cut")
    def at(s):
        for i in range(len(route) - 1):
            seg = (route[i + 1] - route[i]); l = seg.length
            if s <= l or i == len(route) - 2: return route[i] + seg.normalized() * min(s, l), seg
            s -= l
    z0 = rig.location.z; feet = {}; base = {}
    for fr in range(fr0, fr1 + 1):          # pass 1: pose at the start point, facing the first leg, to measure the feet
        t = (fr - fr0) * 30.0 / fps * speed; ts = R.f0 + t % n
        p, d = at(0); yaw = math.atan2(d.y, d.x) + math.pi / 2
        rig.location = (p.x, p.y, z0); rig.rotation_euler = (0, 0, yaw); bpy.context.view_layer.update()
        rots, hp = R.sample(ts); R.apply(rots, fr)
        bpy.context.view_layer.update()
        root = rig.matrix_world.translation.copy(); fw = V((-math.sin(yaw), math.cos(yaw), 0)) * -1   # facing direction
        fl = [rig.matrix_world @ rig.pose.bones[_b(x)].head - root for x in ("LeftFoot", "RightFoot")]
        feet[fr] = [(f.dot(fw), f.z) for f in fl]; base[fr] = hp.z * R.k
    s = 0.0; prev = None; last_yaw = [None]
    for fr in range(fr0, fr1 + 1):          # pass 2: advance by the planted foot, along the route
        if prev is not None:
            (la, lz), (ra, rz) = feet[fr - 1]; (lb, lz2), (rb, rz2) = feet[fr]
            wl = 1 / (1 + math.exp((lz2 - rz2) / 0.006)); s -= (lb - la) * wl + (rb - ra) * (1 - wl)
        prev = fr; s_ = min(max(0.0, s), L); p, d = at(s_)
        ahead = at(min(L, s_ + 0.45))[0]; behind = at(max(0.0, s_ - 0.45))[0]; dd = ahead - behind      # corners are rounded over ~0.9 m
        if dd.length > 1e-3: d = dd
        yaw = math.atan2(d.y, d.x) + math.pi / 2
        if last_yaw[0] is not None: yaw = last_yaw[0] + ((yaw - last_yaw[0] + math.pi) % (2 * math.pi) - math.pi)   # no 360-degree flips
        last_yaw[0] = yaw
        rig.location = (p.x, p.y, z0 + base[fr]); rig.rotation_euler = (0, 0, yaw)
        rig.keyframe_insert("location", frame=fr); rig.keyframe_insert("rotation_euler", frame=fr)
    R.done(); _mods(True)
    return s

# ---------------------------------------------------------------------------------------------------- hands on a handwheel
def find_wheel(near):
    """The handwheel rim nearest a point: returns (rim object, prefix, centre, axis, radius)."""
    best = None
    for o in bpy.data.objects:
        if not o.name.endswith("_hw_rim") or o.type != "CURVE": continue
        pts = [o.matrix_world @ V(p.co[:3]) for p in o.data.splines[0].points]
        c = sum(pts, V()) / len(pts); d = (c - V(near)).length
        if best is None or d < best[0]:
            ax = (pts[0] - c).cross(pts[len(pts) // 4] - c).normalized(); r = sum((p - c).length for p in pts) / len(pts)
            best = (d, o, o.name[:-len("_rim")], c, ax, r)
    return best[1:] if best else None

def turn_valve(rig, near, t0, t1, fps=24, strokes=None, open_=True, turn=True):
    """The person (already standing, idle clip baked) reaches the wheel, turns it hand over hand from t0 to t1 (s), lets go.
    The wheel parts rotate about the stem. Medium shots only (hands are not filmed close up)."""
    w = find_wheel(near)
    if not w: print("[hscr] turn_valve: no handwheel near", near); return
    rim, pre, C, ax, WR = w
    if ax.dot(V((0, 0, 1))) < 0 and abs(ax.z) > 0.5: ax = -ax
    piv = bpy.data.objects.new(pre + "_pivot", None); bpy.context.scene.collection.objects.link(piv); piv.location = C
    piv.rotation_mode = "QUATERNION"; bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o.name.startswith(pre) and o is not piv and o.parent is None]:
        mw = o.matrix_world.copy(); o.parent = piv; o.matrix_parent_inverse = piv.matrix_world.inverted(); o.matrix_world = mw
    sc = bpy.context.scene; F0 = int(t0 * fps) + 1; F1 = int(t1 * fps) + 1
    FG = F0 + 14; FR0 = F1 - 14
    shoulder = (rig.matrix_world @ rig.pose.bones[_b("Spine2")].head)
    toward = (shoulder - C); toward -= ax * toward.dot(ax); toward.normalize()        # rim side nearest the person
    u = toward; v = ax.cross(u).normalized()
    def rimpt(a): return C + (u * math.cos(a) + v * math.sin(a)) * WR
    side_sign = 1 if v.dot(rig.matrix_world.to_3x3() @ V((1, 0, 0))) > 0 else -1     # +v toward the person's left
    G0 = {"L": math.radians(float(os.environ.get("HSCR_GRIP_DEG", 75))) * side_sign, "R": -math.radians(float(os.environ.get("HSCR_GRIP_DEG", 75))) * side_sign}
    seq = []; f = FG + 2; STROKE = math.radians(50); n = strokes or max(1, int((FR0 - FG - 4) / 36))
    sgn0 = 1 if open_ else -1
    G0 = {k: v - sgn0 * STROKE / 2 for k, v in G0.items()}      # each stroke is centred on the hand's own side: no hand crosses to the middle
    for i in range(n): seq += [(f, f + 20, "turn"), (f + 20, f + 28, "regripL"), (f + 28, f + 36, "regripR")]; f += 36
    sgn = 1 if open_ else -1
    def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
    def turned(fr):
        a = 0.0
        for s0, s1, k in seq:
            if k == "turn": a += STROKE * sm((fr - s0) / (s1 - s0))
        return a
    def grip(sd, fr):
        a = G0[sd] + turned(fr) * sgn
        for s0, s1, k in seq:
            if k == "regrip" + sd: a -= STROKE * sgn * sm((fr - s0) / (s1 - s0))
        return a
    def lift(sd, fr):
        for s0, s1, k in seq:
            if k == "regrip" + sd and s0 <= fr <= s1: return math.sin(math.pi * (fr - s0) / (s1 - s0))
        return 0.0
    PB = rig.pose.bones; W = rig.matrix_world
    def palm_rest(sd):
        p_ = "Left" if sd == "L" else "Right"; m1 = rig.data.bones[_b(p_ + "HandMiddle1")]; m3 = rig.data.bones[_b(p_ + "HandMiddle3")]
        h1, t1_, t3 = W @ m1.head_local, W @ m1.tail_local, W @ m3.tail_local; d1 = (t1_ - h1).normalized(); dt = t3 - h1
        n = dt - d1 * dt.dot(d1)
        if n.length < 0.01 * dt.length:        # straight fingers in the rest pose (Mixamo's own characters): palm normal from the knuckle line
            hb = rig.data.bones[_b(p_ + "Hand")]; hy = (W.to_3x3() @ hb.matrix_local.to_3x3() @ V((0, 1, 0))).normalized()
            across = (W @ rig.data.bones[_b(p_ + "HandIndex1")].head_local) - (W @ rig.data.bones[_b(p_ + "HandPinky1")].head_local)
            n = hy.cross(across)
            up = W.to_3x3() @ V((0, 0, 1))
            if n.dot(up) > 0: n = -n                 # T-pose: palms face down
        return n.normalized()
    def frame(a, b): a = a.normalized(); b = (b - a * b.dot(a)).normalized(); return Mx((b, a, b.cross(a))).transposed()
    palm_down = -(shoulder - C).normalized(); palm_down = (palm_down - ax * 0) .normalized()
    if abs(ax.z) > 0.7: palm_down = -ax if (shoulder - C).dot(ax) > 0 else ax                 # horizontal wheel: palm on top
    tgt = {}
    for sd in "LR":
        p_ = "Left" if sd == "L" else "Right"
        e = bpy.data.objects.new(f"ik_{rig.name}_{sd}", None); sc.collection.objects.link(e)
        r = bpy.data.objects.new(f"rot_{rig.name}_{sd}", None); sc.collection.objects.link(r); r.rotation_mode = "QUATERNION"
        pl = bpy.data.objects.new(f"pole_{rig.name}_{sd}", None); sc.collection.objects.link(pl)
        pl.location = W @ (rig.data.bones[_b(p_ + "ForeArm")].head_local + V((0.45 if sd == "L" else -0.45, 0.3, -0.1)))   # replaced below
        c = PB[_b(p_ + "ForeArm")].constraints.new("IK"); c.target = e; c.chain_count = 2; c.pole_target = pl; c.pole_angle = math.radians(-90); c.use_tail = True
        c2 = PB[_b(p_ + "Hand")].constraints.new("COPY_ROTATION"); c2.target = r
        for cc in (c, c2):
            cc.influence = 0; cc.keyframe_insert("influence", frame=F0); cc.influence = 1; cc.keyframe_insert("influence", frame=F0 + 10)
            cc.keyframe_insert("influence", frame=FR0); cc.influence = 0; cc.keyframe_insert("influence", frame=F1)
        M0 = (W @ rig.data.bones[_b(p_ + "Hand")].matrix_local).to_3x3(); y0 = (M0 @ V((0, 1, 0))).normalized()
        tgt[sd] = (e, r, M0, y0, palm_rest(sd))
    # elbows point outward and a little back, never in toward the chest: pole targets beside each shoulder, and the pole
    # angle that really gives an outward elbow is chosen by measuring it (the right value depends on the skeleton)
    sc.frame_set(F0); bpy.context.view_layer.update()
    bwp = lambda n: rig.matrix_world @ PB[_b(n)].head
    latL = (bwp("LeftUpLeg") - bwp("RightUpLeg")); latL.z = 0; latL.normalize()
    bfw = latL.cross(V((0, 0, 1))).normalized()
    if bfw.dot(C - bwp("Hips")) < 0: bfw = -bfw
    for sd in "LR":
        p_ = "Left" if sd == "L" else "Right"; lat = latL if sd == "L" else -latL
        pl = bpy.data.objects[f"pole_{rig.name}_{sd}"]
        pl.location = bwp(p_ + "Arm") + lat * 0.45 - bfw * 0.30 + V((0, 0, -0.30))
    BEST_POLE = {}
    HL = 0.095; tube = WR * 0.08
    fwd = -(rig.matrix_world.to_3x3() @ V((0, 1, 0))).normalized() * -1
    fwd = (C - shoulder); fwd.z = 0; fwd.normalize()
    for fr in range(max(1, F0 - 1), F1 + 2):
        ap = max(0.0, min(1.0, (1 - sm((fr - F0 - 4) / (FG - F0 - 4))) + sm((fr - FR0) / (F1 - FR0))))
        for sd in "LR":
            e, r, M0, y0, pr = tgt[sd]; a = grip(sd, fr); G = rimpt(a); rad = (G - C).normalized(); lf = lift(sd, fr)
            inward = (-rad * 0.75 + fwd * 0.65).normalized(); fingers = (inward + palm_down * 0.22).normalized()
            contact = G - palm_down * (tube + 0.016 + 0.02 * lf + 0.13 * ap) + rad * (0.015 * lf + 0.07 * ap)
            e.location = contact - fingers * HL * 0.62; e.keyframe_insert("location", frame=fr)
            Rw = frame(fingers, palm_down) @ frame(y0, pr).inverted(); r.rotation_quaternion = (Rw @ M0).to_quaternion(); r.keyframe_insert("rotation_quaternion", frame=fr)
        piv.rotation_quaternion = Q(ax, turned(fr) * sgn if turn else 0.0); piv.keyframe_insert("rotation_quaternion", frame=fr)
    probe = int((FG + FR0) / 2)
    for sd in "LR":
        p_ = "Left" if sd == "L" else "Right"; lat = latL if sd == "L" else -latL
        c = next(cc for cc in PB[_b(p_ + "ForeArm")].constraints if cc.type == "IK")
        best = None
        for pa in range(-180, 180, 15):
            c.pole_angle = math.radians(pa); outs = []
            for pf in range(FG + 6, FR0 - 4, 9):
                sc.frame_set(pf); bpy.context.view_layer.update()
                sh, el, wr = bwp(p_ + "Arm"), bwp(p_ + "ForeArm"), bwp(p_ + "Hand")
                mid = (sh + wr) / 2; outs.append((el - mid).dot(lat) + 0.5 * (el - mid).dot(-bfw) - 0.3 * max(0, (el - mid).z))
            out = min(outs) + 0.2 * sum(outs) / len(outs)
            if best is None or out > best[0]: best = (out, pa)
        c.pole_angle = math.radians(best[1]); BEST_POLE[sd] = best
    print("[hscr] elbow pole angles", {k: v[1] for k, v in BEST_POLE.items()})
    # fingers curl round the rim while holding (added on top of the baked clip)
    CURL = {"Index": (70, 80, 50), "Middle": (72, 82, 50), "Ring": (72, 82, 50), "Pinky": (70, 80, 50), "Thumb": (25, 30, 25)}
    fc = {}
    for f_ in (rig.animation_data.action.fcurves if hasattr(rig.animation_data.action, "fcurves") and rig.animation_data.action.fcurves else _fcurves(rig.animation_data.action)):
        if f_.data_path.endswith("rotation_quaternion"): fc[(f_.data_path.split('"')[1], f_.array_index)] = f_
    for sd in "LR":
        p_ = "Left" if sd == "L" else "Right"; n_ = tgt[sd][4]
        for fn, angs in CURL.items():
            for j in (1, 2, 3):
                nm = _b(f"{p_}Hand{fn}{j}")
                if nm not in rig.data.bones or (nm, 0) not in fc: continue
                M = (W @ rig.data.bones[nm].matrix_local).to_3x3(); dx = (M @ V((0, 0, 1))).dot(n_); dz = -(M @ V((1, 0, 0))).dot(n_)
                axis, sg = (V((1, 0, 0)), 1 if dx > 0 else -1) if abs(dx) > abs(dz) else (V((0, 0, 1)), 1 if dz > 0 else -1)
                for fr in range(F0, F1 + 1):
                    g = sm((fr - (FG - 6)) / 6) * (1 - sm((fr - FR0) / 8)); l_ = lift(sd, fr); g *= 1 - 0.35 * l_                    # regrip: the hand slides along the rim half-closed, it does not open and flop
                    base = Q([fc[(nm, i)].evaluate(fr) for i in range(4)])
                    PB[nm].rotation_quaternion = base @ Q(axis, sg * math.radians(angs[j - 1]) * max(0.0, g)); PB[nm].keyframe_insert("rotation_quaternion", frame=fr)

def _fcurves(act):
    out = []
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out.extend(cb.fcurves)
    except Exception: pass
    return out

# ---------------------------------------------------------------------------------------------------- reach, press, hold
def reach(rig, point, t0, t1, fps=24, hand="R", push=0.0, ease=0.5):
    """Move one hand to a point (a button, a vent lever, a chest-height clipboard) from t0 to t1 (s) on top of the baked
    clip: the hand arrives in `ease` seconds, stays, and returns. push > 0 presses that far along the line from the
    shoulder once, half-way through (a push-button)."""
    import bpy
    sc = bpy.context.scene; P_ = "Left" if hand == "L" else "Right"; PB = rig.pose.bones; W = rig.matrix_world
    F0 = int(t0 * fps) + 1; F1 = int(t1 * fps) + 1; E = max(4, int(ease * fps))
    e = bpy.data.objects.new(f"ik_{rig.name}_{hand}_reach{F0}", None); sc.collection.objects.link(e)
    pl = bpy.data.objects.new(f"pole_{rig.name}_{hand}_reach{F0}", None); sc.collection.objects.link(pl)
    pl.location = W @ (rig.data.bones[_b(P_ + "ForeArm")].head_local + V((0.5 if hand == "L" else -0.5, 0.25, -0.35)))
    c = PB[_b(P_ + "ForeArm")].constraints.new("IK"); c.target = e; c.chain_count = 2; c.pole_target = pl; c.pole_angle = math.radians(-90); c.use_tail = True
    c.influence = 0; c.keyframe_insert("influence", frame=max(1, F0)); c.influence = 1; c.keyframe_insert("influence", frame=F0 + E)
    c.keyframe_insert("influence", frame=max(F0 + E, F1 - E)); c.influence = 0; c.keyframe_insert("influence", frame=F1)
    sh = W @ rig.data.bones[_b(P_ + "Shoulder")].head_local; P = V(point); d = (P - sh).normalized()
    hand_len = (rig.data.bones[_b(P_ + "Hand")].length) * W.to_scale()[0]
    for fr in range(max(1, F0), F1 + 1):
        x = (fr - F0) / max(1, F1 - F0); pr = push * max(0.0, math.sin(math.pi * min(1, max(0, (x - 0.35) / 0.3))))
        e.location = P - d * (hand_len * 0.9 - pr); e.keyframe_insert("location", frame=fr)

def hold(rig, prop, hand="R", offset=(0, 0.08, 0.02), rot=(0, 0, 0)):
    """Put a prop (radio, clipboard) in a hand: it follows the hand bone for the whole shot."""
    import bpy
    bn = _b(("Left" if hand == "L" else "Right") + "Hand")
    prop.parent = rig; prop.parent_type = "BONE"; prop.parent_bone = bn
    prop.location = V(offset) - V((0, rig.data.bones[bn].length, 0)); prop.rotation_euler = rot
