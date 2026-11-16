"""SPDU layout on his exact board (90 x 130, outline in pcbgen_local.py). pcbgen frame: X = x_his - 51.8,
Y = -y_his - 38.3 (his KiCad position / IPC netlist coordinates). Y = 0 is the front edge (J1, J2, fans),
Y = 130 the rear / PD-module edge. Kept at his exact positions: J1, J2, J17, J18, J20, J3..J12, H1..H4, F1, D6,
the input bulk caps and every per-channel TVS / bulk / 1 uF / 100 nF (his D1-D5, C5-C19).

Power copper (2 oz outer): J1 -> F1 -> a +24V pour down the left side -> a +24V bus across the board above the
eFuses (F.Cu + B.Cu), with a finger into each eFuse's IN/P_IN pins; CHn_OUT pours run straight down from each
eFuse's OUT pins to the module pad. Stitched with 0.4 mm vias (pcbgen_local.py).

Run:  /usr/bin/python3 UPS/PCB/spdu/pcbgen_local.py UPS/PCB/spdu/spdu_layout.py [--no-route]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tools"))
import spdu_design  # noqa: E402

_d = spdu_design.build()


def refs(value=None, net=None, prefix=None):
    """Refs (in schematic order) of parts with this value (prefix match) touching this net."""
    out = []
    for p in _d.parts:
        if value and not p.value.startswith(value):
            continue
        if net and net not in p.nets.values():
            continue
        if prefix and not p.ref.startswith(prefix):
            continue
        out.append(p.ref)
    return out


def one(**kw):
    r = refs(**kw)
    assert len(r) == 1, (kw, r)
    return r[0]


NAME = "spdu"
W, H = 90.0, 130.0
LAYERS = 4          # 2 oz outer / 1 oz inner: In1 solid GND, In2 signals (the 24 V pours take most of F/B mid-board)
CY = 73.5           # eFuse row centre (his F2..F6 sat at Y 75.6..78.6)
CX = [10.0 + 17 * i for i in range(5)]    # eFuse centres: OUT pins line up over his TVS/bulk/module pad column

FIXED = {
    # ---- his connectors and holes (exact)
    "J1": (4.6, 15.5, 0), "J2": (76.9325, 15.5, 0),
    "J17": (36.4, 3.67, 0), "J18": (48.52, 3.67, 0),
    "J20": (3.65, 63.2, 90),
    "H1": (64.9257, 9.0761, 0), "H2": (64.9257, 61.0800, 0), "H3": (25.0756, 9.0761, 0), "H4": (25.0756, 61.0800, 0),
    # ---- his input parts
    "F1": (4.825, 28.85, 270),
    one(value="SMCJ26A"): (16.99, 28.86, 0),
    refs(value="330uF/50V", net="+24V")[0]: (13.75, 39.55, 0),
    refs(value="330uF/50V", net="+24V")[1]: (13.76, 52.05, 0),
    refs(value="1uF/50V", net="+24V")[0]: (15.6, 59.4, 0),    # his C3: +24V pad in the pour, GND pad outside
    one(value="4.7k"): (40.0, 61.6, 90),                        # his R1 bleeder: +24V pad in the bus pour
    # ---- logic supply (top middle, between his fan headers and the eFuse row)
    one(value="1A 63V"): (35.0, 61.6, 90),       # +24V pad in the bus pour
    one(value="LMR16006XDDCR"): (36.5, 15.5, 0),
    one(value="B340A (catch)"): (36.5, 20.5, 180),
    one(value="47uH 1.2A"): (43.5, 16.0, 0),
    one(value="TPS563201DDCR"): (51.0, 15.5, 0),
    one(value="2.2uH 2.95A"): (56.0, 16.0, 0),
    one(value="100nF", net="BST_3V3"): (51.0, 12.7, 180),     # bootstrap cap right over VBST (pin 6) / SW
    # ---- MCU and its connectors
    one(value="ESP32-S3-MINI-1U-N4R2"): (45.0, 38.0, 0),
    "J31": (24.5, 19.5, 0),          # FRONT (LEDs + USB), below H3
    "J30": (69.0, 22.0, 0),          # CTRL RS-485, below H1
    one(value="SP3485EN-L/TR"): (69.0, 30.0, 0),
    # board NTC between channel 3 and 4 (hottest spot: eFuse row)
    one(value="10k B3950 (CMFB103F3950FANT)"): (52.0, 82.0, 90),
}
EP_VIAS = []
for i, cx in enumerate(CX):
    n = f"CH{i + 1}"
    u = one(value="TPS16630PWPR", net=f"{n}_OUT")
    EP_VIAS.append(u)
    FIXED[u] = (cx, CY, 270)                                          # IN/P_IN on top, OUT bottom-right
    dx = 17 * i
    FIXED[one(value="SMBJ26A", net=f"{n}_OUT")] = (9.22 + dx, 81.6, 180)
    FIXED[one(value="330uF/50V", net=f"{n}_OUT")] = (8.12 + dx, 91.7, 180)
    FIXED[one(value="1uF/50V", net=f"{n}_OUT")] = (9.22 + dx, 99.81, 180)
    FIXED[one(value="100nF/50V", net=f"{n}_OUT")] = (9.80 + dx, 103.39, 180)
    FIXED[f"J{i + 3}"] = (12.0 + dx, 107.4, 0)
    FIXED[f"J{i + 8}"] = (3.3 + dx, 107.4, 0)
    # input decoupling right of the IN finger
    FIXED[refs(value="1uF/50V", net="+24V")[1 + i]] = (cx + 5.0, 68.15, 270)     # +24V pad inside the bus pour
    FIXED[refs(value="100nF/50V", net="+24V")[i]] = (cx + 6.9, 67.95, 270)

NEAR = {}
for i, cx in enumerate(CX):
    n = f"CH{i + 1}"
    for net in (f"{n}_ILIM", f"{n}_IMON", f"{n}_DVDT", f"{n}_EN", f"{n}_FLT"):
        for r in refs(net=net):
            if r not in FIXED and not r.startswith("U"):
                NEAR[r] = (cx - 7.0, CY + 1.0)

KEEPOUT = [(0.0, 104.6, 90.0, 130.0),          # PD modules stand here (rear edge)
           (0.0, 28.4, 16.0, 64.6),            # +24V pour down the left side
           (0.0, 61.6, 90.0, 67.8)]            # +24V bus
for cx in CX:
    KEEPOUT += [(cx - 0.8, 67.8, cx + 3.8, 69.6),      # IN finger
                (cx - 9.5, 67.8, cx - 0.8, 70.6),      # escape room (vias) for UVLO/OVP/GND/dVdT on the top row
                (cx - 4.0, 77.0, cx + 0.1, 79.4),      # escape room for ILIM/SHDN/IMON/FLT on the bottom row
                (cx + 0.1, 77.4, cx + 3.8, 104.6)]     # CHn_OUT strip

# +24V copper: F.Cu = left pour + bus + fingers; B.Cu = left pour + deeper bus. CHn_OUT: strip on F.Cu and B.Cu.
P24 = []
for ly in ("F.Cu", "B.Cu"):
    P24 += [("+24V_IN", ly, (0.3, 18.6, 16.6, 27.8), 3),
            ("+24V", ly, (0.3, 29.6, 15.6, 67.4), 3),   # stops short of the C1/C2 GND pads
            ("+24V", ly, (0.3, 62.0, 89.7, 67.4), 4)]   # F + B: 5.4 mm each (2.8 mm past H2/H4)      # same-net overlaps need
    # distinct priorities (DRC zones_intersect); all power zones connect pads solid (pcbgen_local.py)
for i, cx in enumerate(CX):
    P24 += [("+24V", "F.Cu", (cx - 0.65, 67.0, cx + 3.6, 71.5), 5),
            (f"CH{i + 1}_OUT", "F.Cu", (cx + 1.3, 75.2, cx + 3.6, 78.4), 4),
            (f"CH{i + 1}_OUT", "F.Cu", (cx + 0.3, 78.4, cx + 3.6, 108.8), 3),
            (f"CH{i + 1}_OUT", "B.Cu", (cx + 0.3, 78.4, cx + 3.6, 108.8), 3)]

ZONES = [("GND", "In1.Cu")]
POWER = P24          # pcbgen_local.py: routing keepouts while Freerouting runs (Power class not routed: -inc Power),
                     # then real pours (solid pad connection) + stitching vias before the fill
ZONES_AFTER = [("GND", "B.Cu"), ("GND", "F.Cu")]
STITCH = [("+24V", (1.5, 31.0, 14.5, 66.0), 2.5), ("+24V", (23.0, 63.0, 89.0, 66.6), 1.8),
          ("+24V_IN", (1.0, 22.5, 15.5, 25.5), 2.0)] + \
         [(f"CH{i + 1}_OUT", (cx + 1.0, 84.0, cx + 3.0, 104.0), 2.0) for i, cx in enumerate(CX)]

NETCLASSES = {
    "Power": dict(width=0.4, clearance=0.2, via=0.8, drill=0.4, nets=["+24V", "+24V_IN", "CH?_OUT"]),   # pours only
    "Logic12": dict(width=0.4, clearance=0.2, via=0.8, drill=0.4, nets=["+24V_LOGIC", "+12V", "SW_*", "FAN?_LS"]),
    "Supply": dict(width=0.25, clearance=0.15, via=0.6, drill=0.3, nets=["+3V3", "GND"]),
}
ROUTE_PASSES = 100
NO_ROUTE_CLASSES = ["Power"]    # +24V / +24V_IN / CHn_OUT are pours only
ROUTE_TIMEOUT = 3600
SPACING = 0.5
BACK_OK = False
