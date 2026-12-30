"""hscr_lib: building blocks for HSCR training videos in Blender (4.2 LTS to 5.x), run headless on Google Colab.

Everything is built from code with real proportions (metres). Equipment is assembled from many parts (nozzles with flanges and
bolts, platforms with handrails, ladders with cages, motors with cooling fins...), never from a single box or cylinder.
Your own assets (HDRIs, Poly Haven texture .blend files, rigged characters, Mixamo animations) are used when present and the
code falls back to procedural materials when they are not.

A video script does:   import hscr_lib as H
                        H.setup(args)                     # render settings, resume, preview/final
                        ... build the set with H.* builders ...
                        H.camera_path([...])              # keyframed camera
                        H.labels([...]); H.captions(...)  # recorded for the overlay pass (drawn after rendering, crisp)
                        H.finish()                        # saves the .blend and the overlay JSON, renders if asked
Read API.md for every function with its arguments.
"""
import bpy
import bpy, bmesh, math, os, sys, json, random, glob, zipfile, mathutils
from mathutils import Matrix
V = mathutils.Vector; Q = mathutils.Quaternion; PI = math.pi
random.seed(11)
STATE = dict(fps=24, res=(1920, 1080), out="frames", assets="assets", overlay=[], captions=[], titles=[], cam=None, mode="preview")

# =====================================================================================================  setup and render
def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    def opt(n, k=1, d=None):
        if n in a: i = a.index(n); return a[i + 1] if k == 1 else a[i + 1:i + 1 + k]
        return d
    return dict(out=opt("--out", d="frames"), assets=opt("--assets", d="assets"), mode=opt("--mode", d="preview"),
                stills=opt("--stills"), samples=opt("--samples"), cpu="--cpu" in a)

def setup(seconds, fps=24, res=(1920, 1080), outdoor=True):
    """Start an empty scene. Modes (--mode): preview = 960x540, 16 samples, every 4th frame; final = full size.
    Frames already on disk are skipped, so re-running the render resumes after a disconnect."""
    A = args(); STATE.update(fps=fps, out=os.path.abspath(A["out"]), assets=os.path.abspath(A["assets"]), mode=A["mode"], stills=A["stills"])
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; STATE["room"] = None
    sc.render.engine = "CYCLES"; sc.render.fps = fps; sc.frame_start = 1; sc.frame_end = int(round(seconds * fps))
    prev = STATE["mode"] == "preview"
    sc.render.resolution_x, sc.render.resolution_y = (res[0] // 2, res[1] // 2) if prev else res; sc.render.resolution_percentage = 100
    STATE["res"] = (sc.render.resolution_x, sc.render.resolution_y)
    sc.cycles.samples = int(A["samples"] or (16 if prev else 32)); sc.frame_step = 4 if prev else 1
    try:                                                   # adaptive sampling + denoising: clean frames at low sample counts
        sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04; sc.cycles.adaptive_min_samples = 8
    except Exception: pass
    try: sc.cycles.use_denoising = True
    except Exception: pass
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 4; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    try: sc.view_settings.look = "AgX - Medium High Contrast" if sc.view_settings.view_transform == "AgX" else "Medium High Contrast"
    except Exception: pass
    sc.view_settings.exposure = -0.7
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5        # natural blur on moving people and camera
    sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 93
    os.makedirs(STATE["out"], exist_ok=True); sc.render.filepath = os.path.join(STATE["out"], "f_")
    sc.render.use_overwrite = False; sc.render.use_placeholder = True; sc.render.use_persistent_data = True
    if not A["cpu"]: gpu()
    cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
    cam_d.sensor_width = 36; cam_d.clip_start = 0.05; cam_d.clip_end = 600; STATE["cam"] = cam
    return sc

def gpu():
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                prefs.compute_device_type = kind; prefs.get_devices(); devs = [d for d in prefs.devices if d.type == kind]
                if devs:
                    for d in prefs.devices: d.use = d.type == kind
                    bpy.context.scene.cycles.device = "GPU"; print("[hscr] GPU:", kind, [d.name for d in devs]); return
            except Exception: pass
    except Exception as e: print("[hscr] no GPU, CPU render:", e)

def finish(name):
    """Save the .blend and overlay data; then render (stills given by --stills F,F,... or the animation)."""
    sc = bpy.context.scene
    data = dict(fps=STATE["fps"], res=STATE["res"], frames=sc.frame_end, labels=STATE["overlay"], captions=STATE["captions"], titles=STATE["titles"])
    with open(os.path.join(STATE["out"], "overlay.json"), "w") as f: json.dump(data, f)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(STATE["out"], name + ".blend"), compress=True)
    if STATE.get("stills"):
        for fr in [int(x) for x in STATE["stills"].split(",")]:
            sc.frame_set(fr); sc.render.filepath = os.path.join(STATE["out"], f"still_{fr:04d}.jpg"); bpy.ops.render.render(write_still=True)
    else:
        fr = os.environ.get("HSCR_FRAMES")                 # "a-b": render only these frames (one shot split across machines)
        if fr: a, b = [int(x) for x in fr.split("-")]; sc.frame_start = max(1, a); sc.frame_end = min(sc.frame_end, b)
        bpy.ops.render.render(animation=True)

