"""FRONT-L layout, 30 x 81 mm, 4-layer (2-layer did not route: 17-22 nets left after 150 passes). Seen from the REAR (F.Cu faces into the chassis; B.Cu faces the panel,
3 mm away). Origin top-left in this rear view.

Panel -> board (19"): bx = -188 - px, by = 83 - py   (board spans px -218..-188, py 2..83)
                10" : bx =  -75 - px, by = 83 - py   (board spans px -105..-75)
  SYS button (px -205 / -92, py 64) -> (17, 19);  BAT button (py 22) -> (17, 61): 22 mm cut-outs
  LEDs 14 mm above each button at 8 mm pitch: bx 25 / 17 / 9 = px -213 / -205 / -197 (left->right on the panel)
B.Cu (panel side): only the six WS2812B-2020 under the light pipes (<= 0.84 mm tall) and 0402/0603 passives.
F.Cu (rear side): connectors, buck, ICs."""
import math

NAME = "front_left"
W, H = 30.0, 81.0
LAYERS = 4
CUTOUTS = [(17.0, 19.0, 22.0), (17.0, 61.0, 22.0)]


def _ring(cx, cy, r, step=1.0):
    """Keep-out rectangles covering a circle of radius r, in horizontal bands of `step` mm."""
    out, y = [], cy - r
    while y < cy + r - 1e-6:
        y1 = min(y + step, cy + r)
        d = 0.0 if y <= cy <= y1 else min(abs(y - cy), abs(y1 - cy))
        w = math.sqrt(max(r * r - d * d, 0.0))
        out.append((cx - w, y, cx + w, y1))
        y = y1
    return out


LED = {"SYS": 5.0, "BAT": 47.0}
FIXED = {
    # panel side LEDs (B), mirrored order: panel-left LED (G) is at the rear-view right
    "=WS2812B-2020 SYS_G": (25.0, LED["SYS"], 0, "B"), "=WS2812B-2020 SYS_A": (17.0, LED["SYS"], 0, "B"),
    "=WS2812B-2020 SYS_R": (9.0, LED["SYS"], 0, "B"),
    "=WS2812B-2020 BAT_G": (25.0, LED["BAT"], 0, "B"), "=WS2812B-2020 BAT_A": (17.0, LED["BAT"], 0, "B"),
    "=WS2812B-2020 BAT_R": (9.0, LED["BAT"], 0, "B"),
    # harness from CTRL along the top edge (above the SYS cut-out)
    "=CTRL (FRONT harness)": (15.0, 3.6, 0),
    "=SMBJ33A (TVS)": (2.3, 5.2, 90),
    # left strip between the cut-outs: buttons + USB link
    "=BUTTONS": (3.4, 29.6, 90),
    "=USB to FRONT-U": (3.4, 49.6, 90),
    # display connector along the bottom edge
    "=DISPLAY": (15.0, 77.3, 0),
    # 24V -> 5V buck in the middle strip
    "=TPS54360BDDAR": (11.5, 34.0, 0),                  # VIN/BOOT/EN/RT left, SW/GND/COMP/FB right
    "=15uH 2.7A (FNR6045S150MT)": (19.6, 35.4, 0),      # pad 1 (SW) faces U1
    "=SS36 (catch, 60V 3A)": (16.0, 41.3, 180),         # K right (SW, under L1 pad 1), A left (GND, by Cin)
    "=4.7uF/50V#1": (9.4, 38.8, 0),                     # input loop: Cin GND next to the diode anode
    "=4.7uF/50V#2": (7.6, 33.4, 90, "B"),               # second Cin right behind VIN (pin 2)
    "=22uF/10V#1": (21.2, 40.5, 90), "=22uF/10V#2": (21.2, 44.5, 90),
    # SOIC-8s on the panel side (1.75 mm tall, 3 mm gap to the panel), middle strip
    "=SP3485EN-L/TR": (19.5, 33.8, 0, "B"),
    "=WS2811 (DNP)": (19.5, 40.8, 0, "B"),
    # M3 holes: two in the middle strip, two along the bottom edge
    "=M3#1": (3.6, 40.0, 0), "=M3#2": (26.4, 40.0, 0), "=M3#3": (3.6, 77.4, 0), "=M3#4": (26.4, 77.4, 0),
}
NEAR = {"=100nF/50V": "=TPS54360BDDAR", "=100nF#1": "=TPS54360BDDAR",
        "=10k B3950 1% (CMFB103F3950FANT)": (1.5, 61.0)}   # rear-view x 0 = panel x -188: the BAT fan intake side
KEEPOUT = [b for (cx, cy, d) in CUTOUTS for b in _ring(cx, cy, d / 2 + 0.6)]
ZONES = [("GND", "In1.Cu")]           # solid GND plane; In2 signal
ZONES_AFTER = [("GND", "B.Cu"), ("GND", "F.Cu")]
NETCLASSES = {
    "Power": dict(width=0.5, clearance=0.2, via=0.8, drill=0.4, nets=["+24V_FRONT", "SW_5V", "VDISP"]),
    "Rail5": dict(width=0.4, clearance=0.15, via=0.6, drill=0.3, nets=["+5V"]),        # <= 1 A (10" display)
    "Supply": dict(width=0.25, clearance=0.15, via=0.6, drill=0.3, nets=["+3V3", "GND"]),
}
ROUTE_PASSES = 100
SPACING = 0.5
ROUTE_TIMEOUT = 1200
ROUTE_ROUNDS = 3
BACK_OK = True
