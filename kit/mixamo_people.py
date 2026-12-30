"""HSCR people from Mixamo's own characters (Remy, Megan, ...) with their own animations: no retargeting.

The PPE is made from each character's own body mesh, so it bends with the same skeleton and cannot pass through the body:
  coverall (navy, reflective bands, HSCR chest logo), hi-vis vest (HSCR badge on the back), gloves, safety shoes,
  hard hat (HSCR badge) and safety glasses fixed to the head bone.

Run in Blender:  blender -b -P mixamo_people.py -- <preset> <out.blend>
Presets are in PRESETS below; their FBX files are found with hscr_lib.find_asset (assets/characters/<Name>/...)."""
import bpy, bmesh, sys, os, math, mathutils, re
V = mathutils.Vector
KIT = os.path.dirname(os.path.abspath(__file__))

PRESETS = {   # preset: character file, height (m), outfit
    "remy-operator": dict(fbx="characters/Remy/Remy.fbx", h=1.78, outfit="field", hat=(0.95, 0.95, 0.93)),
    "megan-operator": dict(fbx="characters/Megan/Left Turn.fbx", h=1.65, outfit="field", hat=(0.95, 0.95, 0.93)),
    "megan-panel": dict(fbx="characters/Megan/Left Turn.fbx", h=1.65, outfit="panel", hat=None),
}
NAVY = (0.025, 0.05, 0.12); ORANGE = (0.9, 0.25, 0.02); TAN = (0.6, 0.48, 0.3)
LOGO = os.path.join(KIT, "assets_kit", "logo", "hscr_badge.png")


def find(rel):
    for root in [os.environ.get("HSCR_ASSETS", ""), os.path.join(KIT, "assets_kit"), "/home/claude/mx", KIT]:
        p = os.path.join(root, rel)
        if root and os.path.exists(p): return p
    raise FileNotFoundError(rel)


def cloth(name, col, rough=0.85, scale=420, bumpk=0.2):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; P = N["Principled BSDF"]
    P.inputs["Roughness"].default_value = rough; P.inputs["Specular IOR Level"].default_value = 0.25; P.inputs["Sheen Weight"].default_value = 0.1
    tc = N.new("ShaderNodeTexCoord")
    w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.inputs["Scale"].default_value = scale; w.inputs["Distortion"].default_value = 2
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 14; nz.inputs["Detail"].default_value = 3
    L.new(tc.outputs["Generated"], w.inputs["Vector"]); L.new(tc.outputs["Generated"], nz.inputs["Vector"])
    mx = N.new("ShaderNodeMath"); mx.operation = "ADD"; L.new(w.outputs[1], mx.inputs[0]); L.new(nz.outputs[0], mx.inputs[1])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bumpk; bp.inputs["Distance"].default_value = 0.002
    L.new(mx.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], P.inputs["Normal"])
    cv = N.new("ShaderNodeMix"); cv.data_type = "RGBA"; cv.inputs[6].default_value = (*[c * 0.82 for c in col], 1); cv.inputs[7].default_value = (*col, 1)
    L.new(nz.outputs[0], cv.inputs[0]); m["base"] = cv.outputs[2].name
    return m, P, cv, N, L


