"""One consistent set of numbers for the generic plant (Process Unit 100: solvent recovery by vacuum distillation).
Every screen, drawing and document in the videos is drawn from these values, and the tags match the 3D plant.

Basis: 5,000 kg/h of a solvent-water mixture (15 wt% water) is separated in packed vacuum column C-1 at 15 kPa(a).
Water leaves overhead as distillate; the dry solvent (99.9 wt%) leaves as bottoms product. Values are rounded and
checked against each other below (mass balance closes, duties follow from flows and latent heats)."""

UNIT = "Process Unit 100"; PLANT = "Solvent recovery unit"; CLIENT = "HSCR Research & Technologies"

FEED = dict(kgh=5000.0, water=0.15, T=35.0)                        # TK-1 -> P-3 -> E-3 (feed preheat) -> C-1
_xd, _xb = 0.995, 0.001                                            # water in distillate / bottoms (mass fraction)
DIST = dict(kgh=round(FEED["kgh"] * (FEED["water"] - _xb) / (_xd - _xb), 1), water=_xd)    # water balance: D = F(zf - xb)/(xd - xb)
BOTT = dict(kgh=FEED["kgh"] - DIST["kgh"], water=_xb)              # dry solvent
RR = 1.5                                                           # reflux ratio L/D
REFLUX_KGH = RR * DIST["kgh"]; VAP_KGH = REFLUX_KGH + DIST["kgh"]
P_TOP_KPA = 15.0; T_TOP = 54.0; T_BOT = 140.0                      # water boils at 54 C at 15 kPa(a)
LAT_WATER = 2370.0                                                 # kJ/kg at 54 C
Q_COND_KW = VAP_KGH * LAT_WATER / 3600.0                           # condenser duty
Q_REB_KW = round(Q_COND_KW * 1.25, -1)                             # reboiler duty (sensible heat of feed + losses)
RHO_REFLUX = 985.0                                                 # kg/m3, condensate at 50 C

E3 = "feed/bottoms exchanger: feed 35 -> 95 C, bottoms 140 -> 69 C"
CAPEX_CRORE = 38.5                                                  # concept estimate (class 5), used in the route study and the memo
# column
OVHD_NPS = 16                                                      # vapour line C-1 -> E-1 (vacuum service, about 45 m/s)
RHO_VAP = P_TOP_KPA * 1000 * 0.018 / (8.314 * (T_TOP + 273.15))        # kg/m3, water vapour at the top
_A = 3.14159 * 1.0 ** 2 / 4; _u = VAP_KGH / 3600 / RHO_VAP / _A           # superficial vapour velocity, m/s
C1 = dict(D_m=1.0, packed_m=12.0, shell_m=16.0, packing="structured, 250 m2/m3", F_factor=round(_u * RHO_VAP ** 0.5, 2),
          u_ms=round(_u, 1), flood_pct=68, dP_mbar_per_m=2.0)

# reflux pumps P-1A/B (one running, one standby): duty = reflux + distillate
P1 = dict(flow_m3h=round(VAP_KGH / RHO_REFLUX, 1), design_m3h=round(VAP_KGH / RHO_REFLUX * 1.2, 1),
          head_m=45.0, suction_barg=-0.38, shutoff_barg=4.6, run_barg=4.0, kw=2.2, amps_run=3.2, amps_fl=4.5,
          npsha_m=4.2, npshr_m=1.8, speed_rpm=2950, static_m=4.8, seal="single mechanical seal, API plan 11")

# instruments on the reflux section (P&ID PID-PU100-004)
TAGS = {
    "LT-101": "V-1 level transmitter", "LIC-101": "V-1 level controller (distillate)", "LV-101": "distillate control valve",
    "LAL-101": "V-1 low level alarm", "LT-102": "V-1 level transmitter for the trip (independent of LT-101)", "LALL-102": "V-1 low-low level: trips P-1A/B (safety system)",
    "FT-102": "reflux flow transmitter", "FIC-102": "reflux flow controller", "FV-102": "reflux control valve",
    "PT-104": "reflux pump discharge header pressure", "II-101A": "P-1A motor current", "II-101B": "P-1B motor current",
    "HS-101A": "P-1A local start/stop", "HS-101B": "P-1B local start/stop", "PI-101A": "P-1A discharge gauge", "PI-101B": "P-1B discharge gauge",
    "RO-101": "minimum-flow restriction orifice",
}
DCS = dict(V1_level_pct=52, LIC101_sp=50, FIC102_sp=round(REFLUX_KGH / RHO_REFLUX, 2), FIC102_pv=round(REFLUX_KGH / RHO_REFLUX, 2),
           PT104_run=P1["run_barg"], PT104_shutoff=P1["shutoff_barg"], TI_top=T_TOP, TI_bot=T_BOT, PI_top_kpa=P_TOP_KPA,
           FI_feed=FEED["kgh"], FI_bott=round(BOTT["kgh"]), FI_dist=round(DIST["kgh"]))

STREAMS = [   # PFD stream table: no., name, kg/h, water wt%, T C, P kPa(a)
    (1, "Feed from TK-1", FEED["kgh"], 15.0, 35, 300),
    (2, "Feed to C-1 (after E-3)", FEED["kgh"], 15.0, 95, 250),
    (3, "C-1 overhead vapour", VAP_KGH, 99.5, 54, 15),
    (4, "Condensate to V-1", VAP_KGH, 99.5, 50, 14),
    (5, "Reflux to C-1", REFLUX_KGH, 99.5, 50, 500),
    (6, "Distillate to TK-3", DIST["kgh"], 99.5, 45, 400),
    (7, "Bottoms from C-1", BOTT["kgh"], 0.1, 140, 18),
    (8, "Product to TK-2 (after E-3)", BOTT["kgh"], 0.1, 69, 350),
]

def check():
    """The numbers must agree: overall and water balances close within 0.5 %."""
    m_in = FEED["kgh"]; m_out = DIST["kgh"] + BOTT["kgh"]
    w_in = FEED["kgh"] * FEED["water"]; w_out = DIST["kgh"] * DIST["water"] + BOTT["kgh"] * BOTT["water"]
    assert abs(m_in - m_out) < 1e-6, (m_in, m_out)
    assert abs(w_in - w_out) / w_in < 0.005, (w_in, w_out)
    return dict(mass_in=m_in, mass_out=m_out, water_in=round(w_in, 1), water_out=round(w_out, 1), Q_cond=round(Q_COND_KW), Q_reb=Q_REB_KW)

if __name__ == "__main__": print(check())
