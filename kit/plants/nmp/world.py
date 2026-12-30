"""Solvent (NMP) recovery plant, v2: compact layout from the course design data (values.json) and the plot plan
(fx/plot/plot_plan.png). Every item is connected: air path from the coating hall through E-101A/B/C, the E-102 and E-103
coil banks and the K-101 fans, back to the ovens and to the C-103A/B scrubbers and stacks; distillation C-101/C-102 in their
structures; tank farm in a bund with the transfer pump bay outside it; utility area (cooling tower, chillers, compressed air,
nitrogen, LP steam station, substation) feeding the users through the pipe rack. x east, y north, z up, metres.
The old layout is kept as world_v1.py for the videos already rendered with it."""
import math
import hscr_lib as H
from hscr_lib import tag, V
from sets import column_system, outdoor_light, test_area, transfer_pumps, hscr_sign

RACK_Y, RACK_W, RACK_Z = 19.0, 4.0, (5.0, 6.5)
# rack lines: (name, level, y offset, NPS, insulated, colour key). Supply from the utility area at the east end, to the users.
LINES = [("CWS", 0, -1.5, 12, False, "steel_green"), ("CWR", 0, -0.7, 12, False, "steel_green"), ("CHWS", 0, 0.1, 10, True, "ss"),
         ("CHWR", 0, 0.9, 10, True, "ss"), ("LPS", 1, -1.5, 6, True, "ss"), ("CON", 1, -0.9, 2, True, "ss"), ("N2", 1, -0.4, 2, False, "galv"),
         ("IA", 1, 0.0, 2, False, "galv"), ("PA", 1, 0.4, 2, False, "galv"), ("CRUDE", 1, 0.9, 3, False, "ss"), ("PROD", 1, 1.4, 3, False, "ss")]

def line_z(lv, nps, ins): return RACK_Z[lv] + H.NPS_OD[nps] / 2 + (0.05 if ins else 0) + 0.05
def line_xyz(n, x):
    for nm, lv, dy, nps, ins, _ in LINES:
        if nm == n: return V((x, RACK_Y + dy, line_z(lv, nps, ins)))
def branch(Mt, n, x, pts, nps=None, insul=False):
    """A branch off rack header n at station x: up 0.6 m from the header top, then along pts to the user nozzle."""
    p0 = line_xyz(n, x); nps = nps or 2; up = p0 + V((0, 0, 0.6))
    H.pipe(f"br_{n}_{x:.0f}", [tuple(p0), tuple(up)] + [tuple(p) for p in pts], nps, Mt["ss"] if insul else Mt["galv"], (False, True), insul=insul)

