"""Draws the placeholder screen images used on monitors (DCS, HAZOP worksheet, P&ID, emulation, test bench).
Replace any of them with real screenshots of the same name in assets/screens/ (1600x900 PNG)."""
from PIL import Image, ImageDraw, ImageFont
import os, sys
base = sys.argv[1] if len(sys.argv) > 1 else "assets/screens"
# tag sets: "generic" screens for COMMON videos (plant-neutral), one folder per plant package for plant-specific videos
TAGSETS = {"generic": dict(C1="C-1", C2="C-1", P="P-1A", FV="FV-1", E="E-1", V="V-1", PI="PI-1", FI="FI-1", TI="TI-1", LI="LI-1", AI="AI-1", unit="PROCESS UNIT", prod="Product", c1t="C-1 COLUMN", c2t="C-1 OVERHEAD", air="UTILITIES"),
           "nmp": dict(C1="C-101", C2="C-102", P="P-104A", FV="FV-141", E="E-109", V="V-102", PI="PI-1412", FI="FI-141", TI="TI-1201", LI="LI-1021", AI="AI-1071", unit="NMP RECOVERY", prod="Recovered NMP", c1t="C-102 NMP PURIFICATION", c2t="C-101 DEWATERING", air="AIR SIDE AND SCRUBBER")}
