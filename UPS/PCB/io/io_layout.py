"""IO board layout (19" 2U, lies flat on the shelf along the rear panel), 191 x 49 mm, 4 layers, 2 oz outer.

Board coordinates: x = world x + 105 (CAD IO_XZ x -105..86), y = world z + 147 (y = 0 is the rear edge, behind the
panel; y = 49 the front edge towards PWR). Top view, not mirrored.

    x   0 .. 28   port 1 (100 W): USB-C receptacle at the rear edge (x 13.4 = world -91.6), TPS25751D next to it,
                  the TPS55288 stage below (the DC board's AUX1 placement and fan-out, rotated 90 deg), TPS16630 at
                  the +24V_IN band (x 25, y 33.5)
    x  22 .. 94   USB-C 2..5: XPM52C modules / PD30 card stand at x 30.7 / 48.0 / 65.3 / 82.6 (17.3 mm pitch,
                  CAD USBC_X0/USBC_PITCH); their two input pads at y 42; TPS16630 eFuse under each module
    x  94 .. 150  BUS_SW M4 terminals + TVS + bulk, USB-A stacks
                  (x 111.5 / 128 / 144.5 = world 6.5 / 23 / 39.5) with their switches, logic
    x 150 .. 191  5 V / 12 A buck, CTRL harness (J6, right end next to CTRL)

Run:  /usr/bin/python3 UPS/PCB/io/pcbgen_local.py UPS/PCB/io/io_layout.py [--no-route]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "io"
W, H = 191.0, 49.0
LAYERS = 4
X0 = 105.0                                    # world x -> board x
USBC = [-91.6 + i * 17.3 + X0 for i in range(5)]      # 13.4 (port 1, receptacle on IO), 30.7, 48.0, 65.3, 82.6
USBA = [6.5 + X0, 23.0 + X0, 39.5 + X0]               # 111.5, 128.0, 144.5
PAD_Y = 42.0                                  # module input pads (far end of the 43.8 mm module)
FACE = 0.3                                    # connector front faces 0.3 mm inside the rear edge

FIXED = {
    # mounting (boards_2u._corner_holes: 4 mm from the corners)
    "H1": (4.0, 4.0, 0), "H2": (187.0, 4.0, 0), "H3": (4.0, 45.0, 0), "H4": (187.0, 45.0, 0),
    # front edge: BUS_SW +24 V terminal, BUS_SW GND terminal, bulk caps
    "J1": (99.0, 40.5, 0), "J2": (123.5, 41.2, 0),
    "=470uF/35V#1": (136.0, 41.5, 0), "=470uF/35V#2": (136.0, 29.8, 0),
    "D1": (99.0, 27.0, 90), "D2": (124.5, 29.0, 0),
    # 5 V buck: input caps along the rear, HS (Q1) / LS (Q2) with the SW pads facing the inductor
    "=4.7uF/50V#1": (155.1, 4.0, 0), "=4.7uF/50V#2": (160.1, 4.0, 0), "=4.7uF/50V#3": (165.1, 4.0, 0),
    "=4.7uF/50V#4": (170.1, 4.0, 0),
    "Q1": (156.5, 11.0, 90), "Q2": (163.5, 11.0, 270), "L1": (163.0, 24.5, 270),
    "=3mR 2W LR2512": (172.5, 33.5, 270), "U5": (176.5, 11.0, 0), "TH1": (171.5, 16.0, 0),
    "=47uF/10V#1": (160.0, 42.5, 90), "=47uF/10V#2": (163.5, 42.5, 90), "=47uF/10V#3": (167.0, 42.5, 90),
    "=47uF/10V#4": (170.5, 42.5, 90),
    # CTRL harness at the right end (CTRL stands just beyond x 191)
    "J6": (182.5, 26.0, 90),
    # USB-A dual stacks at the rear edge (front face at y = FACE)
    "J3": (USBA[0], FACE + 12.55, 0), "J4": (USBA[1], FACE + 12.55, 0), "J5": (USBA[2], FACE + 12.55, 0),
    # per-port polymer caps on top, TPS2557 switches underneath in the B.Cu +5 V band (A1, A4 | A2, A5 | A3)
    "=150uF/6.3V polymer#1": (107.0, 21.5, 0), "=150uF/6.3V polymer#4": (116.2, 21.5, 0),
    "=150uF/6.3V polymer#2": (125.4, 21.5, 0), "=150uF/6.3V polymer#5": (134.6, 21.5, 0),
    "=150uF/6.3V polymer#3": (144.5, 21.5, 0),
    "U6": (107.0, 21.5, 0, "B"), "U12": (116.2, 21.5, 0, "B"), "U8": (125.4, 21.5, 0, "B"),
    "U14": (134.6, 21.5, 0, "B"), "U10": (144.5, 21.5, 0, "B"),
}
# USB-C ports 2..5: module pads (VIN on +x, GND on -x, 8.7 mm apart) + eFuse under the module + its output cap
for i, (u, tp) in enumerate(zip(("U1", "U2", "U3", "U4"), (1, 3, 5, 7))):
    cx = USBC[i + 1]
    FIXED[f"TP{tp}"] = (cx + 4.35, PAD_Y, 0)
    FIXED[f"TP{tp + 1}"] = (cx - 4.35, PAD_Y, 0)
    FIXED[u] = (cx + 1.5, 33.5, 270)          # IN pins on the top edge, OUT pins on the bottom edge
    FIXED[f"=10uF/50V#{i + 1}"] = (cx + 6.9, 37.0, 90)


# ---------------------------------------------------------------- port 1 (100 W), board x 0..28
# The TPS55288 stage is the DC board's AUX1 (dc_layout.py: placement, locked fan-out, pours), rotated +90 deg:
# IO (x, y) = (A + y_dc, B - x_dc), footprint rotation + 90. DC refs -> IO: U8 -> U21, Q2/Q3 -> Q5/Q6, L4 -> L3,
# C59..C62 -> C80..C83, C63 -> C84, C64..C67 -> C85..C88, C68 -> C89, C57/C58 -> C78/C79.
A1, B1 = 3.0, 76.0


def T(x, y):
    return (round(A1 + y, 3), round(B1 - x, 3))


def TF(x, y, rot, *side):
    return T(x, y) + ((rot + 90) % 360,) + side


USBC1_Y = 2.85                                # receptacle centre: mating face 0.8 mm beyond the rear edge
FIXED.update({
    "J7": (USBC[0], USBC1_Y, 180),            # USB-C 100 W, world x -91.6
    "U23": (25.8, 15.6, 90),                  # TPS25751D: PPHV (26.46, 12.7) / VBUS_IN (25.14, 12.7) face the shunt
    "R72": (24.0, 9.6, 0),                    # 10 mR: pad 1 C1_VO (21.04), pad 2 PPHV_C1 (26.96)
    "U20": (25.0, 33.5, 270),                 # TPS16630 port 1: IN pins in the +24V_IN band, OUT pins at y 36.4
    "U21": TF(59.5, 10.5, 0), "Q5": TF(38.2, 5.0, 90), "Q6": TF(38.2, 14.0, 90), "L3": TF(49.0, 7.5, 0),
    "C81": TF(33.0, 8.0, 90), "C82": TF(33.0, 13.0, 90), "C83": TF(33.0, 18.0, 90),
    "C80": (25.5, 46.6, 0),                   # (DC C59's spot is under the M3 hole H3 here)
    "C84": TF(56.0, 3.9, 0), "C78": TF(59.25, 6.7, 90), "C89": TF(62.45, 11.4, 90, "B"),
    "C87": TF(64.6, 10.5, 90),
    "C85": (17.6, 16.5, 270), "C88": (20.8, 16.5, 270),   # pad 1 (C1_VO) on top, towards the shunt "C86": TF(54.5, 15.2, 0),
    "C94": (21.0, 22.0, 180, "B"),
    "R85": (29.15, 14.3, 90),
    "C93": (26.0, 20.0, 0),                   # LDO_1V5 cap straight under pin 4                  # I2Cc_IRQ pull-up right at pin 18 (the router could not reach it from the back)              # PP5V bulk 150 uF (back), fed by the +5V_USB B.Cu run along y 22
})
NEAR_P1 = {"C79": T(60.8, 6.4), "C102": "U23", "C103": "U23"}
P1_VIAS = [  # DC AUX1 POWER_VIAS, transplanted
    ("C1_SW2", T(53.0, 8.6)), ("C1_SW2", T(54.0, 8.6)), ("C1_SW2", T(55.0, 8.6)),
    ("GND", T(59.375, 13.1), (0.6, 0.3)), ("GND", T(56.9, 13.0), (0.6, 0.3)),
    ("C1_SW2", T(59.5, 10.05), (0.45, 0.2)), ("C1_VO", T(60.125, 10.05), (0.45, 0.2)),
    ("C1_SW2", T(59.5, 10.95), (0.45, 0.2)), ("C1_VO", T(60.125, 10.95), (0.45, 0.2)),
    # VBUS: USB-C VBUS pads and the TPS25751 VBUS_IN pad down to the In2 / B.Cu VBUS pours (5 A, 1 A per via)
    ("VBUS_C1", (10.95, 8.35), (0.6, 0.3)), ("VBUS_C1", (15.85, 8.35), (0.6, 0.3)),
    ("VBUS_C1", (23.4, 9.0)), ("VBUS_C1", (24.6, 9.0)), ("VBUS_C1", (23.4, 10.3)), ("VBUS_C1", (24.6, 10.3)),
    # +5V_USB: B.Cu run -> PP5V
    ("+5V_USB", (22.9, 16.6), (0.6, 0.3)),
]
POWER_VIAS = P1_VIAS
POWER_TRACKS = [  # DC AUX1 POWER_TRACKS, transplanted (SW1, SW2, HG, BT1, GND fan-out)
    ("C1_SW1", ["F.Cu"], 2.5, [T(37.56, 7.9), T(37.56, 11.0)]),
    ("C1_SW1", ["F.Cu"], 2.5, [T(40.0, 12.95), T(44.25, 10.0), "L3.1"]),
    ("C1_SW2", ["B.Cu"], 0.45, [T(59.5, 10.95), T(59.5, 10.05)]), ("C1_SW2", ["B.Cu"], 0.45, [T(59.5, 10.5), T(58.6, 10.5)]),
    ("C1_SW2", ["B.Cu"], 1.5, [T(58.6, 10.5), T(55.0, 10.5), T(54.0, 8.6)]),
    ("C1_HG", ["F.Cu"], 0.25, ["Q5.4", T(41.2, 7.0), T(41.2, 4.8), T(56.6, 4.8), T(56.6, 9.5), "U21.2"]),
    ("C1_BT1", ["F.Cu"], 0.15, [T(59.25, 8.89), T(59.25, 7.18)]),
    ("GND", ["F.Cu"], 0.25, [T(58.875, 10.3), T(58.875, 12.14), T(59.375, 12.14), T(59.375, 13.1)]),
    ("GND", ["F.Cu"], 0.25, [T(57.65, 12.0), T(56.9, 13.0)]),
    # 5 A path: VOUT caps -> shunt pad 1; shunt pad 2 -> TPS25751 PPHV; VBUS_IN -> the four VBUS vias
    ("C1_VO", ["F.Cu"], 1.5, ["C85.1", "C88.1", (21.04, 13.0), "R72.1"]),
    ("PPHV_C1", ["F.Cu"], 1.5, ["R72.2", (26.96, 11.0)]), ("PPHV_C1", ["F.Cu"], 1.0, [(26.96, 11.0), (26.46, 11.8), (26.46, 12.45)]),
    ("VBUS_C1", ["F.Cu"], 0.8, ["U23.23", (25.0, 11.4), (24.6, 10.3), (23.4, 10.3), (23.4, 9.0), (24.6, 9.0)]),
    # short locked stubs the router missed at the TPS25751D's 0.4 mm pitch
    ("PD_CIRQ", ["F.Cu"], 0.15, ["U23.18", (28.4, 13.6), "R85.2"]),
    ("PD_1V5", ["F.Cu"], 0.15, ["U23.4", (26.0, 19.3), "C93.1"]),
    # VBUS stubs: receptacle VBUS pads -> vias
    ("VBUS_C1", ["F.Cu"], 0.6, [(10.95, 6.9), (10.95, 8.35)]), ("VBUS_C1", ["F.Cu"], 0.6, [(15.85, 6.9), (15.85, 8.35)]),
    # +5V_USB for PP5V (3 A): B.Cu run from the TPS2557 +5 V band (x 104) along y 22 to C94 (+) and the PP5V via
    ("+5V_USB", ["B.Cu"], 2.0, [(103.4, 22.0), "C94.1"]),
    ("+5V_USB", ["B.Cu"], 1.2, ["C94.1", (24.12, 20.1), (22.9, 18.9), (22.9, 16.6)]),
    ("+5V_USB", ["F.Cu"], 0.5, [(22.9, 16.6), "U23.34"]),
]
P1_KEEP = [(v[1][0] - 0.9, v[1][1] - 0.9, v[1][0] + 0.9, v[1][1] + 0.9) for v in P1_VIAS]
P1_KEEP += [T(58.6, 12.4) + T(60.2, 13.9), T(56.1, 12.2) + T(57.7, 13.8), T(53.2, 9.4) + T(60.7, 11.6)]
P1_KEEP = [(min(a, c), min(b, d), max(a, c), max(b, d)) for (a, b, c, d) in P1_KEEP]
P1_KEEP += [(5.5, 20.5, 8.0, 38.0)]           # HS gate run under the inductor
KEEPOUT_B = [(21.5, 20.6, 105.0, 23.4), (21.8, 15.8, 24.2, 21.0),  # +5V_USB B.Cu run
             (9.6, 7.7, 25.6, 10.4)]                                 # B.Cu VBUS strip
TRACK_KEEPOUTS = [("In2.Cu", (9.6, 7.7, 25.6, 12.2)),                # In2 VBUS pour stays whole
                  ("B.Cu", (9.6, 7.7, 25.6, 10.4))]                  # and a B.Cu strip under it
KEEPOUT = list(P1_KEEP)
KEEPOUT += [(178.6, 7.5, 184.0, 14.5)]        # LM5148 right pin column fan-out (pre-routed stubs and vias)
for cx in USBC[1:]:                           # module input pads: leave the soldered legs room
    KEEPOUT += [(cx - 6.0, PAD_Y - 1.8, cx - 2.7, PAD_Y + 1.8)]
    KEEPOUT += [(cx - 1.3, 0.0, cx + 1.3, 31.0)]  # nothing under the module PCB edge itself (3.9 mm above the board)
SPACING = 0.5
BACK_OK = True                                # board on 5 mm standoffs: small passives may go underneath

# power-only decoupling caps get no signal-net anchor in the placer; pull each one to the IC or connector it was
# drawn next to in io_design.py (the last non-passive part before it that shares one of its nets)
def _near():
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(HERE.parent / "tools"))
    import io_design
    d = io_design.build()
    near, last = {}, []
    for p in d.parts:
        if not p.footprint:
            continue
        nets = set(p.nets.values())
        if p.ref[0] in "RC" and not p.ref.startswith("CP"):
            if all(n == "GND" or n.startswith("+") for n in nets):
                for q in reversed(last):
                    if nets & q[1] - {"GND"}:
                        near[p.ref] = q[0]
                        break
        else:
            last.append((p.ref, nets))
    return near


NEAR = _near()
NEAR.update(NEAR_P1)
ZONES = [("GND", "In1.Cu")]                   # solid GND plane; In2 stays a signal layer while routing
# (a +24V_IN / +5V_USB plane on In2 during routing left 92 nets unrouted: Freerouting would not cross the bands)

P24 = "+24V_IN"
ZONES_AFTER = [
    ("GND", "B.Cu"), ("GND", "F.Cu"),
    # BUS_SW 24 V: J1 -> TVS / bulk -> eFuse IN pins (top edge, y 30.6, port 1 at x 25) -> buck HS drain
    (P24, "F.Cu", [(21.6, 23.5, 94.5, 31.9), (94.5, 23.5, 104.0, 47.5), (104.0, 23.5, 111.0, 27.6),
                   (150.5, 0.6, 159.6, 9.0)], 2),
    (P24, "B.Cu", [(22.5, 23.5, 144.5, 30.0), (94.5, 23.5, 104.0, 47.5)], 2),
    (P24, "In2.Cu", [(22.5, 23.5, 160.0, 30.0), (94.5, 23.5, 104.0, 47.5), (150.5, 0.6, 160.0, 30.0)], 2),
    # 5 V / 12 A: shunt output -> output caps -> B.Cu / In2 band to the TPS2557 IN pins (B.Cu, y 21.5)
    ("+5V_USB", "F.Cu", [(158.0, 38.8, 175.0, 45.5), (170.0, 36.0, 175.0, 38.8)], 2),
    ("+5V_USB", "B.Cu", [(103.0, 17.5, 151.0, 23.0), (145.0, 17.5, 151.0, 46.0), (151.0, 31.0, 182.0, 46.0)], 3),
    ("+5V_USB", "In2.Cu", [(105.0, 31.0, 182.0, 46.0), (179.3, 7.0, 183.5, 31.0)], 3),
    # inductor -> current-sense shunt (12 A)
    ("B_ISNS", "F.Cu", [(160.5, 28.0, 174.5, 32.0)], 3),
    # buck switch node (HS source / LS drain -> inductor)
    ("B_SW", "F.Cu", [(153.6, 13.0, 166.4, 19.6)], 3),
    # port 1 (100 W): eFuse OUT -> Cin row -> HS drain (5 A at 24 V)
    ("+24V_C1", "F.Cu", [(24.0, 35.4, 28.6, 41.0), (4.4, 41.6, 28.6, 48.2), (4.4, 35.0, 5.6, 41.6)], 3),
    ("+24V_C1", "B.Cu", [(9.0, 41.6, 28.6, 48.2), (24.0, 35.4, 28.6, 41.6)], 3),
    # TPS55288 VOUT -> caps -> shunt pad 1 (DC VO_AUX1 pours, transplanted; the third one runs on to the shunt)
    ("C1_VO", "F.Cu", [T(59.9, 9.6) + T(66.2, 13.3)], 2), ("C1_VO", "F.Cu", [(16.3, 14.0, 22.3, 19.1)], 3),
    ("C1_VO", "F.Cu", [(16.3, 8.4, 21.75, 14.0)], 4),
    # shunt pad 2 -> TPS25751 PPHV; TPS25751 VBUS_IN -> vias -> In2 / B.Cu -> receptacle VBUS pads
    ("PPHV_C1", "F.Cu", [(26.1, 8.0, 28.6, 12.45)], 4),
    ("VBUS_C1", "F.Cu", [(22.4, 8.2, 25.45, 12.45)], 4),
    ("VBUS_C1", "In2.Cu", [(9.6, 7.7, 25.6, 12.2)], 4), ("VBUS_C1", "B.Cu", [(9.6, 7.7, 25.6, 12.2)], 4),
]
for i, cx in enumerate(USBC[1:]):            # eFuse OUT -> module VIN pad
    ZONES_AFTER.append((f"+24V_C{i + 2}", "F.Cu", [(cx + 0.5, 35.3, cx + 8.6, 44.0)], 3))

STITCH = [(P24, (23.0, 24.0, 94.0, 29.5), 2.5), (P24, (95.0, 24.0, 103.5, 33.0), 2.0),
          (P24, (151.0, 1.2, 159.0, 8.5), 1.6),
          ("+5V_USB", (158.5, 39.5, 172.0, 45.0), 1.8), ("+24V_C1", (10.0, 46.6, 22.0, 47.6), 2.0)]
STITCH_VIA = (0.8, 0.4)
VIA_CLEAR = 0.35

NETCLASSES = {    # 0.2 mm: the finest pins these nets reach are 0.5 mm-pitch VQFN/VSSOP pads; the pours carry the current
    "Power24": dict(width=0.2, clearance=0.15, via=0.8, drill=0.4, nets=["+24V*"]),
    "Power5": dict(width=0.2, clearance=0.15, via=0.8, drill=0.4, nets=["+5V_USB"]),
    # 2.4 A per USB-A port, TPS2557 OUT (0.65 mm pitch) -> polymer cap -> receptacle: 0.6 mm still clears the
    # neighbouring pins by 0.17 mm
    "VBUS": dict(width=0.6, clearance=0.15, via=0.8, drill=0.4, nets=["VBUS_*"]),
    "Switch": dict(width=0.2, clearance=0.15, via=0.8, drill=0.4, nets=["B_SW", "B_ISNS", "SW_3V3", "C1_SW1", "C1_SW2",
                                                                      "C1_VO", "PPHV_C1", "VBUS_C1"]),
    # TPS55288 small-signal pins (0.25 mm pads at 0.5 mm pitch): the DC board's finer rules for these nets
    "C1sig": dict(width=0.15, clearance=0.13, via=0.6, drill=0.3,
                  nets=["C1_CDC", "C1_FSW", "C1_FB", "C1_MODE", "C1_ILIMB", "C1_COMP", "C1_CC", "C1_EN", "C1_VCC",
                        "C1_BT2", "C1_LG",
                        # TPS25751D 0.4 mm-pitch pins
                        "PD_1V5", "PD_3V3", "PD_CIRQ", "PD_CSCL", "PD_CSDA", "PD_ADC1", "C1_CC1", "C1_CC2",
                        "C1_DP", "C1_DM", "SRC_9V", "SRC_15V", "SRC_20V", "C1_DRAIN"]),
    "Supply": dict(width=0.2, clearance=0.15, via=0.6, drill=0.3, nets=["+3V3", "GND"]),
}
ROUTE_PASSES = 100
ROUTE_THREADS = 0            # optimiser off (lead's CTRL recipe): routes in minutes
ROUTE_TIMEOUT = 3600
ROUTE_ROUNDS = 2            # a third round on a near-finished board hangs Freerouting to its timeout
EDGE_KEEPOUT = 0.8
# LM5148 VOUT (pin 21) and VCCX (pin 16) are both +5V_USB at the two ends of the right pin column, with PG, PFM, EN
# and ISNS+ between them: give each its own short stub to a via; the In2 +5V strip next to J6 joins them to the plane.
PREROUTE = [("+5V_USB", "F.Cu", 0.2, [(178.295, 9.75), (179.9, 9.75), (180.4, 9.25)]),
            ("+5V_USB", "F.Cu", 0.2, [(178.295, 12.25), (179.9, 12.25), (180.4, 12.75)]),
            # ISNS+ (pin 20, under VOUT) escapes under the +5V via to its own via; the router takes it from there
            ("B_ISNS", "F.Cu", 0.2, [(178.295, 10.25), (181.6, 10.25)])]
PREVIAS = [("+5V_USB", 180.4, 9.25, 0.6, 0.3), ("+5V_USB", 180.4, 12.75, 0.6, 0.3), ("B_ISNS", 181.6, 10.25, 0.45, 0.2)]
# In1 stays a clean GND plane: tools/pcbgen.py keeps every non-GND class off it (use_layer in the .dsn).
TRACK_KEEPOUTS = []          # (a rule-area keep-out acts as a via keep-out in Freerouting 1.9)

GND_SOLID = True             # GND pours connect pads solid: no thermal spokes to starve (reflow assembly)