# =====================================================================================================  world and materials
def hdri(name, strength=1.0, rot_deg=0, sun=None, sky_for_camera=True):
    """Environment light from an HDRI in assets/HDR (e.g. 'red_hill_cloudy_2k.hdr'); falls back to a physical sky.
    sun=(elevation_deg, azimuth_deg, strength) adds a matching sun lamp for crisp shadows outdoors."""
    sc = bpy.context.scene; w = bpy.data.worlds.new("world"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]
    p = find_asset(name)
    if p:
        env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(p)
        mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord"); mp.inputs["Rotation"].default_value[2] = math.radians(rot_deg)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"]); nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        print("[hscr] HDRI not found, physical sky:", name); sky = nt.nodes.new("ShaderNodeTexSky")
        try: sky.sky_type = "NISHITA"; sky.sun_elevation = math.radians(35)
        except Exception: pass
        nt.links.new(sky.outputs[0], bg.inputs["Color"]); strength *= 0.3
    bg.inputs["Strength"].default_value = strength
    if p and sky_for_camera:                         # the HDRI lights the scene; the camera sees a clean physical sky
        sky = nt.nodes.new("ShaderNodeTexSky")
        try: sky.sky_type = "NISHITA"; sky.sun_elevation = math.radians(sun[0] if sun else 35); sky.sun_rotation = math.radians(sun[1] if sun else 0); sky.air_density = 1.4; sky.dust_density = 2.5
        except Exception: pass
        bg2 = nt.nodes.new("ShaderNodeBackground"); bg2.inputs["Strength"].default_value = 0.22
        nt.links.new(sky.outputs[0], bg2.inputs["Color"]); lp = nt.nodes.new("ShaderNodeLightPath"); mix = nt.nodes.new("ShaderNodeMixShader")
        out = nt.nodes["World Output"]; nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0]); nt.links.new(bg.outputs[0], mix.inputs[1]); nt.links.new(bg2.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
    if sun:
        el, az, st = sun; d = bpy.data.lights.new("sun", "SUN"); d.energy = st; d.angle = math.radians(2.0); d.color = (1.0, 0.97, 0.92)
        o = bpy.data.objects.new("sun", d); sc.collection.objects.link(o); o.rotation_euler = (math.radians(90 - el), 0, math.radians(az))

def find_asset(name):
    for root in (STATE["assets"], os.path.dirname(os.path.abspath(__file__))):
        hits = glob.glob(os.path.join(root, "**", name), recursive=True)
        if hits: return hits[0]
    return None

MATS = {}
def mat(name, col, rough=0.6, metal=0.0, noise=0.0, bump=0.0, emit=None, alpha=1.0):
    """Procedural matte material: base colour with subtle large-scale variation (noise) and fine bump."""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if noise:
        tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = noise; n.inputs["Detail"].default_value = 6
        ramp = nt.nodes.new("ShaderNodeMapRange"); ramp.inputs["To Min"].default_value = 0.86; ramp.inputs["To Max"].default_value = 1.08
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"]); nt.links.new(n.outputs["Fac"], ramp.inputs["Value"])
        mul = nt.nodes.new("ShaderNodeVectorMath"); mul.operation = "SCALE"; mul.inputs[0].default_value = col
        nt.links.new(ramp.outputs["Result"], mul.inputs["Scale"]); nt.links.new(mul.outputs["Vector"], b.inputs["Base Color"])
    if bump:
        tc2 = nt.nodes.new("ShaderNodeTexCoord"); n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 180; bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump; nt.links.new(tc2.outputs["Object"], n2.inputs["Vector"]); nt.links.new(n2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if emit: b.inputs["Emission Color"].default_value = (*emit[0], 1); b.inputs["Emission Strength"].default_value = emit[1]
    if alpha < 1: b.inputs["Alpha"].default_value = alpha
    MATS[name] = m; return m

def ph_material(zipname, fallback, scale=1.0):
    """A Poly Haven material from assets/textures/<zipname>.blend.zip (unzipped once next to it); fallback if missing."""
    if zipname in MATS: return MATS[zipname]
    z = find_asset(zipname + ".blend.zip"); blend = None
    if z:
        d = z[:-4] + "_x"
        if not os.path.isdir(d): zipfile.ZipFile(z).extractall(d)
        blend = (glob.glob(os.path.join(d, "**", "*.blend"), recursive=True) or [None])[0]
    if not blend: MATS[zipname] = fallback; return fallback
    with bpy.data.libraries.load(blend, link=False) as (src, dst): dst.materials = src.materials[:1]
    m = dst.materials[0]; m.name = zipname
    nt = m.node_tree                                  # object-space box projection: real texture size on any object, no UVs needed
    tc = next((n for n in nt.nodes if n.type == "TEX_COORD"), None) or nt.nodes.new("ShaderNodeTexCoord")
    for n in nt.nodes:
        if n.type == "MAPPING":
            n.inputs["Scale"].default_value = (scale, scale, scale)
            for l in list(n.inputs["Vector"].links): nt.links.remove(l)
            nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    for n in nt.nodes:
        if n.type == "TEX_IMAGE":
            n.projection = "BOX"; n.projection_blend = 0.3
            if not any(n.inputs["Vector"].links):
                nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    MATS[zipname] = m; return m

def M():
    """The standard material set (matte/satin; colours of real plant finishes)."""
    return dict(
        concrete=ph_material("hangar_concrete_floor_2k", mat("concrete", (0.55, 0.54, 0.51), 0.92, noise=0.8, bump=0.15), 0.25),
        paving=mat("paving", (0.40, 0.39, 0.37), 0.9, noise=0.35, bump=0.25),
        asphalt=ph_material("asphalt_04_2k", mat("asphalt", (0.10, 0.10, 0.11), 0.95, noise=2, bump=0.3), 0.2),
        gravel=mat("gravel", (0.42, 0.40, 0.37), 0.98, noise=40, bump=0.6),
        epoxy=mat("epoxy", (0.38, 0.44, 0.40), 0.45, noise=0.4),
        ss=mat("stainless", (0.62, 0.62, 0.60), 0.42, 0.85, noise=1.5, bump=0.03),
        clad=mat("cladding", (0.66, 0.67, 0.66), 0.42, 0.9, noise=0.6, bump=0.02),
        steel_grey=mat("steel_grey", (0.36, 0.38, 0.39), 0.55, 0.15, noise=1.2, bump=0.05),
        steel_green=mat("steel_green", (0.20, 0.33, 0.27), 0.58, 0.1, noise=1.2, bump=0.05),
        yellow=mat("safety_yellow", (0.80, 0.62, 0.05), 0.55, noise=1.0),
        pump_blue=mat("pump_blue", (0.08, 0.22, 0.42), 0.5, 0.1, noise=1.5),
        motor_grey=mat("motor_grey", (0.42, 0.44, 0.45), 0.5, 0.2, noise=1.5),
        galv=mat("galvanised", (0.55, 0.56, 0.55), 0.55, 0.8, noise=4, bump=0.04),
        bolt=mat("bolt", (0.25, 0.25, 0.26), 0.5, 0.8),
        black=mat("black_rubber", (0.03, 0.03, 0.03), 0.8),
        red=mat("handwheel_red", (0.55, 0.06, 0.05), 0.5, noise=1),
        glass=mat("glass", (0.85, 0.9, 0.92), 0.05, alpha=0.25),
        dial=mat("dial_white", (0.9, 0.9, 0.88), 0.4),
        wall_panel=mat("wall_panel", (0.50, 0.53, 0.54), 0.5, 0.3, noise=0.4),
        grating=mat("grating", (0.55, 0.56, 0.55), 0.6, 0.7, noise=6),
        brick=mat("bund_paint", (0.62, 0.61, 0.58), 0.9, noise=0.7, bump=0.2),
    )

# =====================================================================================================  geometry core
def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o

def mesh_obj(name, bm, m, parent=None, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); o.data.materials.append(m); link(o, parent)
    try:
        mod = o.modifiers.new("ws", "WEIGHTED_NORMAL"); mod.keep_sharp = True
    except Exception: pass
    return o

def lathe(name, prof, m, loc=(0, 0, 0), rot=(0, 0, 0), segs=48, parent=None, cap=True):
    """Solid of revolution about local Z from a profile [(radius, z), ...]."""
    bm = bmesh.new(); rings = []
    for k in range(segs):
        a = 2 * PI * k / segs; ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r * ca, r * sa, z)) for r, z in prof])
    for k in range(segs):
        r0, r1 = rings[k], rings[(k + 1) % segs]
        for i in range(len(prof) - 1):
            if prof[i][0] == 0 and prof[i + 1][0] == 0: continue
            bm.faces.new((r0[i], r1[i], r1[i + 1], r0[i + 1]))
    if cap:
        for idx in (0, len(prof) - 1):
            if prof[idx][0] > 1e-6:
                vs = [rings[k][idx] for k in range(segs)]
                bm.faces.new(vs if idx == len(prof) - 1 else list(reversed(vs)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, m, parent); o.location = loc; o.rotation_euler = rot; return o

def boxm(name, size, loc, m, rot=(0, 0, 0), parent=None, bevel=0.004):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = V((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    o = mesh_obj(name, bm, m, parent, smooth=False); o.location = loc; o.rotation_euler = rot
    if bevel:
        b = o.modifiers.new("bv", "BEVEL"); b.width = bevel; b.segments = 2; b.limit_method = "ANGLE"
    return o

def cyl(name, r, h, loc, m, rot=(0, 0, 0), segs=40, parent=None):
    return lathe(name, [(r, -h / 2), (r, h / 2)], m, loc, rot, segs, parent, cap=True)

def aim(a, b):
    """Rotation that turns local +Z to point from a to b."""
    d = V(b) - V(a); return d.to_track_quat("Z", "Y").to_euler()

def rod(name, a, b, r, m, segs=16, parent=None):
    a, b = V(a), V(b); return cyl(name, r, (b - a).length, (a + b) / 2, m, aim(a, b), segs, parent)

def join(objs, name):
    """Join parts that share one material into one object (faster rendering, fewer objects)."""
    objs = [o for o in objs if o and o.type == "MESH"]
    if not objs: return None
    for o in objs: o.modifiers.clear() if False else None
    ctx = {"active_object": objs[0], "selected_editable_objects": objs, "object": objs[0]}
    with bpy.context.temp_override(**ctx): bpy.ops.object.join()
    objs[0].name = name; return objs[0]

# =====================================================================================================  piping
NPS_OD = {0.5: 0.0213, 0.75: 0.0267, 1: 0.0334, 1.5: 0.0483, 2: 0.0603, 3: 0.0889, 4: 0.1143, 6: 0.1683, 8: 0.2191, 10: 0.273, 12: 0.3239, 16: 0.4064, 24: 0.6096}
def snap(nps): return min(NPS_OD, key=lambda k: abs(k - nps))

def blind(name, at, axis, nps, Mt, parent=None):
    """Blind flange closing a line end (battery limit / future tie-in)."""
    od = NPS_OD[snap(nps)]; D = max(0.09, od * 2.1 + 0.05); t = max(0.014, od * 0.18); ax = V(axis).normalized()
    flange(name + "_f", V(at), ax, nps, Mt["steel_grey"], mat("bolt", (0.25, 0.25, 0.26), 0.5, 0.8), parent)
    cyl(name + "_blind", D / 2, t, V(at) + ax * t, Mt["steel_grey"], ax.to_track_quat("Z", "Y").to_euler(), 40, parent)

def flange(name, at, axis, nps, m, mb, parent=None):
    """ASME B16.5 class 150 style weld-neck flange (approximate dimensions) with bolts and nuts, facing along axis."""
    nps = snap(nps); od = NPS_OD[nps]; D = max(0.09, od * 2.1 + 0.05); t = max(0.014, od * 0.18); nb = 4 if nps <= 1.5 else 8 if nps <= 8 else 12
    rot = V(axis).to_track_quat("Z", "Y").to_euler()
    f = lathe(name, [(od / 2 * 0.98, -t * 1.6), (od / 2 * 1.25, -t * 1.6), (D / 2, -t / 2), (D / 2, t / 2), (od / 2 * 0.98, t / 2)], m, at, rot, 40, parent)
    bc = (D + od) / 2 * 0.98 / 2 * 2 / 2 + D * 0.12; br = max(0.006, od * 0.07)
    q = rot.to_quaternion(); bolts = []
    for k in range(nb):
        a = 2 * PI * (k + 0.5) / nb; off = q @ V((math.cos(a) * (D / 2 - br * 2.2), math.sin(a) * (D / 2 - br * 2.2), 0))
        p = V(at) + off
        bolts.append(cyl(f"{name}_b{k}", br, t * 2.6, p, mb, rot, 6, parent))
    return f

def pipe(name, pts, nps, m, flanges=(True, True), insul=False, parent=None, mb=None, bend=1.5):
    """A pipe through points (orthogonal runs) with long-radius elbows; flanges at the ends if asked.
    insul=True adds 50 mm insulation with aluminium cladding (bands every 1 m)."""
    od = NPS_OD[nps]; r = od / 2 + (0.05 if insul else 0); R = max(od * bend, od)
    _W = parent.matrix_world if parent is not None else Matrix()
    STATE.setdefault("pipes", []).append((name, tuple(_W @ V(pts[0])), tuple(_W @ V(pts[-1])), od))
    mm = mat("cladding", (0.74, 0.75, 0.74), 0.38, 0.9) if insul else m
    pts0 = [V(p) for p in pts]; pts = [pts0[0]]
    for p in pts0[1:]:
        if (p - pts[-1]).length > 1e-3: pts.append(p)
    if len(pts) < 2: return None
    curve = bpy.data.curves.new(name, "CURVE"); curve.dimensions = "3D"
    sp = curve.splines.new("POLY"); path = [pts[0]]
    for i in range(1, len(pts) - 1):                     # replace each corner by an arc of radius R
        a, b, c = pts[i - 1], pts[i], pts[i + 1]; d1 = (b - a).normalized(); d2 = (c - b).normalized()
        if abs(d1.dot(d2)) > 0.999: path.append(b); continue
        p0 = b - d1 * R; p1 = b + d2 * R
        for k in range(9):
            t = k / 8; path.append((1 - t) ** 2 * p0 + 2 * (1 - t) * t * b + t * t * p1)
    path.append(pts[-1]); sp.points.add(len(path) - 1)
    for i, p in enumerate(path): sp.points[i].co = (*p, 1)
    curve.bevel_depth = r; curve.bevel_resolution = 6; curve.use_fill_caps = True
    o = bpy.data.objects.new(name, curve); o.data.materials.append(mm); link(o, parent)
    mb = mb or mat("bolt", (0.25, 0.25, 0.26), 0.5, 0.8)
    if flanges[0]: flange(name + "_f0", pts[0] + (pts[0] - pts[1]).normalized() * 0.0, (pts[0] - pts[1]).normalized(), nps, m, mb, parent)
    if flanges[1]: flange(name + "_f1", pts[-1], (pts[-1] - pts[-2]).normalized(), nps, m, mb, parent)
    if insul:                                           # cladding bands
        L = sum((path[i + 1] - path[i]).length for i in range(len(path) - 1)); s = 0.5
        acc = 0; i = 0
        while i < len(path) - 1:
            seg = path[i + 1] - path[i]
            while acc + seg.length > s and seg.length > 0:
                t = (s - acc) / seg.length; p = path[i] + seg * t
                cyl(f"{name}_band", r * 1.02, 0.02, p, mm, seg.normalized().to_track_quat("Z", "Y").to_euler(), 32, parent); s += 1.0
            acc += seg.length; i += 1
    return o

# =====================================================================================================  valves and instruments
def handwheel(name, c, axis, R, m, parent=None):
    """Handwheel: rim (bevelled curve), three spokes and a hub, in the plane normal to axis."""
    rot = V(axis).to_track_quat("Z", "Y").to_euler(); q = rot.to_quaternion()
    cu = bpy.data.curves.new(name + "_rim", "CURVE"); cu.dimensions = "3D"; s = cu.splines.new("NURBS"); s.points.add(39); s.use_cyclic_u = True
    for k in range(40):
        a = 2 * PI * k / 40; p = V(c) + q @ V((R * math.cos(a), R * math.sin(a), 0)); s.points[k].co = (*p, 1)
    cu.bevel_depth = R * 0.08; cu.bevel_resolution = 4
    ro = bpy.data.objects.new(name + "_rim", cu); ro.data.materials.append(m); link(ro, parent)
    for k in range(3):
        a = 2 * PI * k / 3; p = V(c) + q @ V((R * math.cos(a), R * math.sin(a), 0)); rod(name + f"_sp{k}", c, p, R * 0.05, m, 8, parent)
    cyl(name + "_hub", R * 0.15, R * 0.25, c, m, rot, 20, parent)
    return ro

def valve_body(name, c, axis, nps, m, parent=None, globe=False):
    od = NPS_OD[nps]; L = od * (3.2 if globe else 2.6); ax = V(axis).normalized(); rot = ax.to_track_quat("Z", "Y").to_euler()
    body = lathe(name + "_body", [(od * 0.55, -L / 2), (od * 0.62, -L * 0.36), (od * (1.05 if globe else 0.9), -L * 0.12), (od * (1.05 if globe else 0.9), L * 0.12), (od * 0.62, L * 0.36), (od * 0.55, L / 2)], m, c, rot, 32, parent)
    mb = mat("bolt", (0.25, 0.25, 0.26), 0.5, 0.8)
    flange(name + "_fa", V(c) - ax * L / 2, -ax, nps, m, mb, parent); flange(name + "_fb", V(c) + ax * L / 2, ax, nps, m, mb, parent)
    return body, L

def gate_valve(name, c, axis, nps, up=(0, 0, 1), parent=None, Mt=None):
    """Gate valve: body with flanges, bonnet, yoke with stem and red handwheel."""
    Mt = Mt or M(); od = NPS_OD[nps]; up = V(up).normalized()
    valve_body(name, c, axis, nps, Mt["steel_grey"], parent)
    h = od * 3.2 + 0.12; top = V(c) + up * h
    lathe(name + "_bonnet", [(od * 0.62, 0), (od * 0.62, od * 0.9), (od * 0.35, od * 1.1), (od * 0.35, od * 1.4), (od * 0.5, od * 1.4), (od * 0.5, od * 1.5), (0, od * 1.5)], Mt["steel_grey"], c, up.to_track_quat("Z", "Y").to_euler(), 32, parent)
    side = up.cross(V(axis).normalized()).normalized() * od * 0.32
    for s in (-1, 1): rod(name + f"_yoke{s}", V(c) + up * od * 1.45 + side * s, top - up * 0.02 + side * s * 0.6, od * 0.06 + 0.004, Mt["steel_grey"], 8, parent)
    rod(name + "_stem", V(c) + up * od * 1.4, top + up * 0.06, od * 0.05 + 0.003, Mt["ss"], 8, parent)
    handwheel(name + "_hw", top, up, max(0.08, od * 1.3), Mt["red"], parent)

def ball_valve(name, c, axis, nps, parent=None, Mt=None):
    Mt = Mt or M(); od = NPS_OD[nps]; valve_body(name, c, axis, nps, Mt["ss"], parent)
    stem_top = V(c) + V((0, 0, od * 1.2)); rod(name + "_stem", c, stem_top, od * 0.08 + 0.003, Mt["ss"], 8, parent)
    lever_end = stem_top + V(axis).normalized() * max(0.15, od * 4); rod(name + "_lever", stem_top, lever_end, od * 0.06 + 0.005, Mt["red"], 8, parent)

def check_valve(name, c, axis, nps, parent=None, Mt=None):
    Mt = Mt or M(); od = NPS_OD[nps]; valve_body(name, c, axis, nps, Mt["steel_grey"], parent)
    cyl(name + "_cover", od * 0.7, od * 0.12, V(c) + V((0, 0, od * 0.95)), Mt["steel_grey"], (0, 0, 0), 24, parent)

def control_valve(name, c, axis, nps, parent=None, Mt=None):
    """Globe control valve with yoke, spring diaphragm actuator (two domes), positioner and air tubing."""
    Mt = Mt or M(); od = NPS_OD[nps]; valve_body(name, c, axis, nps, Mt["steel_grey"], parent, globe=True)
    up = V((0, 0, 1)); base = V(c) + up * od * 1.1; yk = base + up * max(0.18, od * 2.2)
    lathe(name + "_bonnet", [(od * 0.6, 0), (od * 0.6, od * 0.5), (od * 0.3, od * 0.8), (od * 0.3, od * 1.0), (0, od * 1.0)], Mt["steel_grey"], V(c) + up * od * 0.6, (0, 0, 0), 32, parent)
    side = V(axis).normalized().cross(up).normalized() * max(0.05, od * 0.6)
    for s in (-1, 1): rod(name + f"_yk{s}", base + side * s, yk + side * s, 0.012, Mt["steel_grey"], 8, parent)
    R = max(0.13, od * 1.8)
    lathe(name + "_act", [(0.02, 0), (R * 0.95, 0.01), (R, 0.04), (R * 1.02, 0.05), (R, 0.06), (R * 0.95, 0.1), (R * 0.4, 0.16), (0, 0.165)], Mt["pump_blue"], yk, (0, 0, 0), 48, parent)
    lathe(name + "_act_b", [(0, 0), (R * 0.4, 0.005), (R * 0.95, 0.06), (R, 0.1), (R * 0.2, 0.11)], Mt["pump_blue"], yk - up * 0.11, (0, 0, 0), 48, parent)
    pos = boxm(name + "_positioner", (0.12, 0.09, 0.14), base + side * 1.9 + up * 0.08, Mt["motor_grey"], parent=parent, bevel=0.008)
    rod(name + "_tube", base + side * 1.9 + up * 0.15, yk + up * 0.05 + side * 0.5, 0.004, Mt["ss"], 6, parent)

def psv(name, c, nps_in, nps_out, out_axis=(1, 0, 0), parent=None, Mt=None):
    """Spring-loaded pressure safety valve: angle body, bonnet, cap and lever; inlet down."""
    Mt = Mt or M(); od = NPS_OD[nps_in]; c = V(c); mb = mat("bolt", (0.25, 0.25, 0.26), 0.5, 0.8)
    flange(name + "_fin", c, (0, 0, -1), nps_in, Mt["steel_grey"], mb, parent)
    lathe(name + "_body", [(od * 0.6, 0), (od * 0.9, od * 0.8), (od * 0.9, od * 1.6), (od * 0.5, od * 2.0)], Mt["red"], c, (0, 0, 0), 32, parent)
    out = c + V((0, 0, od * 1.1)) + V(out_axis) * od * 1.4
    rod(name + "_outbody", c + V((0, 0, od * 1.1)), out, NPS_OD[nps_out] * 0.55, Mt["red"], 24, parent); flange(name + "_fout", out, out_axis, nps_out, Mt["steel_grey"], mb, parent)
    lathe(name + "_bonnet", [(od * 0.5, od * 2.0), (od * 0.35, od * 2.4), (od * 0.35, od * 4.2), (od * 0.25, od * 4.4), (od * 0.25, od * 5.0), (0, od * 5.1)], Mt["red"], c, (0, 0, 0), 24, parent)
    rod(name + "_lever", c + V((0, 0, od * 4.8)), c + V((od * 1.5, 0, od * 4.3)), 0.006, Mt["steel_grey"], 6, parent)

def gauge(name, c, facing=(0, -1, 0), stem=0.12, parent=None, Mt=None):
    """Bourdon pressure gauge (100 mm dial) on a stem with an isolation valve."""
    Mt = Mt or M(); c = V(c); f = V(facing).normalized(); rot = f.to_track_quat("Z", "Y").to_euler()
    rod(name + "_stem", c, c + V((0, 0, stem)), 0.007, Mt["ss"], 8, parent)
    cyl(name + "_valve", 0.014, 0.05, c + V((0, 0, stem * 0.4)), Mt["ss"], (0, 0, 0), 12, parent)
    head = c + V((0, 0, stem + 0.06))
    lathe(name + "_case", [(0, -0.02), (0.058, -0.02), (0.06, -0.015), (0.06, 0.024), (0.054, 0.025), (0.052, 0.014), (0, 0.014)], Mt["ss"], head, rot, 40, parent)
    face = cyl(name + "_dial", 0.05, 0.002, head + f * 0.016, mat("dial_white", (0.9, 0.9, 0.88), 0.4), rot, 40, parent)
    for k in range(9):                                  # scale ticks over 270 degrees
        a = math.radians(225 - 270 * k / 8); q = rot.to_quaternion(); pt = head + f * 0.0175 + q @ V((0.04 * math.cos(a), 0.04 * math.sin(a), 0))
        boxm(name + f"_tick{k}", (0.002, 0.008, 0.0008), pt, Mt["black"], (rot.to_matrix() @ mathutils.Matrix.Rotation(a - PI / 2, 3, "Z")).to_euler(), parent, 0)
    piv = bpy.data.objects.new(name + "_needle_piv", None); link(piv, parent); piv.location = head + f * 0.0185; piv.rotation_euler = rot
    spin = bpy.data.objects.new(name + "_needle_spin", None); link(spin, piv); spin.rotation_euler = (0, 0, math.radians(135))   # needle at zero (lower left)
    needle = boxm(name + "_needle", (0.003, 0.036, 0.0008), (0, 0.012, 0), mat("needle_red", (0.6, 0.05, 0.03), 0.5), (0, 0, 0), spin, 0)
    cyl(name + "_hub", 0.004, 0.002, (0, 0, 0.001), Mt["black"], (0, 0, 0), 12, piv)
    return spin

def transmitter(name, c, facing=(0, -1, 0), parent=None, Mt=None):
    """Pressure/DP transmitter: dual-compartment housing with display cap, sensor module and a 3-valve manifold."""
    Mt = Mt or M(); c = V(c); f = V(facing).normalized(); rot = f.to_track_quat("Z", "Y").to_euler()
    housing = c + V((0, 0, 0.16))
    cyl(name + "_hous", 0.045, 0.11, housing, mat("tx_blue", (0.12, 0.3, 0.55), 0.45, noise=2), (0, PI / 2, 0), 32, parent)
    for s in (-1, 1): cyl(name + f"_cap{s}", 0.048, 0.025, housing + V((s * 0.065, 0, 0)), Mt["motor_grey"], (0, PI / 2, 0), 32, parent)
    cyl(name + "_neck", 0.02, 0.06, c + V((0, 0, 0.1)), Mt["ss"], (0, 0, 0), 16, parent)
    boxm(name + "_module", (0.09, 0.07, 0.08), c + V((0, 0, 0.04)), Mt["ss"], parent=parent, bevel=0.006)
    boxm(name + "_manifold", (0.12, 0.05, 0.04), c - V((0, 0, 0.02)), Mt["ss"], parent=parent, bevel=0.004)
    for s in (-1, 1): rod(name + f"_mh{s}", c + V((s * 0.04, -0.03, -0.02)), c + V((s * 0.04, -0.07, -0.02)), 0.006, Mt["ss"], 8, parent)

# =====================================================================================================  pumps and motors
def motor(name, c, axis, kw, parent=None, Mt=None):
    """TEFC induction motor with cooling fins, feet, terminal box and fan cowl; shaft end at c, body along -axis."""
    Mt = Mt or M(); ax = V(axis).normalized(); R = 0.09 + 0.035 * math.log(kw + 1); L = R * 3.2; rot = ax.to_track_quat("Z", "Y").to_euler(); q = rot.to_quaternion()
    mid = V(c) - ax * (L / 2 + 0.05)
    lathe(name + "_frame", [(R * 0.9, -L / 2), (R, -L / 2 + 0.02), (R, L / 2 - 0.02), (R * 0.9, L / 2)], Mt["motor_grey"], mid, rot, 48, parent)
    for k in range(16):
        a = 2 * PI * k / 16
        if math.sin(a) < -0.6: continue
        p = mid + q @ V((math.cos(a) * R * 1.06, math.sin(a) * R * 1.06, 0))
        boxm(name + f"_fin{k}", (0.006, R * 0.16, L * 0.88), p, Mt["motor_grey"], (rot.to_matrix() @ mathutils.Matrix.Rotation(a, 3, "Z")).to_euler(), parent, 0)
    lathe(name + "_cowl", [(R * 0.98, 0), (R * 1.02, 0.02), (R * 1.0, R * 0.7), (R * 0.6, R * 0.8), (0, R * 0.82)], Mt["motor_grey"], mid - ax * L / 2, (-ax).to_track_quat("Z", "Y").to_euler(), 40, parent)
    lathe(name + "_flangeend", [(R * 0.95, 0), (R * 0.95, 0.03), (R * 0.3, 0.05), (0.03, 0.06)], Mt["motor_grey"], mid + ax * L / 2, rot, 40, parent)
    rod(name + "_shaft", mid + ax * L / 2, V(c), 0.02 + R * 0.08, Mt["ss"], 12, parent)
    boxm(name + "_tbox", (R * 0.9, R * 0.8, R * 0.55), mid + V((0, 0, R + R * 0.25)), Mt["motor_grey"], parent=parent, bevel=0.01)
    for s in (-1, 1):
        side = q @ V((0, s * R * 0.75, 0)) if abs(ax.z) < 0.5 else V((s * R * 0.75, 0, 0))
        boxm(name + f"_foot{s}", (L * 0.7 if abs(ax.x) > 0.5 else R * 0.4, R * 0.4 if abs(ax.x) > 0.5 else L * 0.7, 0.04), mid + side * 0.0 + V((0, 0, -R + 0.01)) + (V((0, s * R * 0.65, 0)) if abs(ax.x) > 0.5 else V((s * R * 0.65, 0, 0))), Mt["motor_grey"], parent=parent)
    return R, L

def pump(name, c, yaw_deg=0, nps_s=3, nps_d=2, kw=7.5, parent=None, Mt=None, foundation=True):
    """End-suction centrifugal pump (ISO 5199 style) on a fabricated baseplate with coupling guard and motor.
    c = centre of the baseplate top on the floor; suction points along local -X, discharge up. Returns dict of nozzle points."""
    Mt = Mt or M(); root = bpy.data.objects.new(name, None); link(root, parent); root.location = c; root.rotation_euler = (0, 0, math.radians(yaw_deg))
    P = root; R = 0.16 + 0.03 * math.log(kw + 1); zc = 0.12 + R + 0.06
    if foundation: boxm(name + "_plinth", (2.0, 0.75, 0.2), (0.15, 0, -0.1), Mt["concrete"], parent=P, bevel=0.01)
    # baseplate: channel frame with drip rim
    boxm(name + "_base", (1.9, 0.62, 0.12), (0.15, 0, 0.06), Mt["steel_grey"], parent=P, bevel=0.006)
    boxm(name + "_rim", (1.92, 0.64, 0.02), (0.15, 0, 0.13), Mt["steel_grey"], parent=P, bevel=0.003)
    for x in (-0.7, 0.95):
        for y in (-0.26, 0.26): cyl(name + "_anchor", 0.012, 0.06, (x, y, 0.15), Mt["bolt"], (0, 0, 0), 8, P)
    # volute casing: scroll approximated by a stack of offset discs with a growing radius, plus suction and discharge nozzles
    for k in range(10):
        a = 2 * PI * k / 10; r = R * (0.92 + 0.12 * k / 10)
        cyl(name + f"_vol{k}", r, 0.16, (-0.55 + 0.0, 0.0 + 0.012 * math.sin(a), zc + 0.012 * math.cos(a)), Mt["pump_blue"], (0, PI / 2, 0), 48, P)
    lathe(name + "_cover", [(0, 0), (R * 0.95, 0.0), (R * 0.9, 0.06), (R * 0.5, 0.1), (NPS_OD[nps_s] * 0.6, 0.12)], Mt["pump_blue"], (-0.63, 0, zc), (0, -PI / 2, 0), 48, P)
    sx = -0.63 - 0.24; rod(name + "_snoz", (-0.70, 0, zc), (sx, 0, zc), NPS_OD[nps_s] * 0.55, Mt["pump_blue"], 24, P)
    flange(name + "_fs", (sx, 0, zc), (-1, 0, 0), nps_s, Mt["pump_blue"], Mt["bolt"], P)
    dz = zc + R + 0.16; rod(name + "_dnoz", (-0.55, 0, zc + R * 0.7), (-0.55, 0, dz), NPS_OD[nps_d] * 0.55, Mt["pump_blue"], 24, P)
    flange(name + "_fd", (-0.55, 0, dz), (0, 0, 1), nps_d, Mt["pump_blue"], Mt["bolt"], P)
    for s in (-1, 1): boxm(name + f"_cfoot{s}", (0.12, 0.08, zc - 0.15), (-0.55, s * R * 0.7, 0.13 + (zc - 0.15) / 2), Mt["pump_blue"], parent=P)
    # bearing frame
    lathe(name + "_brg", [(R * 0.55, 0), (R * 0.45, 0.06), (R * 0.4, 0.34), (R * 0.45, 0.38), (R * 0.2, 0.4)], Mt["pump_blue"], (-0.47, 0, zc), (0, PI / 2, 0), 32, P)
    boxm(name + "_brgfoot", (0.3, 0.2, zc - 0.13 - R * 0.35), (-0.25, 0, 0.13 + (zc - 0.13 - R * 0.35) / 2), Mt["pump_blue"], parent=P)
    # coupling guard (perforated look: thin shell) and motor
    lathe(name + "_guard", [(R * 0.5, 0), (R * 0.75, 0.04), (R * 0.75, 0.32), (R * 0.5, 0.36)], Mt["yellow"], (-0.07, 0, zc), (0, PI / 2, 0), 32, P)
    mR, mL = motor(name + "_m", V((0.3, 0, zc)), V((-1, 0, 0)), kw, P, Mt)
    screen_image(name + "_m_np", "signs/np_" + name + ".png", (0.3 + 0.05 + mL / 2, -mR * 1.17 - 0.004, zc + mR * 0.25), 0.11, 0.044, 270, emit=0.0, parent=P)   # motor nameplate on the walkway side
    boxm(name + "_mpad", (mL * 0.9, 0.36, zc - mR - 0.13), (0.3 + 0.05 + mL / 2, 0, 0.13 + (zc - mR - 0.13) / 2), Mt["steel_grey"], parent=P)
    vz = zc + R * 0.92                                   # casing vent: stub up from the volute, piped out to the walkway side, ball valve there
    vy = -0.42                                           # valve just outside the baseplate edge, where the operator can reach it
    rod(name + "_vent", (-0.62, 0.0, vz - 0.02), (-0.62, 0.0, vz + 0.12), 0.011, Mt["ss"], 8, P)
    rod(name + "_ventrun", (-0.62, 0.0, vz + 0.12), (-0.62, vy + 0.03, vz + 0.12), 0.011, Mt["ss"], 8, P)
    lathe(name + "_ventv", [(0.016, -0.03), (0.022, -0.01), (0.022, 0.01), (0.016, 0.03)], Mt["ss"], (-0.62, vy, vz + 0.12), (PI / 2, 0, 0), 16, P)
    rod(name + "_ventlever", (-0.62, vy, vz + 0.145), (-0.50, vy, vz + 0.145), 0.006, Mt["red"], 6, P)
    # bearing-housing oil sight glass (bull's-eye) on the walkway side: brass ring, glass, oil up to the centre mark
    sg = (-0.27, -(R * 0.43) - 0.006, zc - R * 0.12)
    cyl(name + "_sg_ring", 0.022, 0.008, sg, mat("brass", (0.62, 0.48, 0.2), 0.35, 0.8), (PI / 2, 0, 0), 24, P)
    cyl(name + "_sg_glass", 0.016, 0.004, (sg[0], sg[1] - 0.004, sg[2]), mat("sight_glass_oil", (0.75, 0.55, 0.15), 0.1), (PI / 2, 0, 0), 24, P)
    boxm(name + "_sg_mark", (0.03, 0.002, 0.002), (sg[0], sg[1] - 0.0065, sg[2]), Mt["black"], parent=P)
    # mechanical-seal flush line (API plan 11): small tube from the discharge nozzle to the seal gland, with an orifice union
    rn = NPS_OD[nps_d] * 0.55; t0 = (-0.55, -rn, dz - 0.07); t1 = (-0.55, -R * 0.95, dz - 0.07); t2 = (-0.475, -R * 0.95, zc + R * 0.55); t3 = (-0.475, -R * 0.38, zc + R * 0.55)
    for a_, b_ in ((t0, t1), (t1, t2), (t2, t3)): rod(name + "_flush", a_, b_, 0.005, Mt["ss"], 8, P)
    cyl(name + "_flush_ro", 0.009, 0.025, ((t1[0] + t2[0]) / 2, t1[1], (t1[2] + t2[2]) / 2), Mt["ss"], (0, math.atan2(t2[0] - t1[0], t2[2] - t1[2]), 0), 12, P)
    bpy.context.view_layer.update(); W = root.matrix_world
    return dict(root=root, suction=W @ V((sx, 0, zc)), discharge=W @ V((-0.55, 0, dz)), shaft_height=zc,
                sightglass=W @ V(sg), sealflush=W @ V(t2),
                vent=W @ V((-0.62, vy, vz + 0.12)), casing=W @ V((-0.55, 0, zc)), axis=(W.to_3x3() @ V((1, 0, 0))).normalized(), sdir=(W.to_3x3() @ V((-1, 0, 0))).normalized(),
                side=(W.to_3x3() @ V((0, -1, 0))).normalized())

# =====================================================================================================  vessels
def ell_head(R, n=10, up=True):
    """2:1 semi-elliptical head profile (radius, z) from the tangent line outward."""
    return [(R * math.cos(t), (R / 2) * math.sin(t) * (1 if up else -1)) for t in [i * (PI / 2) / n for i in range(n + 1)]]

NOZZLES = {}          # nozzle name -> (flange face point in world, axis): pipes connect exactly here
def nozzle(name, at, axis, nps, m, parent=None, proj=0.2):
    nps = snap(nps); a = V(at); ax = V(axis).normalized(); od = NPS_OD[nps]; end = a + ax * proj
    face = end + ax * (max(0.014, od * 0.18) / 2 + 0.002)          # flange face (the flange is centred on end)
    if parent is not None:
        bpy.context.view_layer.update(); W = parent.matrix_world; NOZZLES[name] = (W @ face, (W.to_3x3() @ ax).normalized())
    else: NOZZLES[name] = (face.copy(), ax.copy())
    rod(name, a - ax * 0.05, end, od / 2, m, 24, parent)
    lathe(name + "_pad", [(od * 0.9, 0), (od * 0.9, 0.012), (0, 0.012)], m, a, ax.to_track_quat("Z", "Y").to_euler(), 24, parent)
    flange(name + "_f", end, ax, nps, m, mat("bolt", (0.25, 0.25, 0.26), 0.5, 0.8), parent); return end

def platform(name, c, R_in, R_out, a0, a1, z, Mt, parent=None):
    """Circular segment platform around a column: grating, toe plate, handrail posts, top and knee rails."""
    n = max(6, int(abs(a1 - a0) / 12)); g = bmesh.new(); verts_in = []; verts_out = []
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n)
        verts_in.append(g.verts.new((c[0] + R_in * math.cos(a), c[1] + R_in * math.sin(a), z))); verts_out.append(g.verts.new((c[0] + R_out * math.cos(a), c[1] + R_out * math.sin(a), z)))
    for k in range(n): g.faces.new((verts_in[k], verts_out[k], verts_out[k + 1], verts_in[k + 1]))
    gr = mesh_obj(name + "_grating", g, Mt["grating"], parent, smooth=False); s = gr.modifiers.new("t", "SOLIDIFY"); s.thickness = 0.03
    for h, rr in ((0.1, 0.004), (0.55, 0.016), (1.1, 0.02)):
        cu = bpy.data.curves.new(name + f"_rail{h}", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("POLY"); sp.points.add(n)
        for k in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * k / n); sp.points[k].co = (c[0] + R_out * math.cos(a), c[1] + R_out * math.sin(a), z + h, 1)
        if h == 0.1: cu.extrude = 0.05; cu.bevel_depth = 0
        else: cu.bevel_depth = rr
        o = bpy.data.objects.new(name + f"_rail{h}", cu); o.data.materials.append(Mt["yellow"] if h > 0.2 else Mt["grating"]); link(o, parent)
    for k in range(0, n + 1, 2):
        a = math.radians(a0 + (a1 - a0) * k / n); p = (c[0] + R_out * math.cos(a), c[1] + R_out * math.sin(a), z)
        rod(name + f"_post{k}", p, (p[0], p[1], z + 1.1), 0.022, Mt["yellow"], 8, parent)
    for k in range(0, n + 1, 3):                     # brackets back to the shell
        a = math.radians(a0 + (a1 - a0) * k / n)
        rod(name + f"_brk{k}", (c[0] + R_in * math.cos(a), c[1] + R_in * math.sin(a), z - 0.35), (c[0] + R_out * math.cos(a), c[1] + R_out * math.sin(a), z - 0.02), 0.025, Mt["steel_grey"], 6, parent)

def ladder(name, base, top_z, face_yaw_deg, Mt, cage=True, parent=None):
    """Fixed steel ladder with safety cage (hoops every 0.9 m above 2.2 m and vertical cage bars)."""
    b = V(base); yaw = math.radians(face_yaw_deg); right = V((math.cos(yaw + PI / 2), math.sin(yaw + PI / 2), 0)); out = V((math.cos(yaw), math.sin(yaw), 0))
    for s in (-1, 1): rod(name + f"_st{s}", b + right * 0.22 * s, V((b.x, b.y, top_z + 1.0)) + right * 0.22 * s, 0.025, Mt["yellow"], 8, parent)
    z = b.z + 0.3
    while z < top_z: rod(name + f"_r{z:.1f}", V((b.x, b.y, z)) - right * 0.22, V((b.x, b.y, z)) + right * 0.22, 0.012, Mt["yellow"], 8, parent); z += 0.3
    if cage and top_z - b.z > 3:
        z = b.z + 2.3; hoops = []
        while z < top_z + 1.0:
            cu = bpy.data.curves.new(name + "_hoop", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("POLY"); sp.points.add(12)
            for k in range(13):
                a = PI * k / 12; p = V((b.x, b.y, z)) + right * (0.36 * math.cos(a)) + out * (0.36 * math.sin(a) + 0.0); sp.points[k].co = (*p, 1)
            cu.bevel_depth = 0.008; o = bpy.data.objects.new(name + "_hoop", cu); o.data.materials.append(Mt["yellow"]); link(o, parent); z += 0.9
        for k in range(1, 12, 2):
            a = PI * k / 12; p0 = V((b.x, b.y, b.z + 2.3)) + right * (0.36 * math.cos(a)) + out * 0.36 * math.sin(a)
            rod(name + f"_bar{k}", p0, V((p0.x, p0.y, top_z + 1.0)), 0.007, Mt["yellow"], 6, parent)

def column(name, c, D, H_shell, Mt, skirt=3.0, platforms=(), insulated=True, nozzles=(), ladder_yaw=200, parent=None):
    """Vertical packed column: skirt with access opening and base ring, 2:1 heads, insulated shell with cladding bands,
    manways with davits, platforms with handrails, caged ladder, nozzles (list of (name, z_from_tangent, angle_deg, nps)).
    c = (x, y) of the axis; ground at z=0. Returns z of the bottom tangent and top tangent."""
    R = D / 2; x, y = c; z0 = skirt; z1 = skirt + H_shell; m = Mt["clad"] if insulated else Mt["ss"]; Ri = R + (0.08 if insulated else 0)
    boxm(name + "_fdn", (D * 1.8, D * 1.8, 0.4), (x, y, -0.15), Mt["concrete"], bevel=0.02, parent=parent)
    lathe(name + "_basering", [(R * 0.9, 0.05), (R * 1.25, 0.05), (R * 1.25, 0.09), (R * 0.9, 0.09)], Mt["steel_grey"], (x, y, 0), (0, 0, 0), 48, parent)
    lathe(name + "_skirt", [(R, 0.09), (R, skirt - 0.05)], Mt["steel_grey"], (x, y, 0), (0, 0, 0), 64, parent, cap=False)
    boxm(name + "_access", (0.6, 0.05, 0.6), (x + 0.0, y - R - 0.01, 1.0), Mt["black"], parent=parent, bevel=0)
    shell = lathe(name + "_shell", [(Ri, z0)] + [(Ri, z1)], m, (x, y, 0), (0, 0, 0), 72, parent, cap=False)
    lathe(name + "_top", [(r, z1 + zz) for r, zz in ell_head(Ri)], m, (x, y, 0), (0, 0, 0), 72, parent)
    lathe(name + "_bot", [(r, z0 + zz) for r, zz in reversed(ell_head(Ri, up=False))], m, (x, y, 0), (0, 0, 0), 72, parent)
    if insulated:
        z = z0 + 0.6
        while z < z1: lathe(name + "_band", [(Ri + 0.004, z - 0.012), (Ri + 0.004, z + 0.012)], Mt["galv"], (x, y, 0), (0, 0, 0), 72, parent, cap=False); z += 1.2
    for nm, zz, ang, nps in nozzles:
        a = math.radians(ang); d = V((math.cos(a), math.sin(a), 0))
        nozzle(name + "_" + nm, V((x, y, z0 + zz)) + d * Ri * 0.98, d, nps, Mt["ss"], parent, proj=0.25)
    nozzle(name + "_vapour", (x, y, z1 + Ri / 2 - 0.02), (0, 0, 1), max(4, min(16, round(D * 16))), Mt["ss"], parent, proj=0.35)
    nozzle(name + "_btm", (x, y, z0 - Ri / 2 + 0.02), (0, 0, -1), 3, Mt["ss"], parent, proj=0.3)
    for zz, ang in ((1.0, ladder_yaw + 40), (H_shell - 1.2, ladder_yaw + 40)):           # manways with davit
        a = math.radians(ang); d = V((math.cos(a), math.sin(a), 0)); p = V((x, y, z0 + zz)) + d * Ri
        nozzle(name + f"_mw{zz:.0f}", p, d, 24, Mt["ss"], parent, proj=0.3)
        lathe(name + f"_mwcover{zz:.0f}", [(0.34, 0), (0.34, 0.05), (0, 0.05)], Mt["ss"], p + d * 0.32, d.to_track_quat("Z", "Y").to_euler(), 48, parent)
        rod(name + f"_davit{zz:.0f}", p + d * 0.1 + V((0, 0, 0.45)), p + d * 0.5 + V((0, 0, 0.45)), 0.02, Mt["ss"], 8, parent)
    for pz in platforms: platform(name + f"_pf{pz:.0f}", (x, y), Ri + 0.08, Ri + 1.0, ladder_yaw - 70, ladder_yaw + 110, z0 + pz, Mt, parent)
    a = math.radians(ladder_yaw); ladder(name + "_ladder", (x + (Ri + 0.25) * math.cos(a), y + (Ri + 0.25) * math.sin(a), 0), z0 + (max(platforms) if platforms else H_shell), ladder_yaw, Mt, True, parent)
    for s in (-1, 1): boxm(name + f"_lug{s}", (0.05, 0.25, 0.3), (x + s * (Ri + 0.04), y, z1 - 0.4), Mt["ss"], parent=parent)
    return z0, z1

def drum(name, c, D, L, Mt, axis_yaw=0, nozzles=(), parent=None, bridle=True):
    """Horizontal drum on two saddles; nozzles (name, x_from_centre, 'top'|'bottom', nps)."""
    R = D / 2; root = bpy.data.objects.new(name, None); link(root, parent); root.location = c; root.rotation_euler = (0, 0, math.radians(axis_yaw)); P = root
    zc = R + 0.35
    lathe(name + "_shell", [(R, -L / 2), (R, L / 2)], Mt["ss"], (0, 0, zc), (0, PI / 2, 0), 64, P, cap=False)
    lathe(name + "_h1", [(r, L / 2 + z) for r, z in ell_head(R)], Mt["ss"], (0, 0, zc), (0, PI / 2, 0), 64, P)
    lathe(name + "_h2", [(r, -L / 2 + z) for r, z in reversed(ell_head(R, up=False))], Mt["ss"], (0, 0, zc), (0, PI / 2, 0), 64, P)
    for sx in (-L * 0.3, L * 0.3):
        bm = bmesh.new(); n = 16; pts = []
        for k in range(n + 1):
            a = PI + PI * k / n
            pts.append((R * 1.02 * math.cos(a), zc + R * 1.02 * math.sin(a)))
        pts = [p for p in pts if p[1] <= zc - R * 0.35]
        prof = [(pts[0][0], 0.0)] + pts + [(pts[-1][0], 0.0)]
        vs = [bm.verts.new((sx - 0.1, p[0], p[1])) for p in prof] + [bm.verts.new((sx + 0.1, p[0], p[1])) for p in prof]
        m_ = len(prof)
        bm.faces.new(vs[:m_]); bm.faces.new(list(reversed(vs[m_:])))
        for k in range(m_): bm.faces.new((vs[k], vs[(k + 1) % m_], vs[m_ + (k + 1) % m_], vs[m_ + k]))
        mesh_obj(name + "_saddle", bm, Mt["steel_grey"], P, smooth=False)
        boxm(name + "_sbase", (0.32, D * 0.95, 0.02), (sx, 0, 0.01), Mt["steel_grey"], parent=P)
        boxm(name + "_spier", (0.6, D * 1.1, 0.35), (sx, 0, -0.17), Mt["concrete"], parent=P)
    for nm, nx, where, nps in nozzles:
        up = 1 if where == "top" else -1
        nozzle(name + "_" + nm, (nx, 0, zc + up * R * 0.99), (0, 0, up), nps, Mt["ss"], P, proj=0.22)
    if bridle:
        rod(name + "_bridle", (L * 0.15, R + 0.12, zc - R * 0.8), (L * 0.15, R + 0.12, zc + R * 0.8), 0.03, Mt["ss"], 16, P)
        for zz in (-0.8, 0.8): rod(name + f"_brc{zz}", (L * 0.15, R * 0.9, zc + zz * R), (L * 0.15, R + 0.12, zc + zz * R), 0.014, Mt["ss"], 8, P)
        transmitter(name + "_LT", V((L * 0.15, R + 0.35, zc - 0.15)), (0, 1, 0), P, Mt)
    bpy.context.view_layer.update(); return root, zc

def exchanger(name, c, D, L, Mt, axis_yaw=0, parent=None, vertical=False, nps=(3, 3, 2, 2), condenser=False):
    """Shell-and-tube exchanger: bolted channel and cover, shell with saddles (or lugs if vertical), four nozzles.
    nps = sizes of n1 (shell in), n2 (shell out), n3/n4 (tube side). condenser=True puts n2 (condensate out) under the shell.
    The flange faces are in NOZZLES[name + '_n1'] etc."""
    R = D / 2; root = bpy.data.objects.new(name, None); link(root, parent); root.location = c; root.rotation_euler = (0, 0, math.radians(axis_yaw)); P = root
    if vertical:
        rot = (0, 0, 0); zc = 0; ax = V((0, 0, 1)); base = V((0, 0, 0.5))
    else:
        rot = (0, PI / 2, 0); zc = R + 0.35; ax = V((1, 0, 0)); base = V((-L / 2, 0, zc))
    o = lambda t: base + ax * t
    lathe(name + "_shell", [(R, 0), (R, L * 0.82)], Mt["steel_grey"], o(0), rot, 48, P, cap=False)
    lathe(name + "_rear", [(r, L * 0.82 + z) for r, z in ell_head(R)], Mt["steel_grey"], o(0), rot, 48, P)
    lathe(name + "_ch", [(R * 1.25, -0.03), (R * 1.25, 0.03), (R, 0.03), (R, L * 0.12), (R * 1.25, L * 0.12), (R * 1.25, L * 0.12 + 0.06)], Mt["steel_grey"], o(-L * 0.16), rot, 48, P)
    lathe(name + "_cover", [(R * 1.25, 0), (R * 1.25, 0.05), (R * 0.4, 0.1), (0, 0.11)], Mt["steel_grey"], o(-L * 0.16), (rot[0], rot[1] + (PI if not vertical else 0), rot[2]) if not vertical else (PI, 0, 0), 48, P)
    nb = 16
    for k in range(nb):
        a = 2 * PI * k / nb
        for t in (-L * 0.16, -L * 0.04):
            off = V((0, math.cos(a) * R * 1.15, math.sin(a) * R * 1.15)) if not vertical else V((math.cos(a) * R * 1.15, math.sin(a) * R * 1.15, 0))
            cyl(name + "_cb", 0.008, 0.1, o(t) + off, Mt["bolt"], rot, 6, P)
    side = V((0, 0, 1)) if not vertical else V((1, 0, 0))
    bpy.context.view_layer.update()
    nozzle(name + "_n1", o(L * 0.1) + side * R, side, nps[0], Mt["steel_grey"], P, 0.2)
    if condenser and not vertical: nozzle(name + "_n2", o(L * 0.45) - side * R, -side, nps[1], Mt["steel_grey"], P, 0.15)
    else: nozzle(name + "_n2", o(L * 0.72) + side * R, side, nps[1], Mt["steel_grey"], P, 0.2)
    nozzle(name + "_n3", o(-L * 0.08) - side * R * 1.0, -side, nps[2], Mt["steel_grey"], P, 0.2) if vertical else nozzle(name + "_n3", o(-L * 0.08) + V((0, -R, 0)), V((0, -1, 0)), nps[2], Mt["steel_grey"], P, 0.2)
    nozzle(name + "_n4", o(-L * 0.08) + V((0, R, 0)), V((0, 1, 0)), nps[3], Mt["steel_grey"], P, 0.2)
    if not vertical:
        for t in (L * 0.15, L * 0.7):
            boxm(name + "_saddle", (0.18, D * 0.9, zc - R * 0.5), o(t) + V((0, 0, -zc + (zc - R * 0.5) / 2)), Mt["steel_grey"], parent=P)
    bpy.context.view_layer.update(); return root

def tank(name, c, D, H, Mt, bund=None, parent=None):
    """Vertical cone-roof storage tank: course seams, roof with handrail, caged ladder, nozzles, manway, breather valve,
    nitrogen blanket regulator, level transmitter. bund=(x0, y0, x1, y1) draws a concrete bund wall with a step stile."""
    R = D / 2; x, y = c
    boxm(name + "_ring", (D + 0.6, D + 0.6, 0.3), (x, y, 0.15), Mt["concrete"], parent=parent, bevel=0.02) if False else lathe(name + "_ring", [(R + 0.3, 0), (R + 0.3, 0.3), (0, 0.3)], Mt["concrete"], (x, y, 0), (0, 0, 0), 64, parent)
    lathe(name + "_shell", [(R, 0.3), (R, 0.3 + H)], Mt["ss"], (x, y, 0), (0, 0, 0), 80, parent, cap=False)
    z = 0.3 + 1.8
    while z < 0.3 + H: lathe(name + "_seam", [(R + 0.003, z - 0.006), (R + 0.003, z + 0.006)], Mt["ss"], (x, y, 0), (0, 0, 0), 80, parent, cap=False); z += 1.8
    lathe(name + "_roof", [(R + 0.03, 0.3 + H), (R + 0.03, 0.3 + H + 0.03), (0.3, 0.3 + H + R * 0.2), (0, 0.3 + H + R * 0.2)], Mt["ss"], (x, y, 0), (0, 0, 0), 80, parent)
    top = 0.3 + H
    cu = bpy.data.curves.new(name + "_roofrail", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("POLY"); sp.points.add(24)
    for k in range(25):
        a = math.radians(160 + 100 * k / 24); sp.points[k].co = (x + (R - 0.05) * math.cos(a), y + (R - 0.05) * math.sin(a), top + 1.05, 1)
    cu.bevel_depth = 0.018; o = bpy.data.objects.new(name + "_roofrail", cu); o.data.materials.append(Mt["yellow"]); link(o, parent)
    for k in range(0, 25, 4):
        a = math.radians(160 + 100 * k / 24); rod(name + f"_rp{k}", (x + (R - 0.05) * math.cos(a), y + (R - 0.05) * math.sin(a), top + 0.03), (x + (R - 0.05) * math.cos(a), y + (R - 0.05) * math.sin(a), top + 1.05), 0.02, Mt["yellow"], 8, parent)
    a = math.radians(210); ladder(name + "_ladder", (x + (R + 0.25) * math.cos(a), y + (R + 0.25) * math.sin(a), 0.3), top, 210, Mt, True, parent)
    nozzle(name + "_inlet", (x + R * math.cos(math.radians(330)), y + R * math.sin(math.radians(330)), top - 0.5), (math.cos(math.radians(330)), math.sin(math.radians(330)), 0), 3, Mt["ss"], parent, 0.25)
    nozzle(name + "_outlet", (x + R * math.cos(math.radians(300)), y + R * math.sin(math.radians(300)), 0.6), (math.cos(math.radians(300)), math.sin(math.radians(300)), 0), 3, Mt["ss"], parent, 0.3)
    nozzle(name + "_mw", (x + R * math.cos(math.radians(30)), y + R * math.sin(math.radians(30)), 1.0), (math.cos(math.radians(30)), math.sin(math.radians(30)), 0), 24, Mt["ss"], parent, 0.25)
    nozzle(name + "_vent", (x + 0.5, y, top + R * 0.2 - 0.1), (0, 0, 1), 4, Mt["ss"], parent, 0.2)
    boxm(name + "_pvrv", (0.32, 0.32, 0.22), (x + 0.5, y, top + R * 0.2 + 0.25), Mt["steel_grey"], parent=parent, bevel=0.02)
    transmitter(name + "_LT", V((x, y, top + R * 0.2)), (0, -1, 0), parent, Mt)
    if bund:
        x0, y0, x1, y1 = bund; hgt = 1.1; t = 0.25
        for (ax0, ay0, ax1, ay1) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
            mx, my = (ax0 + ax1) / 2, (ay0 + ay1) / 2; L_ = math.hypot(ax1 - ax0, ay1 - ay0) + t
            boxm(name + "_bund", (L_ if ay0 == ay1 else t, t if ay0 == ay1 else L_, hgt), (mx, my, hgt / 2), Mt["brick"], parent=parent, bevel=0.01)
        boxm(name + "_bundfloor", (x1 - x0, y1 - y0, 0.05), ((x0 + x1) / 2, (y0 + y1) / 2, 0.025), Mt["concrete"], parent=parent, bevel=0)
        for s in range(4):                           # step stile over the bund wall
            boxm(name + f"_stair{s}", (0.8, 0.3, 0.02), ((x0 + x1) / 2, y0 - 0.45 - 0.3 * (3 - s) + 0.0, 0.27 * (s + 1)), Mt["grating"], parent=parent, bevel=0)
    return top

# =====================================================================================================  steel, racks, ground
def hbeam(name, a, b, size, m, parent=None):
    """Universal H/I section between two points (flanges + web)."""
    a, b = V(a), V(b); d = b - a; L = d.length; q = d.to_track_quat("Z", "Y"); rot = q.to_euler(); mid = (a + b) / 2
    root = bpy.data.objects.new(name, None); link(root, parent); root.location = mid; root.rotation_euler = rot
    boxm(name + "_w", (0.012, size * 0.9, L), (0, 0, 0), m, parent=root, bevel=0.002)
    for s in (-1, 1): boxm(name + f"_f{s}", (size * 0.9, 0.014, L), (0, s * size * 0.45, 0), m, parent=root, bevel=0.002)
    return root

def pipe_rack(name, x0, x1, y, Mt, levels=(4.5, 6.0), bay=6.0, width=6.0, parent=None):
    """Two-tier steel pipe rack along X: columns on concrete pedestals, beams, longitudinal ties, bracing."""
    xs = [x0 + bay * i for i in range(int((x1 - x0) / bay) + 1)]
    for x in xs:
        for s in (-1, 1):
            boxm(name + "_ped", (0.6, 0.6, 0.4), (x, y + s * width / 2, 0.2), Mt["concrete"], parent=parent)
            hbeam(name + "_col", (x, y + s * width / 2, 0.4), (x, y + s * width / 2, levels[-1] + 0.2), 0.3, Mt["steel_grey"], parent)
        for lv in levels: hbeam(name + "_beam", (x, y - width / 2, lv), (x, y + width / 2, lv), 0.25, Mt["steel_grey"], parent)
    for i in range(len(xs) - 1):
        for s in (-1, 1):
            hbeam(name + "_tie", (xs[i], y + s * width / 2, levels[-1]), (xs[i + 1], y + s * width / 2, levels[-1]), 0.2, Mt["steel_grey"], parent)
            if i % 2 == 0: rod(name + "_brace", (xs[i], y + s * width / 2, 0.6), (xs[i + 1], y + s * width / 2, levels[0] - 0.2), 0.04, Mt["steel_grey"], 8, parent)

def ground(x0, y0, x1, y1, Mt, kind="paving", joint=3.0):
    """Ground slab with saw-cut joints (paving) or plain; outdoors use paving or asphalt, indoors epoxy."""
    boxm("ground_" + kind, (x1 - x0, y1 - y0, 0.2), ((x0 + x1) / 2, (y0 + y1) / 2, -0.1), Mt["paving"] if kind == "paving" else Mt[kind], bevel=0)
    if kind in ("paving", "asphalt") and not bpy.data.objects.get("ground_far"):   # land to the horizon around the site
        boxm("ground_far", (1200, 1200, 0.2), (0, 0, -0.13), mat("far_land", (0.36, 0.35, 0.30), 0.97, noise=0.05, bump=0.4), bevel=0)
    if kind == "paving":
        x = x0 + joint
        jm = mat("joint", (0.30, 0.30, 0.29), 0.95)
        while x < x1: boxm("joint", (0.008, y1 - y0, 0.003), (x, (y0 + y1) / 2, 0.001), jm, bevel=0); x += joint
        y = y0 + joint
        while y < y1: boxm("joint", (x1 - x0, 0.008, 0.003), ((x0 + x1) / 2, y, 0.001), jm, bevel=0); y += joint

def trench(name, x0, x1, y, Mt):
    """Covered drain trench with grating along X."""
    boxm(name, (x1 - x0, 0.4, 0.02), ((x0 + x1) / 2, y, 0.01), Mt["grating"], bevel=0)

# =====================================================================================================  people
def character(path, loc, yaw_deg=0, height=1.75):
    """Place a person. HSCR people (people.py presets, or the old file names they replace) are built from MPFB bodies with
    their own work clothes and the HSCR logo; any other rigged FBX/GLB is imported and scaled to height. Returns the armature."""
    import people_anim as PA
    pr = PA.preset_for(path)
    if pr: return PA.place(pr, loc, yaw_deg)
    p = find_asset(path) or path
    if p.endswith(".zip"):
        d = p[:-4] + "_x"
        if not os.path.isdir(d): zipfile.ZipFile(p).extractall(d)
        p = (glob.glob(os.path.join(d, "**", "*.fbx"), recursive=True) + glob.glob(os.path.join(d, "**", "*.glb"), recursive=True) + glob.glob(os.path.join(d, "**", "*.gltf"), recursive=True))[0]
    before = set(bpy.data.objects)
    if p.lower().endswith(".fbx"): bpy.ops.import_scene.fbx(filepath=p, automatic_bone_orientation=False)
    else: bpy.ops.import_scene.gltf(filepath=p)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next((o for o in new if o.type == "ARMATURE"), None); root = arm or next(o for o in new if o.parent is None)
    bpy.context.view_layer.update()
    zs = [(o.matrix_world @ V(c)).z for o in new if o.type == "MESH" for c in o.bound_box]
    h = max(zs) - min(zs) if zs else 1.75
    for o in new:
        if o.animation_data: o.animation_data_clear()           # drop animation baked into the character file
        if o.parent is None and o is not root: o.parent = root
    if arm:
        for pb in arm.pose.bones: pb.matrix_basis = mathutils.Matrix()
    root.scale = [s * height / h for s in root.scale]; root.location = loc; root.rotation_euler = (root.rotation_euler[0], root.rotation_euler[1], math.radians(yaw_deg))
    bpy.context.view_layer.update()                     # stand the feet on the floor: lowest mesh point at loc.z
    zmin = min((o.matrix_world @ V(c)).z for o in new if o.type == "MESH" for c in o.bound_box)
    root.location.z += V(loc).z - zmin
    for o in new:
        if o.type == "MESH":
            for slot in o.material_slots:            # matte skin and cloth: no plastic shine
                if slot.material and slot.material.node_tree:
                    for n in slot.material.node_tree.nodes:
                        if n.type == "BSDF_PRINCIPLED": n.inputs["Roughness"].default_value = max(0.55, n.inputs["Roughness"].default_value)
    return root

def _norm(n):
    n = n.split(":")[-1].split("|")[-1].replace("mixamorig", "").replace("_", "").lower()
    return n.replace("spine0", "spine").replace("spine02", "spine2")

def animate(arm, anim_fbx, start=1, end=None, loop=True, speed=1.0):
    """Play a Mixamo animation (FBX from assets/Animations) on a character by retargeting it (works across rest poses):
    for each frame, every bone with a matching name copies the source bone's rotation change from its rest pose."""
    if not arm or arm.type != "ARMATURE": print("[hscr] not an armature, no animation"); return
    if "hscr_mpfb" in arm:                       # HSCR people: retarget with foot locking (people_anim)
        import people_anim as PA
        p = find_asset(anim_fbx) or anim_fbx; end = end or bpy.context.scene.frame_end
        if "hscr_route" in arm and "walk" in os.path.basename(p).lower():
            pts = [V(q) for q in arm["hscr_route"]]; PA.walk(arm, pts, p, start, end, STATE["fps"])
        else: PA.play(arm, p, start, end, speed, loop, STATE["fps"])
        return
    p = find_asset(anim_fbx) or anim_fbx; before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=p, automatic_bone_orientation=False)
    src = next(o for o in bpy.data.objects if o not in before and o.type == "ARMATURE"); act = src.animation_data.action
    for o in [o for o in bpy.data.objects if o not in before and o is not src]: o.parent = src
    f0, f1 = [int(x) for x in act.frame_range]; end = end or bpy.context.scene.frame_end
    tb = {_norm(b.name): b.name for b in arm.pose.bones}; pairs = [(b.name, tb[_norm(b.name)]) for b in src.pose.bones if _norm(b.name) in tb]
    if len(pairs) < 10: print("[hscr] animation bones do not match this character:", anim_fbx, len(pairs)); return
    sc = bpy.context.scene; bpy.context.view_layer.update(); order = [p for p in pairs]; order.sort(key=lambda pr: len(arm.pose.bones[pr[1]].parent_recursive))
    hips_s = min(pairs, key=lambda pr: len(src.pose.bones[pr[0]].parent_recursive))[0]
    src_scale = src.matrix_world.to_scale()
    # where the character is and which way it faces at every frame (walk() keys are set before animate()), so the source
    # skeleton is turned the same way: limb directions are then copied in the character's own frame, whichever way it faces
    place = {}
    for fr in range(start, end + 1): sc.frame_set(fr); place[fr] = (arm.matrix_world.copy(), arm.matrix_world.translation.copy(), arm.rotation_euler[2])
    src0 = src.matrix_world.copy(); src0.translation = V((0, 0, 0))      # the animation skeleton's own import rotation and scale
    rest_local_s = {s: src.data.bones[s].matrix_local.to_quaternion() for s, t in pairs}
    rest_local_t = {t: arm.data.bones[t].matrix_local.to_quaternion() for s, t in pairs}
    for fr in range(start, end + 1):
        k = f0 + ((fr - start) * speed) % (f1 - f0) if loop else min(f1, f0 + (fr - start) * speed)
        sc.frame_set(int(k)); Mw, loc, yaw = place[fr]; armq = Mw.to_quaternion()
        src.matrix_world = mathutils.Matrix.Translation(loc) @ mathutils.Matrix.Rotation(yaw, 4, "Z") @ src0; bpy.context.view_layer.update()
        srcq = src.matrix_world.to_quaternion()
        for s, t in order:
            ms = src.matrix_world @ src.pose.bones[s].matrix; qs = ms.to_quaternion(); pb = arm.pose.bones[t]
            rest_s = srcq @ rest_local_s[s]; rest_t = armq @ rest_local_t[t]
            core = any(n in s.lower() for n in ("spine", "neck", "head"))
            if s == hips_s or core:                               # pelvis, spine, neck, head: rotation change from rest (keeps posture upright)
                target_world = (qs @ rest_s.inverted()) @ rest_t
            else:                                                 # limbs: point the bone where the source bone points
                src_dir = (ms.to_3x3() @ V((0, 1, 0))).normalized()
                rest_dir = (rest_t.to_matrix() @ V((0, 1, 0))).normalized()
                target_world = rest_dir.rotation_difference(src_dir) @ rest_t
            mw = armq.inverted() @ target_world
            pb.matrix = mathutils.Matrix.LocRotScale(pb.matrix.to_translation(), mw, V((1, 1, 1)))
            bpy.context.view_layer.update()
            pb.keyframe_insert("rotation_quaternion", frame=fr) if pb.rotation_mode == "QUATERNION" else pb.keyframe_insert("rotation_euler", frame=fr)
    bpy.data.objects.remove(src, do_unlink=True)

def walk(arm, pts, t0, t1):
    """Move a character along points between t0 and t1 (seconds), facing the direction of travel. Use with animate(...Walking.fbx)."""
    if "hscr_mpfb" in arm:                       # HSCR people: the route is walked in animate(), with the planted foot locked
        arm["hscr_route"] = [list(V(p)) for p in pts]; d = V(pts[1]) - V(pts[0]); arm.rotation_euler[2] = math.atan2(d.y, d.x) + PI / 2; return
    fps = STATE["fps"]; pts = [V(p) for p in pts]; L = [0]
    for i in range(1, len(pts)): L.append(L[-1] + (pts[i] - pts[i - 1]).length)
    n = max(2, int((t1 - t0) * fps / 6))
    for k in range(n + 1):
        s = L[-1] * k / n; i = max(1, next((j for j in range(1, len(L)) if L[j] >= s), len(L) - 1)); f = (s - L[i - 1]) / max(1e-6, L[i] - L[i - 1])
        p = pts[i - 1].lerp(pts[i], f); d = pts[i] - pts[i - 1]; fr = int(t0 * fps + (t1 - t0) * fps * k / n) + 1
        arm.location = p; arm.rotation_euler[2] = math.atan2(d.y, d.x) + PI / 2; arm.keyframe_insert("location", frame=fr); arm.keyframe_insert("rotation_euler", frame=fr)

# =====================================================================================================  camera
def camera_path(keys):
    """Camera keys: list of dict(t=seconds, pos=(x,y,z), look=(x,y,z), lens=mm, cut=False).
    Between keys the camera moves smoothly (ease in/out); cut=True jumps to this key with no move."""
    cam = STATE["cam"]; fps = STATE["fps"]; tgt = bpy.data.objects.new("cam_target", None); link(tgt)
    tr = cam.constraints.new("TRACK_TO"); tr.target = tgt; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    for i, k in enumerate(keys):
        fr = int(round(k["t"] * fps)) + 1
        if k.get("cut") and i > 0:
            prev = keys[i - 1]; pf = fr - 1
            cam.location = prev["pos"]; tgt.location = prev["look"]; cam.data.lens = prev.get("lens", 35)
            for o, path in ((cam, "location"), (tgt, "location")): o.keyframe_insert(path, frame=pf)
            cam.data.keyframe_insert("lens", frame=pf)
        cam.location = k["pos"]; tgt.location = k["look"]; cam.data.lens = k.get("lens", 35)
        cam.keyframe_insert("location", frame=fr); tgt.keyframe_insert("location", frame=fr); cam.data.keyframe_insert("lens", frame=fr)
    for data in (cam.animation_data, tgt.animation_data, cam.data.animation_data):
        act = data.action
        for fc in getattr(act, "fcurves", []) or _fcurves(act):
            for kp in fc.keyframe_points: kp.interpolation = "BEZIER"; kp.easing = "AUTO"
    for i, k in enumerate(keys):                 # constant across cuts: the frame before a cut holds, then jumps
        if k.get("cut") and i > 0:
            fr = int(round(k["t"] * fps)) + 1
            for data in (cam.animation_data, tgt.animation_data, cam.data.animation_data):
                for fc in getattr(data.action, "fcurves", []) or _fcurves(data.action):
                    for kp in fc.keyframe_points:
                        if int(kp.co.x) == fr - 1: kp.interpolation = "CONSTANT"

def _fcurves(act):
    """Blender 4.4+/5.x layered actions keep f-curves in channelbags."""
    out = []
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out.extend(cb.fcurves)
    except Exception: pass
    return out

# =====================================================================================================  overlay records (drawn after rendering by overlay.py)
def project(p):
    """World point -> normalised screen (x, y) for the current frame, y down; None if behind the camera."""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene; co = world_to_camera_view(sc, STATE["cam"], V(p))
    if co.z <= 0: return None
    return (co.x, 1 - co.y)

def label(text, at, t0, t1, side="right"):
    """A label with a leader line to a 3D point, shown from t0 to t1 (s). Screen positions are computed per frame."""
    STATE["overlay"].append(dict(text=text, at=list(at), t0=t0, t1=t1, side=side))

def caption_lines(lines):
    """Narration captions: list of (t0, t1, text). Also written to the SRT by the assembly step."""
    STATE["captions"] = [dict(t0=a, t1=b, text=t) for a, b, t in lines]

def title(text, t0, t1, sub=""):
    STATE["titles"].append(dict(text=text, sub=sub, t0=t0, t1=t1))

def bake_overlay():
    """Compute every label's screen position for every frame (call after the camera is set, before finish)."""
    sc = bpy.context.scene; fps = STATE["fps"]
    for lb in STATE["overlay"]:
        pos = {}
        for fr in range(max(1, int(lb["t0"] * fps)), min(sc.frame_end, int(lb["t1"] * fps)) + 1):
            sc.frame_set(fr); pos[fr] = project(lb["at"])
        lb["pos"] = pos

def building(name, x0, y0, x1, y1, h, Mt, windows=True, door=None):
    """Industrial building: insulated sandwich-panel walls with vertical panel joints, parapet, roof, louvres; optional roller door."""
    wm = Mt["wall_panel"]; joint = mat("panel_joint", (0.55, 0.56, 0.56), 0.6, 0.3)
    boxm(name, (x1 - x0, y1 - y0, h), ((x0 + x1) / 2, (y0 + y1) / 2, h / 2), wm, bevel=0.02)
    boxm(name + "_plinth", (x1 - x0 + 0.04, y1 - y0 + 0.04, 0.6), ((x0 + x1) / 2, (y0 + y1) / 2, 0.3), Mt["concrete"], bevel=0.01)
    boxm(name + "_parapet", (x1 - x0 + 0.1, y1 - y0 + 0.1, 0.25), ((x0 + x1) / 2, (y0 + y1) / 2, h + 0.1), mat("coping", (0.45, 0.47, 0.48), 0.5, 0.4), bevel=0.01)
    for (ax, ay, bx, by, nx, ny) in ((x0, y0, x1, y0, 0, -1), (x1, y0, x1, y1, 1, 0), (x1, y1, x0, y1, 0, 1), (x0, y1, x0, y0, -1, 0)):
        L = math.hypot(bx - ax, by - ay); n = int(L / 1.0)
        for k in range(1, n):
            t = k / n; px, py = ax + (bx - ax) * t + nx * 0.01, ay + (by - ay) * t + ny * 0.01
            boxm(name + "_pj", (0.02 if ny else 0.03, 0.03 if ny else 0.02, h - 0.7), (px, py, 0.6 + (h - 0.7) / 2), joint, bevel=0)
        if windows:
            for k in range(1, max(2, int(L / 8))):
                t = k / max(2, int(L / 8)); px, py = ax + (bx - ax) * t + nx * 0.03, ay + (by - ay) * t + ny * 0.03
                boxm(name + "_louvre", (1.2 if ny else 0.05, 0.05 if ny else 1.2, 0.8), (px, py, h * 0.72), mat("louvre", (0.3, 0.32, 0.33), 0.5, 0.3), bevel=0.005)
    if door:
        dx, dy, w, hh, nx, ny = door
        boxm(name + "_door", (w if ny else 0.06, 0.06 if ny else w, hh), (dx, dy, hh / 2), mat("roller_door", (0.6, 0.62, 0.63), 0.45, 0.5, noise=8), bevel=0.01)

def fence(name, pts, Mt, h=2.4):
    """Chain-link security fence: posts every 3 m, top rail and a semi-transparent mesh."""
    mesh_m = mat("chainlink", (0.5, 0.52, 0.5), 0.6, 0.6, alpha=0.35)
    for i in range(len(pts) - 1):
        a, b = V(pts[i]), V(pts[i + 1]); L = (b - a).length; n = max(1, int(L / 3))
        for k in range(n + 1): p = a.lerp(b, k / n); rod(name + "_post", (p.x, p.y, 0), (p.x, p.y, h), 0.03, Mt["galv"], 8)
        rod(name + "_rail", (a.x, a.y, h), (b.x, b.y, h), 0.02, Mt["galv"], 8)
        boxm(name + "_mesh", ((b - a).length if abs(b.y - a.y) < 1e-6 else 0.005, 0.005 if abs(b.y - a.y) < 1e-6 else (b - a).length, h - 0.1), ((a.x + b.x) / 2, (a.y + b.y) / 2, (h - 0.1) / 2 + 0.05), mesh_m, bevel=0)

# =====================================================================================================  tags (named points for cameras and labels)
TAGS = {}
def tag(name, pos, look=None):
    """Register a named point. Shot JSON refers to tags (e.g. "P-104A", "C-102.top") instead of coordinates."""
    TAGS[name] = dict(pos=list(map(float, pos)), look=list(map(float, look or pos)))

def where(t):
    """A tag name, 'tag+dx,dy,dz', or a coordinate list -> Vector."""
    if isinstance(t, (list, tuple)): return V(t)
    off = V((0, 0, 0))
    if "+" in t: t, o = t.split("+", 1); off = V([float(x) for x in o.split(",")])
    if t not in TAGS: raise KeyError(f"unknown tag {t!r}; known: {sorted(TAGS)[:60]}")
    return V(TAGS[t]["pos"]) + off

# =====================================================================================================  air side: ducts, fans, coils, plate exchanger
def duct(name, pts, w, h, Mt, supports=True, parent=None):
    """Rectangular galvanised duct through orthogonal points (centre line), flanged joints every 1.5 m, elbows at corners,
    supports to the ground (a goal-post frame) every 4 m on horizontal runs."""
    pts = [V(p) for p in pts]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; d = b - a; L = d.length; u = d.normalized(); mid = (a + b) / 2
        vert = abs(u.z) > 0.9
        xa = V((1, 0, 0)) if vert else V((0, 0, 1)).cross(u).normalized(); ya = u.cross(xa).normalized()
        rot = mathutils.Matrix((xa, ya, u)).transposed().to_euler()     # local Z along the run, local X across it (width), local Y = height
        boxm(f"{name}_{i}", (w, h, L + (h if i else 0) * 0), mid, Mt["galv"], rot, parent, 0.01)
        n = int(L / 1.5)
        for k in range(1, n + 1):
            p = a + u * min(L - 0.05, k * 1.5); boxm(f"{name}_{i}_fl{k}", (w + 0.08, h + 0.08, 0.04), p, Mt["galv"], rot, parent, 0.005)
        if supports and not vert:
            k = 2.0
            while k < L - 0.5:
                p = a + u * k; side = u.cross(V((0, 0, 1))).normalized()
                for s in (-1, 1):
                    q = p + side * (w / 2 + 0.12) * s
                    if q.z - h / 2 > 0.3: hbeam(f"{name}_sup", (q.x, q.y, 0), (q.x, q.y, q.z - h / 2), 0.15, Mt["steel_grey"], parent)
                if p.z - h / 2 > 0.3: hbeam(f"{name}_supb", p + side * (w / 2 + 0.12) - V((0, 0, h / 2 + 0.08)), p - side * (w / 2 + 0.12) - V((0, 0, h / 2 + 0.08)), 0.15, Mt["steel_grey"], parent)
                k += 4.0
        if i > 0:                                         # elbow block at the corner
            boxm(f"{name}_el{i}", (w + 0.02, h + 0.02, h + 0.02) if not vert else (w + 0.02, h + 0.02, w + 0.02), a, Mt["galv"], (0, 0, 0), parent, 0.02)

def fan(name, c, yaw_deg, Mt, size=1.6, kw=45, parent=None):
    """Centrifugal fan: scroll housing (spiral), inlet cone with flange, rectangular outlet, belt guard, motor on a common skid."""
    root = bpy.data.objects.new(name, None); link(root, parent); root.location = c; root.rotation_euler = (0, 0, math.radians(yaw_deg)); P = root
    R = size / 2; zc = R + 0.45
    boxm(name + "_plinth", (size * 2.6, size * 1.1, 0.25), (size * 0.5, 0, 0.125), Mt["concrete"], parent=P)
    boxm(name + "_skid", (size * 2.4, size * 0.95, 0.18), (size * 0.5, 0, 0.34), Mt["steel_grey"], parent=P)
    bm = bmesh.new(); n = 48; front = []; back = []
    for k in range(n + 1):                                # spiral scroll: radius grows 35% round the turn
        a = 2 * PI * k / n * 0.92; r = R * (0.78 + 0.35 * k / n)
        front.append(bm.verts.new((r * math.cos(a), -size * 0.28, zc + r * math.sin(a)))); back.append(bm.verts.new((r * math.cos(a), size * 0.28, zc + r * math.sin(a))))
    for k in range(n): bm.faces.new((front[k], front[k + 1], back[k + 1], back[k]))
    cf = bm.verts.new((0, -size * 0.28, zc)); cb = bm.verts.new((0, size * 0.28, zc))
    for k in range(n): bm.faces.new((cf, front[k + 1], front[k])); bm.faces.new((cb, back[k], back[k + 1]))
    o = mesh_obj(name + "_scroll", bm, Mt["steel_green"], P); 
    lathe(name + "_inlet", [(R * 0.45, 0), (R * 0.55, 0.15), (R * 0.62, 0.3), (R * 0.7, 0.31), (R * 0.7, 0.35)], Mt["steel_green"], (0, -size * 0.28, zc), (PI / 2, 0, 0), 40, P)
    r_end = R * 1.13; boxm(name + "_outlet", (R * 0.7, size * 0.56, R * 0.9), (r_end * 0.62, 0, zc + r_end * 0.75 + R * 0.25), Mt["steel_green"], parent=P, bevel=0.01)
    lathe(name + "_brg", [(0.12, 0), (0.12, 0.4), (0.05, 0.42)], Mt["steel_grey"], (0, size * 0.28, zc), (-PI / 2, 0, 0), 24, P)
    boxm(name + "_belt", (0.25, 0.35, zc - 0.2), (0.0, size * 0.28 + 0.45, zc / 2 + 0.25), Mt["yellow"], parent=P, bevel=0.02)
    motor(name + "_m", V((size * 1.2, size * 0.28 + 0.45, 0.43 + 0.25)), V((-1, 0, 0)), kw, P, Mt)
    for s in (-1, 1): boxm(name + f"_leg{s}", (0.15, 0.15, zc - R * 0.9 - 0.43), (s * R * 0.6, 0, 0.43 + (zc - R * 0.9 - 0.43) / 2), Mt["steel_green"], parent=P)
    bpy.context.view_layer.update()
    return dict(inlet=root.matrix_world @ V((0, -size * 0.28 - 0.35, zc)), outlet=root.matrix_world @ V((r_end * 0.62, 0, zc + r_end * 0.75 + R * 0.7)))

def coil_housing(name, c, L, W, H, Mt, kind="CW", parent=None):
    """Air cooling coil in a duct housing: casing with stiffeners, access door, header boxes with CW in/out nozzles, drain pan and drain."""
    x, y, z = c
    boxm(name + "_casing", (L, W, H), (x, y, z), Mt["galv"], bevel=0.02, parent=parent)
    for k in range(1, int(L / 0.6)):
        boxm(name + "_st", (0.05, W + 0.04, 0.05), (x - L / 2 + k * 0.6, y, z + H / 2 + 0.01), Mt["galv"], parent=parent, bevel=0)
        boxm(name + "_sts", (0.05, 0.05, H), (x - L / 2 + k * 0.6, y - W / 2 - 0.02, z), Mt["galv"], parent=parent, bevel=0)
    boxm(name + "_door", (0.6, 0.03, 0.9), (x + L * 0.25, y - W / 2 - 0.02, z), Mt["steel_grey"], parent=parent, bevel=0.01)
    for s in (-1, 1): cyl(name + "_hinge", 0.012, 0.08, (x + L * 0.25 - 0.3, y - W / 2 - 0.04, z + s * 0.3), Mt["bolt"], (0, 0, 0), 8, parent)
    boxm(name + "_header", (0.35, 0.3, H * 0.9), (x, y + W / 2 + 0.15, z), Mt["steel_green"] if kind == "CW" else Mt["pump_blue"], parent=parent, bevel=0.01)
    for dz, tg in ((-H * 0.3, "in"), (H * 0.3, "out")):
        nozzle(name + "_" + tg, (x, y + W / 2 + 0.3, z + dz), (0, 1, 0), 3, Mt["steel_grey"], parent, 0.2)
    boxm(name + "_pan", (L * 0.9, W + 0.1, 0.1), (x, y, z - H / 2 - 0.05), Mt["ss"], parent=parent, bevel=0.005)
    rod(name + "_drain", (x - L * 0.4, y, z - H / 2 - 0.1), (x - L * 0.4, y, 0.3), 0.025, Mt["ss"], 12, parent)
    for s in (-1, 1):
        for t in (-1, 1): hbeam(name + "_leg", (x + s * L * 0.4, y + t * W * 0.4, 0), (x + s * L * 0.4, y + t * W * 0.4, z - H / 2 - 0.1), 0.15, Mt["steel_grey"], parent)

def plate_hx(name, c, L, W, H, Mt, parent=None):
    """Air-to-air plate heat exchanger: deep casing with corner posts, bolted access panels and four flanged duct connections."""
    x, y, z = c
    boxm(name + "_body", (L, W, H), (x, y, z), mat("hx_casing", (0.62, 0.64, 0.63), 0.5, 0.5, noise=0.8), bevel=0.03, parent=parent)
    for s in (-1, 1):
        for t in (-1, 1): boxm(name + "_post", (0.1, 0.1, H + 0.05), (x + s * L / 2, y + t * W / 2, z), Mt["steel_grey"], parent=parent, bevel=0.005)
    for k in range(3):
        px = x - L / 2 + L * (k + 0.5) / 3; boxm(name + f"_pnl{k}", (L / 3 - 0.15, 0.03, H - 0.4), (px, y - W / 2 - 0.02, z), mat("hx_panel", (0.58, 0.6, 0.6), 0.5, 0.5), parent=parent, bevel=0.01)
        for s in (-1, 1):
            for t in (-1, 1): cyl(name + "_pb", 0.012, 0.03, (px + s * (L / 6 - 0.12), y - W / 2 - 0.04, z + t * (H / 2 - 0.25)), Mt["bolt"], (PI / 2, 0, 0), 8, parent)
    for s in (-1, 1):
        for t in (-1, 1): hbeam(name + "_leg", (x + s * L * 0.45, y + t * W * 0.45, 0), (x + s * L * 0.45, y + t * W * 0.45, z - H / 2), 0.2, Mt["steel_grey"], parent)

def vac_skid(name, c, yaw, Mt, parent=None):
    """Liquid-ring vacuum package: skid, liquid-ring pump with motor, separator vessel, seal-liquid cooler, inlet knock-out pot."""
    root = bpy.data.objects.new(name, None); link(root, parent); root.location = c; root.rotation_euler = (0, 0, math.radians(yaw)); P = root
    boxm(name + "_plinth", (3.4, 2.2, 0.2), (0, 0, 0.1), Mt["concrete"], parent=P); boxm(name + "_skid", (3.2, 2.0, 0.16), (0, 0, 0.28), Mt["steel_grey"], parent=P)
    lathe(name + "_lrp", [(0.3, -0.3), (0.34, -0.25), (0.34, 0.25), (0.3, 0.3)], Mt["pump_blue"], (-0.7, 0.4, 0.75), (0, PI / 2, 0), 40, P)
    motor(name + "_m", V((-0.2, 0.4, 0.75)), V((-1, 0, 0)), 15, P, Mt)
    lathe(name + "_sep", [(0, 0)] + [(r, 0.4 + 0.25 - z) for r, z in ell_head(0.45, 8)][::-1][:1] + [(0.45, 0.45), (0.45, 1.9)] + [(r, 1.9 + z) for r, z in ell_head(0.45)], Mt["ss"], (0.9, -0.4, 0.36), (0, 0, 0), 40, P)
    for k in range(3): rod(name + f"_sleg{k}", (0.9 + 0.35 * math.cos(2 * PI * k / 3), -0.4 + 0.35 * math.sin(2 * PI * k / 3), 0.36), (0.9 + 0.35 * math.cos(2 * PI * k / 3), -0.4 + 0.35 * math.sin(2 * PI * k / 3), 0.85), 0.03, Mt["ss"], 8, P)
    exchanger(name + "_cooler", (-0.6, -0.6, 0.36), 0.25, 1.4, Mt, 0, P)
    pipe(name + "_p1", [(-0.7, 0.4, 1.1), (-0.7, 0.4, 1.6), (0.9, 0.4, 1.6), (0.9, -0.4 + 0.47, 1.6)], 2, Mt["ss"], (False, False), parent=P)
    nozzle(name + "_sep_in", (0.9, -0.4 + 0.45, 1.6), (0, 1, 0), 2, Mt["ss"], P, 0.02)
    bpy.context.view_layer.update(); return root

def structure(name, x0, y0, x1, y1, decks, Mt, stair_side="W", parent=None):
    """Steel structure: columns on pedestals, deck beams, grating decks with handrails and toe plates, a stair to each deck."""
    xs = [x0, x1] if x1 - x0 <= 7 else [x0, (x0 + x1) / 2, x1]; ys = [y0, y1]; top = max(decks)
    for x in xs:
        for y in ys:
            boxm(name + "_ped", (0.6, 0.6, 0.35), (x, y, 0.17), Mt["concrete"], parent=parent)
            hbeam(name + "_col", (x, y, 0.35), (x, y, top + 1.1), 0.3, Mt["steel_grey"], parent)
    for z in decks:
        for y in ys: hbeam(name + "_bx", (x0, y, z), (x1, y, z), 0.3, Mt["steel_grey"], parent)
        for x in xs: hbeam(name + "_by", (x, y0, z), (x, y1, z), 0.3, Mt["steel_grey"], parent)
        boxm(name + "_deck", (x1 - x0 + 0.3, y1 - y0 + 0.3, 0.03), ((x0 + x1) / 2, (y0 + y1) / 2, z + 0.17), Mt["grating"], parent=parent, bevel=0)
        for (ax, ay, bx, by) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x0, y1, x1, y1)):
            for hh, rr in ((0.55, 0.016), (1.1, 0.02)): rod(name + "_hr", (ax, ay, z + 0.17 + hh), (bx, by, z + 0.17 + hh), rr, Mt["yellow"], 8, parent)
            n = max(1, int(math.hypot(bx - ax, by - ay) / 1.8))
            for k in range(n + 1): p = V((ax, ay, z)).lerp(V((bx, by, z)), k / n); rod(name + "_hp", (p.x, p.y, z + 0.17), (p.x, p.y, z + 1.27), 0.022, Mt["yellow"], 8, parent)
    # switchback stair tower on the west side: two flights per deck (risers about 0.19 m, 40 degrees), side by side in two lanes,
    # landings at both ends spanning both lanes and touching the deck, channel stringers, treads with nosings, handrails with posts
    sg = -1 if stair_side == "W" else 1; xe = x0 if sg < 0 else x1          # the stair tower stands outside the bay, on its west or east side
    lanes = (xe + sg * 2.3, xe + sg * 1.15); tw = 1.0; ang = math.radians(40)
    yA0, yA1 = y0 - 0.15, y0 + 1.15                                  # landing A (south end), landing B (north end)
    def sloped(nm, x, ya, za, yb, zb_, depth, thick, m):
        L = math.hypot(yb - ya, zb_ - za); th = math.atan2(zb_ - za, yb - ya)
        boxm(nm, (thick, L, depth), (x, (ya + yb) / 2, (za + zb_) / 2), m, rot=(th, 0, 0), parent=parent, bevel=0)
    zs = [0.0]
    for z in sorted(decks): zs += [zs[-1] + (z - zs[-1]) / 2, z]
    run = (zs[1] - zs[0]) / math.tan(ang); yB0 = yA1 + run; yB1 = min(y1 + 0.15, yB0 + 1.3)
    for k in range(1, len(zs)):
        za, zt = zs[k - 1], zs[k]; rise = zt - za; run_k = rise / math.tan(ang); lane = lanes[(k - 1) % 2]
        up_to_A = (k % 2 == 1)                                       # odd flights climb from the B end to the A end
        yl, yh = (yB0, yA1) if up_to_A else (yA1, yB0)                # low end, high end (on the flight's own line)
        n = max(2, round(rise / 0.19)); step = (yh - yl) / n
        for sx in (-tw / 2 - 0.03, tw / 2 + 0.03):                    # stringers (steel channels) under the tread ends
            sloped(name + "_stringer", lane + sx, yl, za + 0.02, yh, zt + 0.12, 0.26, 0.012, Mt["steel_grey"])
        for t in range(1, n):
            yc = yl + step * (t - 0.5) + step * 0.5; zc = za + rise * t / n + 0.15
            boxm(name + "_tread", (tw, abs(step) + 0.04, 0.04), (lane, yc, zc), Mt["grating"], parent=parent, bevel=0)
            boxm(name + "_nosing", (tw, 0.035, 0.05), (lane, yc - math.copysign(abs(step) / 2, step), zc + 0.005), Mt["yellow"], parent=parent, bevel=0)
        for sx in (-tw / 2 - 0.06, tw / 2 + 0.06):                    # handrails: top rail, knee rail, posts about every metre
            for hh, rr in ((1.0, 0.02), (0.5, 0.016)): rod(name + "_shr", (lane + sx, yl, za + 0.17 + hh), (lane + sx, yh, zt + 0.17 + hh), rr, Mt["yellow"], 8, parent)
            m_ = max(2, int(abs(yh - yl) / 1.0))
            for j in range(m_ + 1):
                u = j / m_; yy = yl + (yh - yl) * u; zz = za + rise * u + 0.15
                rod(name + "_shp", (lane + sx, yy, zz), (lane + sx, yy, zz + 1.02), 0.022, Mt["yellow"], 8, parent)
        # landing at the high end, across both lanes and up to the deck edge
        ya_, yb_ = (yA0, yA1) if up_to_A else (yB0, yB1)
        lx0, lx1 = sorted((lanes[0] + sg * (tw / 2 + 0.1), xe + sg * 0.1))
        boxm(name + "_landing", (lx1 - lx0, yb_ - ya_, 0.04), ((lx0 + lx1) / 2, (ya_ + yb_) / 2, zt + 0.15), Mt["grating"], parent=parent, bevel=0)
        hbeam(name + "_lbeam", (lx0, ya_, zt), (lx1, ya_, zt), 0.2, Mt["steel_grey"], parent); hbeam(name + "_lbeam", (lx0, yb_, zt), (lx1, yb_, zt), 0.2, Mt["steel_grey"], parent)
        edge = ya_ if up_to_A else yb_                               # guard rail on the outer edge and the outer side
        for hh, rr in ((1.0, 0.02), (0.5, 0.016)):
            rod(name + "_lhr", (lx0, edge, zt + 0.17 + hh), (lx1, edge, zt + 0.17 + hh), rr, Mt["yellow"], 8, parent)
            xo = lx0 if sg < 0 else lx1
            rod(name + "_lhr", (xo, ya_, zt + 0.17 + hh), (xo, yb_, zt + 0.17 + hh), rr, Mt["yellow"], 8, parent)
        for xx in (lx0, (lx0 + lx1) / 2, lx1): rod(name + "_lhp", (xx, edge, zt + 0.17), (xx, edge, zt + 1.19), 0.022, Mt["yellow"], 8, parent)
        for xx, yy in (((lx0 if sg < 0 else lx1), ya_), ((lx0 if sg < 0 else lx1), yb_)): hbeam(name + "_lcol", (xx, yy, 0.0), (xx, yy, zt), 0.18, Mt["steel_grey"], parent)
    boxm(name + "_stairpad", (tw + 0.6, 1.2, 0.1), (lanes[0], yB0 + 0.6, 0.05), Mt["concrete"], parent=parent, bevel=0)

def screen_image(name, img, c, w, h, facing_yaw_deg, emit=0.55, parent=None):
    """A flat display (monitor, wall screen, laptop) showing an image file; glows softly like a real screen."""
    if img.startswith("screens/"):                       # plant-specific screen first (screens/<plant>/...), then the generic one
        img2 = img.replace("screens/", f"screens/{STATE.get('plant', 'generic')}/", 1)
        p = find_asset(img2) or find_asset(img.replace("screens/", "screens/generic/", 1)) or img
    else: p = find_asset(img) or img
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    if os.path.exists(p):
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(p)
        nt.links.new(tx.outputs["Color"], b.inputs["Base Color"]); nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = emit; b.inputs["Roughness"].default_value = 0.25
    b.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1) if not os.path.exists(p) else b.inputs["Base Color"].default_value
    if os.path.exists(p) and emit > 0: nt.links.remove(next(l for l in nt.links if l.to_socket == b.inputs["Base Color"])); b.inputs["Base Color"].default_value = (0.01, 0.01, 0.01, 1)   # a screen glows; it does not reflect room light (emit=0: a printed sign)
    if emit == 0: b.inputs["Roughness"].default_value = 0.6
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.active_object; o.name = name; o.scale = (w, h, 1)
    o.rotation_euler = (PI / 2, 0, math.radians(facing_yaw_deg + 90)); o.location = c; o.data.materials.append(m)   # facing_yaw: direction the screen faces (270 = south)
    if parent: o.parent = parent
    return o

