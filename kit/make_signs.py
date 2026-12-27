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
sign("sign_unit_nmp.png", [("NMP Recovery Unit", 120), ("Solvent recovery for the electrode coating line", 64)])
sign("sign_control_room.png", [("Central Control Room", 120), ("Authorised persons only", 64)], h=560)
sign("sign_site.png", [("Proposed Plant Site", 120), ("Survey and soil investigation in progress", 64)])
sign("sign_room.png", [("Plant Lifecycle Certification", 110), ("hscrgroups.com", 64)], w=2400, h=560)
print("signs written")
