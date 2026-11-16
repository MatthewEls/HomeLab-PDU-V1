"""PD30 carrier card layout: 43.8 x 20 mm, the XPM52C module outline. Stands vertically on the IO board.

x = 0 is the USB-C end (rear panel), y = 0 the top edge, y = 20 the bottom edge (the edge 3.9 mm above the IO board).
Front (F.Cu) = the component side that faces +X in the chassis, like the XPM52C. The back faces the previous module's
parts (6.8 mm free), so only low parts (IC, 0603) go there.

    USB-C (HRO TYPE-C-31-M-12) centred on the 20 mm end | Cout 100 uF | L 22 uH | Cin 100 uF | VIN / GND pads
    IP6520T on the back under the inductor (EPAD to the In1 GND plane through its thermal vias)

Input pads at the far end: VIN top corner, GND bottom corner (same as the XPM52C "+" / "-" half-holes); the legs
(90-degree pin on VIN, bent wire on GND) go down into the IO pads.

Run:  /usr/bin/python3 UPS/PCB/io/pcbgen_local.py UPS/PCB/io/pd30/pd30_layout.py [--no-route]
"""
NAME = "pd30"
W, H = 43.8, 20.0
LAYERS = 4
FIXED = {
    "=USB-C (TYPE-C-31-M-12)": (4.3, 10.0, 270),             # mating face flush with x = 0
    "=100uF/16V polymer": (13.4, 10.0, 90),
    "=22uH 9A TMPC1265HP-220": (23.8, 10.0, 90),
    "=IP6520T_30W_PPS": (23.8, 10.0, 0, "B"),
    "=100uF/35V": (34.0, 10.0, 90),
    "=VIN (to IO +24V_C5)": (41.3, 2.5, 0), "=GND (to IO GND)": (41.3, 17.5, 0),
}
NEAR = {}
KEEPOUT = []
SPACING = 0.4
BACK_OK = True
ZONES = [("GND", "In1.Cu")]
ZONES_AFTER = [("GND", "B.Cu"), ("GND", "F.Cu"),
               ("VIN", "In2.Cu", (24.0, 0.5, 43.3, 19.5), 1), ("VBUS", "In2.Cu", (0.5, 0.5, 22.0, 19.5), 1)]
NETCLASSES = {
    "Power": dict(width=0.5, clearance=0.2, via=0.8, drill=0.4, nets=["VIN", "VBUS", "SW"]),
    "Supply": dict(width=0.25, clearance=0.15, via=0.6, drill=0.3, nets=["GND"]),
}
ROUTE_PASSES = 40
CORNER = 0.5
# USB-C row ties (0.5 mm pitch, the router cannot cross the pairs): D+ A6-B6 around the left pad ends (under the
# receptacle body), D- B7-A7 around the right pad ends. Pad centres from the placed footprint (J1 at 4.3, 10, rot 270).
PREROUTE = [("DP", "F.Cu", 0.2, [(8.35, 9.75), (7.3, 9.75), (7.3, 10.75), (8.35, 10.75)]),
            ("DM", "F.Cu", 0.2, [(8.35, 9.25), (9.45, 9.25), (9.45, 10.25), (8.35, 10.25)]),
            ("VBUS", "F.Cu", 0.4, [(8.35, 12.45), (13.4, 12.45)])]          # A9/B4 -> output cap

GND_SOLID = True             # GND pours connect pads solid: no thermal spokes to starve (reflow assembly)
