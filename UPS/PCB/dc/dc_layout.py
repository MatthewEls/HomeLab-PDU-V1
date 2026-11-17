"""DC board layout (70 x 74 mm, 4-layer, 2 oz outer). Origin top-left, x right, y down.

Bottom edge (y = 74) = harness edge: J3 (H12, 2x6 Micro-Fit to the six panel jacks) and J1 (H5, 2x2 Micro-Fit,
24 V in). Left edge: J2 (H8, GH8 to CTRL). M3 holes at 4 mm from the corners (UPS/CAD/boards_2u.py).

Top side, by zone:
  top-left      53.5 V boost: L3 22 uH, Q1 (TO-252) drain tab -> D5 (SMC) -> C53 + 6 x 2.2 uF; R55 shunt at Q1's source
  middle-left   12 V buck: U6 (HSOP-8) + L2
  top-right     AUX1 (HS/LS FETs -> L4 -> U8), below it AUX2 (same -> L5 -> U9); output shunts + caps on the right edge
  right column  input: J1 -> F1 -> D1 (SMBJ33A) -> U1 (input eFuse) -> D2 (SMBJ28A) / C5 100 uF -> +24V_P
Back side: the six port eFuses (two rows of three right above J3), both ADC128D818 and the TCA9535.

Run:  /usr/bin/python3 UPS/PCB/dc/pcbgen_local.py UPS/PCB/dc/dc_layout.py [--no-route]
"""
NAME = "dc"
W, H = 70.0, 74.0
LAYERS = 4