def ceiling_lights(x0, y0, x1, y1, z, spacing=3.0, power=30):
    """LED panel fixtures (visible housings) that are the real light sources of an indoor room."""
    fm = mat("fixture", (0.9, 0.9, 0.9), 0.4, emit=((1, 0.97, 0.92), 2.5))
    x = x0 + spacing / 2
    while x < x1:
        y = y0 + spacing / 2
        while y < y1:
            boxm("fixture", (1.2, 0.3, 0.04), (x, y, z - 0.02), fm, bevel=0)
            d = bpy.data.lights.new("panel", "AREA"); d.shape = "RECTANGLE"; d.size = 1.2; d.size_y = 0.3; d.energy = power; d.color = (1, 0.97, 0.92)
            o = bpy.data.objects.new("panel", d); link(o); o.location = (x, y, z - 0.05)
            y += spacing
        x += spacing

def clear_view(target, pos, ignore=()):
    """True if nothing (equipment or a person) stands between the camera position and its target."""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); t = V(target); p = V(pos); d = p - t; L = d.length
    hit, loc, n, i, ob, m = sc.ray_cast(dg, t + d.normalized() * 0.35, d.normalized(), distance=max(0.01, L - 0.35))
    return not hit or (ob is not None and ob.name in ignore)

def foreground_blocked(cam_pos, target, lens, wide=True):
    """True if something solid sits close in front of the camera across the middle of the frame (left, centre, right),
    e.g. a steel column filling a third of the picture. Objects in the back half of the view do not count."""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); c = V(cam_pos); t = V(target); d = t - c; L = d.length
    if L < 0.5: return True
    f = d.normalized(); side = f.cross(V((0, 0, 1))); side = side.normalized() if side.length > 1e-6 else V((1, 0, 0))
    half = L * (18.0 / lens) * 0.55
    for k in ((-1, 0), (-0.5, 0), (0.5, 0), (1, 0), (0, -0.4)):
        p = t + side * half * k[0] + V((0, 0, 1)) * half * k[1]; r = (p - c)
        hit, loc, n, i, ob, m = sc.ray_cast(dg, c + r.normalized() * 0.05, r.normalized(), distance=r.length * 0.45)
        if hit and ob is not None and not (ob.parent and ob.parent.type == "ARMATURE"): return True
    return False

