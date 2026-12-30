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
plant = shot.get("plant", video.get("plant", "generic")); H.STATE["plant"] = plant             # "generic" for COMMON videos, the package name (e.g. "nmp") for plant-specific ones
if st == "plant":
    importlib.import_module(f"plants.{plant}.world").build(Mt, shot.get("time", "day"))
elif st == "site_plot": S.build_site_plot(Mt, shot.get("time", "dawn"))
elif st == "screenshot":
    from PIL import Image as _I
    _p = H.find_asset(shot["image"].replace("screens/", "screens/generic/", 1)) or ""
    _asp = (lambda im: im.width / im.height)(_I.open(_p)) if _p else 1.6
    S.build_screenshot(Mt, shot["image"], _asp)
else: S.COMMON_SETS[st](Mt)

# ---------------------------------------------------------------- people
PEOPLE = []
import people_anim as PA
expanded = []
for p in shot.get("people", []):                     # a group file becomes several people standing side by side
    if p.get("char") in PA.GROUPS:
        for j, pr in enumerate(PA.GROUPS[p["char"]]):
            q = dict(p); q["char"] = pr; base = H.where(p["at"]); q["at"] = [base.x + (j - 1) * 0.9, base.y + (0.35 if j == 1 else 0), 0]; q["yaw"] = p.get("yaw", 0) + (j - 1) * 12
            q.setdefault("anim", ("Pointing.fbx", "Thinking.fbx", "Standing Idle.fbx")[j % 3])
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
            pos = V((C.x, C.y, 0)) + d * (w[4] + float(act.get("standoff", 0.42))); p["yaw"] = math.degrees(math.atan2(-d.y, -d.x)) + 90
            if not 0.75 < C.z < 1.5: print(f"[hscr] WARNING: handwheel at {C.z:.2f} m is out of comfortable reach")
    def _face(target, stand):
        f_ = V(target) - V(stand); f_.z = 0; return math.degrees(math.atan2(f_.y, f_.x)) + 90
    if act.get("press") and (act["press"] + "_stand") in H.TAGS:             # stand in front of the push-button station, facing it
        pos = H.where(act["press"] + "_stand"); pos.z = 0.0; p["yaw"] = _face(H.where(act["press"]), pos)
    if act.get("stand"):                                                        # any action: stand at this point, facing the action's target
        pos = H.where(act["stand"]); pos.z = 0.0
        tgt_ = act.get("reach") or act.get("look_at")
        if tgt_: p["yaw"] = _face(H.where(tgt_), pos)
    if p.get("sit"):                                                            # seated on a chair: {"sit": "ch1"} (chair seat centre, facing its desk)
        seat = bpy.data.objects.get(p["sit"] + "_seat"); back = bpy.data.objects.get(p["sit"] + "_back")
        if seat and back:
            f_ = seat.location - back.location; f_.z = 0; f_.normalize()
            pos = V((seat.location.x, seat.location.y, 0)) - f_ * p.get("sit_back", 0.08); p["yaw"] = math.degrees(math.atan2(f_.y, f_.x)) + 90
    NATIVE = str(p.get("char", "")).startswith("mx:")
    if NATIVE:                                         # Mixamo's own character, native clips, stand point and facing measured (mx_lib)
        import mx_lib as MXL
        preset = p["char"][3:]; arm = MXL.load_person(preset, sc); PEOPLE.append(arm)
        if act.get("turn_valve") or act.get("check_valve"):
            w = PA.find_wheel(H.where(act.get("turn_valve") or act["check_valve"])); stand, face = MXL.stand_for_wheel(w[2], w[4], w[1].rsplit("_", 1)[0], 3.0 if p.get("walk_from") else 0, axis=w[3]); print(f"[mx] handwheel at {w[2].z:.2f} m, stem {'vertical' if abs(w[3].z) > 0.7 else 'horizontal'}")
        else:
            stand = pos; y_ = math.radians(p.get("yaw", 0)); face = V((math.sin(y_), -math.cos(y_), 0))
            if act.get("look_at") or act.get("reach") or act.get("press"):
                t_ = H.where(act.get("look_at") or act.get("reach") or act.get("press")); f_ = V((t_.x - stand.x, t_.y - stand.y, 0))
                if f_.length > 1e-3: face = f_.normalized()
        if p.get("walk_from"): p["walk_from"] = list(H.where(p["walk_from"]))[:2]
        MXL.plan(arm, preset, p, secs, sc.render.fps, stand, face)
        p["_stand"] = list(stand); p["_face"] = list(face)
    else:
        arm = H.character(p.get("char", "mechanic-rigged.fbx"), pos, p.get("yaw", 0), p.get("height", 1.75)); PEOPLE.append(arm)
    if NATIVE: pass
    elif p.get("walk_to"):                                   # path first, so the animation follows the way the person faces
        end = H.where(p["walk_to"]); end.z = pos.z
        arm.hide_viewport = True; bpy.context.view_layer.update()            # the person must not block their own path check
        route = H.walk_route(pos, end); arm.hide_viewport = False
        if route is None:
            print("[hscr] WARNING: no clear walking route; the person stands at the end point instead"); arm.location = end; p["anim"] = p.get("anim") if p.get("anim") != "Walking.fbx" else "Standing Idle.fbx"
        else:
            if len(route) > 2: print(f"[hscr] walking route goes round equipment ({len(route) - 2} corner(s))")
            H.walk(arm, route, 0, secs)
    if not NATIVE and (p.get("anim") or act or "hscr_mpfb" in arm): H.animate(arm, p.get("anim") or "Standing Idle.fbx", 1, sc.frame_end)   # a person never stands in a T-pose
    if "hscr_mpfb" in arm and not NATIVE and not p.get("sit") and not p.get("walk_to") and "Kneel" in (p.get("anim") or ""):      # kneeling: knee and toes rest on the floor
        dg = bpy.context.evaluated_depsgraph_get(); low = 9.0
        parts = [o for o in bpy.data.objects if o.parent == arm and o.type == "MESH"]
        for fr in range(1, sc.frame_end + 1, max(1, sc.frame_end // 8)):
            sc.frame_set(fr); dg.update()
            for o in parts:
                ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world
                if len(me.vertices): low = min(low, min((mw @ v.co).z for v in me.vertices))
                ev.to_mesh_clear()
        if low < 9:
            arm.location.z += (pos.z - low) + 0.002; print(f"[hscr] {p.get('char')}: kneeling set on the floor ({(pos.z - low) * 1000:+.0f} mm)")
    if "hscr_mpfb" in arm and not p.get("sit") and not p.get("walk_to") and "Kneel" not in (p.get("anim") or ""):   # boots never sink into the floor
        dg = bpy.context.evaluated_depsgraph_get(); low = 9.0
        boots = [o for o in bpy.data.objects if o.parent == arm and o.name.startswith("boot")]
        for fr in range(1, sc.frame_end + 1, max(1, sc.frame_end // 12)):
            sc.frame_set(fr); dg.update()
            for o in boots:
                ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world
                low = min(low, min((mw @ v.co).z for v in me.vertices)); ev.to_mesh_clear()
        if low < 9 and low < pos.z - 0.003:
            arm.location.z += (pos.z - low) + 0.002; print(f"[hscr] {p.get('char')}: lifted {(pos.z - low) * 1000:.0f} mm so the boots stand on the floor")
    if p.get("sit") and "hscr_mpfb" in arm:                    # seat the hips on the chair: hip joint about 9 cm above the seat top
        seat = bpy.data.objects.get(p["sit"] + "_seat")
        if seat:
            sc.frame_set(1); bpy.context.view_layer.update()
            hz = (arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head).z; top = seat.matrix_world.translation.z + 0.04
            dz = (top + 0.145) - hz
            if abs(dz) > 0.01:
                arm.location.z += dz; print(f"[hscr] seated {p.get('char')}: hips moved {dz * 100:+.0f} cm onto the seat")
    if act.get("turn_valve") and "hscr_mpfb" in arm:
        if NATIVE: sc.frame_set(int(act.get("t0", 0.6) * sc.render.fps)); bpy.context.view_layer.update()
        PA.turn_valve(arm, H.where(act["turn_valve"]), act.get("t0", 0.6), act.get("t1", secs - 0.4), sc.render.fps, open_=act.get("open", True))
    if "hscr_mpfb" in arm:
        fps_ = sc.render.fps
        if act.get("press"):                                 # press a push-button (START) once, mid-way through t0..t1
            PA.reach(arm, H.where(act["press"]) + V((0, 0, 0)), act.get("t0", 0.8), act.get("t1", min(secs - 0.3, 3.2)), fps_, "R", push=0.025)
        if act.get("check_valve"):                           # both hands on the rim, a firm try in the closing direction: it does not move (shut)
            sc.frame_set(int(act.get("t0", 0.6) * fps_)); bpy.context.view_layer.update()
            PA.turn_valve(arm, H.where(act["check_valve"]), act.get("t0", 0.6), act.get("t1", secs - 0.4), fps_, strokes=1, open_=False, turn=False)
        if act.get("reach"):                                 # one hand to a point (a vent lever, a gauge), held, then back
            PA.reach(arm, H.where(act["reach"]), act.get("t0", 0.6), act.get("t1", secs - 0.4), fps_, act.get("hand", "R"))
        if act.get("hold"):                                  # radio at the ear (with Talking On A Cell Phone) or a clipboard read at chest height
            kind = act["hold"]
            if kind == "radio" and NATIVE:                   # the character's own phone/radio clip: hand at the ear as authored
                PA.hold(arm, H.radio_prop(f"p{i}", Mt), "R", (0.0, 0.05, 0.03), (math.radians(90), 0, 0))
            elif kind == "radio":                              # radio raised to the right ear, held there while speaking
                PA.hold(arm, H.radio_prop(f"p{i}", Mt), "R", (0.0, 0.05, 0.03), (math.radians(90), 0, 0))
                Wm = arm.matrix_world; head_ = Wm @ arm.data.bones["mixamorig:Head"].head_local
                right_ = (Wm.to_3x3() @ V((-1, 0, 0))).normalized(); fwd_ = (Wm.to_3x3() @ V((0, -1, 0))).normalized()
                PA.reach(arm, head_ + right_ * 0.11 + fwd_ * 0.06 - V((0, 0, 0.02)), act.get("t0", 0.3), secs + 1, fps_, "R", ease=0.6)
            elif kind == "calibrator":                      # loop calibrator held in the left hand at chest height, read while the right hand works
                cal = H.calibrator_prop(f"p{i}", Mt); PA.hold(arm, cal, "L", (0.02, 0.08, 0.0), (0, 0, math.radians(90)))
                fwd_ = arm.matrix_world.to_3x3() @ V((0, -1, 0)); chest = arm.matrix_world.translation + V((0, 0, 1.15)) + fwd_ * 0.3
                PA.reach(arm, chest + (arm.matrix_world.to_3x3() @ V((0.1, 0, 0))), 0.0, secs + 1, fps_, "L", ease=0.01)
            elif kind == "clipboard":
                cb = H.clipboard_prop(f"p{i}", Mt, act.get("sheet", "checklist")); PA.hold(arm, cb, "L", (0.02, 0.1, 0.0), (0, 0, math.radians(90)))
                fwd_ = arm.matrix_world.to_3x3() @ V((0, -1, 0)); chest = arm.matrix_world.translation + V((0, 0, 1.12)) + fwd_ * 0.32
                PA.reach(arm, chest + (arm.matrix_world.to_3x3() @ V((0.08, 0, 0))), 0.0, secs + 1, fps_, "L", ease=0.01)
    import bpy; bpy.context.scene.frame_set(1)

# ---------------------------------------------------------------- camera preset (checked angles indoors): used as given
cam = shot.get("camera", {})
if st == "screenshot":
    w_, h_ = H.STATE["screenshot"]; lens = 50.0; fw = 36.0                     # sensor width 36 mm
    def at(u, v, fill):                                                         # camera that shows `fill` of the page width centred on (u, v)
        x = (u - 0.5) * w_; z = (0.5 - v) * h_; d = lens / fw * w_ * fill
        hw = w_ * fill / 2; hh = hw * H_ / W_                                   # keep the view inside the page
        x = max(-w_ / 2 + hw, min(w_ / 2 - hw, x)); z = max(-h_ / 2 + hh, min(h_ / 2 - hh, z)) if hh < h_ / 2 else 0.0
        return dict(pos=(x, -d, z), look=(x, 0, z), lens=lens)
    f0 = cam.get("focus", [0.5, 0.5]); f1 = cam.get("focus_end", f0)
    z0 = cam.get("fill", min(1.0, (h_ * W_ / H_) / w_)); z1 = cam.get("fill_end", z0 * 0.9)
    H.camera_path([dict(t=0, **at(f0[0], f0[1], z0)), dict(t=secs, **at(f1[0], f1[1], z1))]); cam = None
    import bpy; bpy.context.scene.camera.data.sensor_fit = "HORIZONTAL"      # 36 mm across the frame width, also in 9:16
elif "preset" in cam:
    pr = S.PRESETS[cam["preset"]]
    H.camera_path([dict(t=0, pos=pr["pos"], look=pr["look"], lens=pr["lens"]), dict(t=secs, pos=pr["pos2"] if cam.get("move", True) else pr["pos"], look=pr["look"], lens=pr["lens"])])
    cam = None

# ---------------------------------------------------------------- camera "auto": searched round a person (Mixamo people), never guessed
if cam and cam.get("auto"):
    import mx_lib as MXL
    pp = shot["people"][cam.get("person", 0)]; stand, face = V(pp["_stand"]), V(pp["_face"])
    must = [H.where(t_) for t_ in cam.get("must", [])]
    if (pp.get("action") or {}).get("turn_valve"):
        w_ = PA.find_wheel(H.where(pp["action"]["turn_valve"])); Cw = w_[2]
        must += [Cw + (stand - Cw).normalized() * w_[4] + V((0, 0, 0.04))]
    rig_ = PEOPLE[cam.get("person", 0)]; sc.frame_set(int(secs * sc.render.fps * 0.6)); bpy.context.view_layer.update()
    body_pts = [rig_.matrix_world @ b.head for b in rig_.pose.bones if any(k in b.name for k in ("Head", "Spine2", "Hips", "Hand", "ForeArm", "Leg", "Foot")) and "Top" not in b.name and "Thumb" not in b.name and "Index" not in b.name and "Middle" not in b.name and "Ring" not in b.name and "Pinky" not in b.name]
    c0 = MXL.find_camera(stand, face, must, body_pts=body_pts, want_rel=cam.get("rel", 50), want_dist=cam.get("dist", 2.3), hgts=tuple(cam.get("heights", (1.4, 1.55, 1.7))))
    look = H.where(cam["look"]) if cam.get("look") else stand + face * 0.25 + V((0, 0, cam.get("look_z", 1.15)))
    if cam.get("look_mix"):                    # aim between the person and the thing they work on, so both are in frame
        t_, k_ = cam["look_mix"]; look = look.lerp(H.where(t_), k_)
    keys = []
    if pp.get("walk_from"):
        keys.append(dict(t=0, pos=tuple(c0 + V((0, 0, 0.05))), look=tuple(V(pp["walk_from"]).to_3d() * 0.5 + stand * 0.5 + V((0, 0, 1.2))), lens=cam.get("lens", 30)))
        keys.append(dict(t=min(secs * 0.45, 4.0), pos=tuple(c0), look=tuple(look), lens=cam.get("lens_end", 34)))
    else:
        keys.append(dict(t=0, pos=tuple(c0), look=tuple(look), lens=cam.get("lens", 34)))
    keys.append(dict(t=secs, pos=tuple(c0 + (look - c0).normalized() * cam.get("push", 0.15)), look=tuple(look), lens=cam.get("lens_end", cam.get("lens", 34)) + 1))
    H.camera_path(keys); cam = None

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
    o.rotation_euler[ax] = base + math.radians(m.get("from_deg", 0)); o.keyframe_insert("rotation_euler", index=ax, frame=1)
    o.keyframe_insert("rotation_euler", index=ax, frame=fr0); o.rotation_euler[ax] = base + math.radians(m.get("deg", 90)); o.keyframe_insert("rotation_euler", index=ax, frame=fr1)

# ---------------------------------------------------------------- screens that change during the shot: {"mon00_screen": [[0, "screens/a.png"], [6.5, "screens/b.png"]]}
for oname, seq in shot.get("screens", {}).items():
    import bpy
    o = bpy.data.objects.get(oname)
    if not o or not o.active_material: print("[hscr] no screen object:", oname); continue
    nt = o.active_material.node_tree; b = nt.nodes["Principled BSDF"]
    cur = None
    for i, (t, img) in enumerate(seq):
        p = H.find_asset(img.replace("screens/", f"screens/{plant}/", 1)) or H.find_asset(img.replace("screens/", "screens/generic/", 1))
        if not p: print("[hscr] missing screen image:", img); continue
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(p)
        if cur is None: cur = tx.outputs["Color"]; continue
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        nt.links.new(cur, mx.inputs[6]); nt.links.new(tx.outputs["Color"], mx.inputs[7])
        fr = int(t * sc.render.fps) + 1; f = mx.inputs[0]
        f.default_value = 0.0; f.keyframe_insert("default_value", frame=fr - 1); f.default_value = 1.0; f.keyframe_insert("default_value", frame=fr)
        cur = mx.outputs[2]
    if cur is not None:
        for l in [l for l in nt.links if l.to_socket == b.inputs["Emission Color"]]: nt.links.remove(l)
        nt.links.new(cur, b.inputs["Emission Color"])
    ad = o.active_material.node_tree.animation_data
    if ad and ad.action:
        fcs = list(getattr(ad.action, "fcurves", []) or [])
        for ly in getattr(ad.action, "layers", []):
            for stp in ly.strips:
                for cb in stp.channelbags: fcs += list(cb.fcurves)
        for fc in fcs:
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"

# ---------------------------------------------------------------- lamps that light ({"P-1A_pbs_lampmat": 4.2}) and liquid streams shown between two times
for mname, t_on in shot.get("lamps", {}).items():
    import bpy
    m_ = bpy.data.materials.get(mname)
    if not m_: print("[hscr] no lamp material:", mname); continue
    b_ = m_.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; fr = int(t_on * sc.render.fps) + 1
    b_.default_value = 0.0; b_.keyframe_insert("default_value", frame=max(1, fr - 1)); b_.default_value = 25.0; b_.keyframe_insert("default_value", frame=fr)
for oname, (ta, tb) in shot.get("streams", {}).items():
    import bpy
    o_ = bpy.data.objects.get(oname)
    if not o_: print("[hscr] no stream object:", oname); continue
    for fr, hid in ((1, True), (int(ta * sc.render.fps) + 1, False), (int(tb * sc.render.fps) + 1, True)):
        o_.hide_render = hid; o_.keyframe_insert("hide_render", frame=fr); o_.hide_viewport = hid; o_.keyframe_insert("hide_viewport", frame=fr)
for oname in shot.get("hide_streams_default", ["_vd_stream"]):     # every other vent stream stays hidden
    import bpy
    for o_ in bpy.data.objects:
        if o_.name.endswith(oname) and o_.name not in shot.get("streams", {}): o_.hide_render = True; o_.hide_viewport = True

# ---------------------------------------------------------------- overlay records
def _lab_at(a_):
    if isinstance(a_, str) and a_.startswith("page:"):                       # a point on a screenshot page, (u, v) from the top-left
        u, v = [float(x) for x in a_[5:].split(",")]; w_, h_ = H.STATE["screenshot"]; return ((u - 0.5) * w_, 0.0, (0.5 - v) * h_)
    return tuple(H.where(a_))
for lb in shot.get("labels", []):
    H.label(lb["text"], _lab_at(lb["at"]), lb.get("t0", 0.4), lb.get("t1", secs - 0.2), lb.get("side", "right"))
if shot.get("title"): H.title(shot["title"], 0, secs, shot.get("sub", ""))
H.bake_overlay()
with open(os.path.join(out, "shot.json"), "w") as f: json.dump(dict(shot=shot, secs=secs, card=shot.get("set") == "card"), f)

# ---------------------------------------------------------------- clash check: nothing may pass through anything (static, people, camera)
if os.environ.get("HSCR_CLASH", "1") == "1":
    import bpy, clash as CL
    os.makedirs(out, exist_ok=True)
    people_parts = {o.name for r_ in PEOPLE for o in bpy.data.objects if o.parent == r_}
    env = [b for b in CL.bodies() if b.name not in people_parts and not b.name.startswith(("ik_", "rot_", "pole_"))]
    frames = list(range(1, sc.frame_end + 1, max(1, sc.render.fps // 4))) + [sc.frame_end]
    contact = {b.name for b in env if "_hw" in b.name}            # hands may hold handwheels
    contact |= {b.name for b in env if any(w in b.name for w in ("_pbs", "_radio", "_clip"))}
    rep = dict(static=CL.static_clashes(env), people=CL.dedupe(CL.moving_clashes(PEOPLE, env, frames, contact=contact), ("person", "object")),
               camera=CL.dedupe(CL.camera_clashes(sc.camera, env, frames), ("object",)))
    json.dump(rep, open(os.path.join(out, "clash.json"), "w"), indent=1)
    n = sum(len(v) for v in rep.values())
    print(f"[hscr] clash check: {len(rep['static'])} static, {len(rep['people'])} people, {len(rep['camera'])} camera")
    for kind, items in rep.items():
        for it in items[:10]: print(f"[hscr]   {kind}: {it}")
    sc.frame_set(1)
    if n and os.environ.get("HSCR_CLASH_STRICT", "1") == "1":
        print("[hscr] CLASH: not rendering this shot until the clashes are fixed"); sys.exit(3)
H.finish(f"s{k:02d}")
