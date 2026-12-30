"""Baked lighting for the browser field exercises, step 1 of 3 (one runner).
Builds the plant, cuts it into 16 m ground tiles, joins each tile into one object, gives it a world-scale UV set and a
second UV set for its baked texture, and saves the scene. Parts that must stay live go apart as their own objects:
handwheels, push-buttons and lamps (act_), anything glowing or carrying printed text (live_), bolts and other small
detail (detail_), and the land beyond the site (far_).
usage: python lm_prep.py --assets ASSETS --out DIR"""
import sys, os, json, math, re, collections, argparse
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KIT)
import bpy, bmesh, mathutils, importlib
import hscr_lib as H
ap = argparse.ArgumentParser(); ap.add_argument("--assets", required=True); ap.add_argument("--out", required=True); ap.add_argument("--plant", default="nmp")
A = ap.parse_args(); os.makedirs(A.out, exist_ok=True)
H.setup(1, fps=30, res=(640, 360)); H.STATE["assets"] = os.path.abspath(A.assets); H.STATE["plant"] = A.plant
# the scanned hangar-floor concrete is dark (its average albedo is ~0.03): in a baked view plinths and pads turn black.
# The plain light concrete of the material set is used instead, as in the plant renders.
H.ph_material = lambda zipname, fallback, scale=1.0: fallback
Mt = H.M(); importlib.import_module(f"plants.{A.plant}.world").build(Mt, "day")
sc = bpy.context.scene
json.dump({k: list(v["pos"]) for k, v in H.TAGS.items()}, open(os.path.join(A.out, f"tags_{A.plant}.json"), "w"))

TILE, DTILE = 16.0, 8.0
INTER = re.compile(r"(_hw|_pbs|_lamp)")
def live_mat(m):
    """Materials that are not baked: they glow, or they carry printed text/images that need full sharpness."""
    if not m or not m.use_nodes: return False
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED" and n.inputs["Emission Strength"].default_value > 0 and sum(n.inputs["Emission Color"].default_value[:3]) > 0.01: return True
        if n.type == "TEX_IMAGE" and n.image and ("sign" in (n.image.filepath + n.image.name).lower() or "plate_" in n.image.name or "np_" in n.image.name): return True
    return False
tiles = collections.defaultdict(lambda: [bmesh.new(), []])               # key -> (bmesh, material list)
def add(key, bm, slots):
    """Append bm (material indices into slots) to the group key, remapping indices to the group's own material list."""
    tb, ml = tiles[key]
    for f in bm.faces:
        m = slots[f.material_index] if f.material_index < len(slots) else None
        if m not in ml: ml.append(m)
        f.material_index = ml.index(m)
    me = bpy.data.meshes.new("t"); bm.to_mesh(me); tb.from_mesh(me); bpy.data.meshes.remove(me)