def ortho(a, b, z):
    """Orthogonal pipe route at height z from point a to point b (x first, then y)."""
    return [V((a.x, a.y, z)), V((b.x, a.y, z)), V((b.x, b.y, z))]

def seg_hits(a, b, r, ignore=()):
    """Objects a straight pipe of radius r from a to b would pass through (rays along the axis and four sides)."""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); a = V(a); b = V(b); d = b - a; L = d.length
    if L < 0.05: return []
    f = d.normalized(); u = f.cross(V((0, 0, 1))); u = u.normalized() if u.length > 1e-3 else V((1, 0, 0)); w = f.cross(u).normalized()
    hits = []
    for off in (V(), u * r * 1.15, -u * r * 1.15, w * r * 1.15, -w * r * 1.15):
        o = a + off + f * 0.03; left = L - 0.06
        while left > 0:
            hit, loc, n, i, ob, m = sc.ray_cast(dg, o, f, distance=left)
            if not hit: break
            if ob is not None and not any(ob.name.startswith(p) for p in ignore): hits.append((ob.name, loc.copy()))
            step = (loc - o).length + 0.005; o = o + f * step; left -= step
    return hits

def choose_route(cands, r, ignore):
    """First candidate polyline that passes through nothing (except the ignored equipment); else the one with fewest hits."""
    best = None
    for pts in cands:
        hits = [h for i in range(len(pts) - 1) for h in seg_hits(pts[i], pts[i + 1], r, ignore)]
        if not hits: return pts, []
        if best is None or len(hits) < len(best[1]): best = (pts, hits)
    return best

