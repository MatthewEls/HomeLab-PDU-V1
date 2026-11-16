"""IO board layout (19" 2U, lies flat on the shelf along the rear panel), 191 x 49 mm, 4 layers, 2 oz outer.

Board coordinates: x = world x + 105 (CAD IO_XZ x -105..86), y = world z + 147 (y = 0 is the rear edge, behind the
panel; y = 49 the front edge towards PWR / PD140). Top view, not mirrored.

    x   0 .. 22   kept clear (140 W USB-C extension behind panel slot 1 at x 13.4)
    x  22 .. 94   USB-C 2..5: XPM52C modules / PD30 card stand at x 30.7 / 48.0 / 65.3 / 82.6 (17.3 mm pitch,
                  CAD USBC_X0/USBC_PITCH); their two input pads at y 42; TPS16630 eFuse under each module
    x  94 .. 150  BUS_SW M4 terminals + TVS + bulk, port-1 feed (LM5069, Micro-Fit to PD140), USB-A stacks
                  (x 111.5 / 128 / 144.5 = world 6.5 / 23 / 39.5) with their switches, logic
    x 150 .. 191  5 V / 12 A buck, CTRL harness (J7, right end next to CTRL)

Run:  /usr/bin/python3 UPS/PCB/io/pcbgen_local.py UPS/PCB/io/io_layout.py [--no-route]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "io"
W, H = 191.0, 49.0
LAYERS = 4
X0 = 105.0                                    # world x -> board x
USBC = [-91.6 + i * 17.3 + X0 for i in range(5)]      # 13.4 (port 1, not on IO), 30.7, 48.0, 65.3, 82.6
USBA = [6.5 + X0, 23.0 + X0, 39.5 + X0]               # 111.5, 128.0, 144.5
PAD_Y = 42.0                                  # module input pads (far end of the 43.8 mm module)
FACE = 0.3                                    # connector front faces 0.3 mm inside the rear edge

FIXED = {
    # mounting (boards_2u._corner_holes: 4 mm from the corners)
    "H1": (4.0, 4.0, 0), "H2": (187.0, 4.0, 0), "H3": (4.0, 45.0, 0), "H4": (187.0, 45.0, 0),
    # front edge: BUS_SW +24 V terminal, Micro-Fit to PD140, BUS_SW GND terminal, bulk caps
    "J1": (99.0, 40.5, 0), "J3": (108.5, 40.0, 0), "J2": (123.5, 41.2, 0),
    "=470uF/35V#1": (136.0, 41.5, 0), "=470uF/35V#2": (136.0, 29.8, 0),
    "D1": (99.0, 27.0, 90), "D2": (124.5, 29.0, 0),
    # port 1 (140 W) feed: shunt (24 V on top) -> FET (drain left, source right) -> J3
    "=5mR 2W LR2512": (108.5, 30.0, 270), "Q1": (114.5, 31.0, 180),
    "U1": (114.5, 25.8, 0, "B"), "U2": (106.5, 26.3, 0, "B"), "D3": (114.5, 33.6, 0, "B"),   # LM5069, INA228, clamp
    # 5 V buck: input caps along the rear, HS (Q2) / LS (Q3) with the SW pads facing the inductor
    "=4.7uF/50V#1": (155.1, 4.0, 0), "=4.7uF/50V#2": (160.1, 4.0, 0), "=4.7uF/50V#3": (165.1, 4.0, 0),
    "=4.7uF/50V#4": (170.1, 4.0, 0),
    "Q2": (156.5, 11.0, 90), "Q3": (163.5, 11.0, 270), "L1": (163.0, 24.5, 270),
    "=3mR 2W LR2512": (172.5, 33.5, 270), "U7": (176.5, 11.0, 0), "TH1": (171.5, 16.0, 0),
    "=47uF/10V#1": (160.0, 42.5, 90), "=47uF/10V#2": (163.5, 42.5, 90), "=47uF/10V#3": (167.0, 42.5, 90),
    "=47uF/10V#4": (170.5, 42.5, 90),
    # CTRL harness at the right end (CTRL stands just beyond x 191)
    "J7": (182.5, 26.0, 90),
    # USB-A dual stacks at the rear edge (front face at y = FACE)
    "J4": (USBA[0], FACE + 12.55, 0), "J5": (USBA[1], FACE + 12.55, 0), "J6": (USBA[2], FACE + 12.55, 0),
    # per-port polymer caps on top, TPS2557 switches underneath in the B.Cu +5 V band (A1, A4 | A2, A5 | A3)
    "=150uF/6.3V polymer#1": (107.0, 21.5, 0), "=150uF/6.3V polymer#4": (116.2, 21.5, 0),
    "=150uF/6.3V polymer#2": (125.4, 21.5, 0), "=150uF/6.3V polymer#5": (134.6, 21.5, 0),
    "=150uF/6.3V polymer#3": (144.5, 21.5, 0),
    "U8": (107.0, 21.5, 0, "B"), "U14": (116.2, 21.5, 0, "B"), "U10": (125.4, 21.5, 0, "B"),
    "U16": (134.6, 21.5, 0, "B"), "U12": (144.5, 21.5, 0, "B"),
}
# USB-C ports 2..5: module pads (VIN on +x, GND on -x, 8.7 mm apart) + eFuse under the module + its output cap
for i, (u, tp) in enumerate(zip(("U3", "U4", "U5", "U6"), (1, 3, 5, 7))):
    cx = USBC[i + 1]
    FIXED[f"TP{tp}"] = (cx + 4.35, PAD_Y, 0)
    FIXED[f"TP{tp + 1}"] = (cx - 4.35, PAD_Y, 0)
    FIXED[u] = (cx + 1.5, 33.5, 270)          # IN pins on the top edge, OUT pins on the bottom edge
    FIXED[f"=10uF/50V#{i + 1}"] = (cx + 6.9, 37.0, 90)

KEEPOUT = [(0.0, 0.0, 22.0, H)]               # 140 W extension behind panel slot 1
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
ZONES = [("GND", "In1.Cu")]                   # solid GND plane; In2 stays a signal layer while routing
# (a +24V_IN / +5V_USB plane on In2 during routing left 92 nets unrouted: Freerouting would not cross the bands)

P24 = "+24V_IN"
ZONES_AFTER = [
    ("GND", "B.Cu"), ("GND", "F.Cu"),
    # BUS_SW 24 V: J1 -> TVS / bulk -> eFuse IN pins (top edge, y 30.6) -> LM5069 shunt -> buck HS drain
    (P24, "F.Cu", [(22.5, 23.5, 94.5, 31.9), (94.5, 23.5, 104.0, 47.5), (104.0, 23.5, 111.0, 27.6),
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
    # port-1 shunt -> FET drain (6.3 A)
    ("C1_SNS", "F.Cu", [(106.8, 31.4, 116.0, 34.2)], 4),
    # port-1 output: FET source -> Micro-Fit J3
    ("+24V_PD140", "F.Cu", [(105.0, 34.5, 114.5, 47.5), (114.5, 28.0, 119.5, 36.5)], 3),
]
for i, cx in enumerate(USBC[1:]):            # eFuse OUT -> module VIN pad
    ZONES_AFTER.append((f"+24V_C{i + 2}", "F.Cu", [(cx + 0.5, 35.3, cx + 8.6, 44.0)], 3))

STITCH = [(P24, (23.0, 24.0, 94.0, 29.5), 2.5), (P24, (95.0, 24.0, 103.5, 33.0), 2.0),
          (P24, (151.0, 1.2, 159.0, 8.5), 1.6),
          ("+5V_USB", (158.5, 39.5, 172.0, 45.0), 1.8), ("+24V_PD140", (105.5, 44.5, 114.0, 47.0), 1.8)]
STITCH_VIA = (0.8, 0.4)
VIA_CLEAR = 0.35

NETCLASSES = {    # 0.2 mm: the finest pins these nets reach are 0.5 mm-pitch VQFN/VSSOP pads; the pours carry the current
    "Power24": dict(width=0.2, clearance=0.15, via=0.8, drill=0.4, nets=["+24V*"]),
    "Power5": dict(width=0.2, clearance=0.15, via=0.8, drill=0.4, nets=["+5V_USB"]),
    # 2.4 A per USB-A port, TPS2557 OUT (0.65 mm pitch) -> polymer cap -> receptacle: 0.6 mm still clears the
    # neighbouring pins by 0.17 mm
    "VBUS": dict(width=0.6, clearance=0.15, via=0.8, drill=0.4, nets=["VBUS_*"]),
    "Switch": dict(width=0.2, clearance=0.15, via=0.8, drill=0.4, nets=["B_SW", "B_ISNS", "C1_SNS", "SW_3V3"]),
    "Supply": dict(width=0.2, clearance=0.15, via=0.6, drill=0.3, nets=["+3V3", "GND"]),
}
ROUTE_PASSES = 100
ROUTE_THREADS = 0            # optimiser off (lead's CTRL recipe): routes in minutes
ROUTE_TIMEOUT = 3600
ROUTE_ROUNDS = 3
EDGE_KEEPOUT = 0.8
# LM5148 VOUT (pin 21) and VCCX (pin 16) are both +5V_USB at the two ends of the right pin column, with PG, PFM, EN
# and ISNS+ between them: give each its own short stub to a via; the In2 +5V strip next to J7 joins them to the plane.
PREROUTE = [("+5V_USB", "F.Cu", 0.2, [(178.295, 9.75), (179.9, 9.75), (180.4, 9.25)]),
            ("+5V_USB", "F.Cu", 0.2, [(178.295, 12.25), (179.9, 12.25), (180.4, 12.75)]),
            # ISNS+ (pin 20, under VOUT) escapes under the +5V via to its own via; the router takes it from there
            ("B_ISNS", "F.Cu", 0.2, [(178.295, 10.25), (181.6, 10.25)])]
PREVIAS = [("+5V_USB", 180.4, 9.25, 0.6, 0.3), ("+5V_USB", 180.4, 12.75, 0.6, 0.3), ("B_ISNS", 181.6, 10.25, 0.45, 0.2)]
# In1 stays a clean GND plane: tools/pcbgen.py keeps every non-GND class off it (use_layer in the .dsn).
TRACK_KEEPOUTS = []          # (a rule-area keep-out acts as a via keep-out in Freerouting 1.9)

GND_SOLID = True             # GND pours connect pads solid: no thermal spokes to starve (reflow assembly)
