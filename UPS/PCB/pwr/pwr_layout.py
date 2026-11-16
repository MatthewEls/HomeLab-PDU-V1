"""PWR board layout, 54 x 150 mm (54 x 130 did not fit, see DESIGN.md section 11), 4 layers, 2 oz outer.
Origin top-left, x across (54), y along (150). Parts on both sides (5 mm standoffs: <= 4 mm parts on the bottom).

Run:  /usr/bin/python3 UPS/PCB/pwr/pcbgen_local.py UPS/PCB/pwr/pwr_layout.py   (tools/pcbgen.py main + PWR hooks)

Floor plan (follows UPS/CAD/boards_2u.py pwr()):
  y   0-15  M4 terminals PSU A+ | GND | PSU B+ (cables from the PSUs arrive at this end)
  y  15-33  PSU A OR-ing (left) | bus TVS | PSU B OR-ing (right); INA228s next to their shunts
  y  33-50  bus bulk: 2 x 470 uF + polymer; DC-OK / NTC connectors on the side edges
  y  50-135 left: BQ25822 stage (RAC -> BQ_IN caps -> 2 HS + 2 LS FETs -> 17 mm inductor -> RBAT) and BQ25822;
            middle: BUS spine (x 28.5-35, kept free of signal wiring on F.Cu/B.Cu);
            right: DC tap (fuse + P-FET + Micro-Fit), J7 CTRL harness, LMR16006, LM5069 + D2PAK FET;
            bottom side: TCA9535, ADS1115, TPS3420, latch, TPS563201 and most small passives
  y 135-150 M4 terminals BAT+ | BUS_SW+ | GND (to the breaker / IO board / returns)
Power copper: PWR_RECTS poured on F.Cu, In2.Cu and B.Cu after routing (priority 2, pads solid), stitched with
via grids; In1 is a solid GND plane.
"""
NAME = "pwr"
W, H = 54.0, 150.0      # lead's hard limit (10in column between CTRL and the battery fans)
LAYERS = 4
HOLES = [(4, 4), (50, 4), (4, H - 4), (50, H - 4)]
YB = H - 7.6            # bottom terminal row
FIXED = {
    # M4 terminals (XFCN T44007): PSU end on top, BAT / BUS_SW / return at the bottom
    "=M4 PSU A +": (13.0, 7.6, 0), "=M4 GND#1": (27.0, 7.6, 0), "=M4 PSU B +": (41.0, 7.6, 0),
    "=M4 BAT +": (13.0, YB, 0), "=M4 BUS_SW +": (27.0, YB, 0), "=M4 GND#2": (41.0, YB, 0),
    "=M3#1": (4, 4, 0), "=M3#2": (50, 4, 0), "=M3#3": (4, H - 4, 0), "=M3#4": (50, H - 4, 0),
    # PSU A / PSU B OR-ing
    "=1m 3W (FPM253WFR001)#1": (13.0, 20.0, 270), "=BSC014N06NS#1": (13.0, 29.0, 270),
    "=SMBJ33A (TVS)#1": (5.0, 19.0, 90), "=LM5050MKX-1#1": (6.0, 28.0, 0), "=INA228AIDGSR#1": (20.0, 20.0, 0),
    "=1m 3W (FPM253WFR001)#2": (41.0, 20.0, 270), "=BSC014N06NS#2": (41.0, 29.0, 270),
    "=SMBJ33A (TVS)#2": (49.0, 19.0, 90), "=LM5050MKX-1#2": (48.0, 28.0, 0), "=INA228AIDGSR#2": (34.0, 20.0, 0),
    "=SMCJ33A (TVS)": (27.0, 22.0, 90),
    # bus bulk + side connectors
    "=470uF/50V (ERS1HM471G20OT)#1": (14.5, 40.0, 0), "=470uF/50V (ERS1HM471G20OT)#2": (26.5, 40.0, 0),
    "=68uF/63V polymer#1": (40.5, 40.0, 90),
    "=DC-OK A (GH2)": (4.0, 36.0, 90), "=NTC PSU A (PH2)": (4.0, 45.0, 90),
    "=DC-OK B (GH2)": (50.0, 36.0, 270), "=NTC PSU B (PH2)": (50.0, 45.0, 270),
    # BQ25822 power stage (left), BAT terminal below it
    "=2.5m 4W (ASR-K-3-2.5F) RAC_SNS": (8.0, 53.0, 270),
    "=68uF/63V polymer#2": (5.5, 62.5, 90), "=68uF/63V polymer#3": (15.5, 62.5, 90),
    # BQ_IN MLCCs: a row between the polymers and the FETs, two more under the HS drains (bottom side)
    "=10uF/50V#5": (3.0, 69.6, 0), "=10uF/50V#6": (8.3, 69.6, 0), "=10uF/50V#7": (13.6, 69.6, 0),
    "=10uF/50V#8": (18.9, 69.6, 0), "=10uF/50V#9": (4.5, 75.0, 0, "B"), "=10uF/50V#10": (4.5, 82.5, 0, "B"),
    "=BSC028N06NS (HS)#1": (6.0, 75.0, 180), "=BSC028N06NS (HS)#2": (6.0, 82.5, 180),
    "=BSC028N06NS (LS)#1": (15.0, 75.0, 180), "=BSC028N06NS (LS)#2": (15.0, 82.5, 180),
    "=BQ25822RRVR": (24.0, 78.0, 0),
    "=4.7uH 25A (TMPC1707HP-4R7MG-D)": (11.0, 97.0, 270),
    "=2.5m 4W (ASR-K-3-2.5F) RBAT_SNS": (11.0, 112.0, 270),
    "=68uF/63V polymer#4": (25.0, 98.0, 90), "=68uF/63V polymer#5": (24.0, 113.0, 0),
    "=SMCJ26A (TVS)": (4.2, 126.0, 90),
    # right: DC tap, CTRL harness, logic supplies
    "=10A 125V (0451010.MRL)": (40.0, 52.0, 0), "=NCE60P50K (-60V)": (41.0, 58.0, 180),
    "=DC tap (Micro-Fit 2x2)": (42.0, 70.0, 90),
    "=CTRL (GH12)": (49.4, 84.0, 90),
    "=LMR16006XDDCR": (36.3, 78.0, 180), "=47uH 1.2A": (42.0, 78.5, 0),   # LMR VIN pin faces the BUS spine
    "=TPS563201DDCR": (39.0, 76.0, 0, "B"), "=2.2uH 2.95A": (44.5, 76.0, 0, "B"),
    # hot-swap (lower right), BUS_SW terminal below it
    "=2m 3W (FPM253WFR002)": (37.0, 108.0, 270), "=IPB120N06S4-H1": (38.0, 124.0, 90),
    "=LM5069MM-2/NOPB": (46.0, 106.0, 0), "=INA228AIDGSR#3": (46.0, 112.0, 0),
    # logic on the bottom side (<= 4 mm parts may go under the board: 5 mm standoffs)
    "=TCA9535PWR": (42.0, 99.0, 0, "B"), "=ADS1115IDGSR": (38.5, 87.0, 0, "B"),
    "=TPS3420DDRYT": (45.0, 86.0, 0, "B"), "=SN74LVC1G74DCUR": (45.0, 91.0, 0, "B"),
}
# parts on the bottom must stay out of the B.Cu power-pour areas
KEEPOUT_B = [(0, 0, 54, 50), (0, 50, 20.5, 150), (20, 106, 54, 150), (27, 48, 36, 107), (36, 48, 54, 72)]
# the BUS spine (bus area -> LM5069 sense resistor) runs down x 28.5-34.5 on F.Cu, In2 and B.Cu
KEEPOUT_F = [(28.5, 48, 34.5, 104)]
# no signal tracks/vias across the BUS spine on the outer layers while routing (signals cross on In2 only)
ROUTE_KEEPOUT = [(ly, (29.0, 53.0, 34.5, 103.0)) for ly in ("F.Cu", "B.Cu")]
NEAR = {
    "=249k 0.1%": (19.0, 86.0), "=19.1k 0.1%": (21.0, 85.5),          # FB divider next to BQ25822 pin 12
    "=16.5k 0.1%": (21.5, 70.0), "=41.2k 0.1%": (23.5, 70.0),         # ACUV/ACOV divider next to pins 34/35
    "=10k B3950 1% (hot spot: FETs/inductor)": (21.0, 88.0),
    "=SS56 (output freewheel)": (31.0, 128.0),
    }
