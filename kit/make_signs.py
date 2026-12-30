"""HSCR signboards for the 3D sets (printed signs: white board, HSCR logo, unit name). python make_signs.py"""
import os
from PIL import Image, ImageDraw, ImageFont
KIT = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(KIT, "fonts")
LOGO = Image.open(os.path.join(KIT, "assets_kit", "logo", "hscr_logo_on_light.png")).convert("RGBA")
def sign(fn, lines, w=2400, h=600, accent=(176, 90, 41)):
    im = Image.new("RGBA", (w, h), (246, 246, 243, 255)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w - 1, h - 1), outline=(40, 40, 40, 255), width=14); d.rectangle((0, h - 38, w, h), fill=accent + (255,))
    lg = LOGO.resize((int(LOGO.width * 190 / LOGO.height), 190), Image.LANCZOS); im.alpha_composite(lg, ((w - lg.width) // 2, 60))
    y = 290
    for i, (t, size) in enumerate(lines):
        f = ImageFont.truetype(os.path.join(F, "Poppins-SemiBold.ttf" if i == 0 else "Poppins-Regular.ttf"), size)
        tw = d.textlength(t, font=f); d.text(((w - tw) / 2, y), t, font=f, fill=(30, 30, 30, 255)); y += size + 22
    im.convert("RGB").save(os.path.join(KIT, "assets_kit", "signs", fn), quality=95)
sign("sign_unit_generic.png", [("Process Unit 100", 120), ("Distillation and solvent recovery", 64)])
sign("sign_unit_nmp.png", [("Solvent Recovery Unit", 120), ("Solvent recovery for the electrode coating line", 64)])
sign("sign_control_room.png", [("Central Control Room", 120), ("Authorised persons only", 64)], h=560)
sign("sign_site.png", [("Proposed Plant Site", 120), ("Survey and soil investigation in progress", 64)])
sign("sign_room.png", [("Plant Lifecycle Emulation", 110), ("hscrgroups.com", 64)], w=2400, h=560)
print("signs written")

# ---------------------------------------------------------------- small plates: pump push-button stations, motor nameplates, equipment ID boards
import json, re
def plate(fn, title, sub="", w=750, h=300, bg=(246, 246, 243), fg=(30, 30, 30)):
    im = Image.new("RGBA", (w, h), bg + (255,)); d = ImageDraw.Draw(im); d.rectangle((0, 0, w - 1, h - 1), outline=(60, 60, 60, 255), width=8)
    lg = LOGO.resize((int(LOGO.width * 70 / LOGO.height), 70), Image.LANCZOS); im.alpha_composite(lg, (24, 22))
    f1 = ImageFont.truetype(os.path.join(F, "Poppins-SemiBold.ttf"), 96); f2 = ImageFont.truetype(os.path.join(F, "Poppins-Regular.ttf"), 40)
    d.text((24, 104), title, font=f1, fill=fg + (255,));
    if sub: d.text((24, 226), sub, font=f2, fill=fg + (255,))
    im.convert("RGB").save(os.path.join(KIT, "assets_kit", "signs", fn), quality=95)
TAGS = json.load(open(os.path.join(KIT, "tags.json")))
pumps = sorted({k.split(".")[0] for grp in TAGS.values() for k in grp})
pumps = [p for p in pumps if re.fullmatch(r"P-\d+[A-Z]", p)]
import plant_data as P
KW = {"P-1": P.P1["kw"], "P-2": 4.0, "P-3": 5.5, "P-4": 7.5}          # as built in sets.py / plants/generic/world.py
for p in pumps:
    plate(f"plate_{p}.png", p, "START  /  STOP")
    fam = re.sub(r"[A-Z]$", "", p)
    plate(f"np_{p}.png", p, (f"{KW[fam]} kW  415 V  2950 rpm" if fam in KW else "415 V  50 Hz  2950 rpm"), bg=(205, 208, 210))
for eq, svc in (("C-1", "Solvent recovery column"), ("V-1", "Reflux drum"), ("TK-1", "Feed tank"), ("TK-2", "Product tank"), ("TK-3", "Water tank"),
                ("C-101", "Solvent distillation column"), ("C-102", "Solvent finishing column")):
    plate(f"eq_{eq}.png", eq, svc, w=1200, h=420)
im = Image.new("RGB", (630, 840), (250, 250, 247)); d = ImageDraw.Draw(im)
fa = ImageFont.truetype(os.path.join(F, "Poppins-SemiBold.ttf"), 34); fb = ImageFont.truetype(os.path.join(F, "Poppins-Regular.ttf"), 26)
d.text((30, 30), "P-1A pre-start checklist", font=fa, fill=(20, 20, 20)); y = 100
for t in ("Work permit closed", "Isolations removed", "Coupling guard fitted", "Bearing oil at mark", "Seal flush open", "Suction valve open",
          "Casing vented", "Discharge valve closed", "Min-flow line open", "Control room informed"):
    d.rectangle((30, y, 58, y + 28), outline=(30, 30, 30), width=3); d.text((76, y - 4), t, font=fb, fill=(30, 30, 30)); y += 66
im.save(os.path.join(KIT, "assets_kit", "signs", "checklist.png"))
print("plates written:", len(pumps), "pumps")

def sheet(fn, title, rows):
    im = Image.new("RGB", (630, 840), (250, 250, 247)); d = ImageDraw.Draw(im); y = 100
    d.text((30, 30), title, font=fa, fill=(20, 20, 20))
    for t in rows:
        d.rectangle((30, y, 58, y + 28), outline=(30, 30, 30), width=3); d.text((76, y - 4), t, font=fb, fill=(30, 30, 30)); y += 66
    im.save(os.path.join(KIT, "assets_kit", "signs", fn))
sheet("fat_record.png", "P-1A performance test", ["Speed 2950 rpm", "Point 1: shut-off", "Point 2: 0.6 m3/h", "Point 3: 1.2 m3/h", "Point 4: 2.3 m3/h (rated)", "Point 5: 2.8 m3/h", "Vibration", "Seal leakage", "Noise", "Witness signature"])
sheet("hydro_record.png", "Hydrostatic test record", ["Spool number", "Test medium: water", "Test pressure", "Hold time: 30 min", "Gauge calibrated", "Vents open, air out", "Pressure held", "No visible leaks", "Drained after test", "Inspector signature"])
sheet("loop_record.png", "Loop check: PT-104", ["Range 0-10 barg", "4 mA at 0 %", "12 mA at 50 %", "20 mA at 100 %", "DCS reading", "Alarm PAL-104", "P-1B auto-start", "Tag plate fitted", "Cable glands", "Signature"])
