"""sets: the COMMON sets used by every plant package (indoor rooms, vendor workshop, empty site plot) and the shared
builders a plant world uses (column_system, tank_farm, outdoor_light). Each build_* registers TAGS (named points).
The outdoor plant itself lives in plants/<plant>/world.py (plants/generic for common videos, plants/nmp for the NMP package).
Coordinates in metres: x east, y north, z up, ground at z = 0."""
import math
import hscr_lib as H
from hscr_lib import tag, V

def pump_tags_safe(name, p, pp): H.pump_tags(name, p, pp)

def outdoor_light(time="day"):
    if time == "dusk":
        H.hdri("red_hill_cloudy_2k.hdr", 0.25, 120, sun=(4, 250, 0.6))
    elif time == "dawn":
        H.hdri("red_hill_cloudy_2k.hdr", 0.45, 120, sun=(8, 80, 1.2))
    else:
        H.hdri("red_hill_cloudy_2k.hdr", 0.8, 120, sun=(42, 210, 2.0))

# ------------------------------------------------------------------------------------------------------------------ the plant
def column_system(Mt, C, x, y, D, Hs, cond, drum_, reb, pumps_top, pumps_bot, vac):
    """A packed vacuum column with its whole system: structure bay east of it with the condenser on the top deck,
    reflux drum on the middle deck, reflux/product pumps at grade under the drum, reboiler west of the column,
    bottoms pumps south of the column, vacuum package next to the structure. Pipes connect flange to flange."""
    z0, z1 = H.column(C, (x, y), D, Hs, Mt, skirt=3.0, platforms=(Hs * 0.45, Hs - 0.2 + 0.5),
                      nozzles=[("feed", Hs * 0.5, 0, 3), ("reflux", Hs - 0.9, 20, 2), ("reb_ret", 1.2, 180, 6)], ladder_yaw=250)
    top = z1 + (D / 2 + 0.08) / 2 + 0.35
    tag(C, (x, y, 0.5 * (z0 + z1))); tag(C + ".top", (x, y, top)); tag(C + ".base", (x, y, 1.0))
    sx0, sx1, sy0, sy1 = x + D / 2 + 1.6, x + D / 2 + 8.6, y - 2.5, y + 3.5
    H.structure(C + "_str", sx0, sy0, sx1, sy1, (5.5, 11.0), Mt, stair_side="E")
    hx = H.exchanger(cond, ((sx0 + sx1) / 2, y + 0.5, 11.17), 0.9, 4.8, Mt, nps=(16, 4, 4, 4), condenser=True)
    n1 = H.NOZZLES[cond + "_n1"][0]; n2 = H.NOZZLES[cond + "_n2"][0]
    tag(cond, ((sx0 + sx1) / 2, y + 0.5, 12.0))
    dr, zc = H.drum(drum_, ((sx0 + sx1) / 2, y + 0.5, 5.67 - 0.35 + 0.17), 1.2, 3.0, Mt, nozzles=[("in", 1.0, "top", 4), ("out", -1.1, "bottom", 3), ("vac", 0.2, "top", 2), ("mf", 0.55, "bottom", 2)])
    tag(drum_, ((sx0 + sx1) / 2, y + 0.5, 5.5 + 0.17 + 0.6))
    # vapour line: column top nozzle -> up -> across -> condenser inlet nozzle (n1, on top near the channel end)
    cx = (sx0 + sx1) / 2; ty = y + 0.5
    vn = H.NOZZLES[C + "_vapour"][0]; top = vn.z
    H.pipe(C + "_ovhd", [(x, y, top), (x, y, top + 0.8), (x, ty, top + 0.8), (n1.x, ty, top + 0.8), (n1.x, n1.y, n1.z)], 16, Mt["ss"], (False, False), insul=True)
    # condensate: condenser bottom nozzle -> down -> drum top inlet nozzle
    din = H.NOZZLES.get(drum_ + "_in", (V((cx + 1.0, ty, 5.67 + zc + 0.6 + 0.22 - 0.35 + 0.17)), None))[0]
    H.pipe(C + "_cond", [(n2.x, n2.y, n2.z), (n2.x, n2.y, 8.0), (din.x, n2.y, 8.0), (din.x, din.y, 8.0), (din.x, din.y, din.z)], 4, Mt["ss"], (False, False))
    pA = H.pump(pumps_top + "A", (cx - 1.4, y - 1.4, 0.2), 90, 3, 2, 2.2, Mt=Mt); pB = H.pump(pumps_top + "B", (cx + 1.4, y - 1.4, 0.2), 90, 3, 2, 2.2, Mt=Mt)
    out = V((cx - 1.1, ty, 5.67 - 0.35 + 0.17 + zc - 0.6 - 0.22))
    mfn = H.NOZZLES.get(drum_ + "_mf", (None,))[0]; hdr_y = ty + 0.5; hdr_z = 2.0
    for p, nm in ((pA, "A"), (pB, "B")):
        pp = H.pump_piping(f"{pumps_top}{nm}", p, out, (x + D / 2 + 0.9, y - 1.4, 3.2), Mt, route_z=2.6, dest_z=3.2, src_owner=drum_)
        if mfn is not None:       # minimum-flow line: tee below the check valve -> restriction orifice RO-101A/B -> header -> reflux drum
            d = V(p["discharge"]); ax = V(p["axis"]); r = H.NPS_OD[2] / 2; t = d + V((0, 0, 0.17)); s0 = t + ax * r
            run = [tuple(s0), (s0.x, hdr_y, s0.z), (s0.x, hdr_y, hdr_z), (mfn.x, hdr_y, hdr_z)]
            H.pipe(f"{pumps_top}{nm}_mf", run, 1, Mt["ss"], (False, False))
            ro = V((s0.x, min(hdr_y - 0.35, s0.y + 1.85), s0.z))                  # orifice flanges on the horizontal run, just past the motor
            for k_ in (-1, 1): H.cyl(f"{pumps_top}{nm}_mf_RO{k_}", 0.062, 0.022, tuple(ro + V((0, k_ * 0.012, 0))), Mt["ss"], (math.pi / 2, 0, 0), 24)
            H.boxm(f"{pumps_top}{nm}_mf_ROtab", (0.05, 0.006, 0.03), tuple(ro + V((0, 0, 0.075))), Mt["ss"])
            pp["mf_ro"] = ro
        pump_tags_safe(f"{pumps_top}{nm}", p, pp)
    if mfn is not None:
        H.pipe(f"{pumps_top}_mf_hdr", [(mfn.x, hdr_y, hdr_z), (mfn.x, hdr_y, mfn.z - 0.5), (mfn.x, mfn.y, mfn.z - 0.5), (mfn.x, mfn.y, mfn.z)], 1, Mt["ss"], (False, False))
    H.control_valve(C + "_FV_reflux", (x + D / 2 + 1.2, y - 1.4, 3.2), (-1, 0, 0), 2, Mt=Mt)
    # reboiler: vertical thermosyphon west of the column
    rb = H.exchanger(reb, (x - D / 2 - 1.6, y, 0.3), 0.7, 3.4, Mt, vertical=True)
    tag(reb, (x - D / 2 - 1.6, y, 2.0))
    H.pipe(C + "_rebret", [(x - D / 2 - 1.6, y, 0.8 + 3.4 * 0.82 + 0.6), (x - D / 2 - 1.6, y, z0 + 1.2), (x - D / 2 - 0.35, y, z0 + 1.2)], 6, Mt["ss"], (True, False), insul=True)
    pb = H.pump(pumps_bot + "A", (x - 0.9, y - D / 2 - 3.2, 0.2), 0, 3, 2, 4.0, Mt=Mt); pb2 = H.pump(pumps_bot + "B", (x - 0.9, y - D / 2 - 4.7, 0.2), 0, 3, 2, 4.0, Mt=Mt)
    b = V((x, y, z0 - (D / 2 + 0.08) / 2 - 0.3))
    for p, nm in ((pb, "A"), (pb2, "B")):
        pp = H.pump_piping(f"{pumps_bot}{nm}", p, b, (x + D / 2 + 3.0, y - D / 2 - 5.0, 3.0), Mt, route_z=1.5 if nm == "A" else 1.7, dest_z=3.0, src_owner=C)
        pump_tags_safe(f"{pumps_bot}{nm}", p, pp)
    sk = H.vac_skid(vac, (sx0 + 3.6, y - 5.6, 0.0), 0, Mt); tag(vac, (sx0 + 3.6, y - 5.6, 1.2))          # south of the structure (the stair tower is on its east side)
    return dict(top=top, cx=cx)