KEEPOUT = []
SPACING = 0.5
BACK_OK = True          # 0402/0603 passives may go on the back (5 mm standoffs); power pours avoid them
BACK_IF_FARTHER = 8.0
ZONES = [("GND", "In1.Cu")]
PWR_RECTS = {   # net: rectangles (x0, y0, x1, y1); same on F.Cu, In2.Cu and B.Cu
    "PSU_A": [(7.3, 0.5, 18.7, 18.0), (3.0, 18.0, 8.0, 23.0)],
    "PSUA_IN": [(8.0, 22.0, 20.5, 27.2)],
    "PSU_B": [(35.3, 0.5, 46.7, 18.0), (46.0, 18.0, 51.0, 23.0)],
    "PSUB_IN": [(33.5, 22.0, 46.0, 27.2)],
    "BUS": [(0.5, 27.2, 53.5, 50.0), (21.0, 24.2, 33.0, 27.2), (0.5, 50.0, 35.0, 52.4), (28.5, 52.4, 35.0, 107.0),
            (35.0, 103.6, 40.0, 106.6)],
    "BQ_IN": [(0.5, 55.6, 21.0, 71.4), (0.5, 71.4, 7.6, 86.0)],
    "SW": [(7.9, 71.4, 17.0, 87.0), (4.5, 87.0, 17.5, 91.3)],
    "BQ_L": [(0.5, 101.5, 28.0, 111.0), (19.0, 97.5, 27.5, 101.5)],
    "BAT": [(0.5, 111.6, 20.3, 149.5), (18.0, 111.6, 23.5, 115.0)],
    "HS_D": [(31.5, 109.5, 44.5, 128.0)],
    "BUS_SW": [(20.8, 128.3, 34.2, 149.5), (34.2, 128.3, 42.5, 135.0)],
    "AON_DCF": [(42.0, 50.3, 47.8, 57.0)],
    "DC_OUT": [(36.0, 57.0, 44.0, 72.0)],
}
OUTER_ONLY = {"SW"}      # switch node: F.Cu only (small dV/dt area; GND underneath on In1/In2/B.Cu)
ZONES_AFTER = [("GND", "B.Cu"), ("GND", "F.Cu"), ("GND", "In2.Cu")] + [
    (net, layer, rects, 2) for net, rects in PWR_RECTS.items()
    for layer in (("F.Cu",) if net in OUTER_ONLY else ("F.Cu", "In2.Cu", "B.Cu"))]
