"""Baked lighting, step 2 of 3 (many runners in parallel). Bakes the full diffuse appearance (surface colour x direct
and bounced light from the sun and the sky image used in the videos) of the given tiles into their second UV set.
usage: python lm_bake.py --blend plant_lm.blend --tiles lm_0_1,lm_2_3 --out DIR [--samples 160]"""
import sys, os, json, argparse
import bpy
ap = argparse.ArgumentParser(); ap.add_argument("--blend", required=True); ap.add_argument("--tiles", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--samples", type=int, default=160); A = ap.parse_args(); os.makedirs(A.out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=A.blend)
info = json.load(open(os.path.join(os.path.dirname(A.blend), "tiles.json")))
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = A.samples
sc.cycles.use_denoising = False; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 1
# metals bake as their own colour without the metal factor: a diffuse bake of a metallic surface comes out near black,
# while in the videos rough galvanised and stainless steel read as light grey
for m in bpy.data.materials:
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and not n.inputs["Metallic"].links: n.inputs["Metallic"].default_value = 0.0
sc.render.threads_mode = "AUTO"; sc.render.bake.margin = 8; sc.render.bake.margin_type = "EXTEND"
for key in A.tiles.split(","):
    ob = bpy.data.objects.get(key)
    if not ob: print("missing", key); continue
    if key.startswith("vc_"):                                           # thin parts: bake into their vertex colours
        for s in ob.material_slots:
            if s.material is None: s.material = bpy.data.materials.get("lm_none") or bpy.data.materials.new("lm_none")
        ob.data.color_attributes.active_color_name = "lm"
        bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR", "DIRECT", "INDIRECT"}, target="VERTEX_COLORS", use_clear=True)
        import numpy as np
        a = np.zeros(len(ob.data.vertices) * 4, np.float32); ob.data.color_attributes["lm"].data.foreach_get("color", a)
        np.save(os.path.join(A.out, key + ".npy"), a.reshape(-1, 4)[:, :3].astype(np.float16)); print("baked", key, "vertex colours", flush=True); continue
    n = info[key]["size"]; img = bpy.data.images.new(key, n, n, float_buffer=True)
    for s in ob.material_slots:
        if s.material is None: s.material = bpy.data.materials.get("lm_none") or bpy.data.materials.new("lm_none"); s.material.use_nodes = True
        m = s.material
        if not m or not m.use_nodes: continue
        nt = m.node_tree; node = nt.nodes.get("LM_BAKE") or nt.nodes.new("ShaderNodeTexImage"); node.name = "LM_BAKE"
        node.image = img; nt.nodes.active = node
    ob.data.uv_layers.active_index = 1                                  # bake into the lightmap UV set
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR", "DIRECT", "INDIRECT"}, use_clear=True)
    ob.data.uv_layers.active_index = 0
    img.filepath_raw = os.path.join(A.out, key + ".exr"); img.file_format = "OPEN_EXR"; img.save()
    print("baked", key, n, flush=True); bpy.data.images.remove(img)