FIXED = {
    # mounting holes, 4 mm from the corners
    "=M3#1": (4.0, 4.0, 0), "=M3#2": (66.0, 4.0, 0), "=M3#3": (4.0, 70.0, 0), "=M3#4": (66.0, 70.0, 0),
    # harness connectors
    "=JACKS (H12) Micro-Fit 2x6": (12.0, 63.5, 0),
    "=PWR IN (H5) Micro-Fit 2x2": (52.0, 63.5, 0),
    "=CTRL (H8) GH8": (3.6, 40.0, 270),
    # input chain (right column, bottom to top): F1 -> D1 (K up) -> U1 (rot 90: IN pins 1-3 bottom-left facing F1, OUT 18-20 top-left facing C5) -> D2 / C5 -> +24V_P
    "=10A fast 63V (0458010.DR)": (60.5, 59.0, 90),
    "=SMBJ33A (TVS)": (65.5, 58.0, 270),
    "=TPS16630PWPR": (61.0, 50.0, 90),
    "=SMBJ28A (TVS)": (67.5, 50.5, 90),
    "=100uF/50V": (63.3, 41.0, 0),
    # 53.5 V boost (top-left). Hot loop: Q1 drain tab -> D5 (A top, K bottom) -> C46..C51 -> GND -> R55 -> Q1 source.
    # Q1 leads face left (G top, S bottom), R55 runs down from S; L3 (pad 2 = SW on the left) feeds the tab.
    "=AOD66923 100V 11mR": (9.0, 11.2, 0),
    "=22uH 9A (SRP1265A-220M)": (22.0, 11.2, 180),
    "=12mR 1% 1W (PA2512FKF070R012E)": (4.5, 19.0, 270),
    "=SS10100-SMC 100V 10A": (11.0, 19.8, 90),
    "=47uF/100V": (24.5, 27.0, 0),
    "=LM5155DSSR": (12.0, 4.5, 0),
    "C46": (4.6, 26.6, 0), "C47": (4.6, 30.1, 0), "C48": (10.1, 26.6, 0), "C49": (10.1, 30.1, 0),
    "C50": (15.2, 26.6, 0), "C51": (15.2, 30.1, 0),
    # 12 V buck (middle-left)
    "=LMR33630ADDAR": (14.4, 37.5, 0),
    "=15uH 6A (SRP7050TA-150M)": (23.4, 37.5, 0),
    # AUX1 (top-right) and AUX2 (below): buck leg = HS over LS, both rot 90 (drain tab up, sources down), so the
    # HS sources meet the LS drain tab in one SW1 area that runs right to the inductor; Cin column on their left
    "=BSC093N04LSG HS (AUX1)": (38.2, 5.0, 90), "=BSC093N04LSG LS (AUX1)": (38.2, 14.0, 90),
    "=6.8uH 12A (MWSA1004S-6R8MT)#1": (49.0, 7.5, 0),
    "=TPS55288RPMR (0x74)": (59.5, 10.5, 0),
    "=BSC093N04LSG HS (AUX2)": (38.2, 25.0, 90), "=BSC093N04LSG LS (AUX2)": (38.2, 34.0, 90),
    "=6.8uH 12A (MWSA1004S-6R8MT)#2": (49.0, 28.0, 0),
    "=TPS55288RPMR (0x75)": (59.5, 29.5, 0),
    # power capacitors (references: power-only nets, so they are placed by hand)
    "C44": (22.0, 19.6, 0), "C45": (27.0, 19.6, 0),                                        # boost Cin (under L3)
    "C29": (12.25, 44.4, 0), "C30": (12.25, 47.8, 0),                                        # 12 V Cin
    "C34": (30.2, 35.2, 90), "C35": (33.6, 35.2, 90), "C36": (30.2, 39.9, 90), "C37": (33.6, 39.9, 90),  # 12 V Cout
    "C59": (33.0, 3.0, 90), "C60": (33.0, 8.0, 90), "C61": (33.0, 13.0, 90), "C62": (33.0, 18.0, 90),   # AUX1 Cin
    "C64": (59.5, 14.9, 0), "C65": (54.5, 15.2, 0), "C66": (64.6, 10.5, 90), "C67": (59.5, 18.6, 0),     # AUX1 VOUT
    "=10mR 1% 1W (25121WF100MT4E)#1": (67.6, 19.0, 270), "C69": (63.2, 22.0, 0),                         # AUX1 shunt/out
    "C75": (33.0, 23.0, 90), "C76": (33.0, 28.0, 90), "C77": (44.0, 35.2, 0), "C78": (49.0, 35.2, 0),   # AUX2 Cin
    "C80": (64.6, 28.0, 90), "C81": (59.5, 33.8, 0), "C82": (64.6, 33.0, 90), "C83": (54.5, 35.6, 0),   # AUX2 VOUT
    "=10mR 1% 1W (25121WF100MT4E)#2": (50.0, 39.6, 180), "C85": (47.0, 44.2, 0),                          # AUX2 shunt/out
    "C6": (55.3, 44.0, 90), "C7": (55.3, 49.0, 90),                                         # +24V_P bulk at U1 OUT
    # 53.5 V feedback divider + 48 V jumper on the back, next to the +53V vias at (20.4 / 21.8, 24.6); OVP dividers of
    # the 53.5 V eFuses next to their pins (HV parts are placed by hand: the router keeps 0.6 mm around them)
    "R37": (16.6, 26.6, 0, "B"),          # VS_53V sense divider top (240k) beside the +53V vias
    "R58": (23.4, 26.6, 180, "B"), "JP1": (23.4, 28.9, 180, "B"), "R59": (20.2, 26.6, 180, "B"),
    "R81": (29.25, 45.4, 0), "C94": (29.25, 47.0, 0), "R85": (42.0, 45.8, 180), "C98": (43.7, 47.6, 0),
    "C57": (59.25, 6.7, 90),              # U8 BOOT1 cap straight above pin 22
    "R83": (21.4, 49.1, 270, "B"), "R87": (35.65, 49.1, 270, "B"),   # ILIM of the 53.5 V eFuses at pin 11
    "C101": (33.6, 48.9, 0),             # PORT_DC4 output cap, on the via into the In2 run
    "C68": (62.45, 11.4, 90, "B"), "C84": (62.45, 30.4, 90, "B"),   # VO HF caps on the back, near the bar vias
    "C63": (56.0, 3.9, 0), "C79": (56.0, 23.9, 0),   # TPS55288 VIN caps, clear of the locked high-side gate runs
    "C1": (56.0, 56.2, 90), "C2": (56.4, 53.4, 90), "C52": (16.2, 22.6, 0),
    # back side: port eFuses in two rows of three above J3, each with its SS110 output clamp on its left;
    # ADCs + expander to their right; the 3.3 V logic buck under the 12 V buck
    # rot 180 on the back: IN pins (1-3, 6) face right (x + 2.86), OUT pins (18-20) face left (x - 2.86), where
    # each port's SS110 clamp sits. Row A (y 44.5): DC2, DC3, DC4; row B (y 54, next to J3): DC1, AUX1, AUX2,
    # so the B-row outputs reach J3 pins 1/5/6 on B.Cu without crossing, and every rail arrives on In2.
    # columns at x 10.0 / 24.25 / 38.5 (14.25 mm pitch leaves a routing channel beside every IN side)
    "=TPS16630PWPR (DC2)": (10.0, 44.5, 180, "B"), "=TPS16630PWPR (DC3)": (24.25, 44.5, 180, "B"),
    "=TPS16630PWPR (DC4)": (38.5, 44.5, 180, "B"), "=TPS16630PWPR (DC1)": (10.0, 54.0, 180, "B"),
    "=TPS16630PWPR (AUX1)": (24.25, 54.0, 180, "B"), "=TPS16630PWPR (AUX2)": (38.5, 54.0, 180, "B"),
    "=SS110 (out clamp)#1": (3.6, 54.0, 270, "B"), "=SS110 (out clamp)#2": (3.6, 44.5, 270, "B"),
    "=SS110 (out clamp)#3": (17.85, 44.5, 270, "B"), "=SS110 (out clamp)#4": (32.1, 44.5, 270, "B"),
    "=SS110 (out clamp)#5": (17.85, 54.0, 270, "B"), "=SS110 (out clamp)#6": (32.1, 54.0, 270, "B"),
    "=ADC128D818CIMT (ADC_I)": (50.6, 44.5, 0, "B"), "=ADC128D818CIMT (ADC_V)": (50.6, 53.0, 0, "B"),
    "=TCA9535PWR": (47.5, 53.0, 90),
    "=LMR16006XDDCR": (13.0, 31.0, 0, "B"), "=22uH 1.3A (SWPA4030S220MT)": (19.0, 31.0, 0, "B"),
    "=SS16 (catch)": (20.0, 35.3, 0, "B"), "=SMAJ33A (TVS)": (7.0, 31.0, 90, "B"),
}
# decoupling/bulk caps sit on power nets only, which the placer ignores, so each gets an anchor here
# (references from the current schematic; re-check if dc_design.py changes the part order)
NEAR = {
    "=10k B3950 1%#1": (14.5, 16.5),       # NTC_BOOST beside Q1 / D5
    "=10k B3950 1%#2": (48.0, 18.0),       # NTC_AUX between the two AUX stages
    "C38": (14.5, 2.0), "C52": (12.0, 25.0), "C31": (11.0, 34.0), 
    "C8": (56.5, 42.5), "C11": (8.5, 41.0),
    # eFuse support parts (OVP divider, ILIM, IMON, dVdT) next to their eFuse; sense-divider bottoms next to the ADC
    "R2": "U1", "R3": "U1", "C3": "U1", "R4": "U1", "C4": "U1", "R5": "U1", "R1": "U1", "R73": "U10", "R74": "U10", "C87": "U10", "R75": "U10", "C88": "U10", "R76": "U10", "R77": "U11", "R78": "U11", "C91": "U11", "R79": "U11", "C92": "U11", "R80": "U11", "R82": "U12", "C95": "U12", "R83": "U12", "C96": "U12", "R84": "U12", "R86": "U13", "C99": "U13", "R87": "U13", "C100": "U13", "R88": "U13", "R89": "U14", "R90": "U14", "C103": "U14", "R91": "U14", "C104": "U14", "R92": "U14", "R93": "U15", "R94": "U15", "C107": "U15", "R95": "U15", "C108": "U15", "R96": "U15", "C20": "U5", "R34": "U5", "C21": "U5", "R36": "U5", "C22": "U5", "R38": "U5", "C23": "U5", "R40": "U5", "C24": "U5", "R42": "U5", "C25": "U5", "R44": "U5", "C26": "U5", "R46": "U5",
    "C58": (60.8, 6.4), "C73": (58.6, 25.4), "C74": (60.8, 25.4),   # TPS55288 BOOT caps above the top row
    "R9": (8.2, 43.2),
    "C86": "U10", "C90": "U11", "C94": "U12", "C98": "U13", "C102": "U14", "C106": "U15",
}
SPACING = 0.5
BACK_OK = True          # nothing presses on the back: the board sits on standoffs on the shelf
ZONES = [("GND", "In1.Cu")]
# after routing: power pours (priority > GND) over the high-current areas, then GND everywhere else
ZONES_AFTER = [
    ("+53V", "F.Cu", (2.0, 23.6, 22.6, 31.9), 2),          # boost output: D5 K, C46..C51, C53 +
    ("+24V_IN", "F.Cu", (50.5, 59.6, 62.4, 65.2), 2),       # J1 pins 1-2 -> F1
    ("+24V_F", "F.Cu", (57.4, 53.6, 66.8, 58.4), 2),        # F1 -> U1 IN, D1
    ("+24V_P", "F.Cu", (57.6, 40.0, 61.5, 46.3), 2),        # U1 OUT -> C5 +
    ("VO_AUX1", "F.Cu", (59.9, 9.6, 66.2, 13.3), 2), ("VO_AUX1", "F.Cu", (56.9, 13.3, 62.0, 20.2), 3),
    ("VO_AUX1", "F.Cu", (62.0, 13.3, 69.6, 17.0), 4),       # U8 VOUT bar/pins -> C64..C68 -> R66
    ("VO_AUX2", "F.Cu", (59.9, 28.6, 66.2, 35.4), 2), ("VO_AUX2", "F.Cu", (52.2, 31.5, 59.9, 35.4), 3),
    ("VO_AUX2", "F.Cu", (52.2, 35.4, 56.9, 41.4), 4),       # U9 VOUT -> C80..C84 -> R72
    # no full-board outer GND pours: In1 is the plane; outer pours fragment into islands on this dense board
]
# locked power copper drawn before routing (pcbgen_local.py); widths in mm. 2 oz outer, In2 is 1 oz.
POWER_TRACKS = [
    # 24 V input: J1 -> F1 (6 A), F1 -> U1 IN pins 1-3 and the SMBJ33A, U1 OUT pins 18-20 -> C5 / C6
    ("+24V_IN", ["F.Cu", "B.Cu"], 2.0, ["J1.1", "J1.2", (58.0, 61.5), "F1.1"]),
    ("+24V_F", ["F.Cu"], 1.5, ["F1.2", (58.73, 55.6), (58.73, 52.86)]),
    ("+24V_F", ["F.Cu"], 1.0, ["F1.2", (63.0, 57.6), "D1.1"]),
    ("+24V_F", ["F.Cu"], 0.4, [(61.33, 52.86), (61.33, 57.6)]),          # U1 P_IN (pin 6), past the NC pins 4-5
    ("+24V_P", ["F.Cu"], 1.5, [(58.73, 47.14), (58.73, 44.0), "C5.1"]),
    ("+24V_P", ["F.Cu"], 1.0, [(58.73, 45.5), "C6.1"]),
    # +24V_P distribution: In2 trunk U1 -> (57.6, 21) -> spine at x 31.05; F.Cu spine feeds the AUX Cin columns,
    # the HS drains, L3 (boost) and, along y 32.7, the 12 V buck's VIN pin
    ("+24V_P", ["In2.Cu"], 2.0, [(57.6, 45.5), (57.85, 44.6), (57.85, 21.0), (31.05, 21.0)]),
    ("+24V_P", ["In2.Cu"], 2.5, [(31.05, 4.0), (31.05, 30.5)]),
    ("+24V_P", ["F.Cu"], 0.8, [(31.05, 4.47), (31.05, 32.55), (9.9, 32.55), (9.9, 36.87), "U6.2"]),
    ("+24V_P", ["F.Cu"], 0.8, [(31.05, 9.47), "C60.1"]), ("+24V_P", ["F.Cu"], 0.8, [(31.05, 14.47), "C61.1"]),
    ("+24V_P", ["F.Cu"], 0.8, [(31.05, 19.47), "C62.1"]), ("+24V_P", ["F.Cu"], 0.8, [(31.05, 29.47), "C76.1"]),
    ("+24V_P", ["F.Cu"], 1.5, [(31.05, 4.47), "C59.1", "Q2.5"]),
    ("+24V_P", ["F.Cu"], 1.5, [(31.05, 24.47), "C75.1", "Q4.5"]),
    ("+24V_P", ["F.Cu"], 2.0, [(30.4, 11.2), "L3.1"]),
    # boost switch node: L3 pad 2 -> Q1 drain tab -> D5 anode; Q1 source -> R55 (RS_B)
    ("SW_B", ["F.Cu"], 4.0, ["L3.2", "Q1.2"]),
    ("SW_B", ["F.Cu"], 2.5, [(11.0, 13.4), "D5.2"]),
    ("RS_B", ["F.Cu"], 1.5, ["Q1.3", "R55.1"]),
    # AUX buck legs: HS sources -> LS drain tab (SW1), SW1 -> inductor pad 1
    ("SW1_AUX1", ["F.Cu"], 2.5, [(37.56, 7.9), (37.56, 11.0)]),
    ("SW1_AUX1", ["F.Cu"], 2.5, [(40.0, 12.95), (44.25, 10.0), "L4.1"]),
    ("SW1_AUX2", ["F.Cu"], 2.5, [(37.56, 27.9), (37.56, 31.0)]),
    ("SW1_AUX2", ["F.Cu"], 2.5, [(40.0, 32.95), (44.25, 30.0), "L5.1"]),
    # SW2: inductor pad 2 -> vias -> B.Cu -> vias in the TPS55288 centre bar (pad 25)
    ("SW2_AUX1", ["B.Cu"], 0.45, [(59.5, 10.95), (59.5, 10.05)]), ("SW2_AUX1", ["B.Cu"], 0.45, [(59.5, 10.5), (58.6, 10.5)]),
    ("SW2_AUX1", ["B.Cu"], 1.5, [(58.6, 10.5), (55.0, 10.5), (54.0, 8.6)]),
    ("SW2_AUX2", ["B.Cu"], 0.45, [(59.5, 29.95), (59.5, 29.05)]), ("SW2_AUX2", ["B.Cu"], 0.45, [(59.5, 29.5), (58.6, 29.5)]),
    ("SW2_AUX2", ["B.Cu"], 1.5, [(58.6, 29.5), (55.0, 29.5), (54.0, 29.1)]),
    # converter outputs to the back-side eFuses
    ("+12V", ["F.Cu"], 1.5, ["L2.2", (25.0, 40.4)]),
    ("+12V", ["In2.Cu"], 1.5, [(25.0, 40.4), (17.2, 40.4), (14.6, 43.0), (14.6, 51.73)]),
    ("+53V", ["In2.Cu"], 1.5, [(20.4, 24.6), (28.2, 24.6), (28.2, 40.0), (28.85, 40.65), (28.85, 43.8)]),
    ("+53V", ["In2.Cu"], 1.5, [(28.2, 40.0), (43.1, 40.0), (43.1, 42.23)]),
    ("VAUX1", ["F.Cu"], 2.0, ["R66.2", (67.6, 23.6)]),
    ("VAUX1", ["In2.Cu"], 2.5, [(67.6, 23.6), (67.6, 58.6), (28.85, 58.6), (28.85, 51.73)]),
    ("VAUX2", ["F.Cu"], 1.2, [(47.04, 40.6), (45.5, 41.6), (45.5, 42.4)]),
    ("VAUX2", ["In2.Cu"], 2.0, [(45.5, 42.4), (45.6, 44.0), (45.6, 49.6), (43.1, 51.73)]),
    # back side: via -> eFuse IN pins 1-3 (pin 2) and P_IN (pin 6)
    ("+12V", ["B.Cu"], 1.0, [(14.6, 42.23), (12.86, 42.23)]), ("+12V", ["B.Cu"], 0.4, [(14.6, 42.23), (14.6, 44.83), (12.86, 44.83)]),
    ("+53V", ["B.Cu"], 1.4, [(28.85, 43.8), (28.85, 42.23), (27.11, 42.23)]), ("+53V", ["B.Cu"], 0.4, [(28.85, 43.8), (28.85, 44.83), (27.11, 44.83)]),
    ("+53V", ["B.Cu"], 1.4, [(43.1, 42.23), (41.36, 42.23)]), ("+53V", ["B.Cu"], 0.4, [(43.1, 42.23), (43.1, 44.83), (41.36, 44.83)]),
    ("+12V", ["B.Cu"], 1.0, [(14.6, 51.73), (12.86, 51.73)]), ("+12V", ["B.Cu"], 0.4, [(14.6, 51.73), (14.6, 54.33), (12.86, 54.33)]),
    ("VAUX1", ["B.Cu"], 1.0, [(28.85, 51.73), (27.11, 51.73)]), ("VAUX1", ["B.Cu"], 0.4, [(28.85, 51.73), (28.85, 54.33), (27.11, 54.33)]),
    ("VAUX2", ["B.Cu"], 1.0, [(43.1, 51.73), (41.36, 51.73)]), ("VAUX2", ["B.Cu"], 0.4, [(43.1, 51.73), (43.1, 54.33), (41.36, 54.33)]),
    # 53.5 V eFuses (U12 / U13): OUT pins -> output clamp cathode; UVLO (NRST) pin 7 escapes beside the P_IN stub
    ("PORT_DC3", ["B.Cu"], 1.4, [(21.39, 42.23), (17.85, 42.23)]),
    ("PORT_DC4", ["B.Cu"], 1.4, [(35.64, 42.23), (32.1, 42.23)]),
    ("NRST", ["B.Cu"], 0.2, [(27.11, 45.48), (29.55, 45.48)]),
    ("NRST", ["B.Cu"], 0.2, [(41.36, 45.48), (43.8, 45.48)]),
    ("NRST", ["B.Cu"], 0.2, [(12.86, 45.48), (15.3, 45.48)]),         # UVLO escapes of the other four eFuses
    ("NRST", ["B.Cu"], 0.2, [(12.86, 54.98), (15.3, 54.98)]),
    ("NRST", ["B.Cu"], 0.2, [(27.11, 54.98), (29.55, 54.98)]),
    ("NRST", ["B.Cu"], 0.2, [(41.36, 54.98), (43.8, 54.98)]),
    ("+53V", ["F.Cu"], 0.5, [(28.85, 43.8), "R81.1", "C94.1"]),
    ("+53V", ["F.Cu"], 0.5, [(43.1, 42.23), (43.1, 45.8), "R85.1", "C98.1"]),
    # 53.5 V port outputs: clamp cathode -> via -> In2 -> J3 pins 3 / 4
    ("PORT_DC3", ["In2.Cu"], 1.0, [(17.85, 43.2), (17.85, 61.5), "J3.3"]),
    ("PORT_DC4", ["In2.Cu"], 1.0, [(32.1, 43.2), (32.1, 46.4), (25.0, 46.4), (22.0, 49.4), (22.0, 61.5), "J3.4"]),
    ("PORT_DC4", ["In2.Cu"], 1.0, [(32.1, 46.4), (32.1, 48.9)]), ("PORT_DC4", ["F.Cu"], 0.5, [(32.1, 48.9), "C101.1"]),
    ("+53V", ["B.Cu"], 0.4, [(20.4, 24.6), (17.17, 24.6), "R37.1"]),
    # 53.5 V feedback divider (back): +53V via -> R58 / JP1, tap -> R59
    ("+53V", ["B.Cu"], 0.4, [(21.8, 24.6), (24.23, 24.6), "R58.1", "JP1.1"]),
    ("FB_B_TAP", ["B.Cu"], 0.4, ["R59.1", "R58.2", "JP1.2"]),
    ("EILIM_DC3", ["B.Cu"], 0.2, [(21.39, 47.42), "R83.1"]),
    ("EILIM_DC4", ["B.Cu"], 0.2, [(35.64, 47.42), "R87.1"]),
    # high-side gate drive (DR1H -> HS FET gate): above the inductor pads, under the inductor body
    ("HG_AUX1", ["F.Cu"], 0.25, ["Q2.4", (41.2, 7.0), (41.2, 4.8), (56.6, 4.8), (56.6, 9.5), "U8.2"]),
    ("HG_AUX2", ["F.Cu"], 0.25, ["Q4.4", (41.2, 27.0), (41.2, 24.8), (56.6, 24.8), (56.6, 28.5), "U9.2"]),
    ("BT1_AUX1", ["F.Cu"], 0.15, [(59.25, 8.89), (59.25, 7.18)]),
    # TPS55288 PGND / AGND / DITH fan-out: centre bar 24 -> pins 9, 10 -> via; pin 7 -> via
    ("GND", ["F.Cu"], 0.25, [(58.875, 10.3), (58.875, 12.14), (59.375, 12.14), (59.375, 13.1)]),
    ("GND", ["F.Cu"], 0.25, [(57.65, 12.0), (56.9, 13.0)]),
    ("GND", ["F.Cu"], 0.25, [(58.875, 29.3), (58.875, 31.14), (59.375, 31.14), (59.375, 32.1)]),
    ("GND", ["F.Cu"], 0.25, [(57.4, 31.0), (56.4, 31.4)]),
    # B-row eFuse outputs (pins 18-20): short B.Cu stub to two vias beside the pins, then F.Cu to J3 pins 1 / 5 / 6,
    # so the eFuses' signal pins (11-17, same side) keep B.Cu free to escape
    ("PORT_DC1", ["B.Cu"], 1.0, [(7.14, 51.73), (5.6, 51.73)]),
    ("PORT_DC1", ["F.Cu"], 1.0, [(5.6, 51.3), (5.6, 59.0), (10.0, 62.3), "J3.1"]),
    ("PORT_AUX1", ["B.Cu"], 1.0, [(21.39, 51.73), (19.85, 51.73)]),
    ("PORT_AUX1", ["F.Cu"], 1.5, [(19.85, 51.3), (19.85, 58.5), (24.0, 60.8), "J3.5"]),
    ("PORT_AUX2", ["B.Cu"], 1.0, [(35.64, 51.73), (34.1, 51.73)]),
    ("PORT_AUX2", ["F.Cu"], 1.5, [(34.1, 51.3), (34.1, 58.5), (27.0, 60.8), "J3.6"]),
]
POWER_VIAS = [
    ("+24V_P", (58.73, 44.6)),
    ("+24V_P", (57.6, 45.5)),
    ("+24V_P", (31.05, 6.5)),
    ("+24V_P", (31.05, 11.2)),
    ("+24V_P", (31.05, 16.5)),
    ("+24V_P", (31.05, 21.0)),
    ("+24V_P", (31.05, 26.5)),
    ("VAUX1", (67.0, 23.6)),
    ("VAUX1", (68.3, 23.6)),
    ("VAUX1", (28.85, 51.73)),
    ("VAUX2", (45.5, 42.4)),
    ("VAUX2", (45.5, 43.6)),
    ("VAUX2", (43.1, 51.73)),
    ("+12V", (25.0, 40.4)),
    ("+12V", (14.6, 42.23)),
    ("+12V", (14.6, 51.73)),
    ("+53V", (21.8, 24.6)),
    ("+53V", (20.4, 24.6)),
    ("+53V", (28.85, 43.8)),
    ("+53V", (43.1, 42.23)),
    ("SW2_AUX1", (53.0, 8.6)),
    ("SW2_AUX1", (54.0, 8.6)),
    ("SW2_AUX1", (55.0, 8.6)),
    ("SW2_AUX2", (53.0, 29.1)),
    ("SW2_AUX2", (54.0, 29.1)),
    ("SW2_AUX2", (55.0, 29.1)),
    ("PORT_DC1", (5.6, 51.3)), ("PORT_DC1", (5.6, 52.2)),
    ("PORT_DC3", (17.85, 43.2)), ("PORT_DC4", (32.1, 43.2)), ("PORT_DC4", (32.1, 48.9)),     # vias in the clamp cathode pads
    ("PORT_AUX1", (19.85, 51.3)), ("PORT_AUX1", (19.85, 52.2)),
    ("PORT_AUX2", (34.1, 51.3)), ("PORT_AUX2", (34.1, 52.2)),
    ("GND", (59.375, 13.1), (0.6, 0.3)), ("GND", (56.9, 13.0), (0.6, 0.3)),
    ("GND", (59.375, 32.1), (0.6, 0.3)), ("GND", (56.4, 31.4), (0.45, 0.2)),
    ("GND", (30.2, 33.73), (0.5, 0.25)), ("GND", (33.6, 33.73), (0.5, 0.25)),   # 12 V Cout GND pads -> In1 (via in pad)
    ("GND", (30.2, 38.2), (0.5, 0.25)), ("GND", (33.6, 38.2), (0.5, 0.25)),
    # 0.45 / 0.2 mm vias in the TPS55288 centre bars SW2 (25) and VOUT (26); PGND (24) joins pin 9 on F.Cu
    ("SW2_AUX1", (59.5, 10.05), (0.45, 0.2)),
    ("VO_AUX1", (60.125, 10.05), (0.45, 0.2)),
    ("SW2_AUX1", (59.5, 10.95), (0.45, 0.2)),
    ("VO_AUX1", (60.125, 10.95), (0.45, 0.2)),
    ("SW2_AUX2", (59.5, 29.05), (0.45, 0.2)),
    ("VO_AUX2", (60.125, 29.05), (0.45, 0.2)),
    ("SW2_AUX2", (59.5, 29.95), (0.45, 0.2)),
    ("VO_AUX2", (60.125, 29.95), (0.45, 0.2)),
]
# keep auto-placed parts off the locked copper and vias (applies to both sides)
KEEPOUT = [
    (58.6, 12.4, 60.2, 13.9), (56.1, 12.2, 57.7, 13.8), (58.6, 31.4, 60.2, 32.9), (56.0, 31.0, 56.8, 31.8),
    (4.6, 57.8, 35.0, 61.8), (4.6, 50.5, 6.6, 58.0), (18.85, 50.5, 20.85, 58.0), (33.1, 50.5, 35.1, 58.0),
    (30.3, 3.6, 31.8, 33.0), (9.4, 32.0, 31.8, 33.0), (9.4, 32.0, 10.4, 37.4),
    (53.2, 9.4, 60.7, 11.6), (53.2, 28.4, 60.7, 30.6), (55.0, 59.6, 61.8, 63.2), (60.8, 53.7, 61.9, 57.2),
] + [(v[1][0] - 0.9, v[1][1] - 0.9, v[1][0] + 0.9, v[1][1] + 0.9) for v in POWER_VIAS if len(v) == 2 or v[2][0] >= 0.5]
NETCLASSES = {
    # 53.5 V nets: 0.6 mm to other copper for tracks/vias/zones (IPC-2221B B2, 51-100 V); pads relaxed in dc.kicad_dru
    "HV": dict(width=0.4, clearance=0.6, via=0.8, drill=0.4, nets=["+53V", "SW_B", "PORT_DC3", "PORT_DC4", "FB_B_TAP"]),
    "Power": dict(width=0.5, clearance=0.2, via=0.8, drill=0.4,
                  nets=["+24V_IN", "+24V_F", "+12V", "PORT_DC1", "PORT_DC2", "PORT_AUX*", "SW_12V", "RS_B"]),
    # these reach 0.25 mm pins (TPS55288 VIN/ISN/SW, LM5155 BIAS): narrow routing, the locked copper and pours carry current
    "Supply": dict(width=0.25, clearance=0.13, via=0.5, drill=0.25,
                   nets=["+24V_P", "+24V_DC", "+3V3", "GND", "VO_*", "VAUX*", "SW1_*", "SW2_*"]),
}
# finer default rules than pcbgen's 0.2 / 0.15 / 0.6 via (JLC 4-layer: 0.1 mm track/space, 0.45 / 0.2 mm via)
DEFAULT_CLASS = dict(width=0.15, clearance=0.13, via=0.5, drill=0.25)
ROUTE_PASSES = 140
ROUTE_ROUNDS = 2
ROUTE_TIMEOUT = 7200
ROUTE_THREADS = 0
EDGE_KEEPOUT = 0.8
STITCH = []