# ------------------------------------------------------------------------------------------------------------------ indoor and other sets
def room(name, x0, y0, x1, y1, h, Mt, floor="epoxy", wall=(0.58, 0.58, 0.55)):
    H.STATE["room"] = (x0 + 0.3, y0 + 0.3, x1 - 0.3, y1 - 0.3, h - 0.25)      # cameras must stay inside this box
    wm = H.mat(name + "_wall", wall, 0.85, noise=0.5); fl = H.mat(name + "_floor", (0.42, 0.44, 0.43) if floor == "epoxy" else (0.55, 0.52, 0.48), 0.45 if floor == "epoxy" else 0.7, noise=0.6, bump=0.03)
    H.boxm(name + "_floor", (x1 - x0, y1 - y0, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, -0.05), fl, bevel=0)
    H.boxm(name + "_ceiling", (x1 - x0, y1 - y0, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, h + 0.05), H.mat("ceiling", (0.7, 0.7, 0.69), 0.9), bevel=0)
    for (ax, ay, bx, by) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x0, y1, x1, y1), (x0, y0, x0, y1)):
        H.boxm(name + "_wall", ((bx - ax) or 0.15, (by - ay) or 0.15, h), ((ax + bx) / 2, (ay + by) / 2, h / 2), wm, bevel=0)
    H.boxm(name + "_skirting", (x1 - x0 - 0.2, 0.02, 0.1), ((x0 + x1) / 2, y1 - 0.09, 0.05), H.mat("skirt", (0.2, 0.2, 0.2), 0.6), bevel=0)
    H.hdri("small_empty_room_3_2k.hdr", 0.05)
    H.ceiling_lights(x0, y0, x1, y1, h)
    dress_room(name, x0, y0, x1, y1, h, Mt, wall)

