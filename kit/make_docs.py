"""Screens and engineering documents for the videos, drawn from plant_data.py (one set of numbers, tags as in 3D).
HTML/SVG pages rendered to PNG with headless Chromium:   python make_docs.py [names...]
Output: assets_kit/screens/generic/<name>.png (16:9, 1920 x 1080)."""
import os, sys, math, json, base64
import plant_data as P
KIT = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(KIT, "assets_kit", "screens", "generic"); os.makedirs(OUT, exist_ok=True)
FONT = os.path.join(KIT, "fonts")
def _b64(p): return base64.b64encode(open(p, "rb").read()).decode()
LOGO_LIGHT = "data:image/png;base64," + _b64(os.path.join(KIT, "assets_kit", "logo", "hscr_logo_on_light.png"))
LOGO_DARK = "data:image/png;base64," + _b64(os.path.join(KIT, "assets_kit", "logo", "hscr_logo.png"))
f1 = lambda x, n=1: f"{x:,.{n}f}"

CSS = f"""
@font-face {{ font-family: P; src: url(file://{FONT}/Poppins-Regular.ttf); }}
@font-face {{ font-family: P; font-weight: 500; src: url(file://{FONT}/Poppins-Medium.ttf); }}
@font-face {{ font-family: P; font-weight: 600; src: url(file://{FONT}/Poppins-SemiBold.ttf); }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ width: 1920px; height: 1080px; overflow: hidden; font-family: P, sans-serif; color: #1e1e1e; background: #fff; }}
.sheet {{ position: absolute; inset: 18px; border: 3px solid #222; }}
.tb {{ position: absolute; right: 0; bottom: 0; width: 760px; height: 150px; border-left: 2px solid #222; border-top: 2px solid #222; display: grid;
       grid-template-columns: 200px 1fr 120px; grid-template-rows: 1fr 1fr 1fr; font-size: 15px; }}
.tb div {{ border-right: 1px solid #555; border-bottom: 1px solid #555; padding: 4px 8px; }}
.tb .logo {{ grid-row: 1 / 4; display: flex; align-items: center; justify-content: center; }}
.tb .logo img {{ width: 170px; }}
.tb b {{ font-weight: 600; }}
.h1 {{ font-size: 30px; font-weight: 600; }}
table {{ border-collapse: collapse; }}
th, td {{ border: 1px solid #8a8a8a; padding: 7px 10px; font-size: 19px; text-align: left; vertical-align: top; }}
th {{ background: #23344f; color: #fff; font-weight: 500; }}
.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
.hdr {{ display: flex; align-items: center; justify-content: space-between; padding: 18px 28px 10px; border-bottom: 2px solid #222; }}
.hdr img {{ height: 52px; }}
.stamp {{ position: absolute; border: 6px solid #1d7a35; color: #1d7a35; font-weight: 600; font-size: 46px; padding: 6px 26px; transform: rotate(-8deg); border-radius: 10px; opacity: 0.9; }}
"""

def title_block(title, docno, rev="A", status="Issued for review", date="2027-01-15"):
    return f"""<div class="tb"><div class="logo"><img src="{LOGO_LIGHT}"></div>
      <div><b>{P.CLIENT}</b> &nbsp; {P.UNIT} &ndash; {P.PLANT}</div><div>Rev <b>{rev}</b></div>
      <div class="h1" style="font-size:21px">{title}</div><div>{date}</div>
      <div>Doc. <b>{docno}</b> &nbsp; {status}</div><div>Sheet 1 of 1</div></div>"""

def page(body, css=""):
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}{css}</style></head><body>{body}</body></html>"

# ------------------------------------------------------------------------------------------------- SVG helpers (ISA-5.1 style)
class S:
    def __init__(self): self.e = []
    def add(self, x): self.e.append(x); return self
    def line(self, pts, w=2.2, dash=None, arrow=False, col="#111"):
        d = " ".join(f"{'M' if i == 0 else 'L'}{x},{y}" for i, (x, y) in enumerate(pts))
        self.add(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" {'stroke-dasharray="%s"' % dash.strip("'") if dash else ""} {'marker-end="url(#arr)"' if arrow else ""}/>')
    def signal(self, pts): self.line(pts, 1.4, "'8 5'")
    def text(self, x, y, t, size=16, anchor="middle", weight=400, col="#111"):
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{col}">{t}</text>')
    def gate(self, x, y, vertical=False, label=None):
        if vertical: self.add(f'<path d="M{x-9},{y-12} L{x+9},{y-12} L{x-9},{y+12} L{x+9},{y+12} Z" fill="#fff" stroke="#111" stroke-width="2"/>')
        else: self.add(f'<path d="M{x-12},{y-9} L{x-12},{y+9} L{x+12},{y-9} L{x+12},{y+9} Z" fill="#fff" stroke="#111" stroke-width="2"/>')
        if label:
            left = label.startswith("<")
            label = label.lstrip("<")
            self.text(x + ((-16 if left else 16) if vertical else 0), y + (4 if vertical else -14), label, 12, ("end" if left else "start") if vertical else "middle")
    def check(self, x, y):           # vertical check valve, flow up
        self.add(f'<path d="M{x-9},{y-12} L{x+9},{y-12} L{x-9},{y+12} L{x+9},{y+12} Z" fill="#fff" stroke="#111" stroke-width="2"/>')
        self.add(f'<path d="M{x-9},{y+12} L{x+9},{y-12}" stroke="#111" stroke-width="2"/><circle cx="{x+9}" cy="{y-12}" r="3" fill="#111"/>')
    def control(self, x, y, tag, vertical=False):
        self.gate(x, y, vertical)
        self.add(f'<path d="M{x},{y} L{x},{y-30}" stroke="#111" stroke-width="2"/><path d="M{x-14},{y-30} A14,14 0 0 1 {x+14},{y-30} Z" fill="#fff" stroke="#111" stroke-width="2"/>')
        self.text(x, y + 30, tag, 13)
    def strainer(self, x, y):                 # Y-type strainer on a horizontal line
        self.add(f'<path d="M{x-14},{y-8} L{x-14},{y+8} M{x+14},{y-8} L{x+14},{y+8} M{x-14},{y} L{x+14},{y} M{x-4},{y} L{x+8},{y+16}" stroke="#111" stroke-width="2" fill="none"/>'
                 f'<path d="M{x+2},{y+20} L{x+14},{y+12}" stroke="#111" stroke-width="3"/>'); self.text(x, y - 14, "Y", 11)
    def bubble(self, x, y, tag, kind="field"):
        a, b = tag.split("-")
        if kind == "dcs":
            self.add(f'<rect x="{x-30}" y="{y-30}" width="60" height="60" fill="#fff" stroke="#111" stroke-width="1.8"/>')
            self.add(f'<circle cx="{x}" cy="{y}" r="30" fill="#fff" stroke="#111" stroke-width="1.8"/><path d="M{x-30},{y} L{x+30},{y}" stroke="#111" stroke-width="1.6"/>')
        else:
            self.add(f'<circle cx="{x}" cy="{y}" r="28" fill="#fff" stroke="#111" stroke-width="1.8"/>')
            if kind == "local_panel": self.add(f'<path d="M{x-28},{y} L{x+28},{y}" stroke="#111" stroke-width="1.6"/>')
        self.text(x, y - 3 if kind != "field" else y - 2, a, 15, weight=600); self.text(x, y + 16, b, 13)
    def pump(self, x, y, tag, r=34):
        self.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" stroke="#111" stroke-width="2.4"/>')
        self.add(f'<path d="M{x},{y-r} L{x+r+10},{y-r} L{x+r+10},{y-r+16}" fill="none" stroke="#111" stroke-width="2.4"/>')
        self.add(f'<path d="M{x-r*0.7},{y+r*0.7} L{x-r*0.9},{y+r+14} L{x+r*0.9},{y+r+14} L{x+r*0.7},{y+r*0.7}" fill="none" stroke="#111" stroke-width="2"/>')
        self.text(x, y + r + 40, tag, 17, weight=600)
    def drum(self, x, y, w, h, tag, sub=""):
        r = h / 2
        self.add(f'<path d="M{x+r},{y} L{x+w-r},{y} A{r},{r} 0 0 1 {x+w-r},{y+h} L{x+r},{y+h} A{r},{r} 0 0 1 {x+r},{y} Z" fill="#fff" stroke="#111" stroke-width="2.6"/>')
        self.text(x + w / 2, y + h / 2 + 2, tag, 20, weight=600); self.text(x + w / 2, y + h / 2 + 24, sub, 13)
    def offsheet(self, x, y, txt, right=True):
        if right: self.add(f'<path d="M{x},{y-14} L{x+120},{y-14} L{x+140},{y} L{x+120},{y+14} L{x},{y+14} Z" fill="#fff" stroke="#111" stroke-width="1.8"/>'); self.text(x + 65, y + 5, txt, 13)
        else: self.add(f'<path d="M{x},{y-14} L{x-120},{y-14} L{x-140},{y} L{x-120},{y+14} L{x},{y+14} Z" fill="#fff" stroke="#111" stroke-width="1.8"/>'); self.text(x - 65, y + 5, txt, 13)
    def svg(self, w=1880, h=890):
        return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" style="font-family:P">'
                '<defs><marker id="arr" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 Z" fill="#111"/></marker></defs>'
                + "".join(self.e) + "</svg>")