def ortho_y(a, b, z):
    """Orthogonal route at height z, y first, then x."""
    return [V((a.x, a.y, z)), V((a.x, b.y, z)), V((b.x, b.y, z))]


def pushbutton_station(name, c, facing, Mt):
    """Local control station on a post: START (green, flush), STOP (red, mushroom), green RUN lamp, HSCR tag plate.
    facing = direction the operator stands in front of it. The lamp glows when its material's emission is keyed (render_shot 'lamps')."""
    c = V(c); f = V(facing).normalized(); yaw = math.atan2(f.y, f.x)
    rod(name + "_post", c, c + V((0, 0, 1.05)), 0.03, Mt["steel_grey"], 12)
    boxm(name + "_foot", (0.18, 0.18, 0.012), c + V((0, 0, 0.006)), Mt["steel_grey"])
    box = c + V((0, 0, 1.2)) + f * 0.05
    boxm(name + "_box", (0.09, 0.16, 0.26), box, mat("pbs_grey", (0.55, 0.56, 0.56), 0.5), (0, 0, yaw), bevel=0.008)
    side = V((-f.y, f.x, 0)); fz = box + f * 0.047
    lampm = mat(name + "_lampmat", (0.42, 0.5, 0.42), 0.15, emit=((0.25, 1.0, 0.3), 0.0))
    lathe(name + "_lamp", [(0.02, 0), (0.02, 0.008), (0.016, 0.016), (0.008, 0.021), (0, 0.022)], lampm, fz + V((0, 0, 0.08)) - f * 0.004, f.to_track_quat("Z", "Y").to_euler(), 24)
    cyl(name + "_lampring", 0.023, 0.006, fz + V((0, 0, 0.08)), Mt["ss"], (0, PI / 2, yaw), 24)
    cyl(name + "_start", 0.019, 0.012, fz + V((0, 0, 0.0)), mat("btn_green", (0.05, 0.4, 0.08), 0.4), (0, PI / 2, yaw), 24)
    cyl(name + "_stop", 0.024, 0.02, fz + V((0, 0, -0.08)), mat("btn_red", (0.6, 0.04, 0.03), 0.4), (0, PI / 2, yaw), 24)
    plate = screen_image(name + "_plate", "signs/plate_" + name.split("_")[0] + ".png", fz + V((0, 0, -0.145)), 0.075, 0.03, math.degrees(yaw), emit=0.0)
    return dict(start=fz + V((0, 0, 0.0)), lamp=fz + V((0, 0, 0.08)), stand=c + f * 0.62)

