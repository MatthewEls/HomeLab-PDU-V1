"""BANK board layout (54 x 100 mm, 4 layers, 2 oz outer). Origin top-left, x across the 54 mm width,
y along the 100 mm length. The board lies flat on four 5 mm standoffs (boards_2u.py), so small passives
may go on the back.

Floor plan:
  y  0-8    pre-charge path (Q8, 2 x 200R, D11) between the top M3 holes
  y  8-23   four M4 terminals in one row on the pack/bus edge: PACK+ | PACK- | BUS- | BUS+
  y 23-51   32 A stage, a U-shaped loop under the terminals:
              PACK+ -> F1 (vertical) -> BAT_F -> Q2/Q3 DSG -> DSG_P -> Q5/Q6 ideal diode -> BUS_P -> BUS+
            the 1 mOhm shunt R1 sits between PACK- and BUS- right under the terminals (return loop)
  y 51-63   5 A charge row: BAT_F -> Q4 -> U5 TPS16630 -> Q9 -> BUS_P, LM5050s beside their FETs
  y 63-100  logic: XH-7 cell taps on the left edge with the BQ76942 beside them (taps and SRP/SRN stay out
            of the power area), 12 V / 3.3 V supply in the middle, ESP32-S3-MINI-1U right, fans along
            the far edge and the right edge, CAN GH connectors mid-board, front GH on the far edge.
Power copper: wide locked tracks drawn before routing (POWER_TRACKS, see pcbgen_local.py), via fields
(STITCH), then pours on F.Cu + B.Cu with priority 2 (ZONES_AFTER). In1 = solid GND, In2 = signals.
"""
NAME = "bank"
W, H = 54.0, 100.0
LAYERS = 4

TY = 15.0                      # terminal row centre (clears the M3 holes at y = 4)
Q_DSG = [(16.0, 39.0), (16.0, 47.0)]          # rot 180: drain tab left (BAT_F), sources right, gate top-right
Q_ID = [(29.0, 40.27), (29.0, 48.27)]         # rot 0: sources left (aligned with the DSG sources), drain right
FIXED = {
    # mounting holes, 4 mm from the corners (boards_2u.py _corner_holes)
    "=M3#1": (4.0, 4.0, 0), "=M3#2": (50.0, 4.0, 0), "=M3#3": (4.0, 96.0, 0), "=M3#4": (50.0, 96.0, 0),
    # terminals
    "=PACK+": (7.5, TY, 0), "=PACK-": (20.5, TY, 0), "=BUS-": (33.5, TY, 0), "=BUS+": (46.5, TY, 0),
    # fuse under PACK+ (pad 1 up), shunt between PACK- and BUS-
    "F1": (7.5, 31.0, 270),
    "R1": (27.0, 27.5, 0),
    # 32 A FETs
    "=BSC010N04LS (DSG)#1": (*Q_DSG[0], 180), "=BSC010N04LS (DSG)#2": (*Q_DSG[1], 180),
    "=BSC010N04LS (ideal diode)#1": (*Q_ID[0], 0), "=BSC010N04LS (ideal diode)#2": (*Q_ID[1], 0),
    "TH1": (15.5, 43.0, 0),                      # FET hot-spot NTC between the DSG drains
    # TVS on BAT_F and BUS_P (cathode up, at the end of each pour)
    "D1": (4.0, 54.5, 270), "D7": (39.0, 54.5, 270),
    # pre-charge strip
    "=SI2319A": (10.5, 4.5, 90), "=200R 1W#1": (18.0, 4.0, 0), "=200R 1W#2": (27.0, 4.0, 0),
    "D11": (36.0, 4.0, 0),
    # charge row
    "=BSC010N04LS (CHG)": (10.0, 56.5, 270), "=TPS16630PWPR": (20.8, 58.3, 270),
    "=BSC010N04LS (charge block)": (31.5, 57.0, 270),
    # BMS
    "=CELLS (XH-7)": (3.7, 88.0, 90),
    "U1": (18.0, 81.0, 0),
    "=NTC PACK1": (38.5, 25.0, 0), "=NTC PACK2": (38.5, 31.0, 0),
    # supply
    "=LMR16006XDDCR": (26.5, 74.5, 0), "=47uH 1.2A": (32.5, 75.0, 0), "=B340A (catch)": (32.5, 80.5, 0),
    "=TPS563201DDCR": (27.0, 85.5, 0), "=2.2uH 2.95A": (33.0, 85.5, 0),
    # MCU
    "U8": (44.5, 82.5, 0),
    "=NTC PACK3/AIR": (4.5, 63.5, 0),
    "=DEBUG (DNP)": (40.5, 64.0, 0, "B"),
    "SW1": (40.5, 80.0, 0, "B"), "SW2": (48.5, 80.0, 0, "B"),       # reset/boot on the back, under the ESP side
    # connectors
    "=CAN IN": (16.5, 67.5, 0), "=CAN OUT": (30.0, 67.5, 0),
    "=FRONT (btn + LEDs)": (38.0, 94.0, 0),
    "=FAN1": (9.5, 92.3, 0), "=FAN2": (21.0, 92.3, 0), "=FAN3": (49.5, 52.5, 270), "=FAN4": (49.5, 64.0, 270),
}
NEAR = {"R66": (40.5, 94.5),       # TERM_N pull-up next to Q12/Q13 (was pulled to the board edge)
        # U5 at 270 deg: pins 11-20 (OUT, ILIM, SHDN, IMON, FLT) face the logic area below, pins 1-10 face up
        # BAT_F bulk caps (C1/C2 4.7uF, C3 100nF) beside the BAT_F pour, not on the back under U5
        "C1": (2.5, 59.0), "C2": (2.5, 61.0), "C3": (13.0, 33.5),
        "=115k": (26.0, 55.5), "=178k": (26.0, 58.0), "=3.57k": (26.0, 60.5), "=15k": (26.0, 62.5)}