def dress_room(name, x0, y0, x1, y1, h, Mt, wall):
    """What makes a room read as a real workplace, not an empty box: daylight windows with frames and blinds on the east
    wall, a two-tone wall with a dado rail, a door with its frame, a wall clock, a fire extinguisher with its sign,
    a notice board with pinned sheets, sockets, and a split air-conditioner. Kept off the north (screen) wall."""
    dark = H.mat(name + "_dado", tuple(c * 0.78 for c in wall), 0.8, noise=0.6)
    for (ax, ay, bx, by, nx, ny) in ((x0, y0, x1, y0, 0, 1), (x1, y0, x1, y1, -1, 0), (x0, y0, x0, y1, 1, 0)):
        L = math.hypot(bx - ax, by - ay); cx, cy = (ax + bx) / 2 + nx * 0.085, (ay + by) / 2 + ny * 0.085
        H.boxm(name + "_dadowall", (L if ny else 0.01, L if nx else 0.01, 1.0), (cx, cy, 0.5), dark, bevel=0)
        H.boxm(name + "_rail", (L if ny else 0.03, L if nx else 0.03, 0.05), (cx + nx * 0.01, cy + ny * 0.01, 1.02), H.mat("rail", (0.75, 0.74, 0.7), 0.5), bevel=0.003)
    # windows on the east wall: frame, mullions, sky pane, half-drawn blinds, and the daylight they let in
    frame = H.mat("win_frame", (0.82, 0.82, 0.8), 0.45, 0.2); sky = H.mat("win_sky", (0.75, 0.85, 0.95), 0.2, emit=((0.78, 0.87, 1.0), 2.2))
    slat = H.mat("blind", (0.88, 0.87, 0.83), 0.6); n = max(1, int((y1 - y0 - 2) / 2.6)); xw = x1 - 0.08
    for k in range(n):
        yc = y0 + (y1 - y0) * (k + 0.5) / n; ww, wh, zc = 1.6, 1.3, 1.75
        H.boxm(name + "_sky", (0.01, ww, wh), (xw - 0.005, yc, zc), sky, bevel=0)
        for dy in (-ww / 2, 0, ww / 2): H.boxm(name + "_mull", (0.05, 0.05, wh + 0.05), (xw - 0.02, yc + dy, zc), frame, bevel=0.002)
        for dz in (-wh / 2, wh / 2): H.boxm(name + "_sill", (0.08 if dz < 0 else 0.05, ww + 0.05, 0.05), (xw - 0.03, yc, zc + dz), frame, bevel=0.002)
        for j in range(9): H.boxm(name + "_slat", (0.012, ww - 0.04, 0.035), (xw - 0.07, yc, zc + wh / 2 - 0.05 - j * 0.055), slat, (0, math.radians(20), 0), bevel=0)
        import bpy
        d = bpy.data.lights.new("window", "AREA"); d.shape = "RECTANGLE"; d.size = ww; d.size_y = wh; d.energy = 120; d.color = (0.85, 0.92, 1.0)
        o = bpy.data.objects.new("window", d); H.link(o); o.location = (xw - 0.1, yc, zc); o.rotation_euler = (0, math.radians(-90), 0)
    # door on the south wall
    dx = x0 + 1.2; H.boxm(name + "_door", (0.95, 0.04, 2.1), (dx, y0 + 0.09, 1.05), H.mat("door", (0.42, 0.33, 0.24), 0.55, noise=2, bump=0.03), bevel=0.004)
    for sx in (-0.5, 0.5): H.boxm(name + "_doorframe", (0.06, 0.06, 2.15), (dx + sx, y0 + 0.1, 1.075), frame, bevel=0.003)
    H.boxm(name + "_doorhead", (1.06, 0.06, 0.06), (dx, y0 + 0.1, 2.15), frame, bevel=0.003)
    H.rod(name + "_handle", (dx + 0.35, y0 + 0.12, 1.0), (dx + 0.35, y0 + 0.17, 1.0), 0.01, Mt["ss"], 8); H.rod(name + "_handle2", (dx + 0.35, y0 + 0.17, 1.0), (dx + 0.23, y0 + 0.17, 1.0), 0.01, Mt["ss"], 8)
    # clock above the door, extinguisher and sign beside it
    H.cyl(name + "_clock", 0.16, 0.04, (dx, y0 + 0.1, 2.55), H.mat("clock_face", (0.92, 0.92, 0.9), 0.4), (math.pi / 2, 0, 0), 32)
    H.cyl(name + "_clockrim", 0.17, 0.035, (dx, y0 + 0.095, 2.55), Mt["black"], (math.pi / 2, 0, 0), 32)
    for a, Lh in ((60, 0.08), (-30, 0.12)): H.boxm(name + "_hand", (0.008, 0.002, Lh), (dx + math.sin(math.radians(a)) * Lh / 2, y0 + 0.125, 2.55 + math.cos(math.radians(a)) * Lh / 2), Mt["black"], (0, math.radians(a), 0), bevel=0)
    ex = H.mat("ext_red", (0.6, 0.05, 0.04), 0.35)
    H.cyl(name + "_ext", 0.08, 0.5, (dx + 0.95, y0 + 0.2, 0.55), ex, (0, 0, 0), 24); H.cyl(name + "_extvalve", 0.03, 0.08, (dx + 0.95, y0 + 0.2, 0.84), Mt["black"], (0, 0, 0), 12)
    H.boxm(name + "_extsign", (0.2, 0.01, 0.2), (dx + 0.95, y0 + 0.09, 1.3), H.mat("ext_sign", (0.7, 0.08, 0.06), 0.5), bevel=0)
    # notice board with pinned sheets on the west wall
    H.boxm(name + "_board", (0.03, 1.2, 0.9), (x0 + 0.1, y0 + (y1 - y0) * 0.45, 1.55), H.mat("cork", (0.55, 0.42, 0.28), 0.8, noise=6, bump=0.05), bevel=0.004)
    for j, (dy, dz, c) in enumerate(((-0.35, 0.15, (0.95, 0.95, 0.92)), (0.05, 0.2, (0.95, 0.93, 0.8)), (0.35, 0.05, (0.92, 0.95, 0.95)), (-0.1, -0.2, (0.95, 0.95, 0.95)), (0.3, -0.25, (0.9, 0.92, 0.95)))):
        H.boxm(name + "_sheet", (0.004, 0.21, 0.28), (x0 + 0.118, y0 + (y1 - y0) * 0.45 + dy, 1.55 + dz), H.mat(f"sheet{j}", c, 0.7), bevel=0)
    # sockets and a split air-conditioner high on the west wall
    for yy in (y0 + 1.5, y1 - 1.5): H.boxm(name + "_socket", (0.02, 0.09, 0.09), (x0 + 0.09, yy, 0.35), H.mat("socket", (0.9, 0.9, 0.88), 0.5), bevel=0.003)
    H.boxm(name + "_ac", (0.22, 0.9, 0.3), (x0 + 0.2, y1 - 1.3, h - 0.45), H.mat("ac_white", (0.9, 0.9, 0.88), 0.4), bevel=0.03)
    hscr_sign(name + "_hscr_sign", "sign_room.png", (x0 + 0.12, y0 + (y1 - y0) * 0.80, 1.75), 1.3, 0.30, 0, Mt)      # HSCR branding on the west wall
    H.boxm(name + "_acgrille", (0.01, 0.8, 0.05), (x0 + 0.31, y1 - 1.3, h - 0.56), Mt["motor_grey"], bevel=0)

def hscr_sign(name, img, c, w, h, yaw, Mt, posts=False):
    """HSCR signboard (printed, matte) with a dark frame behind it; on two steel posts when free-standing."""
    a = math.radians(yaw); nx, ny = math.cos(a), math.sin(a); x, y, z = c
    H.boxm(name + "_frame", (0.06 if abs(nx) > 0.5 else w + 0.08, w + 0.08 if abs(nx) > 0.5 else 0.06, h + 0.08), (x - nx * 0.035, y - ny * 0.035, z), Mt["black"], bevel=0.01)
    H.screen_image(name, "signs/" + img, (x + nx * 0.002, y + ny * 0.002, z), w, h, yaw, emit=0.0)
    if posts:
        tx, ty = -ny, nx
        for s_ in (-1, 1): H.rod(name + "_post", (x - nx * 0.08 + tx * s_ * w * 0.4, y - ny * 0.08 + ty * s_ * w * 0.4, 0), (x - nx * 0.08 + tx * s_ * w * 0.4, y - ny * 0.08 + ty * s_ * w * 0.4, z + h / 2), 0.04, Mt["steel_grey"], 12)