# ------------------------------------------------------------------------------------------------- P&ID: reflux drum and pumps
def pid(rev="A", comment=None):
    s = S(); gaps = []
    def gap(x, y, horizontal=True): s.add(f'<rect x="{x-10}" y="{y-4}" width="20" height="8" fill="#fff"/>' if horizontal else f'<rect x="{x-4}" y="{y-10}" width="8" height="20" fill="#fff"/>')
    # V-1 with two independent level transmitters: LT-101 (control and alarm), LT-102 (trip)
    s.drum(260, 130, 520, 150, "V-1", "Reflux drum, 1.2 m ID x 3.0 m T/T")
    s.line([(380, 50), (380, 130)], arrow=True); s.offsheet(380, 50, "From E-1", right=False); s.text(390, 95, '4"-PL-1004-A1A', 12, "start")
    s.line([(660, 130), (660, 50)]); s.offsheet(660, 50, "To VP-1 (vacuum)")
    for y0, tag in ((185, "LT-101"), (245, "LT-102")):
        s.line([(780, y0 - 10), (840, y0 - 10)], 1.8); s.line([(780, y0 + 10), (840, y0 + 10)], 1.8); s.bubble(870 if tag == "LT-101" else 870, y0 if tag == "LT-101" else y0 + 30, tag)
    s.signal([(898, 185), (1002, 185)]); s.bubble(1030, 185, "LIC-101", "dcs"); s.bubble(1030, 95, "LAL-101", "dcs"); s.signal([(1030, 155), (1030, 125)])
    s.signal([(898, 275), (1002, 275)]); s.bubble(1030, 275, "LALL-102", "dcs"); s.text(1068, 270, "Safety system:", 13, "start"); s.text(1068, 288, "trips P-1A and P-1B", 13, "start")
    # suction header from the V-1 bottom outlet; each pump: suction valve, strainer; discharge: gauge, check valve,
    # minimum-flow tee with its own orifice (between the check valve and the discharge valve), discharge valve
    s.line([(420, 280), (420, 600)]); s.text(430, 470, '3"-PL-1010-A1A', 12, "start"); s.line([(330, 600), (1060, 600)])
    for x, sfx in ((360, "A"), (1040, "B")):
        px = x + 104; rx = px + 44; py = 715
        s.line([(x, 600), (x, py), (px - 34, py)]); s.gate(x, 650, True, f"HV-1{sfx}1"); s.strainer(x + 34, py)
        s.pump(px, py, f"P-1{sfx}")
        # casing vent (to drain funnel) and casing drain
        s.line([(px - 12, py - 32), (px - 12, py - 78)], 1.4); s.gate(px - 12, py - 58, True, "casing vent")
        s.text(px, py + 92, f"{P.P1['design_m3h']} m3/h, {P.P1['head_m']:.0f} m, {P.P1['kw']:.1f} kW", 12)
        s.add(f'<circle cx="{px+120}" cy="{py+15}" r="22" fill="#fff" stroke="#111" stroke-width="2"/>'); s.text(px + 120, py + 21, "M", 17, weight=600); s.line([(px + 34, py + 15), (px + 98, py + 15)], 1.6, "'3 3'")
        s.bubble(px + 215, py + 70, f"HS-101{sfx}", "local_panel"); s.signal([(px + 140, py + 25), (px + 190, py + 55)]); s.text(px + 250, py + 75, "local start/stop", 12, "start")
        s.bubble(px + 215, py - 40, f"II-101{sfx}", "dcs"); s.signal([(px + 140, py + 5), (px + 186, py - 28)])
        s.line([(rx, py - 34), (rx, 440)]); s.check(rx, 575); s.gate(rx, 520, True, f"<HV-1{sfx}2")
        s.line([(rx, 640), (rx + 36, 640)], 1.6); s.bubble(rx + 64, 640, f"PI-101{sfx}")
        s.line([(rx, 548), (rx + 60, 548), (rx + 60, 480)], 1.8)
        s.add(f'<rect x="{rx+46}" y="{500}" width="28" height="22" fill="#fff" stroke="#111" stroke-width="1.8"/>'); s.text(rx + 82, 516, f"RO-101{sfx}", 12, "start")
    gap(508, 600); s.line([(508, 590), (508, 612)])                  # P-1A riser crosses the suction header: not connected
    s.line([(568, 480), (1350, 480)], 1.8); gap(1188, 480); s.line([(1188, 470), (1188, 492)])
    s.line([(1350, 480), (1350, 360), (720, 360), (720, 280)], 1.8, arrow=True); s.text(1000, 352, '1"-PL-1013 minimum flow to V-1', 12)
    # discharge header -> PT-104, FT-102, FV-102 reflux to C-1; distillate branch via LV-101
    s.line([(508, 440), (1640, 440)]); gap(1350, 440, True); s.line([(1350, 430), (1350, 452)], 1.8); s.text(560, 430, '2"-PL-1011-A1A', 12, "start")
    s.bubble(1470, 375, "PT-104"); s.line([(1470, 403), (1470, 440)], 1.6)
    s.add('<rect x="1520" y="428" width="40" height="24" fill="#fff" stroke="#111" stroke-width="2"/>'); s.text(1540, 470, "FT-102", 12)
    s.control(1690, 440, "FV-102"); s.line([(1640, 440), (1678, 440)]); s.line([(1702, 440), (1745, 440)], arrow=True); s.offsheet(1745, 440, "Reflux to C-1 top")
    s.bubble(1610, 300, "FIC-102", "dcs"); s.signal([(1540, 428), (1590, 322)]); s.signal([(1640, 300), (1690, 300), (1690, 410)])
    s.line([(1420, 440), (1420, 640), (1678, 640)]); s.control(1690, 640, "LV-101"); s.line([(1702, 640), (1745, 640)], arrow=True); s.offsheet(1745, 640, "Distillate to TK-3")
    s.signal([(1060, 185), (1780, 185), (1780, 560), (1690, 560), (1690, 610)])
    s.text(30, 900, "Notes: 1. One pump running, one on automatic standby (P-1B starts on low discharge pressure PT-104). 2. LT-102 and LALL-102 are independent of the control loop.", 13, "start")
    s.text(30, 920, "3. Crossing lines shown with a break are not connected. 4. Line class A1A: carbon steel, ASME class 150.", 13, "start")
    note = ""
    if comment:
        note = f'<div style="position:absolute;left:1160px;top:690px;width:640px;background:#fff6d6;border:2px solid #c79a18;padding:12px 16px;font-size:19px;"><b>Reviewer comment ({comment[0]}):</b><br>{comment[1]}</div>'
    revb = '<div style="position:absolute;left:1200px;top:750px;font-size:17px;color:#a11">&#9651; B: low-flow alarm FAL-102 added; minimum-flow valve shown</div>' if rev == "B" else ""
    return page(f'<div class="sheet"><div style="position:absolute;left:24px;top:10px" class="h1">P&amp;ID &ndash; Reflux drum V-1 and reflux pumps P-1A/B</div>'
                f'<div style="position:absolute;left:0;top:40px">{s.svg(1880, 940)}</div>{note}{revb}{title_block("Piping and instrument diagram: reflux system", "PID-PU100-004", rev, "Issued for review" if rev == "A" else "Approved for construction")}</div>')