# keep auto-placed parts out of the power copper corridors (both sides)
KEEPOUT = [
    (3.0, 8.0, 12.0, 30.0),        # PACK+ neck (back side under F1 too)
    (3.0, 30.0, 17.6, 52.5),       # BAT_F + DSG drains
    (8.0, 49.0, 12.5, 54.0),       # BAT_F branch to Q4 sources
    (29.5, 49.0, 34.5, 55.0),      # BUS_P branch to Q9 sources
    (37.0, 49.0, 41.0, 53.5),      # BUS_P branch to the D7 TVS
    (18.2, 36.0, 26.8, 51.0),      # DSG_P
    (27.6, 35.5, 52.0, 51.0),      # BUS_P under the ideal diodes
    (41.0, 21.0, 52.0, 35.5),      # BUS_P up to BUS+
    (17.0, 21.0, 34.5, 30.0),      # VSS / GND return + shunt
]
SPACING = 0.5
EDGE_KEEPOUT = 0.8
BACK_OK = True                 # flat board on 5 mm standoffs: parts <= 2.5 mm tall may go on the back
SMALL_REFS = r"(R|C|D|Q|U|NT|TH|F)\d"   # small passives AND small actives (SOT-23/-5/-6, SOD, 1812) may go back
SMALL_AREA = 16.0                         # mm^2 footprint area limit for "small"
BACK_IF_FARTHER = 4.0
ROUTE_PASSES = 60
ROUTE_THREADS = 0          # Freerouting 1.9: -mt 0 = no post-route optimiser (it ran out of heap / time on BANK)
ROUTE_TIMEOUT = 3600
ROUTE_OIT = 2.0          # stop the optimiser when a pass gains < 2 %
REPAIR_TRIES = 0          # the DRC-driven rip-up deleted vias the router then did not restore; off