def build(Mt, time="day"):
    outdoor_light(time)
    H.ground(-60, -45, 70, 75, Mt)
    # ================================================================ roads (6 m: fire tenders on two sides of every area)
    for nm, (x0, y0, x1, y1) in {"road_s": (-46, -31, 56, -26.5), "road_w": (-46, -31, -41, 36), "road_e": (51, -31, 56, 36),
                                 "road_m": (-46, 13, 16.5, 16.5), "road_u": (16.5, -31, 21, 16.5)}.items():
        H.boxm(nm, (x1 - x0, y1 - y0, 0.02), ((x0 + x1) / 2, (y0 + y1) / 2, 0.01), Mt["asphalt"], bevel=0)
    H.fence("fence", [(-48, -33), (58, -33), (58, 36)], Mt)
    # ================================================================ coating hall (the customer)
    H.building("coating_hall", -42, 36, 42, 62, 12, Mt, door=(30, 36, 4, 4.5, 0, -1)); tag("coating_hall", (-20, 36, 4), (-20, 44, 4))
    # ================================================================ air side: hall -> header -> E-101A/B/C -> E-102A-D -> E-103A-D -> K-101A-H
    zA = 3.4                                                               # centre line height of the air path
    H.duct("exh_out", [(-30.0, 35.9, 9.4), (-30.0, 33.3, 9.4)], 3.5, 2.4, Mt, supports=False)
    H.duct("exh_hdr", [(-38.2, 33.3, 9.4), (-25.0, 33.3, 9.4)], 3.5, 2.4, Mt)
    for i, x in enumerate((-37.75, -32.25, -26.75)):
        t = f"E-101{'ABC'[i]}"; H.plate_hx(t, (x, 27.5, zA), 4.2, 5.6, 5.0, Mt); tag(t, (x, 27.5, zA))
        H.duct(t + "_in", [(x, 33.3, 8.2), (x, 33.3, zA + 1.2), (x, 30.3, zA + 1.2)], 2.2, 1.6, Mt, supports=False)
        H.duct(t + "_out", [(x, 24.7, zA), (x, 23.2, zA)], 2.2, 1.6, Mt, supports=False)
    H.duct("hot_coll", [(-38.9, 23.2, zA), (-23.0, 23.2, zA), (-23.0, 27.5, zA), (-22.1, 27.5, zA)], 2.4, 1.8, Mt, supports=False)
    for xx in (-36.0, -30.0, -24.4): H.boxm("hot_coll_stool", (2.6, 0.3, zA - 0.9), (xx, 23.2, (zA - 0.9) / 2), Mt["steel_grey"], bevel=0)
    banks = []
    for j in range(4):
        x = -20.9 + j * 2.25; t = f"E-102{'ABCD'[j]}"; H.coil_housing(t, (x, 27.5, zA), 2.2, 5.6, 4.4, Mt, "CW"); banks.append((t, x, "CW")); tag(t, (x, 27.5, zA))
    H.duct("coil_link", [(-12.95, 27.5, zA), (-12.45, 27.5, zA)], 4.0, 3.4, Mt, supports=False)
    for j in range(4):
        x = -11.3 + j * 2.25; t = f"E-103{'ABCD'[j]}"; H.coil_housing(t, (x, 27.5, zA), 2.2, 5.6, 4.4, Mt, "CHW"); banks.append((t, x, "CHW")); tag(t, (x, 27.5, zA))
    # fan suction header (south of the fans) and the eight fans K-101A-H (7 operating + 1 installed spare)
    H.duct("fan_suc", [(-3.25, 27.5, zA), (-1.8, 27.5, zA), (-1.8, 23.4, zA), (-1.8, 23.4, 1.6), (31.2, 23.4, 1.6)], 2.4, 2.0, Mt, supports=False)
    fan_out = []
    for i in range(8):
        x = 0.6 + i * 4.3; t = f"K-101{'ABCDEFGH'[i]}"
        f = H.fan(t, (x, 26.4, 0), 0, Mt, size=1.6, kw=160); tag(t, (x + 0.8, 26.4, 1.5))
        inl = f["inlet"]; H.duct(t + "_suc", [(inl.x, 24.4, inl.z), (inl.x, inl.y, inl.z)], 1.0, 1.0, Mt, supports=False)
        fan_out.append(f["outlet"])
    zr = 6.6                                                               # discharge header over the fans: west to the ovens, east to the scrubbers
    for i, o in enumerate(fan_out): H.duct(f"K-101{'ABCDEFGH'[i]}_dis", [(o.x, o.y, o.z), (o.x, o.y, zr - 0.9)], 0.9, 1.0, Mt, supports=False)
    H.duct("dis_hdr", [(fan_out[0].x - 1.0, fan_out[0].y, zr), (fan_out[-1].x + 1.0, fan_out[0].y, zr)], 2.6, 1.8, Mt)
    H.duct("ret_air", [(fan_out[0].x - 1.0, fan_out[0].y, zr), (fan_out[0].x - 1.0, fan_out[0].y, 10.4), (fan_out[0].x - 1.0, 35.9, 10.4)], 2.6, 1.8, Mt, supports=False)
    # bleed to the scrubbers C-103A/B (2 shells), each with its own stack; P-106A/B recirculation pumps south of them
    H.duct("bleed_hdr", [(fan_out[-1].x + 1.0, fan_out[0].y, zr), (46.0, fan_out[0].y, zr)], 1.6, 1.4, Mt, supports=False)
    for k, xs in enumerate((40.0, 46.0)):
        t = f"C-103{'AB'[k]}"
        H.column(t, (xs, 30.5), 3.3, 8.0, Mt, skirt=1.5, platforms=(7.8,), insulated=False, nozzles=[("gas_in", 0.9, 270, 24), ("water_in", 7.0, 90, 4), ("liq_out", 0.3, 180, 4)], ladder_yaw=0)
        tag(t, (xs, 30.5, 6.0)); tag(t + ".stack", (xs, 30.5, 17.0))
        H.lathe(t + "_stack", [(0.75, 9.5 + 1.7), (0.75, 19.0), (0.82, 19.0), (0.82, 19.2), (0.75, 19.2)], Mt["ss"], (xs, 30.5, 0), (0, 0, 0), 40, None, cap=False)
        gi = H.NOZZLES[t + "_gas_in"][0]
        H.duct(t + "_bleed", [(xs, fan_out[0].y, zr - 0.7), (xs, fan_out[0].y, gi.z), (xs, gi.y, gi.z)], 1.6, 1.4, Mt, supports=False)
    for k, xs in enumerate((40.0, 46.0)):
        p = H.pump(f"P-106{'AB'[k]}", (xs - 2.8, 23.2, 0.2), 90, 4, 3, 11, Mt=Mt)
        src = H.NOZZLES[f"C-103{'AB'[k]}_liq_out"]
        wi = H.NOZZLES[f"C-103{'AB'[k]}_water_in"][0]
        pp = H.pump_piping(f"P-106{'AB'[k]}", p, src[0], (wi.x, wi.y + 0.3, wi.z), Mt, route_z=1.0, dest_z=wi.z, nps_s=4, nps_d=3, src_owner=f"C-103{'AB'[k]}", src_axis=src[1])
        H.pump_tags(f"P-106{'AB'[k]}", p, pp)
    # ================================================================ pipe rack (two levels) and its lines, from the utility area (east) to the users
    H.pipe_rack("rack", -40, 46, RACK_Y, Mt, levels=RACK_Z, bay=6.0, width=RACK_W)
    for nm, lv, dy, nps, ins, mk in LINES:
        z = line_z(lv, nps, ins); x_end = 44.0 if nm not in ("CRUDE", "PROD") else 30.0
        H.pipe(f"rack_{nm}", [(-38.5, RACK_Y + dy, z), (x_end, RACK_Y + dy, z)], nps, Mt[mk], (False, False), insul=ins)
        for xx in range(-36, int(x_end), 6): H.boxm("shoe", (0.25, 0.12, 0.06), (xx, RACK_Y + dy, RACK_Z[lv] + 0.03), Mt["steel_grey"], bevel=0)
        H.blind(f"rack_{nm}_end", (-38.5, RACK_Y + dy, z), (-1, 0, 0), nps, Mt)
    tag("rack", (0, RACK_Y, 6.0))
    # coil banks: CW to E-102A-D, CHW to E-103A-D (supply into the lower nozzle, return from the upper one), over the casing to its north side
    for t, x, kind in banks:
        s, r = ("CWS", "CWR") if kind == "CW" else ("CHWS", "CHWR")
        for hdr, noz, dx in ((s, "_in", -0.45), (r, "_out", 0.45)):
            nz = H.NOZZLES.get(t + noz, (None,))[0]
            if nz is None: continue
            z_over = 7.8 + (0.4 if hdr in ("CWR", "CHWR") else 0.0)
            branch(Mt, hdr, x + dx, [(x + dx, RACK_Y + dict((l[0], l[2]) for l in LINES)[hdr], z_over), (x + dx, nz.y + 0.5, z_over), (x + dx, nz.y + 0.5, nz.z), (nz.x, nz.y + 0.5, nz.z), (nz.x, nz.y, nz.z)], nps=3)
    # ================================================================ distillation, south of the rack
    s1 = column_system(Mt, "C-101", -24, 8.5, 1.4, 15.0, "E-107", "V-101", "E-108", "P-102", "P-103", "VP-101")
    s2 = column_system(Mt, "C-102", -4, 8.5, 2.2, 15.0, "E-109", "V-102", "E-110", "P-104", "P-105", "VP-102")
    H.exchanger("E-105", (-32, 9.0, 0.0), 0.5, 3.0, Mt, 90); tag("E-105", (-32, 9.0, 1.0))
    H.exchanger("E-111", (10.5, 9.0, 0.0), 0.45, 2.8, Mt, 90); tag("E-111", (10.5, 9.0, 1.0))
    # utilities to the distillation users (condensers on the top decks: CW; reboilers: LP steam; vacuum packages: CW seal coolers)
    for C, sx, cond, drum_, reb in (("C-101", -24, "E-107", "V-101", "E-108"), ("C-102", -4, "E-109", "V-102", "E-110")):
        n4 = H.NOZZLES[cond + "_n4"][0]; n3 = H.NOZZLES[cond + "_n3"][0]
        branch(Mt, "CWS", n4.x, [(n4.x, RACK_Y - 2.4, line_xyz("CWS", n4.x).z + 0.6), (n4.x, RACK_Y - 2.4, 13.4), (n4.x, n4.y + 0.7, 13.4), (n4.x, n4.y + 0.7, n4.z), (n4.x, n4.y, n4.z)], nps=4)
        branch(Mt, "CWR", n3.x - 0.6, [(n3.x - 0.6, RACK_Y - 2.4, line_xyz("CWR", n3.x - 0.6).z + 0.6), (n3.x - 0.6, RACK_Y - 2.4, 13.9), (n3.x - 0.6, n3.y - 0.7, 13.9), (n3.x - 0.6, n3.y - 0.7, n3.z), (n3.x, n3.y - 0.7, n3.z), (n3.x, n3.y, n3.z)], nps=4)
        branch(Mt, "LPS", sx - 2.6, [(sx - 2.6, RACK_Y - 1.5, 8.0), (sx - 2.6, 9.5, 8.0), (sx - 2.6, 9.5, 4.6)], nps=3, insul=True)
        vn = H.NOZZLES.get(drum_ + "_vac", (None,))[0]
        if vn is not None: branch(Mt, "N2", vn.x + 0.4, [(vn.x + 0.4, RACK_Y - 0.4, 7.2), (vn.x + 0.4, vn.y, 7.2), (vn.x + 0.4, vn.y, vn.z + 0.4), (vn.x, vn.y, vn.z + 0.4), (vn.x, vn.y, vn.z)], nps=1)
    # ================================================================ tank farm in its bund (110 % of TK-101), transfer pump bay outside
    bund = (-40, -25, -7, -8)
    for nm, x, y, D, Hh in (("TK-101", -33.5, -16.5, 8.4, 7.5), ("TK-102", -21.5, -16.5, 7.8, 7.5), ("TK-103", -12, -12.5, 3.5, 5.0), ("TK-104", -12, -20, 1.6, 2.5)):
        top = H.tank(nm, (x, y), D, Hh, Mt, bund=None); tag(nm, (x, y, Hh / 2)); tag(nm + ".roof", (x, y, top + 0.8))
    x0, y0, x1, y1 = bund
    for (ax0, ay0, ax1, ay1) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        mx, my = (ax0 + ax1) / 2, (ay0 + ay1) / 2; L = math.hypot(ax1 - ax0, ay1 - ay0) + 0.25
        H.boxm("bund_wall", (L if ay0 == ay1 else 0.25, 0.25 if ay0 == ay1 else L, 1.4), (mx, my, 0.7), Mt["brick"], bevel=0.01)
    H.boxm("bund_floor", (x1 - x0, y1 - y0, 0.05), ((x0 + x1) / 2, (y0 + y1) / 2, 0.025), Mt["concrete"], bevel=0)
    for s in range(5): H.boxm("bund_step", (1.0, 0.28, 0.03), (-24, -7.6 + 0.28 * s, 0.28 * (5 - s)), Mt["grating"], bevel=0)
    tag("bund", (-24, -16, 1.0))
    H.boxm("pumpbay", (30, 3.4, 0.15), (-23, -4.5, 0.075), Mt["concrete"], bevel=0.01)
    for nm, x, kw, tk in (("P-101", -33.5, 5.5, "TK-101"), ("P-107", -21.5, 7.5, "TK-102"), ("P-108", -12, 4.0, "TK-103")):
        transfer_pumps(Mt, nm, x, -4.5, kw, -16.5, 4.0, tank=tk if tk + "_outlet" in H.NOZZLES else None)
    H.trench("trench", -38, -8, -6.6, Mt)
    # fire water tank and fire pump house
    H.tank("FWT", (-0.5, -15), 8.0, 7.0, Mt, bund=None); tag("FWT", (-0.5, -15, 3.5))
    H.building("fire_pumps", 6, -19, 14, -14, 3.6, Mt, door=(10, -14, 1.2, 2.2, 0, 1)); tag("fire_pumps", (10, -14, 1.5))
    # ================================================================ utility area (east)
    utility_area(Mt)
    # ================================================================ control room (safe area, upwind) and signs
    H.building("control_room_bldg", 40, -24, 50.5, -16, 4.5, Mt, door=(42, -16, 1.2, 2.2, 0, 1)); tag("control_room_bldg", (45, -16, 2.2))
    hscr_sign("unit_sign", "sign_unit_nmp.png", (-11, 35.92, 10.8), 8.0, 2.0, 270, Mt)
    hscr_sign("ccr_sign", "sign_control_room.png", (47.2, -15.92, 2.3), 4.0, 0.94, 90, Mt)
    tag("site", (0, 5, 4), (0, 5, 4))
    test_area(Mt, 30, -8.5)