# ------------------------------------------------------------------------------------------------- DCS screens (ISA-101 high-performance style: grey, colour only for state/alarm)
DCSS = """body{background:#c9cbcd;color:#1c1c1c;font-family:P}
.bar{position:absolute;left:0;right:0;top:0;height:56px;background:#3c4048;color:#e8e8e8;display:flex;align-items:center;padding:0 22px;font-size:22px;gap:30px}
.bar img{height:34px}.bar .r{margin-left:auto;font-size:18px;color:#cfd3d8}
.val{font-family:'DejaVu Sans Mono',monospace;font-weight:600;font-size:22px;fill:#1a2a6c}
.fp{position:absolute;background:#dfe1e3;border:2px solid #777;padding:12px 16px;font-size:19px}
.fp h3{font-size:20px;font-weight:600;margin-bottom:8px}
.fp .row{display:flex;justify-content:space-between;gap:20px}.fp .v{font-family:'DejaVu Sans Mono',monospace;color:#1a2a6c;font-weight:600}
.btn{display:inline-block;border:2px solid #555;padding:4px 14px;margin:6px 6px 0 0;background:#eceeef;font-size:17px}
.on{background:#2f7d3c;color:#fff;border-color:#215a2b}"""
def dcs_pump(running=False, opened=False):
    """Reflux system graphic: before the start, just after the start (discharge still closed) and in normal running."""
    s = S(); G = "#555"
    lv = P.DCS["V1_level_pct"]; pv = P.DCS["PT104_run"] if opened else (P.DCS["PT104_shutoff"] if running else P.P1["suction_barg"])
    amps = P.P1["amps_run"] if opened else (round(P.P1["amps_run"] * 0.55, 1) if running else 0.0)
    flow = P.DCS["FIC102_pv"] if opened else 0.0; dist = P.DCS["FI_dist"] if opened else 0
    def brk(x, y): s.add(f'<rect x="{x-10}" y="{y-6}" width="20" height="12" fill="#c9cbcd"/>')
    # V-1 and level
    s.add('<path d="M330,100 L690,100 A70,70 0 0 1 690,240 L330,240 A70,70 0 0 1 330,100 Z" fill="#d7d9db" stroke="#444" stroke-width="3"/>'); s.text(510, 178, "V-1", 26, weight=600)
    s.add(f'<rect x="800" y="90" width="34" height="160" fill="#eee" stroke="#444" stroke-width="2"/><rect x="800" y="{250-1.6*lv}" width="34" height="{1.6*lv}" fill="#5b6f91"/>')
    s.text(817, 278, "LI-101", 16); s.add(f'<text x="817" y="306" text-anchor="middle" class="val">{lv} %</text>')
    # suction header and branches
    s.line([(560, 240), (560, 440)], 4, col=G); s.line([(220, 440), (880, 440)], 4, col=G)
    for cx, tag, st in ((330, "P-1A", running), (770, "P-1B", False)):
        s.line([(cx - 110, 440), (cx - 110, 620), (cx - 44, 620)], 4, col=G)
        s.add(f'<circle cx="{cx}" cy="620" r="44" fill="{"#2f7d3c" if st else "#d7d9db"}" stroke="#333" stroke-width="3"/>')
        s.text(cx, 700, tag, 22, weight=600); s.text(cx, 726, "RUNNING" if st else ("STANDBY  AUTO" if tag == "P-1B" else "STOPPED"), 16, col="#1e5a28" if st else "#333")
        s.line([(cx + 44, 600), (cx + 70, 600), (cx + 70, 330)], 4, col=G)
    for xb in (400, 840): brk(xb, 440); s.line([(xb, 430), (xb, 452)], 4, col=G)       # the discharge risers cross the suction header
    s.add(f'<text x="330" y="770" text-anchor="middle" class="val">II-101A  {amps:.1f} A</text>')
    # discharge header, reflux and distillate
    s.line([(400, 330), (1500, 330)], 4, col=G); brk(560, 330); s.line([(550, 330), (570, 330)], 0.1, col="#c9cbcd"); s.line([(560, 318), (560, 342)], 4, col=G)
    s.line([(1500, 330), (1560, 330)], 4, col=G); s.add('<path d="M1560,318 L1584,330 L1560,342 Z" fill="#555"/>'); s.text(1600, 336, "Reflux to C-1", 17, "start")
    s.add(f'<text x="980" y="315" class="val">PT-104  {pv:.1f} barg</text>')
    s.add(f'<text x="1300" y="315" class="val">FI-102  {flow:.2f} m3/h</text>')
    s.line([(1180, 330), (1180, 480), (1560, 480)], 4, col=G); s.add('<path d="M1560,468 L1584,480 L1560,492 Z" fill="#555"/>'); s.text(1600, 486, "Distillate to TK-3", 17, "start")
    s.add(f'<text x="1220" y="465" class="val">FI-103  {dist:,} kg/h</text>')
    fp = f"""<div class="fp" style="left:1060px;top:640px;width:780px">
      <h3>P-1A reflux pump</h3>
      <div class="row"><span>Status</span><span class="v">{'RUNNING' if running else 'STOPPED'}</span></div>
      <div class="row"><span>Start permitted (V-1 level above LALL-102)</span><span class="v">YES</span></div>
      <div class="row"><span>Start/stop from</span><span class="v">LOCAL  HS-101A</span></div>
      <div class="row"><span>Motor current II-101A</span><span class="v">{amps:.1f} A</span></div>
      <div class="row"><span>Discharge pressure PT-104</span><span class="v">{pv:.1f} barg</span></div>
      <div style="margin-top:6px"><span class="btn {'on' if running else ''}">RUN</span><span class="btn {'' if running else 'on'}">STOP</span><span class="btn">P-1B: AUTO STANDBY</span></div></div>
      <div class="fp" style="left:1060px;top:930px;width:780px"><h3 style="margin:0">FIC-102 reflux flow &nbsp; SP {P.DCS['FIC102_sp']:.2f} m3/h &nbsp; PV {flow:.2f} m3/h &nbsp; <span class="v">{'AUTO' if opened else 'MANUAL, output 0 %'}</span></h3></div>"""
    return page(f'<div class="bar"><img src="{LOGO_DARK}"><span>{P.UNIT} &nbsp;|&nbsp; C-1 reflux system</span><span class="r">Console 2 &nbsp; 08:42:15</span></div>'
                f'<div style="position:absolute;left:0;top:70px">{s.svg(1900, 1000)}</div>{fp}', DCSS)

