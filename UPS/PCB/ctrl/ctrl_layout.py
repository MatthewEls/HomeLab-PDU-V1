"""CTRL board layout (standing board, 110 x 38 mm). x = 0 is the rear edge (RJ45 opening), y = 0 the top edge.
Top row: BANK/SPDU/fans/NTC connectors. Bottom row: PWR, FRONT, IO, DC harnesses. RJ45 bottom-left with the
W5500 above it (short MDI traces); ESP32-S3-WROOM-1U (u.FL) in the middle; power supply at the front end;
two M3 holes at the front end for the right-angle bracket (the jack locates the rear end in the panel)."""
NAME = "ctrl"
W, H = 110.0, 39.0      # 39 mm: 1 mm under the 10" shelf
LAYERS = 4
FIXED = {
    "=HR911105A (RJ45 + magnetics)": (17.3, 21.6, 270),       # opening flush with x = 0, jack centre y = 26
    "=W5500": (11.0, 8.0, 0),
    "=ESP32-S3-WROOM-1U-N16R8": (70.0, 18.0, 90),
    # top row (y = 4.1)
    "=BANK (CAN)": (32.0, 4.1, 0), "=SPDU (RS-485)": (45.0, 4.1, 0),
    "=FAN1": (52.5, 4.1, 0), "=FAN2": (64.5, 4.1, 0), "=NTC_EXH": (78.5, 4.1, 0),
    # bottom row (y = 31.9)
    "=PWR": (35.5, 31.9, 0), "=FRONT": (57.0, 31.9, 0), "=IO": (76.5, 31.9, 0), "=DC": (93.0, 31.9, 0),
    # 24 V -> 12 V -> 3.3 V supply at the front end (short loop, away from the Ethernet)
    "=LMR16006XDDCR": (85.5, 11.5, 0), "=SS16 (catch)": (86.0, 17.3, 0), "=47uH 1.2A": (94.0, 12.5, 0),
    "=TPS563201DDCR": (86.0, 23.5, 0), "=2.2uH 2.95A": (92.0, 23.0, 0),
    "=DEBUG (DNP)": (24.5, 21.0, 0),
    "=M3 (bracket)#1": (105.5, 4.5, 0), "=M3 (bracket)#2": (105.5, 34.5, 0),
}
NEAR = {}
KEEPOUT = []
ZONES = [("GND", "In1.Cu")]                # In1 solid GND plane; In2 is a signal layer
ZONES_AFTER = []          # In1 is the solid GND plane; outer pours fragmented into islands on this dense board
EDGE_KEEPOUT = 0.8
NETCLASSES = {   # wide only where the pins allow it; GND/3V3 reach fine-pitch pins, so they stay narrow (plane + vias)
    "Power": dict(width=0.5, clearance=0.2, via=0.8, drill=0.4, nets=["+24V*", "+12V", "SW_*"]),
    "Supply": dict(width=0.25, clearance=0.15, via=0.6, drill=0.3, nets=["+3V3", "+3V3A", "GND"]),
}
ROUTE_PASSES = 100
ROUTE_THREADS = 0       # 0 = Freerouting 1.9 optimiser off (BANK agent): routes in minutes, no heap blow-up
SPACING = 0.6
BACK_OK = True          # standing board: 0402/0603 passives may go on the back (3 mm to the wall)