# the generic plant's screens are now real pages drawn by make_docs.py from plant_data.py (one consistent data set);
# this script only draws the stand-ins for plant packages that do not have their pages yet
TAGSETS.pop("generic", None)
for PLANT, T in TAGSETS.items():
  out = os.path.join(base, PLANT); os.makedirs(out, exist_ok=True)
  def font(sz, bold=False):
      for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""), "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"):
          if os.path.exists(p): return ImageFont.truetype(p, sz)
      return ImageFont.load_default()
  W, H = 1600, 900
  def dcs(name, title, tagrows, flow=True):
      im = Image.new("RGB", (W, H), (196, 198, 196)); d = ImageDraw.Draw(im)
      d.rectangle((0, 0, W, 54), fill=(60, 66, 72)); d.text((20, 12), title, font=font(28, True), fill=(235, 235, 235))
      d.text((W - 330, 14), T["unit"] + "  |  OPERATOR 1", font=font(20), fill=(200, 205, 210))
      if flow:   # process graphic in the grey high-performance HMI style: grey lines, colour only for abnormal states
          g = (110, 112, 110); d.line((120, 500, 600, 500), fill=g, width=6); d.line((600, 500, 600, 300), fill=g, width=6); d.line((600, 300, 1100, 300), fill=g, width=6)
          d.rounded_rectangle((300, 380, 420, 620), 50, outline=(70, 70, 70), width=4, fill=(180, 182, 180)); d.text((320, 630), T["C2"], font=font(22, True), fill=(30, 30, 30))
          d.ellipse((800, 440, 880, 520), outline=(70, 70, 70), width=4, fill=(150, 200, 150)); d.text((790, 530), T["P"], font=font(22, True), fill=(30, 30, 30))
          d.polygon(((1000, 280), (1040, 300), (1000, 320)), fill=(70, 70, 70)); d.polygon(((1080, 280), (1040, 300), (1080, 320)), fill=(70, 70, 70)); d.text((1000, 330), T["FV"], font=font(20), fill=(30, 30, 30))
      y = 600 if flow else 100
      for tg, desc, val, unit in tagrows:
          d.rectangle((1150, y, 1560, y + 56), fill=(225, 226, 225), outline=(150, 150, 150))
          d.text((1162, y + 6), tg, font=font(20, True), fill=(20, 20, 20)); d.text((1162, y + 30), desc, font=font(16), fill=(60, 60, 60))
          d.text((1400, y + 12), f"{val} {unit}", font=font(24, True), fill=(10, 10, 120)); y += 66
      im.save(os.path.join(out, name))
  dcs("dcs_1.png", T["c1t"], [(T["PI"], T["P"] + " discharge", "4.1", "barg"), (T["FI"], "Reflux flow", "3.6", "m3/h"), (T["TI"], T["C2"] + " top", "109.8", "°C")])
  dcs("dcs_2.png", T["c2t"], [(T["PI"] + "0", T["C1"] + " top", "15.2", "kPa(a)"), (T["LI"], T["V"] + " level", "52", "%"), (T["TI"] + "5", T["C1"] + " bottom", "139.6", "°C")])
  dcs("dcs_3.png", T["air"], [(T["TI"] + "3", "Cooling water out", "34.1", "°C"), (T["AI"], "Stack emission", "4.2", "mg/Nm3"), (T["FI"] + "6", "Cooling water", "120", "m3/h")])
  dcs("dcs_overview.png", "PLANT OVERVIEW", [(T["FI"] + "0", T["prod"], "1.9", "t/h"), (T["AI"] + "4", "Water in product", "140", "ppm")])
  im = Image.new("RGB", (W, H), (250, 250, 248)); d = ImageDraw.Draw(im)
  d.text((30, 20), "HAZOP WORKSHEET  -  Node 4: " + T["C2"] + " overhead and reflux", font=font(30, True), fill=(20, 20, 20))
  cols = [("Guide word", 170), ("Deviation", 230), ("Causes", 330), ("Consequences", 330), ("Safeguards", 290), ("Actions", 200)]
  x = 30; y = 90
  for c, w in cols: d.rectangle((x, y, x + w, y + 44), fill=(40, 60, 90)); d.text((x + 8, y + 10), c, font=font(20, True), fill=(255, 255, 255)); x += w
  rows = [("NO", "No reflux flow", T["P"] + " trips; " + T["FV"] + " fails closed", "Off-spec product, top temperature rises", T["P"][:-1] + "B auto-start; TAH", "Check " + T["FV"] + " fail position"),
          ("MORE", "More pressure", "Loss of cooling water to " + T["E"], "Vacuum lost, column pressure rises", "PAH; PSV", "Confirm PSV sizing case"),
          ("LESS", "Less level " + T["V"], "Reflux > condensate", T["P"] + " loses suction", "LAL; LALL trips pump", "None")]
  for r in rows:
      y += 44; x = 30; hgt = 110
      for (c, w), t in zip(cols, r):
          d.rectangle((x, y, x + w, y + hgt), outline=(150, 150, 150)); 
          words = t.split(); line = ""; yy = y + 8
          for wd in words:
              if d.textlength(line + wd, font=font(18)) > w - 16: d.text((x + 8, yy), line, font=font(18), fill=(20, 20, 20)); yy += 24; line = ""
              line += wd + " "
          d.text((x + 8, yy), line, font=font(18), fill=(20, 20, 20)); x += w
      y += hgt - 44
  im.save(os.path.join(out, "hazop.png"))
  for nm, ttl in (("pid.png", "P&ID  PID-004  " + T["C2"] + " reflux system"), ("emulation.png", "HSCR Plant Lifecycle Emulation  -  P&ID editor")):
      im = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(im)
      d.rectangle((0, 0, W, 60), fill=(29, 29, 29) if nm == "emulation.png" else (255, 255, 255)); d.text((20, 15), ttl, font=font(26, True), fill=(240, 240, 240) if nm == "emulation.png" else (0, 0, 0))
      if nm == "emulation.png": d.rectangle((0, 60, 260, H), fill=(240, 238, 234)); [d.text((20, 90 + 40 * i), t, font=font(20), fill=(40, 40, 40)) for i, t in enumerate(("Pump", "Gate valve", "Check valve", "Control valve", "Instrument", "Line"))]
      ox = 300 if nm == "emulation.png" else 60
      d.rounded_rectangle((ox + 80, 160, ox + 200, 560), 60, outline=(0, 0, 0), width=3); d.text((ox + 95, 570), T["C2"], font=font(22, True), fill=(0, 0, 0))
      d.line((ox + 140, 160, ox + 140, 110, ox + 600, 110, ox + 600, 200), fill=(0, 0, 0), width=3); d.rectangle((ox + 540, 200, ox + 660, 260), outline=(0, 0, 0), width=3); d.text((ox + 560, 270), T["E"], font=font(20, True), fill=(0, 0, 0))
      d.line((ox + 600, 260, ox + 600, 360), fill=(0, 0, 0), width=3); d.ellipse((ox + 520, 360, ox + 700, 450), outline=(0, 0, 0), width=3); d.text((ox + 570, 455), T["V"], font=font(20, True), fill=(0, 0, 0))
      d.line((ox + 610, 450, ox + 610, 640, ox + 700, 640), fill=(0, 0, 0), width=3); d.ellipse((ox + 700, 600, ox + 780, 680), outline=(0, 0, 0), width=3); d.text((ox + 700, 690), T["P"], font=font(20, True), fill=(0, 0, 0))
      d.line((ox + 780, 640, ox + 1000, 640, ox + 1000, 300, ox + 200, 300), fill=(0, 0, 0), width=3); d.ellipse((ox + 930, 500, ox + 990, 560), outline=(0, 0, 0), width=2); d.text((ox + 938, 518), "FIC", font=font(16), fill=(0, 0, 0))
      if nm == "emulation.png": d.rounded_rectangle((ox + 1020, 580, ox + 1280, 700), 10, fill=(255, 244, 214), outline=(176, 90, 41), width=2); d.text((ox + 1034, 595), "Reviewer (I&C):", font=font(18, True), fill=(120, 60, 20)); d.text((ox + 1034, 625), "Add a flow transmitter", font=font(17), fill=(60, 40, 20)); d.text((ox + 1034, 650), "upstream of " + T["FV"] + ".", font=font(17), fill=(60, 40, 20))
      im.save(os.path.join(out, nm))
  im = Image.new("RGB", (W, H), (30, 34, 38)); d = ImageDraw.Draw(im); d.text((40, 30), "PUMP PERFORMANCE TEST  -  ISO 9906 Grade 2B", font=font(32, True), fill=(230, 230, 230))
  for i, (k, v) in enumerate((("Flow", "18.2 m3/h"), ("Head", "46.8 m"), ("Power", "4.31 kW"), ("Speed", "2950 rpm"), ("Vibration", "1.8 mm/s"))):
      d.text((60, 140 + 80 * i), k, font=font(30), fill=(180, 190, 200)); d.text((420, 140 + 80 * i), v, font=font(34, True), fill=(120, 220, 140))
  im.save(os.path.join(out, "test_bench.png")); print("screens ->", out)
  sg = Image.new("RGB", (700, 450), (245, 245, 240)); d = ImageDraw.Draw(sg)
  d.rectangle((0, 0, 700, 110), fill=(200, 30, 25)); d.text((40, 28), "DANGER", font=font(56, True), fill=(255, 255, 255))
  d.text((40, 150), "HYDROTEST IN PROGRESS", font=font(44, True), fill=(20, 20, 20)); d.text((40, 230), "Line under pressure", font=font(36), fill=(20, 20, 20))
  d.text((40, 300), "KEEP OUT", font=font(52, True), fill=(200, 30, 25)); sg.save(os.path.join(out, "sign_hydrotest.png"))
