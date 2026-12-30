"""validate.py: checks a video JSON before anything is rendered. python validate.py videos/common/F5.json [more.json ...]
Returns a list of problems in plain words (empty list = OK). produce.py runs it first and stops on any problem."""
import json, os, sys, re
KIT = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(KIT, "sets.py")).read(); PRESETS = eval(_src[_src.index("PRESETS = {") + 10:_src.index("}\n\nCOMMON_SETS") + 1])
TAGS = json.load(open(os.path.join(KIT, "tags.json")))
SETS = ["plant", "site_plot", "control_room", "office", "meeting_room", "test_bench", "card", "screenshot", "flat"]
RIGGED = {"construction-worker-rigged.fbx", "female-mechanic-rigged.fbx", "mechanic-rigged.fbx",
          "operator-male-ppe-rigged.fbx", "operator-female-ppe-rigged.fbx", "engineer-male-site-rigged.fbx", "engineer-male-office-rigged.fbx",
          "dcs-operator-female-rigged.fbx", "hse-officer-male-rigged.fbx", "lab-chemist-female-rigged.fbx",
          "operator-male-ppe", "operator-female-ppe", "engineer-male-site", "hse-officer-male", "engineer-male-office", "dcs-operator-female", "lab-chemist-female",
          "engineer-male-meeting", "hse-officer-meeting", "engineer-female-office"}
STATIC = {"nuclear_report_engineer.zip", "field_technician_with_tablet.zip", "orange_high-visibility_safety_gear.glb", "construction_worker_in_high_visibility.glb",
          "009-male-worker-welder-00.zip", "firefighter_in_turnout_gear.glb", "on-site_architect.glb", "young_scientist_in_a_white_lab_coat.glb",
          "blue_overalls_technician.zip", "surveyors-team.zip"}
ANIMS = {"Walking.fbx", "Standing Idle.fbx", "Pointing.fbx", "Talking.fbx", "Thinking.fbx", "Head Nod Yes.fbx", "Talking On A Cell Phone.fbx",
         "Picking Up.fbx", "Kneeling Idle.fbx", "Climbing Ladder.fbx", "Shaking Hands 2.fbx", "Sitting Idle.fbx", "Typing.fbx", "Sitting Talking.fbx"}   # seated clips need "sit": chair
OUTDOOR_OK = {"construction-worker-rigged.fbx", "nuclear_report_engineer.zip", "field_technician_with_tablet.zip", "orange_high-visibility_safety_gear.glb",
              "construction_worker_in_high_visibility.glb", "firefighter_in_turnout_gear.glb", "surveyors-team.zip",
              "operator-male-ppe", "operator-female-ppe", "engineer-male-site", "hse-officer-male"}   # PPE in the plant

def tags_for(video, st):
    return TAGS.get("plant:" + video.get("plant", "generic"), {}) if st == "plant" else TAGS.get(st, {})

import math
def pos_of(t, names):
    if isinstance(t, list): return t
    base, _, off = t.partition("+"); p = list(names[base]); o = [float(x) for x in off.split(",")] if off else [0, 0, 0]
    return [p[0] + o[0], p[1] + o[1], p[2] + o[2]]

def in_frame(cam_spec, target, person, lens, vertical):
    """True if the person (at chest height) is inside the frame at this camera position, with a small margin."""
    az, d, h = cam_spec; cx, cy = target[0] + d * math.cos(math.radians(az)), target[1] + d * math.sin(math.radians(az))
    v1 = (target[0] - cx, target[1] - cy); v2 = (person[0] - cx, person[1] - cy)
    if math.hypot(*v2) < 0.6: return False
    ang = abs(math.degrees(math.atan2(v1[0] * v2[1] - v1[1] * v2[0], v1[0] * v2[0] + v1[1] * v2[1])))
    half = math.degrees(math.atan((18 if not vertical else 10.1) / lens))     # 36 mm sensor width; 9:16 frames are narrower
    return ang < half * 0.85

def ok_tag(t, names):
    if isinstance(t, list): return len(t) == 3
    return isinstance(t, str) and t.split("+")[0] in names