def dcs_overview():
    s = S(); G = "#555"
    def box(x, y, w, h, t): s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#d7d9db" stroke="#444" stroke-width="2.5"/>'); s.text(x + w / 2, y + h / 2 + 7, t, 20, weight=600)
    def ln(pts): s.line(pts, 3.5, col=G, arrow=True)
    def val(x, y, t, anchor="start"): s.add(f'<text x="{x}" y="{y}" class="val" font-size="19" text-anchor="{anchor}">{t}</text>')
    s.add('<rect x="760" y="120" width="120" height="640" rx="50" fill="#d7d9db" stroke="#444" stroke-width="3"/>'); s.text(820, 450, "C-1", 26, weight=600)
    box(80, 560, 170, 110, "TK-1"); box(330, 585, 120, 60, "P-3A/B"); box(520, 420, 130, 60, "E-3")
    box(1040, 50, 220, 70, "E-1"); box(1040, 220, 220, 70, "V-1"); box(1090, 360, 120, 60, "P-1A/B")
    box(520, 700, 130, 60, "E-2"); box(1000, 790, 130, 60, "P-2A/B"); box(1420, 770, 170, 110, "TK-2"); box(1420, 340, 170, 110, "TK-3")
    ln([(250, 615), (330, 615)]); ln([(450, 615), (585, 615), (585, 480)]); ln([(650, 450), (760, 450)])
    ln([(820, 120), (820, 85), (1040, 85)]); ln([(1150, 120), (1150, 220)]); ln([(1150, 290), (1150, 360)])
    ln([(1090, 390), (960, 390), (960, 170), (880, 170)]); ln([(1210, 390), (1420, 390)])
    ln([(820, 760), (820, 820), (1000, 820)]); ln([(1130, 820), (1420, 820)])
    ln([(760, 730), (650, 730)]); ln([(585, 700), (585, 660), (760, 660)])
    val(290, 690, f"FI-001  {P.DCS['FI_feed']:,.0f} kg/h", "middle"); val(740, 150, f"TI-110  {P.T_TOP:.0f} C", "end"); val(740, 180, f"PI-110  {P.P_TOP_KPA:.0f} kPa(a)", "end")
    val(1280, 262, f"LI-101  {P.DCS['V1_level_pct']} %"); val(1150, 462, f"FIC-102  {P.DCS['FIC102_pv']:.2f} m3/h", "middle"); val(1290, 440, f"FI-103  {P.DCS['FI_dist']:,} kg/h", "middle")
    val(740, 870, f"TI-120  {P.T_BOT:.0f} C", "end"); val(1275, 870, f"FI-121  {P.DCS['FI_bott']:,} kg/h", "middle")
    s.text(585, 790, "reboiler", 15); s.text(1150, 40, "condenser", 15); s.text(585, 410, "feed preheater", 15)
    return page(f'<div class="bar"><img src="{LOGO_DARK}"><span>{P.UNIT} &nbsp;|&nbsp; Overview</span><span class="r">Console 1 &nbsp; 08:42:15</span></div>'
                f'<div style="position:absolute;left:0;top:70px">{s.svg(1900, 1000)}</div>', DCSS)

def dcs_column():
    s = S(); s.add('<rect x="300" y="110" width="140" height="780" rx="60" fill="#d7d9db" stroke="#444" stroke-width="3"/>'); s.text(370, 520, "C-1", 28, weight=600)
    temps = [(54, "TI-110 top"), (61, "TI-111"), (78, "TI-112"), (104, "TI-113"), (127, "TI-114"), (140, "TI-120 bottom")]
    for i, (t, n) in enumerate(temps):
        y = 160 + i * 140; s.line([(440, y), (520, y)], 2, col="#555"); s.text(530, y + 7, n, 18, "start"); s.add(f'<text x="760" y="{y+8}" class="val">{t} C</text>')
        s.add(f'<rect x="900" y="{y-14}" width="{t*4}" height="26" fill="#5b6f91"/>')
    s.text(1100, 990, "Temperature profile, C-1 at 15 kPa(a)", 20)
    return page(f'<div class="bar"><img src="{LOGO_DARK}"><span>{P.UNIT} &nbsp;|&nbsp; C-1 profile</span><span class="r">Console 1 &nbsp; 08:42:15</span></div>'
                f'<div style="position:absolute;left:0;top:70px">{s.svg(1900, 1000)}</div>', DCSS)