def utility_area(Mt):
    """Cooling tower with CW pumps, three air-cooled chillers with CHW pumps, compressor house (instrument and plant air),
    nitrogen storage and vaporiser, LP steam pressure-reducing station with condensate return, substation with transformer.
    Each unit is tied to its rack header at the east end of the rack."""
    green, grey = Mt["steel_green"], Mt["steel_grey"]
    # cooling tower: two cells on a concrete basin, fan stacks on top
    H.boxm("CT_basin", (14, 9, 1.0), (29, 10.5, 0.5), Mt["concrete"], bevel=0.02)
    for k in range(2):
        cx = 25.5 + k * 7
        H.boxm(f"CT_cell{k}", (6.8, 8.6, 6.0), (cx, 10.5, 4.0), H.mat("ct_frp", (0.42, 0.5, 0.55), 0.6, noise=0.8), bevel=0.04)
        for z in (2.2, 3.4, 4.6): H.boxm(f"CT_louvre{k}", (6.6, 0.05, 0.5), (cx, 6.18, z), grey, bevel=0)
        H.lathe(f"CT_stack{k}", [(2.4, 7.0), (2.6, 8.6), (2.7, 8.8)], H.mat("ct_frp", (0.42, 0.5, 0.55), 0.6), (cx, 10.5, 0), (0, 0, 0), 48, None, cap=False)
    tag("CT", (29, 10.5, 4.0))
    for k, x in enumerate((24.0, 29.0, 34.0)):
        p = H.pump(f"P-201{'ABC'[k]}", (x, 3.0, 0.2), 90, 12, 10, 75, Mt=Mt)
        H.nozzle(f"CT_out{k}", (x, 5.98, 0.55), (0, -1, 0), 12, Mt["steel_green"], None, 0.25)
        pp = H.pump_piping(f"P-201{'ABC'[k]}", p, H.NOZZLES[f"CT_out{k}"][0], (x, 1.7, 2.4), Mt, route_z=0.55, dest_z=2.4, nps_s=12, nps_d=10, src_axis=V((0, -1, 0)))
        H.pump_tags(f"P-201{'ABC'[k]}", p, pp)
    H.pipe("CW_dis_hdr", [(23.0, 1.7, 2.4), (36.5, 1.7, 2.4), (36.5, 3.5, 2.4)], 12, green, (False, False))
    H.pipe("CWS_riser", [(36.5, 3.5, 2.4), (36.5, 3.5, line_z(0, 12, False)), (36.5, RACK_Y - 1.5, line_z(0, 12, False)), (44.0, RACK_Y - 1.5, line_z(0, 12, False))], 12, green, (False, False))
    H.pipe("CWR_riser", [(44.0, RACK_Y - 0.7, line_z(0, 12, False)), (29.0, RACK_Y - 0.7, line_z(0, 12, False)), (29.0, RACK_Y - 0.7, 4.3), (29.0, 15.2, 4.3), (29.0, 15.2, 7.4), (29.0, 13.5, 7.4)], 12, green, (False, False))
    # chillers (air-cooled, three units) and CHW pumps
    for k in range(3):
        y = 14.0 - k * 5.4; t = f"CH-{k + 1}"
        H.boxm(t, (10, 4.4, 2.6), (43.0, y, 1.5), H.mat("chiller", (0.78, 0.8, 0.8), 0.5, 0.2, noise=0.6), bevel=0.03)
        for j in range(4): H.lathe(t + f"_fan{j}", [(0.9, 2.8), (0.9, 3.15)], Mt["black"], (39.6 + j * 2.3, y, 0), (0, 0, 0), 32, None, cap=False)
        tag(t, (43.0, y, 1.5))
    for k, y in enumerate((-2.5, -4.5, -6.5)):
        p = H.pump(f"P-202{'ABC'[k]}", (41.0, y, 0.2), 0, 10, 8, 55, Mt=Mt)
        pp = H.pump_piping(f"P-202{'ABC'[k]}", p, V((38.5, y, 0.8)), (46.5, y, 1.0), Mt, route_z=0.8, dest_z=1.0, nps_s=10, nps_d=8, src_axis=V((1, 0, 0)))
        H.pump_tags(f"P-202{'ABC'[k]}", p, pp)
    H.pipe("CHW_suc_hdr", [(38.5, 0.2, 0.8), (38.5, -7.5, 0.8)], 10, Mt["ss"], (False, False), insul=True)
    H.pipe("CHW_dis_hdr", [(46.5, -7.5, 1.0), (46.5, -0.4, 1.0), (48.8, -0.4, 1.0)], 10, Mt["ss"], (False, False), insul=True)
    H.pipe("CHWS_riser", [(48.8, -0.4, 1.0), (48.8, -0.4, line_z(0, 10, True)), (48.8, RACK_Y + 0.1, line_z(0, 10, True)), (44.0, RACK_Y + 0.1, line_z(0, 10, True))], 10, Mt["ss"], (False, False), insul=True)
    H.pipe("CHWR_riser", [(44.0, RACK_Y + 0.9, line_z(0, 10, True)), (49.8, RACK_Y + 0.9, line_z(0, 10, True)), (49.8, 14.0, line_z(0, 10, True)), (49.8, 14.0, 2.0), (48.0, 14.0, 2.0)], 10, Mt["ss"], (False, False), insul=True)
    tag("chillers", (43.0, 9.0, 1.5))
    # compressor house (instrument and plant air: 2 compressors, dryer, receiver inside; receiver outside)
    H.building("comp_house", 22, -6, 36, 1, 5.0, Mt, door=(29, 1, 3.0, 3.5, 0, 1)); tag("comp_house", (29, 1, 2.0))
    H.lathe("IA_receiver", [(0, 0.3)] + [(0.9, 0.5), (0.9, 3.6)] + [(0, 3.9)], Mt["galv"], (37.0, -3.0, 0), (0, 0, 0), 40, None)
    H.pipe("IA_riser", [(37.0, -3.0, 3.9), (37.0, -3.0, line_z(1, 2, False)), (37.0, RACK_Y, line_z(1, 2, False)), (44.0, RACK_Y, line_z(1, 2, False))], 2, Mt["galv"], (False, False))
    H.pipe("PA_riser", [(36.05, -1.5, 3.0), (36.5, -1.5, line_z(1, 2, False) + 0.2), (36.5, RACK_Y + 0.4, line_z(1, 2, False) + 0.2), (36.5, RACK_Y + 0.4, line_z(1, 2, False)), (44.0, RACK_Y + 0.4, line_z(1, 2, False))], 2, Mt["galv"], (False, False))
    tag("IA_receiver", (37.0, -3.0, 2.0))
    # nitrogen: vacuum-insulated liquid nitrogen tank and an ambient vaporiser
    H.lathe("N2_tank", [(0, 0.4), (1.1, 0.6), (1.1, 6.8), (0, 7.2)], H.mat("n2_white", (0.92, 0.92, 0.9), 0.4), (24.5, -10.5, 0), (0, 0, 0), 48, None)
    for k in range(4): H.boxm("N2_vap", (0.25, 0.25, 4.0), (28.0 + (k % 2) * 0.5, -11.0 + (k // 2) * 0.5, 2.2), Mt["galv"], bevel=0.01)
    H.pipe("N2_riser", [(29.0, -10.5, 4.4), (29.0, -10.5, line_z(1, 2, False) + 0.4), (29.0, RACK_Y - 0.4, line_z(1, 2, False) + 0.4), (29.0, RACK_Y - 0.4, line_z(1, 2, False)), (44.0, RACK_Y - 0.4, line_z(1, 2, False))], 2, Mt["galv"], (False, False))
    tag("N2_tank", (24.5, -10.5, 3.5))
    # LP steam station: site steam header at the battery limit, pressure-reducing station, condensate pot and pumps
    H.boxm("PRDS_skid", (6, 3, 0.2), (44.5, -10.5, 0.1), Mt["steel_grey"], bevel=0.01)
    H.pipe("HPS_in", [(51.0, -10.5, 2.0), (45.0, -10.5, 2.0)], 4, Mt["ss"], (True, False), insul=True)
    H.control_valve("PRV-301", (43.5, -10.5, 2.0), (-1, 0, 0), 4, Mt=Mt)
    H.pipe("LPS_riser", [(42.0, -10.5, 2.0), (41.5, -10.5, 2.0), (41.5, -10.5, 9.4), (41.5, RACK_Y - 1.5, 9.4), (41.5, RACK_Y - 1.5, line_z(1, 6, True)), (44.0, RACK_Y - 1.5, line_z(1, 6, True))], 6, Mt["ss"], (False, False), insul=True)
    H.lathe("COND_pot", [(0, 0.3), (0.5, 0.4), (0.5, 1.6), (0, 1.7)], Mt["ss"], (46.5, -12.0, 0), (0, 0, 0), 32, None)
    tag("steam_station", (44.5, -10.5, 1.5))
    # substation: building with MCC room, transformer in its bay
    H.building("substation", 22, -22, 34, -15, 4.5, Mt, door=(26, -15, 1.5, 2.4, 0, 1)); tag("substation", (28, -15, 2.0))
    H.boxm("TR-1", (2.4, 1.8, 2.4), (37.0, -19.0, 1.4), H.mat("tx_grey", (0.5, 0.53, 0.55), 0.5, 0.3), bevel=0.04)
    for k in range(6): H.boxm("TR-1_fin", (0.05, 1.6, 1.8), (35.6 - 0.0 + 0.0, -19.7 + k * 0.28, 1.4), grey, bevel=0)
    H.boxm("TR-1_wall", (0.25, 4.0, 3.0), (39.2, -19.0, 1.5), Mt["brick"], bevel=0.01)
    tag("transformer", (37.0, -19.0, 1.5))