def vent_drain(name, vent_pt, side, floor_z, Mt, axis=(0, 1, 0)):
    """Vent outlet from the casing-vent ball valve to a tundish (drain funnel) on the ground beside the plinth, plus the
    liquid stream shown while the vent is open (render_shot 'streams'). axis = pump shaft direction (suction to motor)."""
    v = V(vent_pt); sd = V(side).normalized(); ax = V(axis).normalized()
    a1 = v + sd * 0.03; a2 = v + sd * 0.12; end = a2 - V((0, 0, 0.3))
    rod(name + "_hose1", a1, a2, 0.007, Mt["ss"], 8); rod(name + "_hose2", a2, end, 0.007, Mt["ss"], 8)
    fun = V((end.x, end.y, floor_z + 0.24)) - ax * 0.0
    lathe(name + "_tundish", [(0.012, -0.24), (0.016, -0.24), (0.016, -0.05), (0.075, 0.02), (0.082, 0.05), (0.076, 0.05), (0.07, 0.025), (0.012, -0.04)], Mt["ss"], fun, (0, 0, 0), 24)
    liq = mat("vent_liquid", (0.75, 0.8, 0.82), 0.05, alpha=0.55)
    st = rod(name + "_stream", end - V((0, 0, 0.005)), fun + V((0, 0, 0.03)), 0.004, liq, 8)
    return dict(funnel=fun, outlet=end, stream=st)

