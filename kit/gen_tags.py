"""Builds every set once and writes tags.json (all valid tag names per set and plant) and docs/TAGS.md. Run after changing a world."""
import sys, os, json, importlib, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hscr_lib as H, sets as S
out = {}
def run(key, fn):
    bpy.ops.wm.read_factory_settings(use_empty=True); H.TAGS.clear(); H.MATS.clear(); H.STATE["cam"] = None
    fn(H.M()); out[key] = {k: [round(x, 2) for x in v["pos"]] for k, v in sorted(H.TAGS.items())}
for p in sorted(os.listdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "plants"))):
    if os.path.isdir(os.path.join("plants", p)) and not p.startswith("_"):
        run("plant:" + p, lambda Mt, p=p: importlib.import_module(f"plants.{p}.world").build(Mt))
run("site_plot", S.build_site_plot)
for k, f in S.COMMON_SETS.items():
    if k != "site_plot": run(k, f)
json.dump(out, open("tags.json", "w"), indent=1)
os.makedirs("docs", exist_ok=True)
with open("docs/TAGS.md", "w") as f:
    f.write("# Tags you may use in shot JSON\n\nA tag is a named point (x, y, z in metres). Use it as a camera target, a label anchor or a person's position.\n"
            "You can offset a tag: `\"P-1A+0,-2,0\"` means 2 m south of P-1A. Only the tags of the set (and plant) in the shot exist.\n\n")
    for k, tags in out.items():
        f.write(f"## {k}\n\n" + ", ".join(f"`{t}`" for t in tags) + "\n\n")
print({k: len(v) for k, v in out.items()})