NOTES = []
def check(v):
    E = []; NOTES.clear()
    synced = any(s.get("say") for s in v.get("shots", []))
    if synced: v = dict(v, narration=" ".join(s.get("say", "") for s in v["shots"]))
    for k in ("id", "scope", "plant", "title", "narration", "shots"):
        if k not in v: E.append(f"missing key '{k}'")
    if E: return E
    if v["scope"] not in ("common", "plant"): E.append("scope must be 'common' or 'plant'")
    if v["scope"] == "common" and v["plant"] != "generic": E.append("a common video must use plant 'generic' (it is reused by every plant package)")
    if v["scope"] == "plant" and v["plant"] == "generic": E.append("a plant-specific video must name its plant package, e.g. 'nmp'")
    if "plant:" + v["plant"] not in TAGS: E.append(f"unknown plant '{v['plant']}'; known: " + ", ".join(k[6:] for k in TAGS if k.startswith("plant:")))
    words = len(" ".join(v["narration"]) .split()) if isinstance(v["narration"], list) else len(v["narration"].split())
    total = sum(float(s.get("secs", 0)) for s in v["shots"]); need = words / 140 * 60 + 1.5
    if not synced and not 0.6 <= need / max(total, 0.1) <= 1.8: E.append(f"shots add up to {total:.0f} s but the narration needs about {need:.0f} s: change the shot seconds")
    for i, s in enumerate(v["shots"]):
        w = f"shot {i}"; st = s.get("set")
        if st not in SETS: E.append(f"{w}: set '{st}' is not one of {SETS}"); continue
        if not 1.5 <= float(s.get("secs", 0)) <= 15: E.append(f"{w}: secs must be 1.5 to 15")
        if st == "flat":                                 # 2D shot: course screens, documents, reused clips (flat.py)
            if not s.get("layers"): E.append(f"{w}: a flat shot needs layers")
            for L in s.get("layers", []):
                if "img" in L and not any(os.path.exists(os.path.join(b, L["img"])) for b in (os.path.join(KIT, "assets_kit"), KIT)): E.append(f"{w}: image '{L['img']}' not found")
                if "clip" in L and not re.fullmatch(r"[A-Za-z0-9]+/s\d\d", L["clip"]): E.append(f"{w}: clip must be like 'F5/s03'")
            if s.get("chip") and len(s["chip"].split()) > 5: E.append(f"{w}: chip '{s['chip']}' has more than 5 words")
            continue
        if st == "screenshot":
            img = s.get("image", "")
            if not os.path.exists(os.path.join(KIT, "assets_kit", img.replace("screens/", "screens/generic/", 1))): E.append(f"{w}: screenshot image '{img}' not found")
            for lb in s.get("labels", []):
                if not str(lb.get("at", "")).startswith("page:"): E.append(f"{w}: screenshot labels need at 'page:u,v'")
                if len(lb.get("text", "").split()) > 4: E.append(f"{w}: label '{lb.get('text')}' has more than 4 words")
            continue
        real = s.get("behind", "plant") if st == "card" else st; names = tags_for(dict(v, plant=s.get("plant", v["plant"])), real)
        c = s.get("camera")
        if not c: E.append(f"{w}: camera missing"); continue
        if real not in ("plant",) and "preset" not in c and "target" not in c: E.append(f"{w}: indoor and site-plot shots must use a camera preset: {sorted(k for k, p in PRESETS.items() if p['set'] == real)}"); continue
        if "preset" in c:
            pr = PRESETS.get(c["preset"])
            if not pr or pr["set"] != real: E.append(f"{w}: preset '{c['preset']}' is not a preset of set '{real}': use one of {sorted(k for k, p in PRESETS.items() if p['set'] == real)}"); continue
            standing = [p for p in s.get("people", []) if not p.get("sit")]
            if len(standing) > len(pr["spots"]): E.append(f"{w}: preset '{c['preset']}' has room for {len(pr['spots'])} standing people")
            for p in standing:
                if p.get("at") not in pr["spots"]: E.append(f"{w}: with preset '{c['preset']}' people stand only on {list(pr['spots'])}")
                if p.get("walk_to"): E.append(f"{w}: no walking in preset shots")
            for p in s.get("people", []):
                ch = p.get("char")
                if str(ch).startswith("mx:"): continue
                if ch not in RIGGED | STATIC: E.append(f"{w}: character '{ch}' is not in the list")
                if p.get("anim") and p["anim"] not in ANIMS: E.append(f"{w}: animation '{p['anim']}' is not allowed")
            for lb in s.get("labels", []):
                if len(lb.get("text", "").split()) > 4: E.append(f"{w}: label '{lb.get('text')}' has more than 4 words")
                if not ok_tag(lb.get("at"), names): E.append(f"{w}: label anchor '{lb.get('at')}' is not a tag of set '{real}'")
            continue
        for key in ("target", "target_end"):
            if key in c and not ok_tag(c[key], names): E.append(f"{w}: camera {key} '{c[key]}' is not a tag of set '{real}'" + (f" (plant {v['plant']})" if real == "plant" else ""))
        if c.get("auto"):                               # searched camera (Mixamo people): needs a person to search round
            if not s.get("people"): E.append(f"{w}: camera 'auto' needs a person in the shot")
        elif "target" not in c: E.append(f"{w}: camera target missing")
        for key in ("from", "to"):
            if key in c:
                if not (isinstance(c[key], list) and len(c[key]) == 3): E.append(f"{w}: camera {key} must be [azimuth_deg, distance_m, height_m]")
                elif not (0.4 <= c[key][1] <= 250 and 0.3 <= c[key][2] <= 120): E.append(f"{w}: camera {key} distance/height out of range")
                elif real != "plant" and real != "site_plot" and c[key][2] > 2.9: E.append(f"{w}: camera height above the ceiling of an indoor set")
        if "from" not in c and not c.get("auto"): E.append(f"{w}: camera from missing")
        if real == "plant" and ok_tag(c.get("target"), names):            # deck-mounted equipment must not be filmed from under the deck
            for key, tk in (("from", "target"), ("to", "target_end")):
                tg = c.get(tk, c["target"])
                if key in c and isinstance(c[key], list) and len(c[key]) == 3 and ok_tag(tg, names):
                    z = pos_of(tg, names)[2]; base = tg.split("+")[0] if isinstance(tg, str) else ""
                    if 4.0 < z < 14.0 and not base.startswith(("C-", "rack", "coating", "building", "site")) and c[key][2] < z - 1.0:
                        E.append(f"{w}: camera {key} is {c[key][2]} m high but '{tg}' is on a deck at {z:.1f} m: the deck above blocks the view. Raise the camera to at least {z - 1:.0f} m")
        for lb in s.get("labels", []):
            if len(lb.get("text", "").split()) > 4: E.append(f"{w}: label '{lb.get('text')}' has more than 4 words")
            if not ok_tag(lb.get("at"), names): E.append(f"{w}: label anchor '{lb.get('at')}' is not a tag of set '{real}'")
            if lb.get("t1", 99) - lb.get("t0", 0) < 2: E.append(f"{w}: label '{lb.get('text')}' must stay at least 2 s")
        if len([p for p in s.get("people", []) if not p.get("sit")]) > 2: E.append(f"{w}: at most 2 standing people per shot")
        for p in s.get("people", []):
            ch = p.get("char")
            if str(ch).startswith("mx:"):              # Mixamo's own characters (mixamo_people.PRESETS), native clips
                if real == "plant" and "operator" not in ch: E.append(f"{w}: '{ch}' has no PPE outfit: not allowed in the plant")
                for ak in ("reach", "turn_valve", "check_valve", "look_at"):
                    av = (p.get("action") or {}).get(ak)
                    if av and not ok_tag(av, names): E.append(f"{w}: action {ak} '{av}' is not a tag of set '{real}'")
                if not ok_tag(p.get("at"), names): E.append(f"{w}: person position '{p.get('at')}' is not a tag of set '{real}'")
                continue
            if ch not in RIGGED | STATIC: E.append(f"{w}: character '{ch}' is not in the list")
            elif ch in STATIC and (p.get("anim") or p.get("walk_to")): E.append(f"{w}: '{ch}' cannot move: remove anim and walk_to")
            if p.get("anim") and p["anim"] not in ANIMS: E.append(f"{w}: animation '{p['anim']}' is not allowed: {sorted(ANIMS)}")
            if p.get("anim") in ("Sitting Idle.fbx", "Typing.fbx", "Sitting Talking.fbx") and not p.get("sit"): E.append(f"{w}: a seated clip needs 'sit': a chair")
            for ak in ("press", "reach", "stand", "turn_valve"):
                av = (p.get("action") or {}).get(ak)
                if av and not ok_tag(av, names): E.append(f"{w}: action {ak} '{av}' is not a tag of set '{real}'")
            if p.get("walk_to") and p.get("anim") != "Walking.fbx": E.append(f"{w}: walk_to needs anim 'Walking.fbx'")
            if real == "plant" and ch not in OUTDOOR_OK: E.append(f"{w}: '{ch}' has no hard hat: not allowed in the plant (PPE)")
            if not ok_tag(p.get("at"), names): E.append(f"{w}: person position '{p.get('at')}' is not a tag of set '{real}'"); continue
            if ok_tag(c.get("target"), names) and "from" in c and isinstance(c["from"], list) and len(c["from"]) == 3:
                tp = pos_of(c["target"], names); pp = pos_of(p["at"], names); pp = [pp[0], pp[1], 1.0]
                vert = v.get("format") == "9:16"
                if not in_frame(c["from"], tp, pp, c.get("lens", 35), vert) and not (p.get("walk_to") and in_frame(c.get("to", c["from"]), pos_of(c.get("target_end", c["target"]), names), [*pos_of(p["walk_to"], names)[:2], 1.0], c.get("lens_end", c.get("lens", 35)), vert)):
                    NOTES.append(f"{w}: person at '{p['at']}' is outside this camera view; the engine will re-aim or move the camera back to include them (aim between person and subject yourself for best framing)")
            if p.get("walk_to") and not ok_tag(p["walk_to"], names): E.append(f"{w}: walk_to '{p['walk_to']}' is not a tag")
        if v["scope"] == "common":
            for lb in s.get("labels", []):
                if re.search(r"\b(NMP|C-10\d|E-1\d\d|P-10\d|V-10\d|TK-10\d)\b", lb.get("text", "")): E.append(f"{w}: common video label '{lb['text']}' names plant-specific equipment")
    if v["scope"] == "common" and re.search(r"\bNMP\b|C-10\d|P-10\d", " ".join(v["narration"]) if isinstance(v["narration"], list) else v["narration"]):
        E.append("common video narration names NMP or NMP equipment: keep common videos plant-neutral")
    return E

if __name__ == "__main__":
    bad = 0
    for f in sys.argv[1:]:
        e = check(json.load(open(f))); bad += bool(e)
        print(("OK   " if not e else "FAIL ") + f + "".join("\n     - " + x for x in e) + "".join("\n     note: " + x for x in NOTES))
    sys.exit(1 if bad else 0)