def desk(name, c, Mt, w=1.6, d=0.8, yaw=0):
    x, y = c; top = H.mat("desk_top", (0.55, 0.47, 0.38), 0.6, noise=3, bump=0.05)
    H.boxm(name, (w, d, 0.04), (x, y, 0.74), top, bevel=0.005)
    for s in (-1, 1):
        H.boxm(name + "_leg", (0.05, d - 0.1, 0.72), (x + s * (w / 2 - 0.05), y, 0.36), Mt["motor_grey"], bevel=0.005)

def keyboard_mouse(name, c, Mt, yaw=0):
    """Keyboard (with key rows) and mouse on its pad, on a desk top at z 0.76. c = keyboard centre; the user sits on -Y."""
    x, y = c; kb = H.mat("kb_black", (0.04, 0.04, 0.045), 0.5)
    H.boxm(name + "_kbd", (0.44, 0.14, 0.018), (x, y, 0.769), kb, (0, 0, math.radians(yaw)), bevel=0.004)
    keys = H.mat("kb_keys", (0.12, 0.12, 0.13), 0.6)
    for r in range(5): H.boxm(name + f"_keys{r}", (0.40, 0.018, 0.006), (x, y - 0.05 + r * 0.025, 0.781), keys, bevel=0.001)
    H.boxm(name + "_pad", (0.22, 0.18, 0.003), (x + 0.36, y, 0.7615), H.mat("pad_grey", (0.18, 0.19, 0.2), 0.8))
    H.lathe(name + "_mouse", [(0.0, 0.0), (0.03, 0.0), (0.03, 0.012), (0.022, 0.028), (0.0, 0.034)], kb, (x + 0.36, y, 0.763), (0, 0, 0), 16).scale = (0.85, 1.6, 1.0)

def notepad(name, c, Mt):
    x, y = c
    H.boxm(name + "_pad", (0.21, 0.29, 0.006), (x, y, 0.768), H.mat("paper", (0.92, 0.92, 0.9), 0.8))
    H.rod(name + "_pen", (x + 0.13, y - 0.1, 0.771), (x + 0.15, y + 0.04, 0.771), 0.004, H.mat("pen_blue", (0.1, 0.15, 0.5), 0.4), 8)

def chair(name, c, yaw, Mt):
    x, y = c; m = H.mat("chair", (0.08, 0.09, 0.1), 0.7)
    H.boxm(name + "_seat", (0.48, 0.46, 0.08), (x, y, 0.47), m, bevel=0.03)
    a = math.radians(yaw); bx, by = x - 0.24 * math.cos(a), y - 0.24 * math.sin(a)
    H.boxm(name + "_back", (0.06, 0.46, 0.55), (bx, by, 0.82), m, (0, 0, a), bevel=0.03)
    H.cyl(name + "_post", 0.03, 0.4, (x, y, 0.25), Mt["motor_grey"])
    for k in range(5):
        t = 2 * math.pi * k / 5; H.rod(name + "_foot", (x, y, 0.06), (x + 0.3 * math.cos(t), y + 0.3 * math.sin(t), 0.05), 0.018, Mt["black"], 6)

def monitor(name, c, yaw, img, Mt, w=0.6, h=0.36):
    x, y, z = c; a = math.radians(yaw)
    H.boxm(name + "_bezel", (0.03, w + 0.03, h + 0.03), (x, y, z), Mt["black"], (0, 0, a), bevel=0.004)
    H.rod(name + "_stand", (x - 0.06 * math.cos(a), y - 0.06 * math.sin(a), 0.76), (x - 0.06 * math.cos(a), y - 0.06 * math.sin(a), z - h / 2), 0.02, Mt["motor_grey"], 8)
    H.screen_image(name + "_screen", img, (x + 0.017 * math.cos(a), y + 0.017 * math.sin(a), z), w, h, yaw)

def build_screenshot(Mt, img, aspect=1.6):
    """A full-frame view of a real course page or document: a glowing flat plane, nothing else. Width 1.6 m at x=0, facing -Y."""
    import bpy
    w = 1.6; h = w / aspect
    o = H.screen_image("shot_screen", img, (0, 0, 0), w, h, 270, emit=1.0)
    sc = bpy.context.scene; sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0.0
    if sc.world and sc.world.node_tree:
        bg = sc.world.node_tree.nodes.get("Background")
        if bg: bg.inputs[1].default_value = 0.0
    for ob in list(bpy.data.objects):
        if ob.type == "LIGHT": bpy.data.objects.remove(ob)
    H.STATE["screenshot"] = (w, h)
    return o

def build_control_room(Mt):
    room("ccr", 0, 0, 10, 7, 3.2, Mt)
    for k, x in enumerate((2.5, 5.0, 7.5)):
        desk(f"console{k}", (x, 4.6), Mt, 2.2, 0.9)
        for j, dx in enumerate((-0.65, 0.0, 0.65)):
            monitor(f"mon{k}{j}", (x + dx, 4.95, 1.12), 270, "screens/" + ("dcs_pump_stopped", "dcs_column", "dcs_overview")[(k * 3 + j) % 3] + ".png", Mt)
        chair(f"ch{k}", (x, 3.7), 90, Mt)
        keyboard_mouse(f"kb{k}", (x, 4.33), Mt)
    H.boxm("wall_screen_frame", (2.5, 0.05, 1.15), (5, 6.895, 2.35), Mt["black"], bevel=0.01)          # on the wall face (y = 6.925)
    H.screen_image("wall_screen", "screens/dcs_overview.png", (5, 6.867, 2.35), 2.4, 1.05, 270)
    tag("ccr", (5, 4.6, 1.1)); tag("ccr.wall", (5, 6.9, 2.35)); tag("ccr.spot1", (4.3, 3.75, 0)); tag("ccr.spot2", (6.2, 3.55, 0)); tag("ccr.spot3", (6.9, 3.6, 0)); tag("ccr.console", (5.0, 4.9, 1.12)); tag("ccr.door", (5, 0.5, 1.6))