def plain(name, col, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; P = m.node_tree.nodes["Principled BSDF"]
    P.inputs["Base Color"].default_value = (*col, 1); P.inputs["Roughness"].default_value = rough; P.inputs["Metallic"].default_value = metal
    return m


def banded(name, col, bands, axis_fn):
    """Fabric with silver reflective bands; bands are (lo, hi) ranges of a value computed from the 'rest' attribute."""
    m, P, cv, N, L = cloth(name, col)
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "rest"; sep = N.new("ShaderNodeSeparateXYZ"); L.new(at.outputs["Vector"], sep.inputs[0])
    val = axis_fn(N, L, sep)
    tape = None
    for lo, hi in bands:
        a = N.new("ShaderNodeMath"); a.operation = "GREATER_THAN"; a.inputs[1].default_value = lo; L.new(val, a.inputs[0])
        b = N.new("ShaderNodeMath"); b.operation = "LESS_THAN"; b.inputs[1].default_value = hi; L.new(val, b.inputs[0])
        ab = N.new("ShaderNodeMath"); ab.operation = "MULTIPLY"; L.new(a.outputs[0], ab.inputs[0]); L.new(b.outputs[0], ab.inputs[1])
        if tape is None: tape = ab.outputs[0]
        else:
            mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; L.new(tape, mx.inputs[0]); L.new(ab.outputs[0], mx.inputs[1]); tape = mx.outputs[0]
    mc = N.new("ShaderNodeMix"); mc.data_type = "RGBA"; L.new(tape, mc.inputs[0]); L.new(cv.outputs[2], mc.inputs[6]); mc.inputs[7].default_value = (0.62, 0.63, 0.62, 1)
    L.new(mc.outputs[2], P.inputs["Base Color"])
    mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = 0.55; L.new(tape, mm.inputs[0]); L.new(mm.outputs[0], P.inputs["Metallic"])
    return m


def build(preset, out):
    PR = PRESETS[preset]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=find(PR["fbx"]), automatic_bone_orientation=False)
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE"); rig.name = "rig_" + preset
    for b in rig.data.bones:                    # one bone naming for every character (Mixamo sometimes writes mixamorig2:, mixamorig5: ...)
        b.name = re.sub(r"^mixamorig\d*:", "mixamorig:", b.name)
    if rig.animation_data: rig.animation_data_clear()
    for pb in rig.pose.bones: pb.matrix_basis = mathutils.Matrix()
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    top = max((o.evaluated_get(dg).matrix_world @ V(c)).z for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box)
    rig.scale = [s * PR["h"] / top for s in rig.scale]
    bpy.ops.object.select_all(action="SELECT"); bpy.context.view_layer.objects.active = rig
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.context.view_layer.update()
    ROLE = {"shirt": "Tops", "tops": "Tops", "pants": "Bottoms", "bottoms": "Bottoms", "trouser": "Bottoms", "jeans": "Bottoms",
            "sneaker": "Shoes", "shoe": "Shoes", "boot": "Shoes", "hair": "Hair", "eyelash": "Eyelashes", "eyes": "Eyes", "body": "Body"}
    meshes = {}
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        n = o.name.split(".")[0].split("_", 1)[-1].lower()
        role = next((r for k, r in ROLE.items() if k in n), o.name)
        meshes[role] = o
    print("[mixamo_people] parts", {k: v.name for k, v in meshes.items()})
    body = meshes["Body"] if "Body" in meshes else max(meshes.values(), key=lambda o: len(o.data.vertices))
    bh = lambda n: rig.matrix_world @ rig.data.bones["mixamorig:" + n].head_local
    gi = {g.index: g.name.replace("mixamorig:", "") for g in body.vertex_groups}

    def dom(v):
        if not v.groups: return ""
        g = max(v.groups, key=lambda g: g.weight); return gi.get(g.group, "")
    def wsum(v, keys): return sum(g.weight for g in v.groups if any(k in gi.get(g.group, "") for k in keys))
    HEAD = ("Head", "Eye"); HAND = ("Hand",); FOOT = ("Foot", "Toe")
    neck = bh("Neck"); head = bh("Head"); ankle = bh("LeftFoot").z
    field = PR["outfit"] == "field"

    def shell(name, keep, push, mat, solid=0.0025, smooth=2, sub=1, src=None, cuts=(), remap=None):
        src = src or body; gi_s = {g.index: g.name.replace("mixamorig:", "") for g in src.vertex_groups}
        o = src.copy(); o.data = src.data.copy(); o.name = name; bpy.context.collection.objects.link(o)
        o.modifiers.clear(); me = o.data
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); dl = bm.verts.layers.deform.active
        mw = o.matrix_world
        class Vw:  # bmesh vert -> weights
            def __init__(s, bv): s.groups = [type("G", (), {"group": k, "weight": w})() for k, w in bv[dl].items()]
        gi.clear(); gi.update(gi_s)
        kill = [bv for bv in bm.verts if not keep(mw @ bv.co, Vw(bv))]
        bmesh.ops.delete(bm, geom=kill, context="VERTS")
        mi = mw.inverted_safe()
        for pc, pn in cuts:        # clean garment edges: cut along a plane, drop the outer side
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=mi @ V(pc), plane_no=(mi.to_3x3() @ V(pn)).normalized(), clear_outer=True)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.normal_update()
        for bv in bm.verts: bv.co += bv.normal * (push(mw @ bv.co, src) if callable(push) else push)
        if remap:
            for bv in bm.verts: bv.co = mi @ remap(mw @ bv.co)
        inner = [v for v in bm.verts if not v.is_boundary]
        for _ in range(smooth): bmesh.ops.smooth_vert(bm, verts=inner, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.to_mesh(me); bm.free()
        ra = me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
        for i, vv in enumerate(me.vertices): ra.data[i].vector = mw @ vv.co
        me.materials.clear(); me.materials.append(mat)
        for p in me.polygons: p.use_smooth = True
        if solid: s = o.modifiers.new("solid", "SOLIDIFY"); s.thickness = solid; s.offset = 1
        if sub: ss = o.modifiers.new("sub", "SUBSURF"); ss.levels = 1; ss.render_levels = sub
        a = o.modifiers.new("Armature", "ARMATURE"); a.object = rig; a.use_deform_preserve_volume = True
        o.parent = rig; return o

    # ---- coverall (field) or work shirt and trousers (panel): everything but head, hands and feet
    def cov_keep(p, v):
        d = dom(v)
        if any(k in d for k in HEAD): return False
        if any(k in d for k in HAND): return False
        if any(k in d for k in FOOT) or p.z < ankle + 0.02: return False
        if "Neck" in d and p.z > neck.z + 0.035: return False
        return True
    def cov_push(p, src):
        if src is not body: return 0.005                          # the character's own shirt / trousers are already outside the body
        return 0.012 if p.z < neck.z - 0.05 else 0.007
    if field:
        rest_x = lambda N, L, sep: sep.outputs[0]
        def legs_arms(N, L, sep):   # band value: leg height (z) below the knee, and |x| along the forearm in the T-pose
            ax = N.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"; L.new(sep.outputs[0], ax.inputs[0])
            # arms (z above 1.2 in T-pose): use |x| + 10; legs: use z
            isarm = N.new("ShaderNodeMath"); isarm.operation = "GREATER_THAN"; isarm.inputs[1].default_value = bh("LeftArm").z - 0.25; L.new(sep.outputs[2], isarm.inputs[0])
            a10 = N.new("ShaderNodeMath"); a10.operation = "ADD"; a10.inputs[1].default_value = 10; L.new(ax.outputs[0], a10.inputs[0])
            mix = N.new("ShaderNodeMix"); mix.data_type = "FLOAT"; L.new(isarm.outputs[0], mix.inputs[0]); L.new(sep.outputs[2], mix.inputs[2]); L.new(a10.outputs[0], mix.inputs[3])
            return mix.outputs[0]
        kn = bh("LeftLeg").z; elb = abs(bh("LeftForeArm").x); wr = abs(bh("LeftHand").x)
        fa = elb + 0.55 * (wr - elb)
        M_cov = banded("coverall", NAVY, [(kn - 0.17, kn - 0.135), (kn - 0.10, kn - 0.065), (10 + fa - 0.02, 10 + fa + 0.015)], legs_arms)
    else:
        M_sh, Ps, cvs, Ns, Ls = cloth("uniform_shirt", (0.42, 0.55, 0.72)); Ls.new(cvs.outputs[2], Ps.inputs["Base Color"])
        M_tr, Pt, cvt, _, Lt = cloth("uniform_trousers", NAVY); Lt.new(cvt.outputs[2], Pt.inputs["Base Color"])
        sh = meshes.get("Tops")
        if sh:      # HSCR logo on the left chest, projected from the rest position
            me = sh.data; ra = me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
            for i, vv in enumerate(me.vertices): ra.data[i].vector = sh.matrix_world @ vv.co
            at = Ns.new("ShaderNodeAttribute"); at.attribute_name = "rest"; sp = Ns.new("ShaderNodeSeparateXYZ"); Ls.new(at.outputs["Vector"], sp.inputs[0])
            lx, lz, szl = 0.085, bh("Spine2").z + 0.05, 0.07
            u = Ns.new("ShaderNodeMath"); u.operation = "MULTIPLY_ADD"; u.inputs[1].default_value = -1 / szl; u.inputs[2].default_value = 0.5 + lx / szl; Ls.new(sp.outputs[0], u.inputs[0])
            v_ = Ns.new("ShaderNodeMath"); v_.operation = "MULTIPLY_ADD"; v_.inputs[1].default_value = 1 / szl; v_.inputs[2].default_value = 0.5 - lz / szl; Ls.new(sp.outputs[2], v_.inputs[0])
            cm = Ns.new("ShaderNodeCombineXYZ"); Ls.new(u.outputs[0], cm.inputs[0]); Ls.new(v_.outputs[0], cm.inputs[1])
            tx = Ns.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(LOGO); tx.extension = "CLIP"; Ls.new(cm.outputs[0], tx.inputs[0])
            fr = Ns.new("ShaderNodeMath"); fr.operation = "LESS_THAN"; fr.inputs[1].default_value = bh("Spine2").y; Ls.new(sp.outputs[1], fr.inputs[0])
            al = Ns.new("ShaderNodeMath"); al.operation = "MULTIPLY"; Ls.new(tx.outputs["Alpha"], al.inputs[0]); Ls.new(fr.outputs[0], al.inputs[1])
            mx = Ns.new("ShaderNodeMix"); mx.data_type = "RGBA"; Ls.new(al.outputs[0], mx.inputs[0]); Ls.new(cvs.outputs[2], mx.inputs[6]); Ls.new(tx.outputs["Color"], mx.inputs[7])
            Ls.new(mx.outputs[2], Ps.inputs["Base Color"])
            me.materials.clear(); me.materials.append(M_sh)
        if meshes.get("Bottoms"): meshes["Bottoms"].data.materials.clear(); meshes["Bottoms"].data.materials.append(M_tr)
        if meshes.get("Shoes"): meshes["Shoes"].data.materials.clear(); meshes["Shoes"].data.materials.append(plain("work_shoe", (0.02, 0.018, 0.016), 0.4))
        rig["hscr_mpfb"] = preset; rig["hscr_native"] = preset
        for o in bpy.data.objects: o.select_set(False)
        for im in bpy.data.images:
            if im.size[0] > 1024: im.scale(1024, max(1, int(im.size[1] * 1024 / im.size[0])))
        bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out); print("[mixamo_people] saved", out); return
    gi_body = dict(gi)
    crotch = bh("LeftUpLeg").z - 0.06
    def leg_axis(p):
        sd = "Left" if p.x > 0 else "Right"; a, b, c = bh(sd + "UpLeg"), bh(sd + "Leg"), bh(sd + "Foot")
        if p.z > b.z: t = (a.z - p.z) / max(1e-3, a.z - b.z); return a.lerp(b, max(0, min(1, t)))
        t = (b.z - p.z) / max(1e-3, b.z - c.z); return b.lerp(c, max(0, min(1, t)))
    R_TOP, R_ANK = 0.088, 0.066
    def trousers(p, outer=False):
        if p.z > crotch or abs(p.x) < 0.02: return p
        ax = leg_axis(p); d = V((p.x - ax.x, p.y - ax.y, 0))
        if d.length < 1e-4: return p
        t = max(0.0, min(1.0, (crotch - p.z) / max(1e-3, crotch - ankle)))
        R = R_TOP + (R_ANK - R_TOP) * t
        w = min(1.0, (crotch - p.z) / 0.08)                              # blend in below the crotch
        q = V((ax.x, ax.y, p.z)) + d.normalized() * (R if outer else max(R, d.length))
        return p.lerp(q, w)
    collar = [((0, 0, neck.z + 0.06), (0, 0, 1))]
    cov = shell("coverall", cov_keep, cov_push, M_cov, 0.003, 3, cuts=collar, remap=trousers)
    garments = [meshes[n] for n in ("Tops", "Bottoms") if n in meshes]
    for g in garments: shell("coverall_" + g.name.lower(), cov_keep, cov_push, M_cov, 0.003, 2, 1, g, cuts=collar, remap=lambda p: trousers(p, True))
    gi.clear(); gi.update(gi_body)

    # ---- hi-vis vest (field): torso only
    if field:
        shL = bh("LeftArm"); hips = bh("Hips")
        def vest_keep(p, v):
            d = dom(v)
            return (d.startswith("Spine") or d == "Hips" or "Shoulder" in d) and hips.z - 0.06 < p.z < neck.z - 0.02 and abs(p.x) < abs(shL.x) + 0.03
        def zval(N, L, sep): return sep.outputs[2]
        tz = hips.z + 0.10
        M_vest = banded("vest_hivis", ORANGE, [(tz, tz + 0.045), (tz + 0.16, tz + 0.205)], zval)
        tops = meshes.get("Tops")
        vcuts = [((0, 0, hips.z - 0.03), (0, 0, -1)), ((abs(shL.x) - 0.06, 0, shL.z), (1, 0, 0.3)), ((-(abs(shL.x) - 0.06), 0, shL.z), (-1, 0, 0.3)),
                 ((0, 0, neck.z - 0.085), (0, 0, 1))]
        vest = shell("vest", vest_keep, 0.024 if not tops else 0.016, M_vest, 0.003, 3, 1, tops, cuts=vcuts)
        gi.clear(); gi.update(gi_body)
        # HSCR badge on the back, projected from the rest position
        N = M_vest.node_tree.nodes; L = M_vest.node_tree.links; P = N["Principled BSDF"]
        at = N.new("ShaderNodeAttribute"); at.attribute_name = "rest"
        mp = N.new("ShaderNodeMapping"); mp.vector_type = "POINT"
        cz = (neck.z - 0.10 + tz + 0.205) / 2; sz = 0.17
        mp.inputs["Location"].default_value = (0.5, 0, 0.5); mp.inputs["Scale"].default_value = (1 / sz, 1, 1 / sz)
        sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = (0, 0, cz)
        L.new(at.outputs["Vector"], sub.inputs[0])
        sw = N.new("ShaderNodeSeparateXYZ"); L.new(sub.outputs[0], sw.inputs[0])
        cmb = N.new("ShaderNodeCombineXYZ"); L.new(sw.outputs[0], cmb.inputs[0]); L.new(sw.outputs[2], cmb.inputs[1])
        sc2 = N.new("ShaderNodeVectorMath"); sc2.operation = "MULTIPLY"; sc2.inputs[1].default_value = (-1 / sz, 1 / sz, 1); L.new(cmb.outputs[0], sc2.inputs[0])
        ad = N.new("ShaderNodeVectorMath"); ad.operation = "ADD"; ad.inputs[1].default_value = (0.5, 0.5, 0); L.new(sc2.outputs[0], ad.inputs[0])
        tx = N.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(LOGO); tx.extension = "CLIP"; L.new(ad.outputs[0], tx.inputs[0])
        back = N.new("ShaderNodeMath"); back.operation = "GREATER_THAN"; back.inputs[1].default_value = hips.y + 0.02; L.new(sw.outputs[1], back.inputs[0])
        al = N.new("ShaderNodeMath"); al.operation = "MULTIPLY"; L.new(tx.outputs["Alpha"], al.inputs[0]); L.new(back.outputs[0], al.inputs[1])
        prev = P.inputs["Base Color"].links[0].from_socket
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(al.outputs[0], mx.inputs[0]); L.new(prev, mx.inputs[6]); L.new(tx.outputs["Color"], mx.inputs[7])
        L.new(mx.outputs[2], P.inputs["Base Color"])

    # ---- gloves (field)
    if field:
        M_glove, Pg, cvg, *_ = cloth("gloves", TAN, 0.9, 700, 0.3); M_glove.node_tree.links.new(cvg.outputs[2], Pg.inputs["Base Color"])
        wrL = bh("LeftHand")
        shell("gloves", lambda p, v: any(k in dom(v) for k in HAND) or (("ForeArm" in dom(v)) and abs(p.x) > abs(wrL.x) - 0.06), 0.0028, M_glove, 0.0, 1)

    # ---- safety shoes: the character's own shoes, black leather with a dark sole
    for n, o in meshes.items():
        if n in ("Shoes",):
            o.data.materials.clear(); o.data.materials.append(plain("safety_shoe", (0.018, 0.016, 0.015), 0.42))
        if n in ("Tops", "Bottoms"):
            bpy.data.objects.remove(o, do_unlink=True)

    # ---- hard hat and safety glasses on the head bone
    def parent_head(o):
        mw = o.matrix_world.copy(); o.parent = rig; o.parent_type = "BONE"; o.parent_bone = "mixamorig:Head"
        bpy.context.view_layer.update(); o.matrix_world = mw
    hv = [body.matrix_world @ v.co for v in body.data.vertices if any(k == dom(v) for k in ("Head", "HeadTop_End"))]
    if PR.get("hat"):
        topz = max(p.z for p in hv); ht = bh("HeadTop_End"); hd = bh("Head")
        cx = ht.x; cy = (ht.y + hd.y) / 2                   # skull centre from the head bones (the face pulls a vertex average forward)
        print("[mixamo_people] hat centre", round(cx, 3), round(cy, 3), "vertex avg y", round(sum(p.y for p in hv) / len(hv), 3))
        wid = max(p.x for p in hv) - min(p.x for p in hv); dep = max(p.y for p in hv) - min(p.y for p in hv)
        hair = meshes.get("Hair"); htop = topz
        if hair: htop = max(htop, max((hair.matrix_world @ v.co).z for v in hair.data.vertices))
        Rx, Ry = wid * 0.5 + 0.018, dep * 0.5 + 0.02
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1)
        hat = bpy.context.object; hat.name = "hardhat"
        bmh = bmesh.new(); bmh.from_mesh(hat.data); bmesh.ops.delete(bmh, geom=[v for v in bmh.verts if v.co.z < -0.02], context="VERTS"); bmh.to_mesh(hat.data); bmh.free()
        Rz = 0.115; hat.scale = (Rx, Ry, Rz); hat.location = (cx, cy + 0.004, topz + 0.03 - Rz)
        s = hat.modifiers.new("s", "SOLIDIFY"); s.thickness = 0.03; s.offset = 1
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1, depth=0.006)
        brim = bpy.context.object; brim.name = "hat_brim"; brim.scale = (Rx * 1.07, Ry * 1.12, 1); brim.location = (cx, cy - 0.018, topz + 0.03 - Rz - 0.004)
        M_hat = plain("hardhat", PR["hat"], 0.38)
        for o in (hat, brim):
            o.data.materials.append(M_hat)
            for p in o.data.polygons: p.use_smooth = True
            parent_head(o)
        Nn = M_hat.node_tree.nodes; Ll = M_hat.node_tree.links; Ph = Nn["Principled BSDF"]
        tc = Nn.new("ShaderNodeTexCoord"); sp = Nn.new("ShaderNodeSeparateXYZ"); Ll.new(tc.outputs["Object"], sp.inputs[0])
        u = Nn.new("ShaderNodeMath"); u.operation = "MULTIPLY_ADD"; u.inputs[1].default_value = 1.7; u.inputs[2].default_value = 0.5; Ll.new(sp.outputs[0], u.inputs[0])
        vv = Nn.new("ShaderNodeMath"); vv.operation = "MULTIPLY_ADD"; vv.inputs[1].default_value = 1.7; vv.inputs[2].default_value = 0.5 - 0.42 * 1.7; Ll.new(sp.outputs[2], vv.inputs[0])
        cm = Nn.new("ShaderNodeCombineXYZ"); Ll.new(u.outputs[0], cm.inputs[0]); Ll.new(vv.outputs[0], cm.inputs[1])
        t = Nn.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(LOGO); t.extension = "CLIP"; Ll.new(cm.outputs[0], t.inputs[0])
        fr = Nn.new("ShaderNodeMath"); fr.operation = "LESS_THAN"; fr.inputs[1].default_value = -0.6; Ll.new(sp.outputs[1], fr.inputs[0])
        al = Nn.new("ShaderNodeMath"); al.operation = "MULTIPLY"; Ll.new(t.outputs["Alpha"], al.inputs[0]); Ll.new(fr.outputs[0], al.inputs[1])
        mx = Nn.new("ShaderNodeMix"); mx.data_type = "RGBA"; Ll.new(al.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (*PR["hat"], 1); Ll.new(t.outputs["Color"], mx.inputs[7])
        Ll.new(mx.outputs[2], Ph.inputs["Base Color"])
        brim.data.materials.clear(); brim.data.materials.append(plain("hat_brim", PR["hat"], 0.38))
        if hair: bpy.data.objects.remove(hair, do_unlink=True)          # short hair stays under the hat: no strands through the shell
    eyes = meshes.get("Eyes")
    if eyes and PR["outfit"] == "field":
        ev = [eyes.matrix_world @ v.co for v in eyes.data.vertices]; ec = sum(ev, V()) / len(ev); ey = min(p.y for p in ev)
        gl = plain("glass_lens", (0.85, 0.88, 0.9), 0.05); gl.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 1
        bm = bmesh.new(); rows = []
        for j in range(9):
            row = []
            for i in range(41):
                th = math.radians(-75 + 150 * i / 40); z = -0.02 + 0.038 * j / 8
                row.append(bm.verts.new(V((ec.x + math.sin(th) * 0.082, ec.y + 0.05 - math.cos(th) * 0.082 * (1 if abs(th) < 1.2 else 1), ec.z + z))))
            rows.append(row)
        for j in range(8):
            for i in range(40): bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
        me = bpy.data.meshes.new("lens"); bm.to_mesh(me); bm.free()
        lens = bpy.data.objects.new("glasses_lens", me); bpy.context.collection.objects.link(lens); me.materials.append(gl)
        sl = lens.modifiers.new("s", "SOLIDIFY"); sl.thickness = 0.0018
        for p in me.polygons: p.use_smooth = True
        parent_head(lens)
    rig["hscr_mpfb"] = preset; rig["hscr_native"] = preset
    for o in bpy.data.objects: o.select_set(False)
    for im in bpy.data.images:                                  # 1k textures are plenty for people at video distance; keeps the files small
        if im.size[0] > 1024: im.scale(1024, max(1, int(im.size[1] * 1024 / im.size[0])))
    bpy.ops.file.pack_all()                                  # every texture inside the file: no missing (pink) images on another machine
    bad = [im.name for im in bpy.data.images if im.source == "FILE" and not im.packed_file]
    if bad: raise SystemExit("images not packed: " + ", ".join(bad))
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("[mixamo_people] saved", out)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    build(a[0], a[1])