# stitching vias tie the three power layers together (and GND pours to In1)
STITCH = [(net, r, 1.6) for net, rects in PWR_RECTS.items() if net not in OUTER_ONLY for r in rects] + [("GND", (0.5, 0.5, 53.5, 149.5), 4.0)]
NETCLASSES = {
    "Power": dict(width=0.25, clearance=0.2, via=0.8, drill=0.4,
                  nets=["SW", "BQ_IN", "BQ_L", "BAT", "BUS_SW", "HS_D", "PSU_A", "PSU_B", "PSUA_IN", "PSUB_IN",
                        "AON_DCF", "DC_OUT", "PC_OUT", "PC_R"]),
    "Bus": dict(width=0.25, clearance=0.2, via=0.8, drill=0.4, nets=["BUS", "+24V_AON", "+10V"]),
    "Supply": dict(width=0.25, clearance=0.15, via=0.6, drill=0.3, nets=["+3V3", "GND"]),
}
ROUTE_PASSES = 100
ROUTE_THREADS = 0       # optimiser off (lead/BANK recipe): routes in minutes
EDGE_KEEPOUT = 0.8
ROUTE_ROUNDS = 2        # a 3rd round hangs in Freerouting 1.9 ("normalization of net failed")
ROUTE_TIMEOUT = 2400
POWER_ZONES_SOLID = True
SOLID_PADS = ["=BQ25822RRVR", "=DC tap (Micro-Fit 2x2)"]   # EP via array / Micro-Fit GND pins: solid to GND
STITCH_VIA = (0.8, 0.4)
VIA_CLEAR = 0.35
