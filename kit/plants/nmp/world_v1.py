"""NMP recovery plant (route C) for the HSCR emulation package 'nmp'. Follows Part 3 of the production pack exactly:
coating hall -> E-101 -> E-102 -> E-103 -> K-101A/B/C -> split (return to ovens / bleed to C-103 scrubber and stack);
condensate to TK-101 -> P-101 -> E-105 -> C-101 (E-107, V-101, P-102, E-108, P-103, VP-101) -> C-102 (E-109, V-102, P-104,
E-110, P-105, VP-102) -> E-111 -> TK-102 -> P-107; TK-103 water -> P-108; TK-104 heavies. Used ONLY by plant-specific videos."""
import math
import hscr_lib as H
from hscr_lib import tag, V
from sets import column_system, outdoor_light, test_area, transfer_pumps

def build(Mt, time="day"):
    outdoor_light(time)
    H.ground(-60, -45, 60, 75, Mt)
    # ---------------------------------------------------------------- coating hall (sealed dry room) and its exhaust
    H.building("coating_hall", -45, 40, 45, 72, 12, Mt, door=(30, 40, 4, 4.5, 0, -1))
    for k in range(4):                                     # glazed viewing strip on the south wall
        H.boxm("hall_glass", (3.0, 0.06, 1.6), (-30 + k * 4, 39.98, 2.2), Mt["glass"], bevel=0)
        H.boxm("hall_glass_frame", (3.1, 0.08, 1.7), (-30 + k * 4, 39.99, 2.2), Mt["steel_grey"], bevel=0) if False else None
    tag("coating_hall", (-20, 40, 4), (-20, 50, 4)); tag("hall_glass", (-26, 39.9, 2.2))
    # air side, west to east at y = 30
    H.duct("exhaust_duct", [(-21.3, 39.86, 8.0), (-21.3, 32, 8.0), (-21.3, 32, 4.4)], 1.4, 1.0, Mt)            # oven exhaust down to E-101
    H.plate_hx("E-101", (-22, 30, 3.0), 3.0, 2.6, 2.6, Mt); tag("E-101", (-22, 30, 3.0))
    H.duct("ret_duct", [(-23.3, 30.0, 4.4), (-23.3, 30.0, 6.4), (-23.3, 36.5, 6.4), (-23.3, 36.5, 9.4), (-23.3, 39.98, 9.4)], 1.2, 0.9, Mt)   # warmed return air back to the ovens
    H.duct("d_e101_e102", [(-20.4, 30, 3.0), (-15.6, 30, 3.0)], 1.4, 1.0, Mt)
    H.coil_housing("E-102", (-14.2, 30, 3.0), 2.4, 1.8, 1.8, Mt, "CW"); tag("E-102", (-14.2, 30, 3.0))
    H.duct("d_e102_e103", [(-13.0, 30, 3.0), (-10.4, 30, 3.0)], 1.4, 1.0, Mt)
    H.coil_housing("E-103", (-9.2, 30, 3.0), 2.4, 1.8, 1.8, Mt, "CHW"); tag("E-103", (-9.2, 30, 3.0))
    H.duct("d_e103_hdr", [(-8.0, 30, 3.0), (-3.0, 30, 3.0)], 1.4, 1.0, Mt)
    for k, yy in enumerate((26.5, 30.0, 33.5)):          # K-101A/B/C: N operating + 1 spare
        f = H.fan(f"K-101{'ABC'[k]}", (0.5, yy, 0), 180 + 90, Mt, size=1.5)
        tag(f"K-101{'ABC'[k]}", (0.5, yy, 1.5))
    H.duct("fan_hdr", [(-2.5, 25.5, 3.0), (-2.5, 34.5, 3.0)], 1.2, 1.0, Mt, supports=False)
    H.duct("bleed_duct", [(3.0, 30, 4.8), (12.0, 30, 4.8), (12.0, 30, 2.0), (14.6, 30, 2.0)], 0.8, 0.6, Mt)
    H.duct("recirc_duct", [(3.0, 34, 4.8), (3.0, 37, 4.8), (-21.0, 37, 4.8)], 1.2, 0.9, Mt)
    # C-103 water scrubber with stack and P-106A/B
    H.column("C-103", (16.5, 30), 1.6, 8.0, Mt, skirt=1.5, platforms=(7.8,), insulated=False, nozzles=[("gas_in", 0.8, 180, 16), ("water_in", 7.0, 0, 3)], ladder_yaw=90)
    tag("C-103", (16.5, 30, 6.0)); tag("C-103.stack", (16.5, 30, 14.5))
    H.lathe("C-103_stack", [(0.45, 9.5 + 0.8), (0.45, 18.0), (0.5, 18.0), (0.5, 18.2), (0.45, 18.2)], Mt["ss"], (16.5, 30, 0), (0, 0, 0), 40, None, cap=False)
    for k, xx in enumerate((15.0, 18.2)):
        p = H.pump(f"P-106{'AB'[k]}", (xx, 25.6, 0.2), 90, 3, 2, 7.5, Mt=Mt)
        pp = H.pump_piping(f"P-106{'AB'[k]}", p, (16.5, 30 - 0.88, 2.0), (17.4, 30.9, 8.2), Mt, route_z=1.5, dest_z=3.0)
        H.pump_tags(f"P-106{'AB'[k]}", p, pp)
    # ---------------------------------------------------------------- pipe rack between air side and distillation
    H.pipe_rack("rack", -30, 30, 14, Mt, levels=(5.0, 6.5))
    for k, (dz, dy, nps, ins) in enumerate(((5.15, -2.2, 6, True), (5.15, -1.2, 4, False), (5.15, 0.0, 8, False), (5.15, 1.4, 3, False), (6.65, -1.8, 6, True), (6.65, -0.4, 4, False), (6.65, 1.0, 2, False), (6.65, 2.2, 3, True))):
        r = H.NPS_OD[nps] / 2 + (0.05 if ins else 0)
        H.pipe(f"rack_line{k}", [(-30, 14 + dy, dz + r + 0.05), (30, 14 + dy, dz + r + 0.05)], nps, Mt["steel_grey"] if not ins else Mt["ss"], (False, False), insul=ins)
        for xx in range(-30, 31, 6): H.boxm("shoe", (0.25, 0.12, 0.06), (xx, 14 + dy, dz + 0.03), Mt["steel_grey"], bevel=0)
    tag("rack", (0, 14, 6.0))
    # ---------------------------------------------------------------- distillation (C-101 west, C-102 east)
    s1 = column_system(Mt, "C-101", -18, 2, 1.4, 15.0, "E-107", "V-101", "E-108", "P-102", "P-103", "VP-101")
    s2 = column_system(Mt, "C-102", 4, 2, 1.2, 17.0, "E-109", "V-102", "E-110", "P-104", "P-105", "VP-102")
    H.exchanger("E-105", (-27, -3.5, 0.0), 0.5, 3.0, Mt, 90); tag("E-105", (-27, -3.5, 1.0))
    H.exchanger("E-111", (17, -3.5, 0.0), 0.45, 2.8, Mt, 90); tag("E-111", (17, -3.5, 1.0))
    # ---------------------------------------------------------------- tank farm in a bund, transfer pumps outside it
    bund = (-30, -30, 20, -14)
    for nm, x, D, Hh in (("TK-101", -22, 6.0, 7.0), ("TK-102", -8, 6.0, 7.0), ("TK-103", 4, 4.5, 5.5), ("TK-104", 13.5, 3.0, 4.0)):
        top = H.tank(nm, (x, -22), D, Hh, Mt, bund=None); tag(nm, (x, -22, Hh / 2)); tag(nm + ".roof", (x, -22, top + 0.8))
        x0, y0, x1, y1 = bund
    for (ax0, ay0, ax1, ay1) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        mx, my = (ax0 + ax1) / 2, (ay0 + ay1) / 2; L = math.hypot(ax1 - ax0, ay1 - ay0) + 0.25
        H.boxm("bund_wall", (L if ay0 == ay1 else 0.25, 0.25 if ay0 == ay1 else L, 1.1), (mx, my, 0.55), Mt["brick"], bevel=0.01)
    H.boxm("bund_floor", (x1 - x0, y1 - y0, 0.05), ((x0 + x1) / 2, (y0 + y1) / 2, 0.025), Mt["concrete"], bevel=0)
    for s in range(4): H.boxm("bund_step", (0.9, 0.3, 0.03), (-5, -13.3 - 0.3 * s, 0.27 * (4 - s)), Mt["grating"], bevel=0)
    tag("bund", (-5, -22, 1.0))
    for nm, x, kw, r in (("P-101", -22, 5.5, 3.0), ("P-107", -8, 7.5, 3.0), ("P-108", 4, 4.0, 2.25)):
        transfer_pumps(Mt, nm, x, -11.0, kw, -22, r)
    H.trench("trench", -30, 30, -8.2, Mt)
    # ---------------------------------------------------------------- control room building and roads
    H.building("control_room_bldg", 34, -26, 50, -12, 5.0, Mt, door=(36, -12, 1.2, 2.2, 0, 1)); tag("control_room_bldg", (42, -12, 2.5))
    from sets import hscr_sign
    hscr_sign("unit_sign", "sign_unit_nmp.png", (-6, 39.85, 9.0), 9.0, 2.25, 270, Mt)
    hscr_sign("ccr_sign", "sign_control_room.png", (44, -11.85, 3.9), 4.4, 1.03, 90, Mt)
    H.boxm("road", (120, 7, 0.02), (0, -38, 0.01), Mt["asphalt"], bevel=0); H.boxm("road2", (7, 110, 0.02), (28, 15, 0.011), Mt["asphalt"], bevel=0)
    H.fence("fence", [(-60, -44), (60, -44)], Mt)
    tag("site", (0, 10, 4), (0, 10, 4))
    test_area(Mt, -40, 4)