PAGES = {
    "pid": lambda: pid("A"),
    "pid_comment": lambda: pid("A", ("I&C", "Add a low-flow alarm on FIC-102 and show the minimum-flow line valve position.")),
    "pid_revB": lambda: pid("B"),
    "dcs_pump_stopped": lambda: dcs_pump(False, False), "dcs_pump_started": lambda: dcs_pump(True, False), "dcs_pump_running": lambda: dcs_pump(True, True),
    "dcs_overview": dcs_overview, "dcs_column": dcs_column,
}

# ------------------------------------------------------------------------------------------------- process documents
def doc(title, docno, body, rev="A", status="Issued for review", extra=""):
    return page(f'<div class="sheet"><div style="position:absolute;left:28px;top:14px" class="h1">{title}</div>'
                f'<div style="position:absolute;left:28px;top:70px;right:28px;bottom:170px;overflow:hidden">{body}</div>{extra}{title_block(title, docno, rev, status)}</div>')

def bfd():
    s = S()
    def blk(x, y, w, h, t, sub=""):
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f3f5f8" stroke="#23344f" stroke-width="2.5"/>'); s.text(x + w / 2, y + h / 2 - 2, t, 21, weight=600); s.text(x + w / 2, y + h / 2 + 24, sub, 15)
    blk(40, 330, 250, 110, "Feed storage", "TK-1"); blk(460, 330, 330, 110, "Feed/bottoms exchanger", "E-3"); blk(960, 300, 320, 170, "Vacuum distillation", "C-1, E-1, V-1, E-2")
    blk(960, 70, 320, 100, "Vacuum system", "VP-1"); blk(1480, 300, 300, 110, "Distillate storage", "TK-3 (water)"); blk(1480, 620, 300, 110, "Product storage", "TK-2 (solvent)")
    s.line([(290, 385), (460, 385)], 3, arrow=True); s.text(375, 365, f"{P.FEED['kgh']:,.0f} kg/h", 16); s.text(375, 410, "15 wt% water, 35 C", 14)
    s.line([(790, 385), (960, 385)], 3, arrow=True); s.text(875, 370, "95 C", 16)
    s.line([(1120, 300), (1120, 170)], 3, arrow=True); s.text(1132, 240, "non-condensables", 14, "start")
    s.line([(1280, 355), (1480, 355)], 3, arrow=True); s.text(1380, 340, f"water {P.DIST['kgh']:,.0f} kg/h", 16)
    s.line([(1120, 470), (1120, 560), (560, 560), (560, 440)], 3, arrow=True); s.text(840, 548, f"hot solvent {P.BOTT['kgh']:,.0f} kg/h, 140 C", 15)
    s.line([(700, 440), (700, 675), (1480, 675)], 3, arrow=True); s.text(1090, 662, "solvent 99.9 wt%, 69 C", 15)
    s.text(930, 30, f"Basis: {P.FEED['kgh']*8000/1000:,.0f} t/a feed at 8,000 h/a  |  C-1 top {P.P_TOP_KPA:.0f} kPa(a), {P.T_TOP:.0f} C  |  solvent recovery 99.5 %", 18)
    return doc("Block flow diagram &ndash; solvent recovery unit", "BFD-PU100-001", s.svg(1860, 820))

def pfd():
    s = S()
    def bx(x, y, w, h, t): s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="#fff" stroke="#111" stroke-width="2.2"/>'); s.text(x + w / 2, y + h / 2 + 6, t, 15, weight=600)
    s.add('<rect x="430" y="80" width="90" height="470" rx="40" fill="#fff" stroke="#111" stroke-width="2.6"/>'); s.text(475, 320, "C-1", 20, weight=600)
    bx(20, 360, 110, 80, "TK-1"); bx(170, 380, 70, 40, "P-3"); bx(250, 610, 110, 40, "E-3"); bx(640, 40, 160, 46, "E-1"); bx(640, 150, 160, 46, "V-1"); bx(670, 250, 100, 40, "P-1A/B")
    bx(560, 430, 90, 40, "E-2"); bx(580, 620, 90, 40, "P-2A/B"); bx(820, 700, 110, 80, "TK-2"); bx(820, 240, 110, 80, "TK-3"); bx(840, 150, 80, 40, "VP-1")
    def tagn(x, y, n): s.add(f'<path d="M{x-13},{y-22} L{x+13},{y-22} L{x+13},{y-4} L{x},{y+3} L{x-13},{y-4} Z" fill="#fff" stroke="#111" stroke-width="1.5"/>'); s.text(x, y - 8, str(n), 12, weight=600)
    L = lambda pts: s.line(pts, 2.2, arrow=True)
    L([(130, 400), (170, 400)]); tagn(150, 390, 1); L([(205, 420), (205, 630), (250, 630)]); L([(305, 610), (305, 400), (430, 400)]); tagn(370, 390, 2)
    L([(475, 80), (475, 60), (640, 60)]); tagn(560, 50, 3); L([(720, 86), (720, 150)]); tagn(735, 125, 4); L([(800, 170), (840, 170)])
    L([(670, 270), (560, 270), (560, 110), (520, 110)]); tagn(610, 260, 5); L([(770, 270), (790, 270), (790, 280), (820, 280)]); tagn(800, 262, 6)
    L([(520, 520), (605, 520), (605, 470)]); L([(605, 430), (605, 410), (520, 410)]); s.text(660, 455, "reboiler", 12, "start")
    L([(475, 550), (475, 640), (580, 640)]); tagn(530, 630, 7); L([(670, 640), (700, 640), (700, 690), (330, 690), (330, 650)])
    L([(280, 650), (280, 740), (820, 740)]); tagn(560, 730, 8)
    rows = "".join(f"<tr><td class='num'>{n}</td><td>{nm}</td><td class='num'>{f1(kg,0)}</td><td class='num'>{w}</td><td class='num'>{t}</td><td class='num'>{p}</td></tr>" for n, nm, kg, w, t, p in P.STREAMS)
    tbl = f"<table><tr><th>No.</th><th>Stream</th><th>kg/h</th><th>Water wt%</th><th>T C</th><th>P kPa(a)</th></tr>{rows}</table>"
    return doc("Process flow diagram with stream table", "PFD-PU100-002",
               f"<div style='display:flex;gap:20px'><div>{s.svg(960, 800)}</div><div style='margin-top:20px'>{tbl}<div style='margin-top:14px;font-size:16px'>E-3: {P.E3}</div></div></div>").replace("th, td { border: 1px solid #8a8a8a; padding: 7px 10px; font-size: 19px;", "th, td { border: 1px solid #8a8a8a; padding: 6px 9px; font-size: 16px;")

