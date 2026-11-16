"""FRONT-U layout, 24 x 20 mm, 2-layer. The board lies horizontal under the shelf line, component side (F) up;
y = 0 is the front edge at the panel. The USB-C mouth is flush with y = 0 and centred on x = 12
(panel: 19" x 205 / 10" x 92, y 43). Board spans panel x 193..217 (19") / 80..104 (10")."""
NAME = "front_usb"
W, H = 24.0, 20.0
LAYERS = 2
FIXED = {
    "=TYPE-C-31-M-12": (12.0, 3.4, 180),          # body y -3.65..+3.65 in the footprint; rotated so the mouth faces y = 0
    "=USBLC6-2SC6": (12.0, 10.95, 0),
    "=USB link": (12.0, 16.5, 180),
    "=M3#1": (3.6, 16.4, 0), "=M3#2": (20.4, 16.4, 0),
}
NEAR = {}
KEEPOUT = []
ZONES = []
ZONES_AFTER = [("GND", "B.Cu"), ("GND", "F.Cu")]
NETCLASSES = {
    "Supply": dict(width=0.25, clearance=0.15, via=0.6, drill=0.3, nets=["GND", "VBUS"]),
    "USB": dict(width=0.3, clearance=0.15, via=0.6, drill=0.3, nets=["USB_D*"]),
}
ROUTE_PASSES = 100
SPACING = 0.4
BACK_OK = True