def build_office(Mt):
    room("office", 0, 0, 7, 6, 3.0, Mt, floor="tiles", wall=(0.62, 0.6, 0.55))
    desk("desk", (3.5, 3.8), Mt, 1.6, 0.8); chair("chair", (3.5, 3.0), 90, Mt)
    lap = H.mat("laptop", (0.6, 0.61, 0.62), 0.4, 0.6)
    H.boxm("laptop_base", (0.34, 0.24, 0.018), (3.5, 3.72, 0.77), lap, bevel=0.004)
    H.boxm("laptop_lid", (0.34, 0.012, 0.22), (3.5, 3.86, 0.88), lap, (math.radians(-12), 0, 0), bevel=0.004)
    H.screen_image("laptop_screen", "screens/emulation.png", (3.5, 3.853, 0.88), 0.32, 0.2, 270).rotation_euler[0] += math.radians(-12)
    monitor("office_mon", (3.0, 4.05, 1.08), 270, "screens/pid.png", Mt, 0.62, 0.36)
    for k in range(3): H.boxm("binder", (0.06, 0.28, 0.32), (5.9 + k * 0.07, 5.7, 1.1), H.mat(f"binder{k}", [(0.1, 0.2, 0.4), (0.5, 0.1, 0.1), (0.15, 0.3, 0.15)][k], 0.6), bevel=0.003)
    H.boxm("shelf", (1.4, 0.35, 0.03), (6.2, 5.75, 0.93), H.mat("desk_top", (0.55, 0.47, 0.38), 0.6), bevel=0.003)
    tag("office", (3.5, 3.8, 0.85)); tag("office.spot1", (2.45, 3.45, 0)); tag("office.spot2", (4.6, 3.3, 0)); tag("laptop", (3.5, 3.85, 0.88)); tag("office_monitor", (3.0, 4.05, 1.08))

def build_meeting_room(Mt):
    room("meet", 0, 0, 8, 6, 3.0, Mt, floor="tiles")
    H.boxm("table", (3.6, 1.4, 0.05), (4, 2.8, 0.74), H.mat("desk_top", (0.55, 0.47, 0.38), 0.6), bevel=0.01)
    for s in (-1, 1): H.boxm("table_leg", (0.1, 1.0, 0.72), (4 + s * 1.5, 2.8, 0.36), Mt["motor_grey"])
    for k, (x, y, yaw) in enumerate(((3.0, 1.7, 90), (5.0, 1.7, 90), (3.0, 3.9, 270), (5.0, 3.9, 270), (1.35, 2.8, 0), (6.65, 2.8, 180))): chair(f"mch{k}", (x, y), yaw, Mt)
    lap = H.mat("laptop", (0.6, 0.61, 0.62), 0.4, 0.6)                           # the HAZOP scribe's laptop at seat 0, notepads at the others
    H.boxm("mlap_base", (0.34, 0.24, 0.018), (3.0, 2.38, 0.774), lap, bevel=0.004)
    H.boxm("mlap_lid", (0.34, 0.012, 0.22), (3.0, 2.52, 0.885), lap, (math.radians(-12), 0, 0), bevel=0.004)
    H.screen_image("mlap_screen", "screens/hazop.png", (3.0, 2.513, 0.885), 0.32, 0.2, 90 + 180).rotation_euler[0] += math.radians(-12)
    for k, (x, y) in enumerate(((5.0, 2.35), (3.0, 3.25), (5.0, 3.25), (2.45, 2.8), (5.55, 2.8))): notepad(f"mnote{k}", (x, y), Mt)
    H.boxm("hazop_frame", (2.7, 0.05, 1.56), (4, 5.895, 1.7), Mt["black"], bevel=0.01)              # on the wall face (y = 5.925)
    H.screen_image("hazop_screen", "screens/hazop.png", (4, 5.867, 1.7), 2.6, 1.46, 270)
    tag("meeting", (4, 2.8, 1.0)); tag("meeting.screen", (4, 5.9, 1.7)); tag("meeting.spot1", (1.2, 4.6, 0)); tag("meeting.spot2", (6.8, 4.6, 0)); tag("meeting.spot3", (4.0, 4.6, 0))

def build_test_bench(Mt):
    """Vendor workshop: a pump on a test bed with a test tank, flow meter, pressure gauges and a control panel."""
    room("shop", 0, 0, 16, 12, 7.0, Mt, wall=(0.5, 0.52, 0.52))
    H.boxm("testbed", (3.2, 1.6, 0.5), (8, 6, 0.25), Mt["concrete"], bevel=0.02)
    p = H.pump("P-TEST", (7.8, 6, 0.5), 0, 3, 2, 7.5, Mt=Mt, foundation=False)
    tk = H.tank("TEST-TANK", (12.5, 6), 2.4, 2.4, Mt)
    s = p["suction"]; d = p["discharge"]
    of, oa = H.NOZZLES["TEST-TANK_outlet"]; inf, ia = H.NOZZLES["TEST-TANK_inlet"]; ol = of + oa * 0.4; il = inf + ia * 0.4
    H.pipe("t_suct", [(s.x, s.y, s.z), (s.x - 0.4, s.y, s.z), (s.x - 0.4, ol.y, s.z), (ol.x, ol.y, s.z), (ol.x, ol.y, of.z), tuple(of)], 3, Mt["ss"], (True, False))
    H.pipe("t_disch", [(d.x, d.y, d.z), (d.x, d.y, 2.2), (il.x, d.y, 2.2), (il.x, il.y, 2.2), (il.x, il.y, inf.z), tuple(inf)], 2, Mt["ss"], (True, False))
    H.gauge("PI-test", (d.x + 0.13, d.y, d.z + 0.25), (0, -1, 0), stem=0.12, Mt=Mt)
    H.control_valve("FV-test", (10.0, d.y, 2.2), (1, 0, 0), 2, Mt=Mt)
    H.boxm("panel", (1.0, 0.4, 1.9), (4.5, 9.5, 0.95), H.mat("panel", (0.75, 0.76, 0.74), 0.5, 0.3), bevel=0.01)
    H.screen_image("panel_hmi", "screens/test_bench.png", (4.5, 9.29, 1.35), 0.5, 0.32, 270)
    tag("test_pump", (7.8, 6, 1.0)); tag("test_bench.spot1", (6.3, 4.4, 0)); tag("test_bench.spot2", (9.3, 7.3, 0)); tag("test_bench.spot3", (3.5, 8.3, 0)); tag("test_gauge", (d.x + 0.13, d.y, d.z + 0.33)); tag("test_panel", (4.5, 9.3, 1.3))