def radio_prop(name, Mt):
    o = boxm(name + "_radio", (0.06, 0.035, 0.13), (0, 0, 0), mat("radio_black", (0.03, 0.03, 0.03), 0.5), bevel=0.008)
    rod(name + "_radio_ant", (0.018, 0, 0.065), (0.018, 0, 0.15), 0.005, Mt["black"], 6).parent = o
    return o

def calibrator_prop(name, Mt):
    """Handheld loop calibrator / HART communicator: yellow body, grey screen, two test leads."""
    o = boxm(name + "_cal", (0.09, 0.035, 0.18), (0, 0, 0), mat("cal_yellow", (0.85, 0.62, 0.05), 0.5), bevel=0.01)
    boxm(name + "_cal_scr", (0.065, 0.004, 0.05), (0, -0.019, 0.045), mat("cal_screen", (0.55, 0.62, 0.55), 0.3), bevel=0.002).parent = o
    for k_, c_ in ((-1, (0.6, 0.05, 0.03)), (1, (0.05, 0.05, 0.05))):
        rod(name + f"_cal_lead{k_}", (k_ * 0.025, 0, 0.09), (k_ * 0.03, 0.02, 0.2), 0.003, mat(f"lead{k_}", c_, 0.5), 6).parent = o
    return o

def clipboard_prop(name, Mt, sheet="checklist"):
    """Clipboard with the document the person is actually working from: checklist (pump pre-start), fat_record (pump test),
    hydro_record (pressure test), loop_record (instrument loop check)."""
    o = boxm(name + "_clip", (0.23, 0.012, 0.32), (0, 0, 0), mat("clip_brown", (0.35, 0.22, 0.1), 0.6), bevel=0.003)
    p = screen_image(name + "_clip_sheet", f"signs/{sheet}.png", (0, -0.0075, -0.01), 0.21, 0.28, 270, emit=0.0); p.parent = o
    boxm(name + "_clip_clamp", (0.08, 0.02, 0.025), (0, -0.008, 0.15), Mt["ss"]).parent = o
    return o

