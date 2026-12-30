"""Native Mixamo animation for HSCR people built by mixamo_people.py: clips downloaded on the SAME character are copied bone
for bone (no retargeting), with their own root motion, so feet stay planted exactly as Mixamo authored them.

bake(rig, segments, fps) plays clips one after another on the rig:
    segments = [dict(clip="Walking.fbx", frames=90, loop=True, at=(x, y), yaw=deg), dict(clip="Stop Walking.fbx", frames=40), ...]
  * the first segment starts with the hips over `at`, facing `yaw` (0 = facing -Y)
  * every next segment continues from where the previous one left the hips (root motion carried over), same facing unless
    it gives its own `yaw` (then the turn is done by the clip, e.g. Left Turn / Right Turn)
  * a looping clip (walking) advances by its own stride each cycle
  * 8-frame blend between clips
Returns the hips floor point and facing at the end, so a stand point can be checked against the plan."""
import bpy, math, mathutils, os, re
V = mathutils.Vector; Q = mathutils.Quaternion; Mx = mathutils.Matrix
_CACHE = {}


def clip_dir(rig):
    import hscr_lib as H
    name = rig.get("hscr_native", "")
    folder = {"remy": "Remy", "megan": "Megan"}.get(name.split("-")[0], name)
    return folder


def load(path):
    """Clip data (per-frame bone rotations + hips position). A baked copy <clip>.mxclip.json beside the clip is used when present,
    so render machines need only these small files, not the character FBX downloads."""
    if path in _CACHE: return _CACHE[path]
    import json
    jp = path[:-4] + ".mxclip.json" if path.lower().endswith(".fbx") else path
    if os.path.exists(jp) and not os.path.exists(path) or (os.path.exists(jp) and os.environ.get("MX_PREFER_JSON", "1") == "1"):
        J = json.load(open(jp))
        frames = {int(f): ({b: Q(q) for b, q in r.items()}, V(h)) for f, (r, h) in J["frames"].items()}
        data = dict(f0=J["f0"], f1=J["f1"], frames=frames, rest_h=J["rest_h"], hips="mixamorig:Hips"); _CACHE[path] = data; return data
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False)
    new = [o for o in bpy.data.objects if o not in before]; src = next(o for o in new if o.type == "ARMATURE")
    for o in new:
        if o is not src: bpy.data.objects.remove(o, do_unlink=True)
    act = src.animation_data.action; f0, f1 = [int(round(x)) for x in act.frame_range]
    sc = bpy.context.scene; frames = {}
    hips = next(p for p in src.pose.bones if p.name.endswith("Hips"))
    for f in range(f0, f1 + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        frames[f] = ({re.sub(r"^mixamorig\d*:", "mixamorig:", p.name): p.rotation_quaternion.copy() if p.rotation_mode == "QUATERNION" else p.matrix_basis.to_quaternion() for p in src.pose.bones},
                     (src.matrix_world @ hips.head).copy())
    rest_h = (src.matrix_world @ src.data.bones[hips.name].head_local).z
    fwd = (src.matrix_world.to_3x3() @ V((0, 0, 1)))          # not used: Mixamo characters face -Y after import
    data = dict(f0=f0, f1=f1, frames=frames, rest_h=rest_h, hips="mixamorig:Hips")
    bpy.data.objects.remove(src, do_unlink=True); _CACHE[path] = data
    try:
        json.dump(dict(f0=f0, f1=f1, rest_h=rest_h, frames={f: ({b: list(q) for b, q in r.items()}, list(h)) for f, (r, h) in frames.items()}), open(jp, "w"))
    except Exception as e: print("[mx] could not save", jp, e)
    return data


def bake(rig, segments, fps=30, clips_root=None):
    sc = bpy.context.scene; PB = rig.pose.bones
    for pb in PB: pb.rotation_mode = "QUATERNION"
    hip = PB["mixamorig:Hips"]; rest_h = (rig.matrix_world @ rig.data.bones["mixamorig:Hips"].head_local).z - rig.matrix_world.translation.z
    rig.animation_data_clear(); base = rig.matrix_world.translation.copy(); base.z = rig.location.z
    keys = []                     # per output frame: (rotations, hips world)
    pos = V(segments[0].get("at", (base.x, base.y))).to_3d(); pos.z = 0; yaw = math.radians(segments[0].get("yaw", 0))
    for seg in segments:
        D = load(os.path.join(clips_root, seg["clip"])); k = rest_h / D["rest_h"]
        if "yaw" in seg and seg is not segments[0]: yaw = math.radians(seg["yaw"])
        n = D["f1"] - D["f0"]; R = Mx.Rotation(yaw, 3, "Z")
        h_start = D["frames"][D["f0"] + int(seg.get("start", 0) if not seg.get("loop") else 0)][1]; h_end = D["frames"][D["f1"]][1]
        cyc = V((h_end.x - h_start.x, h_end.y - h_start.y, 0))
        speed = seg.get("speed", 1.0)
        for i in range(seg["frames"]):
            t = seg.get("start", 0) + i * 30.0 / fps * speed
            if seg.get("loop"): c, ft = divmod(t, n)
            else: c, ft = 0, min(t, n)
            f = D["f0"] + int(ft); a = ft - int(ft); f2 = min(D["f1"], f + 1)
            r1, h1 = D["frames"][f]; r2, h2 = D["frames"][f2]
            rots = {b: r1[b].slerp(r2[b], a) for b in r1}; h = h1.lerp(h2, a)
            d = (h - h_start); d = V((d.x + cyc.x * c, d.y + cyc.y * c, 0)) * k
            hw = pos + R @ d; hw.z = h.z * k
            keys.append((rots, hw, yaw))
        last = keys[-1]; pos = V((last[1].x, last[1].y, 0))
        if seg.get("turn_deg"): yaw += math.radians(seg["turn_deg"])
    # blends between segments (8 frames): rotations slerp, hips eased
    out = []
    bounds = []; acc = 0
    for s in segments[:-1]: acc += s["frames"]; bounds.append(acc)
    rig.rotation_euler = (0, 0, 0)
    for fr, (rots, hw, yw) in enumerate(keys):
        for b0 in bounds:
            if b0 <= fr < b0 + 8 and b0 - 1 >= 0:
                w = (fr - b0 + 1) / 9.0; pr = keys[b0 - 1][0]
                rots = {b: pr[b].slerp(rots[b], w * w * (3 - 2 * w)) if b in pr else rots[b] for b in rots}
        out.append((rots, hw, yw))
    rig.location = (0, 0, base.z); rig.rotation_euler = (0, 0, 0)
    for fr, (rots, hw, yw) in enumerate(out):
        F = fr + 1
        for b, q in rots.items():
            if b in PB:
                if b == "mixamorig:Hips": q = Q((0, 0, 1), yw) @ q if False else q
                PB[b].rotation_quaternion = q; PB[b].keyframe_insert("rotation_quaternion", frame=F)
        # facing: turn the whole rig about the hips point; then put the hips where the clip says
        rig.rotation_euler = (0, 0, yw); rig.location = (0, 0, base.z); bpy.context.view_layer.update()
        hip.location = (0, 0, 0); bpy.context.view_layer.update()
        cur = rig.matrix_world @ hip.head
        rig.location = (hw.x - (cur.x - rig.location.x), hw.y - (cur.y - rig.location.y), base.z)
        bpy.context.view_layer.update(); cur = rig.matrix_world @ hip.head
        dz = hw.z + base.z - cur.z
        Ma = rig.matrix_world.to_3x3().inverted() @ V((0, 0, dz)); loc = hip.bone.matrix_local.to_3x3().inverted() @ Ma
        hip.location = loc
        rig.keyframe_insert("location", frame=F); rig.keyframe_insert("rotation_euler", frame=F); hip.keyframe_insert("location", frame=F)
    for fc in (rig.animation_data.action.fcurves if hasattr(rig.animation_data.action, "fcurves") else []):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    end = out[-1]; return V((end[1].x, end[1].y, 0)), math.degrees(end[2]), len(out)