def build_site_plot(Mt, time="day"):
    """Empty levelled plot next to the existing cell plant: compacted gravel with tyre tracks, survey pegs with pink flagging,
    string lines, a site cabin, a surveyor's tripod, and the existing cell plant building along the north side."""
    outdoor_light(time)
    grav = H.mat("plot_gravel", (0.30, 0.27, 0.22), 0.97, noise=0.6, bump=0.8)
    H.boxm("plot", (90, 70, 0.2), (0, 0, -0.1), grav, bevel=0)
    H.boxm("far", (1200, 1200, 0.2), (0, 0, -0.13), H.mat("far_land", (0.34, 0.33, 0.27), 0.97, noise=0.05, bump=0.4), bevel=0)
    for k in range(-3, 4):                                   # tyre tracks
        H.boxm("track", (60, 0.35, 0.01), (0, k * 0.9 - 12, 0.005), H.mat("track", (0.38, 0.35, 0.3), 0.98, noise=2), bevel=0) if k in (-1, 1) else None
    peg = H.mat("peg", (0.65, 0.45, 0.25), 0.8); pink = H.mat("flag_pink", (0.9, 0.15, 0.45), 0.6)
    for x in range(-24, 25, 6):
        for y in range(-15, 16, 6):
            H.boxm("peg", (0.06, 0.06, 0.8), (x, y, 0.4), peg, bevel=0.003); H.boxm("flag", (0.03, 0.18, 0.06), (x, y + 0.1, 0.72), pink, bevel=0)
    st = H.mat("string", (0.95, 0.85, 0.1), 0.6)
    for y in range(-15, 16, 6): H.rod("string", (-24, y, 0.5), (24, y, 0.5), 0.004, st, 4)
    for x in range(-24, 25, 6): H.rod("string", (x, -15, 0.5), (x, 15, 0.5), 0.004, st, 4)
    for k in range(3):                                       # surveyor's tripod
        a = 2 * math.pi * k / 3; H.rod("tripod", (6 + 0.45 * math.cos(a), -20 + 0.45 * math.sin(a), 0), (6, -20, 1.4), 0.015, H.mat("tripod", (0.8, 0.65, 0.1), 0.5), 6)
    H.boxm("total_station", (0.18, 0.16, 0.26), (6, -20, 1.55), H.mat("ts_yellow", (0.85, 0.7, 0.1), 0.5), bevel=0.02)
    H.building("cell_plant", -45, 24, 45, 50, 16, Mt, door=(10, 24, 6, 6, 0, -1))
    H.building("site_cabin", 30, -26, 36, -23, 2.8, Mt, windows=False, door=(33, -23, 0.9, 2.1, 0, 1))
    hscr_sign("site_sign", "sign_site.png", (24, -27, 1.6), 3.2, 0.8, 270, Mt, posts=True)
    hscr_sign("cell_plant_sign", "sign_room.png", (-12, 23.85, 10.5), 8.0, 1.87, 270, Mt)
    H.fence("fence", [(-45, -34), (45, -34), (45, 22)], Mt)
    tag("plot", (0, 0, 0.5)); tag("cabin", (33, -24.5, 1.4)); tag("plot.tripod", (6, -20, 1.4)); tag("cell_plant", (0, 24, 6)); tag("plot.spot1", (4.5, -21, 0))

def tank_farm(Mt, tanks, bund, stair_x):
    """Tanks [(tag, x, y, D, H)] inside one concrete bund (x0, y0, x1, y1) with a step stile over the wall at stair_x."""
    for nm, x, y, D, Hh in tanks:
        top = H.tank(nm, (x, y), D, Hh, Mt); tag(nm, (x, y, Hh / 2)); tag(nm + ".roof", (x, y, top + 0.8))
    x0, y0, x1, y1 = bund
    for (ax0, ay0, ax1, ay1) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        mx, my = (ax0 + ax1) / 2, (ay0 + ay1) / 2; L = math.hypot(ax1 - ax0, ay1 - ay0) + 0.25
        H.boxm("bund_wall", (L if ay0 == ay1 else 0.25, 0.25 if ay0 == ay1 else L, 1.1), (mx, my, 0.55), Mt["brick"], bevel=0.01)
    H.boxm("bund_floor", (x1 - x0, y1 - y0, 0.05), ((x0 + x1) / 2, (y0 + y1) / 2, 0.025), Mt["concrete"], bevel=0)
    for s in range(4): H.boxm("bund_step", (0.9, 0.3, 0.03), (stair_x, y1 + 0.7 - 0.3 * s, 0.27 * (4 - s)), Mt["grating"], bevel=0)
    tag("bund", ((x0 + x1) / 2, (y0 + y1) / 2, 1.0))

def transfer_pumps(Mt, name, x, y, kw, tank_y, tank_r=3.0, tank=None):
    """A/B pump pair outside the bund: suction from the tank's bottom outlet nozzle over the bund wall (one common line),
    discharges into one header that ends at the unit battery limit with a blind flange (tie-in point)."""
    src = H.NOZZLES[tank + "_outlet"][0] if tank and tank + "_outlet" in H.NOZZLES else V((x, tank_y + tank_r + 0.4, 0.6))
    hz, hy = 3.0, y + 3.5
    for k, dx in enumerate((-1.3, 1.3)):
        p = H.pump(f"{name}{'AB'[k]}", (x + dx, y, 0.2), 90, 3, 2, kw, Mt=Mt)
        pp = H.pump_piping(f"{name}{'AB'[k]}", p, src, (x + dx, hy, hz), Mt, route_z=1.5, dest_z=hz, src_owner=tank,
                           src_axis=H.NOZZLES[tank + "_outlet"][1] if tank and tank + "_outlet" in H.NOZZLES else None)
        pump_tags_safe(f"{name}{'AB'[k]}", p, pp)
    H.pipe(name + "A_disch_hdr", [(x - 1.3, hy, hz), (x + 1.3, hy, hz), (x + 2.6, hy, hz)], 3, Mt["ss"], (False, False))
    H.blind(name + "_BL", (x + 2.6, hy, hz), (1, 0, 0), 3, Mt)