# ------------------------------------------------------------------ power copper (pcbgen_local.py)
# (net, layers, width_mm, [points: (x, y), "REF.PAD" or "REF.PAD@dx,dy"])
OUT = ("F.Cu", "B.Cu")
POWER_TRACKS = [
    ("PACK_POS", OUT, 6.0, [(7.5, 20.0), "F1.1"]),
    ("BAT_F", OUT, 6.0, ["F1.2", (7.5, 49.0)]),
    ("BAT_F", OUT, 4.4, [(7.5, 39.0), "Q2.5"]),
    ("BAT_F", OUT, 4.4, [(7.5, 47.0), "Q3.5"]),
    ("BAT_F", OUT, 2.6, [(10.24, 49.0), "Q4.2"]),
    ("BAT_F", OUT, 1.5, [(5.0, 49.0), "D1.1"]),
    ("DSG_P", OUT, 2.6, ["Q2.2", "Q5.2"]),
    ("DSG_P", OUT, 2.6, ["Q3.2", "Q6.2"]),
    ("BUS_P", OUT, 4.4, ["Q5.5", (46.5, 40.27)]),
    ("BUS_P", OUT, 4.4, ["Q6.5", (46.5, 48.27)]),
    ("BUS_P", OUT, 7.0, [(46.5, 47.0), (46.5, 20.0)]),
    ("BUS_P", OUT, 2.6, ["Q9.2@0,-4.5", "Q9.2"]),
    ("BUS_P", OUT, 1.5, [(39.0, 50.0), "D7.1"]),
    ("VSS", OUT, 5.0, [(20.5, 20.0), (20.5, 27.5), "R1.1"]),
    ("GND", OUT, 5.0, [(33.5, 20.0), (33.5, 27.5), "R1.2"]),
]
# via fields (net, (x0, y0, x1, y1), pitch, (via, drill))
STITCH = [
    ("PACK_POS", (5.0, 21.5, 10.0, 24.0), 1.25, (0.8, 0.4)),
    ("BAT_F", (5.0, 40.5, 10.0, 46.0), 1.3, (0.8, 0.4)),
    ("BAT_F", (5.0, 48.5, 10.0, 49.5), 1.3, (0.8, 0.4)),
    ("DSG_P", (20.5, 38.5, 24.5, 40.8), 1.2, (0.8, 0.4)),
    ("DSG_P", (20.5, 46.5, 24.5, 48.8), 1.2, (0.8, 0.4)),
    ("BUS_P", (35.0, 38.5, 44.0, 42.0), 1.3, (0.8, 0.4)),
    ("BUS_P", (35.0, 46.5, 44.0, 50.0), 1.3, (0.8, 0.4)),
    ("BUS_P", (44.0, 23.0, 49.0, 48.0), 1.3, (0.8, 0.4)),
    ("VSS", (18.5, 22.0, 22.5, 26.5), 1.2, (0.8, 0.4)),
    ("GND", (31.5, 22.0, 35.5, 26.5), 1.2, (0.8, 0.4)),
]
ZONES = [("GND", "In1.Cu")]
ZONES_AFTER = [
    ("GND", "B.Cu"), ("GND", "F.Cu"),
    *[(net, lyr, rect, 3 if rect[1] < 10 and net == "BUS_P" else 2) for lyr in OUT for (net, rect) in (
        ("PACK_POS", (2.6, 8.2, 12.4, 26.0)),
        ("BAT_F", (2.6, 33.0, 17.6, 51.0)),
        ("DSG_P", (18.2, 35.8, 26.8, 51.0)),
        ("BUS_P", (27.6, 35.8, 52.6, 51.0)),
        ("BUS_P", (41.2, 8.2, 52.6, 36.5)),
        ("VSS", (15.2, 8.2, 25.3, 30.0)),
        ("GND", (28.7, 8.2, 38.8, 30.0)),
    )],
]
NETCLASSES = {
    "Pack": dict(width=0.5, clearance=0.25, via=0.8, drill=0.4, nets=["PACK_POS", "BAT_F", "DSG_P", "BUS_P"]),
    "Logic power": dict(width=0.35, clearance=0.2, via=0.6, drill=0.3, nets=["+VLOGIC", "+12V", "SW_12V"]),
    "Charge": dict(width=0.3, clearance=0.2, via=0.8, drill=0.4, nets=["CHG_A", "CHG_B"]),
    "Supply": dict(width=0.25, clearance=0.15, via=0.6, drill=0.3, nets=["+3V3", "GND", "VSS"]),
}

# Connections Freerouting leaves open are finished by bank_finish.py (grid router on In2 / 3 layers) after the
# last routing round, before the final pours.
FINISH = True