tk = lambda x, y, t: f"{int(math.floor(x / t))}_{int(math.floor(y / t))}"
dg = bpy.context.evaluated_depsgraph_get()
objs = [o for o in sc.objects if o.type in ("MESH", "CURVE") and not o.hide_render]
for o in objs:
    ev = o.evaluated_get(dg)
    try: me = ev.to_mesh()
    except Exception: continue
    if me is None or not len(me.polygons): ev.to_mesh_clear(); continue
    me.transform(o.matrix_world); slots = [s.material for s in o.material_slots] or [None]
    bm = bmesh.new(); bm.from_mesh(me); ev.to_mesh_clear()
    if o.name.startswith("ground_far"): add("far_land", bm, slots); continue
    if INTER.search(o.name):
        g = re.match(r"(.+?_(?:HV\w*_hw|pbs|lamp))", o.name); add("act_" + (g.group(1) if g else o.name), bm, slots); continue
    c = o.matrix_world @ (sum((mathutils.Vector(b) for b in o.bound_box), mathutils.Vector()) / 8)
    if max(o.dimensions) < 0.5 or (o.active_material and o.active_material.name == "bolt"):
        add("detail_" + tk(c.x, c.y, DTILE), bm, slots); continue
    # faces of live materials go to their own live group in the tile; the rest is baked
    live = [i for i, m in enumerate(slots) if live_mat(m)]
    if live:
        lb = bm.copy(); bmesh.ops.delete(lb, geom=[f for f in lb.faces if f.material_index not in live], context="FACES")
        if lb.faces: add("live_" + tk(c.x, c.y, TILE), lb, slots)
        lb.free(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in live], context="FACES")
        if not bm.faces: continue
    # thin parts (handrails, ladder rails, small pipes, bracing): their lighting goes into vertex colours, not into the
    # tile's texture, where hundreds of tiny islands would waste it (the floor and big faces then get the texels)
    dims = sorted(o.dimensions); thin = dims[1] < 0.3
    pre = "vc_" if thin else "lm_"
    if thin:
        for _ in range(3):                                            # vertices every ~0.4 m along long thin parts, so shadows land on them
            long = [e for e in bm.edges if e.calc_length() > 0.4]
            if not long: break
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=False)
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]
    if math.floor(min(xs) / TILE) != math.floor(max(xs) / TILE) or math.floor(min(ys) / TILE) != math.floor(max(ys) / TILE):
        for ax, lo, hi in ((0, min(xs), max(xs)), (1, min(ys), max(ys))):          # cut long things at the tile lines
            g = math.floor(lo / TILE + 1) * TILE
            while g < hi:
                co = [0, 0, 0]; co[ax] = g; no = [0, 0, 0]; no[ax] = 1
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no); g += TILE
        by = collections.defaultdict(list)
        for f in bm.faces: cc = f.calc_center_median(); by[tk(cc.x, cc.y, TILE)].append(f)
        if len(by) > 1:
            bm.faces.index_update()
            for t, fs in by.items():
                idx = {f.index for f in fs}; cp = bm.copy(); cp.faces.index_update()
                bmesh.ops.delete(cp, geom=[f for f in cp.faces if f.index not in idx], context="FACES")
                add(pre + t, cp, slots); cp.free()
            bm.free(); continue
        t = next(iter(by))
    else:
        t = tk(c.x, c.y, TILE)
    add(pre + t, bm, slots)
for o in list(sc.objects):
    if o.type != "LIGHT": bpy.data.objects.remove(o, do_unlink=True)
def box_uv(bm):
    """World-space box mapping, 1 UV unit = 1 m (textures tile at true scale)."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal; a = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = l.vert.co; l[uv].uv = (p.y, p.z) if a == 0 else ((p.x, p.z) if a == 1 else (p.x, p.y))
info = {}
for key, (bm, ml) in tiles.items():
    bm.normal_update(); box_uv(bm)
    me = bpy.data.meshes.new(key); bm.to_mesh(me); bm.free()
    for m in ml: me.materials.append(m)
    ob = bpy.data.objects.new(key, me); sc.collection.objects.link(ob)
    if key.startswith("lm_"):
        me.uv_layers.new(name="lm"); area = sum(p.area for p in me.polygons)
        size = int(min(2048, max(256, math.ceil(math.sqrt(area) / 0.042 * 1.15 / 64) * 64)))   # about 4 cm per texel (graphics memory ~300 MB in all)
        info[key] = {"area": round(area), "tris": sum(len(p.vertices) - 2 for p in me.polygons), "size": size}
    if key.startswith("vc_"):
        me.color_attributes.new("lm", "FLOAT_COLOR", "CORNER"); me.color_attributes.active_color_name = "lm"
        info[key] = {"area": 0, "tris": sum(len(p.vertices) - 2 for p in me.polygons), "size": 0, "verts": len(me.vertices)}
# second UV set: islands by angle, packed with a margin (bake target)
for key in [k for k in info if k.startswith("lm_")]:
    ob = bpy.data.objects[key]; me = ob.data
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    me.uv_layers.active_index = 1
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=4.0 / info[key]["size"], area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=6.0 / info[key]["size"])        # fill the square: more texels per metre
    bpy.ops.object.mode_set(mode="OBJECT")
    me.uv_layers.active_index = 0; me.uv_layers[0].active_render = True
    print("uv", key, info[key], flush=True)
bpy.ops.file.pack_all()
json.dump(info, open(os.path.join(A.out, "tiles.json"), "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(A.out, "plant_lm.blend"), compress=True)
print("tiles", len(info), "objects", len(sc.objects), "tris", sum(v["tris"] for v in info.values()))