def test_pump_unit(Mt, cx, cy):
    """Portable motor-driven hydrotest pump, as hired for site tests: tubular frame on two wheels with a push handle,
    a galvanised water tank with filler cap, an electric motor driving a triplex plunger pump through a belt guard,
    a discharge manifold with a relief valve and a calibrated gauge. Built from real parts, no placeholder blocks."""
    import mathutils as _mu
    V = _mu.Vector; frame = Mt["galv"]; blue = H.mat("pump_blue", (0.12, 0.25, 0.42), 0.55, noise=1.0)
    L, W = 0.9, 0.5                                     # frame footprint, m
    for sy in (-1, 1):                                  # two side rails and the front stand
        H.rod("tp_rail", (cx - L / 2, cy + sy * W / 2, 0.12), (cx + L / 2, cy + sy * W / 2, 0.12), 0.016, frame, 10)
        H.rod("tp_stand", (cx + L / 2 - 0.03, cy + sy * W / 2, 0.12), (cx + L / 2 - 0.03, cy + sy * W / 2, 0.0), 0.016, frame, 10)
        H.cyl("tp_foot", 0.03, 0.012, (cx + L / 2 - 0.03, cy + sy * W / 2, 0.006), Mt["black"])
        H.cyl("tp_wheel", 0.12, 0.05, (cx - L / 2 + 0.05, cy + sy * (W / 2 + 0.04), 0.12), Mt["black"], (math.pi / 2, 0, 0), 32)
        H.cyl("tp_hub", 0.045, 0.055, (cx - L / 2 + 0.05, cy + sy * (W / 2 + 0.04), 0.12), frame, (math.pi / 2, 0, 0), 20)
        H.rod("tp_handle", (cx - L / 2, cy + sy * W / 2, 0.12), (cx - L / 2 - 0.12, cy + sy * W / 2, 0.85), 0.014, frame, 10)
    H.rod("tp_axle", (cx - L / 2 + 0.05, cy - W / 2 - 0.04, 0.12), (cx - L / 2 + 0.05, cy + W / 2 + 0.04, 0.12), 0.012, frame, 8)
    H.rod("tp_grip", (cx - L / 2 - 0.12, cy - W / 2, 0.85), (cx - L / 2 - 0.12, cy + W / 2, 0.85), 0.017, Mt["black"], 10)
    for xx in (cx - 0.2, cx + 0.25):                    # cross members carrying the deck
        H.rod("tp_cross", (xx, cy - W / 2, 0.12), (xx, cy + W / 2, 0.12), 0.014, frame, 8)
    H.boxm("tp_deck", (L - 0.06, W - 0.02, 0.012), (cx, cy, 0.135), Mt["steel_grey"], bevel=0.002)
    # water tank at the handle end
    H.boxm("tp_tank", (0.42, 0.2, 0.32), (cx - 0.2, cy + 0.13, 0.3), frame, bevel=0.025)
    H.cyl("tp_cap", 0.045, 0.035, (cx - 0.3, cy + 0.13, 0.475), Mt["black"], (0, 0, 0), 24)
    H.rod("tp_sight", (cx + 0.02, cy + 0.02, 0.18), (cx + 0.02, cy + 0.02, 0.42), 0.008, H.mat("sight_glass", (0.6, 0.7, 0.75), 0.15, alpha=0.6), 8)
    # motor and triplex plunger pump at the front
    H.motor("tp_motor", (cx + 0.16, cy - 0.11, 0.27), (1, 0, 0), 2.2, Mt=Mt)
    H.boxm("tp_crankcase", (0.2, 0.2, 0.16), (cx + 0.31, cy - 0.11, 0.23), blue, bevel=0.02)
    for k in (-1, 0, 1):                                # three plunger heads
        H.cyl("tp_plunger", 0.03, 0.12, (cx + 0.31 + k * 0.06, cy - 0.11, 0.37), Mt["ss"], (0, 0, 0), 20)
    H.boxm("tp_beltguard", (0.05, 0.2, 0.22), (cx + 0.19, cy - 0.11, 0.26), H.mat("guard_yellow", (0.8, 0.62, 0.08), 0.6), bevel=0.01)
    H.rod("tp_manifold", (cx + 0.24, cy - 0.11, 0.44), (cx + 0.41, cy - 0.11, 0.44), 0.016, Mt["ss"], 12)
    H.gauge("tp_PI", (cx + 0.41, cy - 0.11, 0.44), (0, -1, 0), stem=0.06, Mt=Mt)
    H.psv("tp_PSV", (cx + 0.26, cy - 0.11, 0.45), 0.5, 0.5, (1, 0, 0), Mt=Mt)