def hmb():
    rows = "".join(f"<tr><td class='num'>{n}</td><td>{nm}</td><td class='num'>{f1(kg,0)}</td><td class='num'>{f1(kg*w/100,0)}</td><td class='num'>{f1(kg*(1-w/100),0)}</td><td class='num'>{t}</td><td class='num'>{p}</td></tr>" for n, nm, kg, w, t, p in P.STREAMS)
    c = P.check()
    body = (f"<table style='width:100%'><tr><th>No.</th><th>Stream</th><th>Total kg/h</th><th>Water kg/h</th><th>Solvent kg/h</th><th>T (C)</th><th>P kPa(a)</th></tr>{rows}</table>"
            f"<div style='margin-top:26px;font-size:21px;line-height:1.7'><b>Overall balance:</b> in {f1(c['mass_in'],0)} kg/h = out {f1(c['mass_out'],0)} kg/h &nbsp; | &nbsp; <b>Water:</b> in {f1(c['water_in'],1)} = out {f1(c['water_out'],1)} kg/h<br>"
            f"<b>Energy:</b> condenser E-1 duty {c['Q_cond']:,} kW (vapour {f1(P.VAP_KGH,0)} kg/h x {P.LAT_WATER:,.0f} kJ/kg) &nbsp; | &nbsp; reboiler E-2 duty {c['Q_reb']:,.0f} kW<br>"
            f"<b>Reflux ratio</b> L/D = {P.RR} &nbsp; ({f1(P.REFLUX_KGH,0)} kg/h reflux, {f1(P.DIST['kgh'],0)} kg/h distillate)</div>")
    return doc("Heat and mass balance", "HMB-PU100-003", body)

def sizing():
    c1 = P.C1; p1 = P.P1
    body = f"""<div style="display:flex;gap:40px">
    <table style="width:880px"><tr><th colspan=3>C-1 column diameter (top section, flooding check)</th></tr>
    <tr><td>Vapour flow (stream 3)</td><td class="num">{f1(P.VAP_KGH,0)} kg/h</td><td>from H&amp;MB</td></tr>
    <tr><td>Vapour density at {P.P_TOP_KPA:.0f} kPa(a), {P.T_TOP:.0f} C</td><td class="num">{P.RHO_VAP:.3f} kg/m3</td><td>&rho; = PM / RT</td></tr>
    <tr><td>Volumetric flow</td><td class="num">{P.VAP_KGH/3600/P.RHO_VAP:.2f} m3/s</td><td></td></tr>
    <tr><td>Selected diameter</td><td class="num">{c1['D_m']:.1f} m</td><td>area {3.1416*c1['D_m']**2/4:.3f} m2</td></tr>
    <tr><td>Superficial velocity</td><td class="num">{c1['u_ms']} m/s</td><td></td></tr>
    <tr><td>F-factor (u&middot;&radic;&rho;)</td><td class="num">{c1['F_factor']} Pa<sup>0.5</sup></td><td>{c1['packing']}</td></tr>
    <tr><td>Approach to flood</td><td class="num">{c1['flood_pct']} %</td><td>design 60&ndash;75 %: <b>OK</b></td></tr></table>
    <table style="width:880px"><tr><th colspan=3>P-1A/B reflux pump head and NPSH</th></tr>
    <tr><td>Rated flow (1.2 x normal {p1['flow_m3h']} m3/h)</td><td class="num">{p1['design_m3h']} m3/h</td><td></td></tr>
    <tr><td>Differential head</td><td class="num">{p1['head_m']:.0f} m</td><td>C-1 top + FV-102 + line losses</td></tr>
    <tr><td>Suction pressure (V-1 at {P.P_TOP_KPA:.0f} kPa(a) + {p1['static_m']} m static)</td><td class="num">{p1['suction_barg']} barg</td><td></td></tr>
    <tr><td>NPSH available</td><td class="num">{p1['npsha_m']} m</td><td>static head &minus; losses (liquid at boiling point)</td></tr>
    <tr><td>NPSH required (vendor)</td><td class="num">{p1['npshr_m']} m</td><td>margin {p1['npsha_m']-p1['npshr_m']:.1f} m: <b>OK</b></td></tr>
    <tr><td>Hydraulic power</td><td class="num">{p1['design_m3h']/3600*P.RHO_REFLUX*9.81*p1['head_m']/1000:.2f} kW</td><td>&rho;gQH</td></tr>
    <tr><td>Motor</td><td class="num">{p1['kw']} kW</td><td>2-pole, 415 V</td></tr></table></div>"""
    return doc("Equipment sizing &ndash; C-1 and P-1A/B", "CAL-PU100-005", body)

def linesizing():
    import math as _m
    def row(line, svc, nps, q_m3s, phase):
        d = {2: 0.0525, 3: 0.0779, 4: 0.1023, 16: 0.381}[nps]; v = q_m3s / (_m.pi / 4 * d * d)
        lim = {"liquid suction": 1.5, "liquid discharge": 3.0, "vacuum vapour": 60, "gravity liquid": 1.0}[phase]
        ok = v <= lim
        return f"<tr><td>{line}</td><td>{svc}</td><td class='num'>{nps}\"</td><td class='num'>{v:.2f}</td><td class='num'>max {lim}</td><td>{'OK' if ok else 'review'}</td></tr>"
    ql = P.P1['flow_m3h'] / 3600; qv = P.VAP_KGH / 3600 / P.RHO_VAP
    rows = (row("16\"-PV-1001", "C-1 overhead vapour to E-1", 16, qv, "vacuum vapour") + row("4\"-PL-1004", "E-1 condensate to V-1", 4, ql, "gravity liquid")
            + row("3\"-PL-1010", "V-1 to P-1A/B suction", 3, ql, "liquid suction") + row("2\"-PL-1011", "P-1A/B discharge header", 2, ql, "liquid discharge"))
    body = f"<table style='width:100%'><tr><th>Line</th><th>Service</th><th>Size</th><th>Velocity (m/s)</th><th>Criterion (m/s)</th><th>Result</th></tr>{rows}</table><div style='margin-top:24px;font-size:20px'>Pump suction lines are sized one size larger than the discharge to keep NPSH losses low.</div>"
    return doc("Line sizing &ndash; C-1 overhead and reflux system", "CAL-PU100-006", body)

