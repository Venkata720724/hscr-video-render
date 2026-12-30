"""Baked lighting, step 3 of 3 (one runner). Puts the baked tiles together for the browser:
plant_<plant>.glb (each baked tile one mesh with only its baked UV set; live parts with their own materials) and
lm/<tile>.webp (baked appearance, scaled by one common factor S and sRGB-encoded) with lm/manifest.json.
usage: python lm_export.py --blend plant_lm.blend --exr DIR --out DIR"""
import sys, os, json, glob, argparse
import bpy, numpy as np
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument("--blend", required=True); ap.add_argument("--exr", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--plant", default="nmp"); A = ap.parse_args(); os.makedirs(os.path.join(A.out, "lm"), exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=A.blend)
# ---------------------------------------------------------------- baked images: one common scale so the tiles match at their seams
imgs = {}
for p in sorted(glob.glob(os.path.join(A.exr, "*.exr"))):
    im = bpy.data.images.load(p); w, h = im.size
    a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[..., :3]; bpy.data.images.remove(im)
    imgs[os.path.basename(p)[:-4]] = a
VC = {os.path.basename(p)[:-4]: np.load(p).astype(np.float32) for p in glob.glob(os.path.join(A.exr, "vc_*.npy"))}
lum = np.concatenate([(a @ np.array([0.2126, 0.7152, 0.0722], np.float32)).ravel() for a in imgs.values()])
S = float(np.percentile(lum[lum > 1e-4], 99.7)) * 1.05
man = {"scale": S, "tiles": {}}
for k, a in imgs.items():
    v = np.clip(a / S, 0, 1); v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)          # sRGB encode
    Image.fromarray((np.flipud(v) * 255 + 0.5).astype(np.uint8)).save(os.path.join(A.out, "lm", k + ".webp"), quality=86, method=5)
    man["tiles"][k] = f"lm/{k}.webp"
man["vc"] = sorted(VC)
json.dump(man, open(os.path.join(A.out, "lm", "manifest.json"), "w"), indent=1)
print("lightmaps", len(imgs), "scale", round(S, 4))
# ---------------------------------------------------------------- geometry: baked tiles keep only their baked UVs and one placeholder material
sc = bpy.context.scene
base = bpy.data.materials.new("lm_baked")
for ob in sc.objects:
    if ob.type != "MESH": continue
    if ob.name.startswith("vc_") and ob.name in VC:                     # baked vertex colours, on the same scale S as the textures
        me = ob.data; v = VC[ob.name].copy()
        if len(v) == len(me.loops):
            # corners a bake ray could not reach (inside a flange, a plinth, a joint) come out black: give them the colour of
            # the same vertex's lit corners, or of neighbouring vertices
            lv = np.zeros(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", lv)
            lum = v.sum(1); ok = lum > 0.003; nv = len(me.vertices)
            acc = np.zeros((nv, 3)); cnt = np.zeros(nv); np.add.at(acc, lv[ok], v[ok]); np.add.at(cnt, lv[ok], 1)
            ev = np.zeros(len(me.edges) * 2, np.int64); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)
            for _ in range(6):
                have = cnt > 0
                if have.all(): break
                na = np.zeros((nv, 3)); nc = np.zeros(nv)
                for a_, b_ in ((0, 1), (1, 0)):
                    src = have[ev[:, a_]]; np.add.at(na, ev[src, b_], acc[ev[src, a_]] / cnt[ev[src, a_], None]); np.add.at(nc, ev[src, b_], 1)
                fill = (~have) & (nc > 0); acc[fill] = na[fill] / nc[fill, None]; cnt[fill] = 1
            vm = np.where(cnt[:, None] > 0, acc / np.maximum(cnt, 1)[:, None], np.median(v[ok], 0) if ok.any() else 0.5)
            v[~ok] = vm[lv[~ok]]
        v = np.clip(v / S, 0, 1); a = np.ones((len(v), 4), np.float32); a[:, :3] = v
        ca = me.color_attributes["lm"]; ca.data.foreach_set("color", a.ravel()); me.color_attributes.active_color_name = "lm"
        for p in me.polygons: p.material_index = 0
        me.materials.clear(); me.materials.append(base)
    if ob.name.startswith("lm_"):
        me = ob.data
        if len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[0])
        for p in me.polygons: p.material_index = 0
        me.materials.clear(); me.materials.append(base)
def flatten_materials():
    """glTF keeps only image textures: procedural colour variation and bump are dropped, the base colour stays."""
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        nt = m.node_tree; b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not b: continue
        for name in ("Base Color", "Normal", "Roughness", "Metallic"):
            for l in list(b.inputs[name].links):
                if l.from_node.type != "TEX_IMAGE" and not (name == "Normal" and l.from_node.type == "NORMAL_MAP"): nt.links.remove(l)
flatten_materials()
for o in list(sc.objects):
    if o.type != "MESH": bpy.data.objects.remove(o, do_unlink=True)
out = os.path.join(A.out, f"plant_{A.plant}.glb")
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_image_format="JPEG", export_jpeg_quality=85,
                          export_texcoords=True, export_normals=True, export_apply=False, export_vertex_color="ACTIVE")
print("glb MB", round(os.path.getsize(out) / 1e6, 1))