def test_area(Mt, x, y):
    """Hydrotest area at grade: a 6 m pipe spool on stands with tagged blind flanges, a vent and a drain, a portable test pump
    with a calibrated gauge, a red-white barricade and a 'Hydrotest in progress' sign. Tags: test_spool, test_spool.blind,
    test_spool.gauge, test_spool.pump, test_spool.sign."""
    z = 0.9; x0, x1 = x - 3, x + 3
    H.pipe("test_spool", [(x0, y, z), (x1, y, z)], 6, Mt["steel_grey"], (True, True))
    for xx in (x0 + 0.8, x, x1 - 0.8):
        H.boxm("spool_stand", (0.5, 0.5, 0.05), (xx, y, 0.03), Mt["steel_grey"], bevel=0); H.rod("spool_post", (xx, y, 0.05), (xx, y, z - 0.1), 0.04, Mt["steel_grey"], 8)
        H.boxm("spool_saddle", (0.25, 0.25, 0.04), (xx, y, z - 0.1), Mt["steel_grey"], bevel=0)
    red = H.mat("blind_red", (0.55, 0.06, 0.05), 0.5)
    for xe, sgn in ((x0, -1), (x1, 1)):
        H.cyl("blind", 0.16, 0.025, (xe + sgn * 0.04, y, z), red, (0, math.pi / 2, 0), 32)
        H.boxm("blind_tag", (0.01, 0.12, 0.08), (xe + sgn * 0.06, y + 0.12, z + 0.2), H.mat("tag_yellow", (0.85, 0.7, 0.1), 0.6), bevel=0)
    H.rod("vent", (x1 - 0.5, y, z + 0.08), (x1 - 0.5, y, z + 0.45), 0.012, Mt["ss"], 8); H.ball_valve("vent_v", (x1 - 0.5, y, z + 0.32), (0, 0, 1), 0.75, Mt=Mt)
    H.rod("drain", (x0 + 0.5, y, z - 0.08), (x0 + 0.5, y, 0.35), 0.012, Mt["ss"], 8)
    test_pump_unit(Mt, x0 + 0.6, y - 1.6)
    # test connection under the spool: nipple and ball valve; the hose from the test pump ends on it
    H.rod("test_conn", (x0 + 1.1, y, z - 0.07), (x0 + 1.1, y, z - 0.24), 0.014, Mt["ss"], 12); H.ball_valve("test_conn_v", (x0 + 1.1, y, z - 0.17), (0, 0, 1), 0.75, Mt=Mt)
    H.pipe("test_hose", [(x0 + 1.01, y - 1.71, 0.44), (x0 + 1.1, y - 1.71, 0.44), (x0 + 1.1, y - 0.25, 0.44), (x0 + 1.1, y, 0.44), (x0 + 1.1, y, z - 0.24)], 0.75, Mt["black"], (False, False))
    H.gauge("test_PI", (x0 + 1.4, y - 0.12, z + 0.05), (0, -1, 0), stem=0.15, Mt=Mt)
    tape = H.mat("tape", (0.8, 0.1, 0.08), 0.6); posts = [(x0 - 1.5, y - 2.6), (x1 + 1.5, y - 2.6), (x1 + 1.5, y + 1.6), (x0 - 1.5, y + 1.6), (x0 - 1.5, y - 2.6)]
    for i in range(len(posts) - 1):
        (ax, ay), (bx, by) = posts[i], posts[i + 1]
        H.rod("tape", (ax, ay, 1.0), (bx, by, 1.0), 0.012, tape, 6)
        n = max(1, int(math.hypot(bx - ax, by - ay) / 2.2))
        for k in range(n + 1):
            px, py = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
            H.cyl("barrier_base", 0.15, 0.05, (px, py, 0.025), Mt["black"]); H.rod("barrier_post", (px, py, 0.05), (px, py, 1.05), 0.022, H.mat("post_white", (0.85, 0.85, 0.83), 0.5), 8)
            for zz in (0.3, 0.7): H.cyl("barrier_band", 0.024, 0.12, (px, py, zz), tape)
    sx, sy = x0 - 1.5 + 2.0, y - 2.62
    H.rod("sign_post", (sx, sy, 0), (sx, sy, 1.6), 0.025, Mt["galv"], 8)
    H.screen_image("hydro_sign", "screens/sign_hydrotest.png", (sx, sy - 0.03, 1.45), 0.7, 0.45, 270, emit=0.0)
    tag("test_spool", (x, y, z)); tag("test_spool.blind", (x1 + 0.04, y, z)); tag("test_spool.gauge", (x0 + 1.4, y - 0.12, z + 0.3))
    tag("test_spool.pump", (x0 + 0.6, y - 1.6, 0.4)); tag("test_spool.sign", (sx, sy, 1.45))

# Checked camera angles for the indoor sets (and the site plot). A shot uses one with "camera": {"preset": NAME}.
# pos -> pos2 is a slow push-in; people placed on the listed spots, with the listed yaw, are in frame.
PRESETS = {
 "ccr.wide":      dict(set="control_room", pos=(9.0, 0.7, 2.3), pos2=(8.5, 1.1, 2.2), look=(4.6, 4.9, 1.2), lens=24, spots={"ccr.spot1": 160, "ccr.spot2": 200}),
 "ccr.operator":  dict(set="control_room", pos=(7.7, 2.1, 1.65), pos2=(7.4, 2.35, 1.6), look=(4.6, 4.5, 1.25), lens=30, spots={"ccr.spot1": 150}),
 "ccr.screens":   dict(set="control_room", pos=(5.0, 2.4, 1.45), pos2=(5.0, 2.8, 1.4), look=(5.0, 4.95, 1.15), lens=35, spots={}),
 "ccr.wallscreen":dict(set="control_room", pos=(4.2, 1.2, 1.7), pos2=(4.3, 1.8, 1.75), look=(5.0, 6.9, 2.2), lens=30, spots={"ccr.spot3": 200}),
 "office.desk":   dict(set="office", pos=(5.7, 1.3, 1.7), pos2=(5.4, 1.6, 1.62), look=(3.3, 3.8, 0.95), lens=28, spots={"office.spot1": 120}),
 "office.screen": dict(set="office", pos=(3.65, 2.85, 1.25), pos2=(3.6, 3.05, 1.2), look=(3.25, 3.95, 1.0), lens=35, spots={}),
 "office.laptop": dict(set="office", pos=(3.9, 3.0, 1.2), pos2=(3.8, 3.2, 1.15), look=(3.5, 3.85, 0.88), lens=40, spots={}),
 "meeting.wide":  dict(set="meeting_room", pos=(7.5, 0.6, 2.2), pos2=(7.2, 0.9, 2.15), look=(3.9, 3.4, 1.2), lens=24, spots={"meeting.spot1": 57, "meeting.spot2": 303}),
 "meeting.screen":dict(set="meeting_room", pos=(4.0, 0.5, 1.75), pos2=(4.0, 1.0, 1.7), look=(4.0, 5.9, 1.6), lens=26, spots={}),
 "bench.wide":    dict(set="test_bench", pos=(2.4, 1.0, 2.5), pos2=(2.9, 1.4, 2.4), look=(8.4, 6.2, 1.0), lens=24, spots={"test_bench.spot1": 130}),
 "bench.pump":    dict(set="test_bench", pos=(9.9, 3.0, 1.5), pos2=(9.6, 3.3, 1.45), look=(8.3, 6.3, 1.0), lens=30, spots={"test_bench.spot2": 210}),
 "bench.panel":   dict(set="test_bench", pos=(7.0, 7.0, 1.65), pos2=(6.7, 7.3, 1.6), look=(4.5, 9.3, 1.3), lens=30, spots={"test_bench.spot3": 143}),
 "plot.wide":     dict(set="site_plot", pos=(-9.0, -31.0, 2.0), pos2=(-7.5, -28.0, 1.9), look=(2.0, -12.0, 0.8), lens=28, spots={"plot.spot1": 300}),
}

COMMON_SETS = dict(control_room=build_control_room, office=build_office, meeting_room=build_meeting_room,
                   test_bench=build_test_bench, site_plot=build_site_plot)