def hazop():
    rows = [("No flow", "P-1A trips; suction valve HV-1A1 left closed; V-1 empty", "Reflux lost; C-1 top temperature rises; off-spec distillate", "P-1B auto-start on low PT-104; LAL-101", "Confirm P-1B auto-start logic in the cause-and-effect chart (I&C)"),
            ("Less level", "LIC-101 fails low; LV-101 fails open", "P-1A/B run dry; seal damage, possible fire from seal leak", "LALL-102 on an independent transmitter trips both pumps", "None"),
            ("More pressure", "Discharge valve closed while the pump runs (deadhead)", "Overheating of the pump; seal failure", "Minimum-flow line with RO-101A/B; operator procedure", "Add low-flow alarm FAL-102 (P&ID rev B)"),
            ("Reverse flow", "Check valve on the stopped pump passing", "Standby pump turns backwards; no start possible", "Check valve per pump; PI-101A/B", "Include check-valve test in the maintenance plan"),
            ("Maintenance", "Pump opened while lined up to V-1 under vacuum", "Air ingress; release of solvent", "Double isolation; drain and vent valves", "Add isolation steps to the pump work procedure")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td><td>{e}</td></tr>" for a, b, c, d, e in rows)
    body = (f"<div style='font-size:19px;margin-bottom:10px'><b>Node 4:</b> V-1 reflux drum and reflux pumps P-1A/B &nbsp; | &nbsp; P&amp;ID PID-PU100-004 rev A &nbsp; | &nbsp; Team: chair, scribe, process, I&amp;C, operations, HSE</div>"
            f"<table style='width:100%'><tr><th style='width:9%'>Guide word</th><th style='width:22%'>Causes</th><th style='width:24%'>Consequences</th><th style='width:22%'>Safeguards</th><th>Actions</th></tr>{tr}</table>")
    return doc("HAZOP worksheet &ndash; node 4: reflux system", "HAZ-PU100-010", body).replace("font-size: 19px;", "font-size: 17px;")

def hazid():
    rows = [("Fire and explosion", "Flammable solvent released from pumps or flanges", "High", "Bunding, gas detection, hazardous-area classification", "Medium"),
            ("Air ingress under vacuum", "Leak in C-1 or overhead line forms a flammable mixture", "High", "Nitrogen blanket on the vacuum system; O2 analyser", "Medium"),
            ("Hot surfaces", "Steam reboiler E-2 and bottoms lines above 140 C", "Medium", "Insulation and personnel protection", "Low"),
            ("Confined space", "Entry into C-1 or V-1 for maintenance", "High", "Permit, gas test, standby person", "Low"),
            ("Environment", "Spill from TK-1 to TK-3", "Medium", "Bunds sized for 110 % of the largest tank", "Low")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td><td>{e}</td></tr>" for a, b, c, d, e in rows)
    return doc("Hazard identification (HAZID) &ndash; concept stage", "HAZ-PU100-001", f"<table style='width:100%'><tr><th>Hazard</th><th>Scenario</th><th>Risk before</th><th>Planned measures</th><th>Risk after</th></tr>{tr}</table>")

def routes():
    rows = [("A", "Vacuum distillation (15 kPa)", P.CAPEX_CRORE, 210, "99.5", "Low (140 C bottoms)", "8.4", True),
            ("B", "Atmospheric distillation", 31, 260, "99.0", "High (above 200 C: solvent degrades)", "5.9", False),
            ("C", "Pervaporation + polishing column", 46, 190, "99.7", "Low; membrane life uncertain", "6.8", False)]
    tr = "".join(f"<tr style='{'background:#e6f2e8' if best else ''}'><td>{a}</td><td>{b}</td><td class='num'>{c}</td><td class='num'>{d}</td><td class='num'>{e}</td><td>{f}</td><td class='num'><b>{g}</b></td></tr>" for a, b, c, d, e, f, g, best in rows)
    body = (f"<table style='width:100%'><tr><th>Route</th><th>Process</th><th>Capital cost (INR crore)</th><th>Operating cost (INR lakh/yr)</th><th>Recovery %</th><th>Product quality risk</th><th>Weighted score /10</th></tr>{tr}</table>"
            "<div style='margin-top:22px;font-size:20px'>Weights: capital cost 30 %, operating cost 25 %, recovery 20 %, quality risk 25 %. <b>Recommended: route A.</b></div>")
    return doc("Process route comparison", "STU-PU100-002", body)

def design_basis():
    items = [("Capacity", f"{P.FEED['kgh']:,.0f} kg/h feed ({P.FEED['kgh']*8000/1000:,.0f} t/a at 8,000 h/a)"), ("Feed", "solvent with 15 wt% water, 35 C, from the production area"),
             ("Product", "solvent 99.9 wt% minimum, water 0.1 wt% maximum"), ("Recovery", "99.5 % of the solvent in the feed"), ("Utilities", "LP steam 4 barg; cooling water 32/42 C; 415 V power; instrument air 6 barg"),
             ("Site", "ambient 15 to 45 C; seismic zone III; 600 m from the production building"), ("Codes", "ASME VIII Div. 1 vessels, ASME B31.3 piping, IS/IEC 60079 hazardous areas")]
    tr = "".join(f"<tr><td style='width:22%'><b>{a}</b></td><td>{b}</td></tr>" for a, b in items)
    return doc("Design basis &ndash; solvent recovery unit", "DB-PU100-001", f"<table style='width:100%'>{tr}</table>")

def estimate():
    eq = 9.8; inst = round(eq * 2.1, 1); own = 2.2; base = eq + inst + own; cont = round(base * 0.18, 1); tot = round(base + cont, 1)
    rows = [("Major equipment (vendor budget quotes)", eq), ("Installation, piping, instruments, electrical, civil (factor 2.1)", inst), ("Owner's costs", own), ("Contingency (18 %)", cont)]
    tr = "".join(f"<tr><td>{a}</td><td class='num'>{b:.1f}</td></tr>" for a, b in rows)
    body = (f"<table style='width:1100px'><tr><th>Item</th><th>INR crore</th></tr>{tr}<tr><td><b>Total installed cost</b></td><td class='num'><b>{tot:.1f}</b></td></tr></table>"
            f"<div style='margin-top:22px;font-size:20px'>Estimate class: order of magnitude (AACE class 5), accuracy &minus;50 % / +50 %: range {tot*0.5:.0f} to {tot*1.5:.0f} INR crore.</div>")
    return doc("Capital cost estimate &ndash; concept stage", "EST-PU100-001", body)

def board():
    body = (f"<div style='font-size:24px;line-height:1.8;width:1250px'><b>To:</b> Investment committee &nbsp; <b>From:</b> Project team &nbsp; <b>Subject:</b> Solvent recovery unit, stage gate 1<br><br>"
            f"The team recommends route A, vacuum distillation, at an estimated installed cost of INR {P.CAPEX_CRORE} crore (class 5, &plusmn;50 %). "
            "The unit recovers 99.5 % of the solvent now sent for disposal, with a payback of about three years. "
            "The major hazards (fire, air ingress under vacuum, confined spaces) have planned safeguards. "
            "<br><br><b>Decision requested:</b> approve basic engineering and long-lead enquiries.</div>")
    stamp = "<div class='stamp' style='left:1250px;top:430px'>APPROVED<br><span style='font-size:24px'>Proceed to basic engineering</span></div>"
    return doc("Decision memo &ndash; stage gate 1", "MEM-PU100-001", body, extra=stamp)

def fat_perf():
    import math as _m
    H0 = (P.P1['shutoff_barg'] - P.P1['suction_barg']) * 1e5 / (P.RHO_REFLUX * 9.81); Qr = P.P1['design_m3h']; Hr = P.P1['head_m']; k = (H0 - Hr) / Qr ** 2
    pts = [(q, H0 - k * q * q + (0.6 if 0 < q < Qr * 1.3 else 0.3)) for q in (0, 0.6, 1.2, 1.8, 2.3, 2.8)]
    s = S(); x0, y0, W, Hh = 100, 60, 1000, 560; qx = lambda q: x0 + q / 3.0 * W; hy = lambda h: y0 + Hh - h / 60 * Hh
    s.line([(x0, y0), (x0, y0 + Hh), (x0 + W, y0 + Hh)], 2)
    for q in (0, 0.5, 1, 1.5, 2, 2.5, 3): s.text(qx(q), y0 + Hh + 28, f"{q}", 15); s.line([(qx(q), y0 + Hh), (qx(q), y0 + Hh + 6)], 1.5)
    for h in range(0, 61, 10): s.text(x0 - 14, hy(h) + 5, f"{h}", 15, "end"); s.line([(x0 - 6, hy(h)), (x0, hy(h))], 1.5)
    s.text(x0 + W / 2, y0 + Hh + 60, "Flow (m3/h)", 17); s.add(f'<text x="40" y="{y0 + Hh / 2}" font-size="17" text-anchor="middle" transform="rotate(-90 40 {y0 + Hh / 2})">Head (m)</text>')
    curve = [(qx(q / 20 * 3.0), hy(H0 - k * (q / 20 * 3.0) ** 2)) for q in range(21)]
    s.line(curve, 3, col="#23344f")
    for q, h in pts: s.add(f'<circle cx="{qx(q)}" cy="{hy(h)}" r="7" fill="#b05a29"/>')
    s.add(f'<path d="M{qx(Qr)-12},{hy(Hr)} L{qx(Qr)+12},{hy(Hr)} M{qx(Qr)},{hy(Hr)-12} L{qx(Qr)},{hy(Hr)+12}" stroke="#1d7a35" stroke-width="4"/>')
    s.text(qx(Qr) + 18, hy(Hr) - 14, f"Guarantee point {Qr} m3/h, {Hr:.0f} m", 16, "start")
    tbl = "".join(f"<tr><td class='num'>{q:.1f}</td><td class='num'>{h:.1f}</td></tr>" for q, h in pts)
    body = (f"<div style='display:flex;gap:30px'><div>{s.svg(1150, 700)}</div><div><table><tr><th>Flow m3/h</th><th>Head m</th></tr>{tbl}</table>"
            f"<div style='margin-top:18px;font-size:19px;line-height:1.6'>ISO 9906 grade 2B tolerance: head &plusmn;5 %<br>Speed {P.P1['speed_rpm']} rpm; vibration 1.8 mm/s<br>Seal: no visible leakage<br><b>Result: ACCEPTED</b></div></div></div>")
    return doc("Factory acceptance test &ndash; P-1A performance", "FAT-PU100-P1A", body, status="Witnessed")

def loopcheck():
    rows = [("Transmitter range set", "0&ndash;10 barg", "&check;"), ("Signal at 0 %", "4.00 mA", "&check;"), ("Signal at 50 %", "12.01 mA", "&check;"), ("Signal at 100 %", "19.99 mA", "&check;"),
            ("DCS reading at 50 %", "5.0 barg", "&check;"), ("Alarm PAL-104 at 1.5 barg", "alarm received", "&check;"), ("P-1B auto-start on PAL-104", "start command seen", "&check;")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td style='text-align:center;font-size:24px;color:#1d7a35'>{c}</td></tr>" for a, b, c in rows)
    return doc("Instrument loop check &ndash; PT-104", "LCS-PU100-104", f"<table style='width:1300px'><tr><th>Check</th><th>Result</th><th>OK</th></tr>{tr}</table>", status="Completed")

PAGES.update(bfd=bfd, pfd=pfd, hmb=hmb, sizing=sizing, linesizing=linesizing, hazop=hazop, hazid=hazid, routes=routes, design_basis=design_basis,
             estimate=estimate, board=board, fat_perf=fat_perf, loopcheck=loopcheck)

def test_bench():
    p1 = P.P1; q = p1["design_m3h"]; H0 = (p1["shutoff_barg"] - p1["suction_barg"]) * 1e5 / (P.RHO_REFLUX * 9.81)
    k = (H0 - p1["head_m"]) / q ** 2; h = H0 - k * q * q + 0.6
    hyd = q / 3600 * P.RHO_REFLUX * 9.81 * h / 1000; eff = 0.34; shaft = hyd / eff
    rows = [("Flow FT-T1", f"{q:.1f} m3/h"), ("Head (from PT-T1 / PT-T2)", f"{h:.1f} m"), ("Shaft power", f"{shaft:.2f} kW"), ("Efficiency", f"{eff*100:.0f} %"),
            ("Speed", f"{p1['speed_rpm']} rpm"), ("Vibration (bearing housing)", "1.8 mm/s"), ("Test point", "4 of 6 (guarantee point)")]
    tr = "".join(f"<div style='display:flex;justify-content:space-between;border-bottom:1px solid #3a4250;padding:16px 0'><span style='color:#b8c0cc'>{a}</span><b style='color:#7fe08a;font-family:Poppins'>{b}</b></div>" for a, b in rows)
    return page(f"""<div style="position:absolute;inset:0;background:#1d2229;color:#e8ecf1;font-family:Poppins;padding:40px 70px">
      <div style="display:flex;justify-content:space-between;align-items:center"><div style="font-size:34px;font-weight:600">P-1A performance test &nbsp;&middot;&nbsp; ISO 9906 grade 2B</div>
      <div style="font-size:22px;color:#b8c0cc">HSCR Research &amp; Technologies &nbsp;|&nbsp; Vendor test bay</div></div>
      <div style="font-size:30px;margin-top:40px;width:1100px">{tr}</div>
      <div style="position:absolute;right:70px;top:170px;width:560px;font-size:22px;line-height:1.7;color:#b8c0cc">Guarantee: {q} m3/h at {p1['head_m']:.0f} m<br>Tolerance on head: &plusmn;5 %<br>Measured head is {(h/p1['head_m']-1)*100:+.1f} % of guarantee<br><b style="color:#7fe08a">Within tolerance</b></div></div>""")
PAGES.update(test_bench=test_bench)

def render(names):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport=dict(width=1920, height=1080))
        for n in names:
            html = PAGES[n](); fn = os.path.join("/tmp", f"doc_{n}.html"); open(fn, "w").write(html)
            pg.goto("file://" + fn); pg.wait_for_timeout(250); pg.screenshot(path=os.path.join(OUT, n + ".png")); print("wrote", n)
        b.close()

if __name__ == "__main__":
    render(sys.argv[1:] or list(PAGES))
