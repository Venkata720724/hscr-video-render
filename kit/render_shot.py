"""Render ONE shot of a video JSON in Blender (headless).
   blender -b -P render_shot.py -- --video videos/F5.json --shot 3 --out /content/drive/MyDrive/HSCR_videos/F5/shots --assets <assets dir> [--mode preview|final] [--stills 1,40]
Frames go to <out>/s<shot>/f_####.jpg; overlay data to <out>/s<shot>/overlay.json. Frames already rendered are skipped (resume)."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hscr_lib as H, sets as S, importlib
from hscr_lib import V

a = sys.argv[sys.argv.index("--") + 1:]
opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
video = json.load(open(opt("--video"))); k = int(opt("--shot")); shot = video["shots"][k]
base_out = opt("--out"); out = os.path.join(base_out, f"s{k:02d}")
sys.argv = [sys.argv[0], "--", "--out", out, "--assets", opt("--assets", "assets"), "--mode", opt("--mode", "preview")] + (["--stills", opt("--stills")] if opt("--stills") else []) + (["--cpu"] if "--cpu" in a else []) + (["--samples", opt("--samples")] if opt("--samples") else [])
secs = float(shot["secs"]) * float(video.get("time_scale", 1.0))
W_, H_ = (1080, 1920) if video.get("format") == "9:16" else (1920, 1080)
sc = H.setup(secs, fps=int(video.get("fps", 24)), res=(W_, H_))
Mt = H.M()

st = shot.get("set", "plant")
if st == "card":                                  # title/end card on a darkened still of another set: render that set, overlay darkens it
    st = shot.get("behind", "plant")
plant = video.get("plant", "generic"); H.STATE["plant"] = plant             # "generic" for COMMON videos, the package name (e.g. "nmp") for plant-specific ones
if st == "plant":
    importlib.import_module(f"plants.{plant}.world").build(Mt, shot.get("time", "day"))
elif st == "site_plot": S.build_site_plot(Mt, shot.get("time", "dawn"))
else: S.COMMON_SETS[st](Mt)

# ---------------------------------------------------------------- people
PEOPLE = []
import people_anim as PA
expanded = []
for p in shot.get("people", []):                     # a group file becomes several people standing side by side
    if p.get("char") in PA.GROUPS:
        for j, pr in enumerate(PA.GROUPS[p["char"]]):
            q = dict(p); q["char"] = pr; base = H.where(p["at"]); q["at"] = [base.x + (j - 1) * 0.9, base.y + (0.35 if j == 1 else 0), 0]; q["yaw"] = p.get("yaw", 0) + (j - 1) * 12
            expanded.append(q)
    else: expanded.append(p)
shot["people"] = expanded
for i, p in enumerate(shot.get("people", [])):
    import bpy
    pos = H.where(p["at"]); pos.z = 0.0
    act = p.get("action") or {}
    if act.get("turn_valve"):                          # stand at arm's length from the handwheel, facing it
        w = PA.find_wheel(H.where(act["turn_valve"]))
        if w:
            C = w[2]; d = V((pos.x - C.x, pos.y - C.y, 0)); d = d.normalized() if d.length > 1e-3 else V((0, 1, 0))
            pos = V((C.x, C.y, 0)) + d * (w[4] + 0.42); p["yaw"] = math.degrees(math.atan2(-d.y, -d.x)) + 90
            if not 0.75 < C.z < 1.5: print(f"[hscr] WARNING: handwheel at {C.z:.2f} m is out of comfortable reach")
    arm = H.character(p.get("char", "mechanic-rigged.fbx"), pos, p.get("yaw", 0), p.get("height", 1.75)); PEOPLE.append(arm)
    if p.get("walk_to"):                                   # path first, so the animation follows the way the person faces
        end = H.where(p["walk_to"]); end.z = pos.z
        arm.hide_viewport = True; bpy.context.view_layer.update()            # the person must not block their own path check
        route = H.walk_route(pos, end); arm.hide_viewport = False
        if route is None:
            print("[hscr] WARNING: no clear walking route; the person stands at the end point instead"); arm.location = end; p["anim"] = p.get("anim") if p.get("anim") != "Walking.fbx" else "Standing Idle.fbx"
        else:
            if len(route) > 2: print(f"[hscr] walking route goes round equipment ({len(route) - 2} corner(s))")
            H.walk(arm, route, 0, secs)
    if p.get("anim") or act: H.animate(arm, p.get("anim") or "Standing Idle.fbx", 1, sc.frame_end)
    if act.get("turn_valve") and "hscr_mpfb" in arm:
        PA.turn_valve(arm, H.where(act["turn_valve"]), act.get("t0", 0.6), act.get("t1", secs - 0.4), sc.render.fps, open_=act.get("open", True))
    import bpy; bpy.context.scene.frame_set(1)

# ---------------------------------------------------------------- camera preset (checked angles indoors): used as given
cam = shot["camera"]
if "preset" in cam:
    pr = S.PRESETS[cam["preset"]]
    H.camera_path([dict(t=0, pos=pr["pos"], look=pr["look"], lens=pr["lens"]), dict(t=secs, pos=pr["pos2"] if cam.get("move", True) else pr["pos"], look=pr["look"], lens=pr["lens"])])
    cam = None

# ---------------------------------------------------------------- camera: target tag + start/end positions in (azimuth deg, distance m, height m)
def campos(spec, tgt):
    az, dist, hgt = spec; t = H.where(tgt)
    return (t.x + dist * math.cos(math.radians(az)), t.y + dist * math.sin(math.radians(az)), hgt)
if cam:
    t0 = cam.get("target"); t1 = cam.get("target_end", t0)
    keys = [dict(t=0, pos=campos(cam["from"], t0), look=tuple(H.where(t0)), lens=cam.get("lens", 35)),
            dict(t=secs, pos=campos(cam.get("to", cam["from"]), t1), look=tuple(H.where(t1)), lens=cam.get("lens_end", cam.get("lens", 35)))]
    # keep every person in frame: if one would fall outside, aim between subject and people and/or move back (up to 2x)
    def inside_room(c):
        r = H.STATE.get("room")
        return r is None or (r[0] <= c[0] <= r[2] and r[1] <= c[1] <= r[3] and 0.3 <= c[2] <= r[4])
    MIN_PERSON = 2.2 if st in ("plant", "site_plot") else 1.6     # people closer than this to the lens look huge and cropped
    def in_frame(spec, tgt_v, pv, lens):
        az, d, h = spec; c = V((tgt_v.x + d * math.cos(math.radians(az)), tgt_v.y + d * math.sin(math.radians(az)), h))
        if not inside_room(c): return False
        a = (tgt_v - c); b = (pv - c); a.z = b.z = 0
        if b.length < MIN_PERSON: return False
        half = math.degrees(math.atan((18 if W_ > H_ else 10.1) / lens))
        return math.degrees(a.angle(b)) < half * 0.85
    def frame_people(spec, tgt, lens, pts):
        t = H.where(tgt)
        if not pts or all(in_frame(spec, t, q, lens) for q in pts): return spec, tgt
        mid = sum(pts, V((0, 0, 0))) / len(pts)
        for k in (1.0, 1.25, 1.5, 1.75, 2.0, 2.5):
            for mix in (0.0, 0.35, 0.5, 0.65, 0.8):
                t2 = t.lerp(V((mid.x, mid.y, t.z * 0.5 + 0.6)), mix); s2 = [spec[0], spec[1] * k, spec[2]]
                if all(in_frame(s2, t2, q, lens) for q in pts):
                    print(f"[hscr] camera re-aimed to keep people in frame (distance x{k}, aim {int(mix * 100)}% toward people)"); return s2, tuple(t2)
        print("[hscr] WARNING: could not fit every person in frame"); return spec, tgt
    P0 = [H.where(p["at"]) for p in shot.get("people", [])]; P1 = [H.where(p.get("walk_to", p["at"])) for p in shot.get("people", [])]
    for q in P0 + P1: q.z = 1.0
    cam["from"], t0 = frame_people(cam["from"], t0, cam.get("lens", 35), P0)
    cam["to"], t1 = frame_people(cam.get("to", cam["from"]), t1, cam.get("lens_end", cam.get("lens", 35)), P1)
    keys[0].update(pos=campos(cam["from"], t0), look=tuple(H.where(t0))); keys[1].update(pos=campos(cam["to"], t1), look=tuple(H.where(t1)))

    # a camera may not sit inside or behind equipment: if its line of sight is blocked, turn it round the target (±10° steps, up to ±90°),
    # then try a little higher, and report what was changed (the overlay keeps working because labels are projected afterwards)
    def person_blocks(t, c):
        """True if any person (any bone, at the start, middle or end of the shot) comes within 0.45 m of the line of sight."""
        import bpy
        sc_ = bpy.context.scene; seg = c - t; L2 = max(seg.length_squared, 1e-6); hit = False; cur = sc_.frame_current
        for fr in (1, sc_.frame_end // 2, sc_.frame_end):
            sc_.frame_set(fr)
            for arm in PEOPLE:
                pts = [arm.matrix_world @ b.head for b in arm.pose.bones] if arm.type == "ARMATURE" else [arm.matrix_world.translation + V((0, 0, z)) for z in (0.3, 0.9, 1.5)]
                for q in pts:
                    u = max(0.0, min(1.0, (q - t).dot(seg) / L2))
                    if u > 0.05 and (t + seg * u - q).length < 0.45: hit = True
        sc_.frame_set(cur); return hit

    def clear_spec(spec, tgt):
        import bpy; bpy.context.view_layer.update()
        az, dist, hgt = spec
        for dh in (0, 0.5, 1.0, 2.0):
            for da in (0, 10, -10, 20, -20, 30, -30, 45, -45, 60, -60, 75, -75, 90, -90):
                s2 = [az + da, dist, hgt + dh]
                if inside_room(campos(s2, tgt)) and H.clear_view(H.where(tgt), campos(s2, tgt)) and not person_blocks(H.where(tgt), V(campos(s2, tgt))) \
               and not H.foreground_blocked(campos(s2, tgt), H.where(tgt), cam.get("lens", 35)):
                    if da or dh: print(f"[hscr] camera moved for a clear view: azimuth {az} -> {az + da}, height {hgt} -> {hgt + dh}")
                    return s2
        print("[hscr] WARNING: no clear view found for camera", spec); return spec
    if cam.get("auto_clear", True):
        keys[0]["pos"] = campos(clear_spec(cam["from"], t0), t0); keys[1]["pos"] = campos(clear_spec(cam.get("to", cam["from"]), t1), t1)
    H.camera_path(keys)


# ---------------------------------------------------------------- moving parts: a gauge needle rising, a valve handwheel turning
for m in shot.get("moves", []):
    import bpy
    o = bpy.data.objects.get(m["object"])
    if not o: print("[hscr] no object for move:", m["object"]); continue
    fr0 = int(m.get("t0", 0) * sc.render.fps) + 1; fr1 = int(m.get("t1", secs) * sc.render.fps) + 1
    ax = "XYZ".index(m.get("axis", "Z")); base = o.rotation_euler[ax]
    o.keyframe_insert("rotation_euler", index=ax, frame=fr0); o.rotation_euler[ax] = base + math.radians(m.get("deg", 90)); o.keyframe_insert("rotation_euler", index=ax, frame=fr1)

# ---------------------------------------------------------------- overlay records
for lb in shot.get("labels", []):
    H.label(lb["text"], tuple(H.where(lb["at"])), lb.get("t0", 0.4), lb.get("t1", secs - 0.2), lb.get("side", "right"))
if shot.get("title"): H.title(shot["title"], 0, secs, shot.get("sub", ""))
H.bake_overlay()
with open(os.path.join(out, "shot.json"), "w") as f: json.dump(dict(shot=shot, secs=secs, card=shot.get("set") == "card"), f)
H.finish(f"s{k:02d}")