def pump_piping(name, p, src, dest, Mt, route_z=2.4, dest_z=3.2, nps_s=3, nps_d=2, src_is_nozzle_down=True, src_owner=None, src_axis=None):
    """Complete, connected piping for one pump: suction from src (an equipment nozzle end) comes down, runs at a clear
    height, drops in front of the suction nozzle and enters it horizontally through a gate valve; discharge rises from
    the nozzle through a pressure gauge tapping, check valve and gate valve (at hand height), then runs to dest.
    Routes are chosen so the pipes pass through no other equipment (checked against everything already built);
    where a bottoms line must leave a column skirt, a skirt sleeve is fitted. Returns the key points."""
    s = V(p["suction"]); u = V(p["sdir"]); q = s + u * 0.9; src = V(src); fam = name[:-1]
    ign = (name, fam + "A_", fam + "B_") + ((src_owner,) if src_owner else ())
    rs = NPS_OD[nps_s] / 2
    cands = []
    lead = [src] + ([src + V(src_axis).normalized() * 0.4] if src_axis is not None else [])   # leave a side nozzle along its axis first
    st = lead[-1]
    for z in (route_z, route_z + 0.6, route_z + 1.2, route_z - 0.5, route_z + 1.8):
        if z < s.z + 0.4: continue
        for fn in (ortho, ortho_y): cands.append(lead + fn(st, q, z) + [V((q.x, q.y, s.z)), s])
    path, hits = choose_route(cands, rs, ign)
    if hits: print(f"[hscr] WARNING: {name} suction passes through {sorted(set(h[0] for h in hits))[:4]}")
    pipe(name + "_suct", path, nps_s, Mt["ss"], (False, False))
    for i in range(len(path) - 1):                   # sleeves where the line leaves a column skirt
        for nm_, loc in seg_hits(path[i], path[i + 1], 0.0, ()):
            if nm_.endswith("_skirt"):
                f = (V(path[i + 1]) - V(path[i])).normalized()
                lathe(nm_ + "_sleeve_" + name, [(rs + 0.03, -0.06), (rs + 0.05, -0.06), (rs + 0.05, 0.06), (rs + 0.03, 0.06)], Mt["steel_grey"], loc, f.to_track_quat("Z", "Y").to_euler(), 24)
                STATE.setdefault("allow", []).append((name + "_suct", nm_))
    gate_valve(name + "_HVs", s + u * 0.45, u, nps_s, up=(0, 0, 1), Mt=Mt)
    # discharge: check valve and isolation valve low enough to reach (handwheel about 1.3 m above the floor)
    d = V(p["discharge"]); dest = V(dest); hv = max(0.55, min(1.05, 1.30 - d.z)); top = d + V((0, 0, hv + 0.55))
    rd = NPS_OD[nps_d] / 2; dc = []
    for z in (dest_z, dest_z + 0.6, dest_z + 1.2, dest_z - 0.4):
        if z < top.z: continue
        for fn in (ortho, ortho_y):
            pts = [d, top, V((top.x, top.y, z))] + fn(V((top.x, top.y, z)), dest, z)[1:]
            if abs(dest.z - z) > 1e-3: pts.append(dest)
            dc.append(pts)
    dpath, dh = choose_route(dc or [[d, top] + ortho(top, dest, max(dest_z, top.z))], rd, ign)
    if dh: print(f"[hscr] WARNING: {name} discharge passes through {sorted(set(h[0] for h in dh))[:4]}")
    clean = [dpath[0]]
    for pt in dpath[1:]:
        if (V(pt) - V(clean[-1])).length > 1e-3: clean.append(pt)
    pipe(name + "_disch", clean, nps_d, Mt["ss"], (False, False))
    check_valve(name + "_NRV", d + V((0, 0, 0.32)), (0, 0, 1), nps_d, Mt=Mt)
    gate_valve(name + "_HVd", d + V((0, 0, hv)), (0, 0, 1), nps_d, up=tuple(V(p["side"])), Mt=Mt)
    sd = V(p["side"]); tap = d + V((0, 0, 0.12)); r = NPS_OD[nps_d] / 2
    rod(name + "_PItap", tap + sd * r, tap + sd * (r + 0.08), 0.008, Mt["ss"], 8)
    needle = gauge(name + "_PI", tap + sd * (r + 0.08), tuple(-V(p["sdir"])), stem=0.1, Mt=Mt)
    ptap = d + V((0, 0, 0.12)); rod(name + "_PTtap", ptap - sd * r, ptap - sd * (r + 0.12), 0.008, Mt["ss"], 8)      # discharge pressure transmitter
    transmitter(name + "_PT", ptap - sd * (r + 0.12) - V((0, 0, 0.0)) + V((0, 0, 0.04)), tuple(-sd), None, Mt)
    W = p["root"].matrix_world; floor_z = 0.0                                  # pumps stand on a 0.2 m plinth on the ground
    pbs = pushbutton_station(name + "_pbs", W @ V((0.75, -0.95, 0)) - V((0, 0, W.translation.z)), tuple(sd), Mt)
    vd = vent_drain(name + "_vd", p["vent"], sd, floor_z, Mt, p.get("axis", (0, 1, 0)))
    return dict(PI=tap + sd * (r + 0.08) + V((0, 0, 0.16)), HVs=s + u * 0.45, HVd=d + V((0, 0, hv)), NRV=d + V((0, 0, 0.32)), needle=needle, PT=ptap - sd * (r + 0.12) + V((0, 0, 0.2)),
                pbs=pbs, vd=vd)

def pump_tags(tagname, p, pp):
    """Register the standard tags of a pump: the pump, its suction, discharge, casing, vent, gauge and valves."""
    root = p["root"].location
    tag(tagname, root + V((0, 0, 0.6))); tag(tagname + ".suction", p["suction"]); tag(tagname + ".discharge", p["discharge"])
    tag(tagname + ".casing", p["casing"]); tag(tagname + ".vent", p["vent"]); tag(tagname + ".PI", pp["PI"])
    if "sightglass" in p: tag(tagname + ".sightglass", p["sightglass"]); tag(tagname + ".sealflush", p["sealflush"])
    if "mf_ro" in pp: tag(tagname + ".RO", pp["mf_ro"])
    if "pbs" in pp:
        tag(tagname + ".pbs", pp["pbs"]["start"]); tag(tagname + ".pbs_stand", pp["pbs"]["stand"]); tag(tagname + ".lamp", pp["pbs"]["lamp"])
        tag(tagname + ".PT", pp["PT"]); tag(tagname + ".PT_stand", V(pp["PT"]) - V(p["side"]) * 0.0 + (V(pp["PT"]) - V(p["discharge"])).normalized() * 0.0 - V((0, 0, V(pp["PT"]).z)) - V(p["side"]) * 0.65)
        tag(tagname + ".funnel", pp["vd"]["funnel"]); tag(tagname + ".vent_stand", V(p["vent"]) + V(p["side"]) * 1.15 - V(p.get("axis", (0, 1, 0))) * 0.15 - V((0, 0, V(p["vent"]).z)))
    tag(tagname + ".suction_valve", pp["HVs"]); tag(tagname + ".discharge_valve", pp["HVd"]); tag(tagname + ".check_valve", pp["NRV"])

def path_clear(a, b, width=0.35):
    """True if a person can walk the straight line a -> b on the floor without passing through equipment:
    vertical rays from 1.9 m down, along the centre line and both shoulders, must reach the floor."""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); a = V((a[0], a[1], 0)); b = V((b[0], b[1], 0)); d = b - a
    if d.length < 0.05: return True
    side = V((-d.y, d.x, 0)).normalized(); n = max(2, int(d.length / 0.2))
    for k in range(n + 1):
        p = a.lerp(b, k / n)
        for o in (-width, 0, width):
            q = p + side * o
            hit, loc, nn, i, ob, m = sc.ray_cast(dg, V((q.x, q.y, 1.9)), V((0, 0, -1)), distance=1.85)
            if hit and loc.z > 0.06 and not (ob.parent and ob.parent.type == "ARMATURE"): return False
    return True

def walk_route(a, b):
    """A clear walking route from a to b: straight if possible, else an L-shaped route (either corner), else via a point
    stepped sideways. Returns a list of points or None if no clear route exists."""
    a = V((a[0], a[1], 0)); b = V((b[0], b[1], 0))
    if path_clear(a, b): return [a, b]
    for c in (V((b.x, a.y, 0)), V((a.x, b.y, 0))):
        if path_clear(a, c) and path_clear(c, b): return [a, c, b]
    d = (b - a); side = V((-d.y, d.x, 0)).normalized()
    for off in (1.0, -1.0, 1.8, -1.8, 2.6, -2.6):
        c1 = a + side * off; c2 = b + side * off
        if path_clear(a, c1) and path_clear(c1, c2) and path_clear(c2, b): return [a, c1, c2, b]
    return None
