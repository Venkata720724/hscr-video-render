"""GENERIC process unit for COMMON videos (promotion, course, phase openers, generic field actions and consequences).
It must not identify any one plant: neutral tags (C-1, V-1, P-1A ...), no NMP air side, no coating hall.
A compact distillation unit: feed tank -> feed pump -> column with condenser, reflux drum, reflux pumps, reboiler,
bottoms pumps and vacuum package -> product tank; pipe rack; process building; control room building."""
import hscr_lib as H
from hscr_lib import tag, V
from sets import column_system, outdoor_light, tank_farm, transfer_pumps, test_area

def build(Mt, time="day"):
    outdoor_light(time)
    H.ground(-45, -40, 45, 45, Mt)
    H.building("process_bldg", -35, 24, 15, 42, 10, Mt, door=(0, 24, 4, 4.5, 0, -1)); tag("building", (-10, 24, 4))
    H.pipe_rack("rack", -30, 24, 14, Mt, levels=(5.0, 6.5))
    for k, (dz, dy, nps, ins) in enumerate(((5.15, -2.0, 6, True), (5.15, -0.6, 4, False), (5.15, 1.0, 8, False), (6.65, -1.5, 6, True), (6.65, 0.2, 3, False), (6.65, 1.8, 2, False))):
        r = H.NPS_OD[nps] / 2 + (0.05 if ins else 0)
        H.pipe(f"rack_line{k}", [(-30.7, 14 + dy, dz + r + 0.05), (24.7, 14 + dy, dz + r + 0.05)], nps, Mt["ss"] if ins else Mt["steel_grey"], (False, False), insul=ins)
        for ex, ax in ((-30.7, -1), (24.7, 1)): H.blind(f"rack_line{k}_BL{ax}", (ex, 14 + dy, dz + r + 0.05), (ax, 0, 0), nps, Mt)      # battery limits
        for xx in range(-30, 25, 6): H.boxm("shoe", (0.25, 0.12, 0.06), (xx, 14 + dy, dz + 0.03), Mt["steel_grey"], bevel=0)
    tag("rack", (0, 14, 6.0)); tag("rack.test_section", (-12, 14, 5.6))
    column_system(Mt, "C-1", -8, 2, 1.0, 16.0, "E-1", "V-1", "E-2", "P-1", "P-2", "VP-1")
    H.exchanger("E-3", (12, -3.5, 0.0), 0.5, 3.0, Mt, 90); tag("E-3", (12, -3.5, 1.0))
    tank_farm(Mt, [("TK-1", -18, -22, 6.0, 7.0), ("TK-2", -4, -22, 6.0, 7.0), ("TK-3", 8, -22, 4.0, 5.0)], (-24, -29, 13, -15), -11)
    transfer_pumps(Mt, "P-3", -18, -11.0, 5.5, -22, tank="TK-1"); transfer_pumps(Mt, "P-4", -4, -11.0, 7.5, -22, tank="TK-2")
    H.trench("trench", -30, 24, -8.2, Mt)
    H.building("control_room_bldg", 26, -24, 40, -12, 5.0, Mt, door=(30, -12, 1.2, 2.2, 0, 1)); tag("control_room_bldg", (33, -12, 2.5))
    from sets import hscr_sign
    hscr_sign("unit_sign", "sign_unit_generic.png", (-20, 23.85, 7.4), 7.0, 1.75, 270, Mt)
    hscr_sign("eq_C-1_board", "eq_C-1.png", (-8, 2 - 0.5 - 0.07, 1.9), 0.9, 0.315, 270, Mt)                   # equipment ID boards: HSCR mark + tag + service
    for tk, x_, r_ in (("TK-1", -18, 3.0), ("TK-2", -4, 3.0), ("TK-3", 8, 2.0)):
        hscr_sign(f"eq_{tk}_board", f"eq_{tk}.png", (x_, -22 + r_ + 0.07, 2.0), 1.2, 0.42, 90, Mt)
    hscr_sign("ccr_sign", "sign_control_room.png", (35.5, -11.85, 3.9), 4.4, 1.03, 90, Mt)
    H.boxm("road", (100, 7, 0.02), (0, -36, 0.01), Mt["asphalt"], bevel=0); H.boxm("road2", (7, 90, 0.02), (21, 5, 0.011), Mt["asphalt"], bevel=0)
    H.fence("fence", [(-45, -40), (45, -40)], Mt)
    tag("site", (0, 5, 4))
    test_area(Mt, -26, 5)
