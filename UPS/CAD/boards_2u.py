"""
Board envelopes and placements for the 2U chassis, from UPS/INTERCONNECT.md (one parts kit everywhere).

Each placement returns render parts and the mounting holes it needs in the sheet metal:
holes["shelf"] / holes["floor"] are world (x, z) points for PEM SO-M3 standoffs (or the M3 holes of a
right-angle PCB bracket for the standing CTRL board).

Board targets (mm): PWR 54 x 130, CTRL 38 x 70 (stands on two right-angle brackets), BANK 54 x 100.
IO, DC and PD140 keep the sizes in INTERCONNECT.md.
"""
from build123d import Align, Cylinder, Pos, Rot

from ups_cad import box

STANDOFF = 5.0          # PEM SO-M3-5 under every horizontal board
T_PCB = 1.6
SIZE = {"PWR": (54.0, 130.0), "CTRL": (38.0, 70.0), "BANK": (54.0, 100.0)}


def _add(parts, key, shape):
    parts[key] = shape if key not in parts else parts[key] + shape


def _corner_holes(x0, z0, x1, z1, inset=4.0):
    return [(x0 + inset, z0 + inset), (x1 - inset, z0 + inset), (x0 + inset, z1 - inset), (x1 - inset, z1 - inset)]


def horizontal(tag, x0, z0, x1, z1, y_base, comps):
    """A flat board on standoffs. comps: (style, u0, v0, u1, v1, h) in board coords from (x0, z0)."""
    parts = {}
    yb = y_base + STANDOFF
    parts[f"pcb@{tag}"] = box(x0, yb, z0, x1, yb + T_PCB, z1)
    for (st, u0, v0, u1, v1, h) in comps:
        _add(parts, f"{st}@{tag}", box(x0 + u0, yb + T_PCB, z0 + v0, x0 + u1, yb + T_PCB + h, z0 + v1))
    for (hx, hz) in _corner_holes(x0, z0, x1, z1):
        so = Pos(hx, y_base, hz) * Rot(-90, 0, 0) * Cylinder(2.5, STANDOFF, align=(Align.CENTER, Align.CENTER, Align.MIN))
        _add(parts, f"comp_metal@{tag}_so", so)
    return parts, _corner_holes(x0, z0, x1, z1)


def pwr(x0, z0, y_base, along="z"):
    """PWR: LTC4370 + 2 FET pairs (PSU A/B), BQ25822 4-FET stage + 17 mm inductor, LM5069 + INA228,
    bulk caps, six M4 power terminals (PSU A, PSU B, BAT, BUS_SW, GND x2)."""
    w, l = SIZE["PWR"]
    comps = [("comp_inductor", 18, 50, 36, 68, 11),
             ("comp_black", 4, 50, 14, 58, 1.2), ("comp_black", 40, 50, 50, 58, 1.2),
             ("comp_black", 4, 60, 14, 68, 1.2), ("comp_black", 40, 60, 50, 68, 1.2),          # BQ25822 FETs
             ("comp_black", 6, 18, 16, 26, 1.2), ("comp_black", 38, 18, 48, 26, 1.2),
             ("comp_black", 6, 28, 16, 36, 1.2), ("comp_black", 38, 28, 48, 36, 1.2),          # LTC4370 FETs
             ("comp_black", 20, 88, 34, 98, 1.2),                                               # LM5069 FET
             ("comp_cap", 6, 74, 16, 84, 16), ("comp_cap", 20, 74, 30, 84, 16),
             ("comp_cap", 34, 74, 44, 84, 16), ("comp_cap", 6, 104, 16, 114, 16),               # bulk caps
             ("comp_metal", 3, 3, 11, 11, 7), ("comp_metal", 43, 3, 51, 11, 7),                 # PSU A / B in
             ("comp_metal", 3, 119, 11, 127, 7), ("comp_metal", 23, 119, 31, 127, 7),          # BAT, BUS_SW
             ("comp_metal", 43, 119, 51, 127, 7), ("comp_metal", 23, 3, 31, 11, 7),            # GND x2
             ("bms_hdr", 40, 100, 52, 114, 4.3)]                                                # JST-GH to CTRL
    if along == "x":                                       # rotate the layout 90 deg: u -> z, v -> x
        comps = [(s, v0, u0, v1, u1, h) for (s, u0, v0, u1, v1, h) in comps]
        return horizontal("pwr", x0, z0, x0 + l, z0 + w, y_base, comps)
    return horizontal("pwr", x0, z0, x0 + w, z0 + l, y_base, comps)


def bank(x0, z0, y_base, along="z"):
    """BANK: BQ76942 + discharge ideal diode + charge limiter FETs, ESP32-S3-MINI-1, CAN, cell taps (XH-7),
    three M4 terminals (PACK+, PACK-, BUS), fan headers."""
    w, l = SIZE["BANK"]
    comps = [("comp_black", 6, 6, 16, 14, 1.2), ("comp_black", 20, 6, 30, 14, 1.2), ("comp_black", 34, 6, 44, 14, 1.2),
             ("comp_black", 6, 18, 16, 26, 1.2), ("comp_black", 20, 18, 30, 26, 1.2),
             ("comp_metal", 30, 40, 45.4, 60.5, 2.4),                                           # ESP32-S3-MINI-1
             ("comp_black", 8, 44, 18, 52, 1.2),                                                # BQ76942
             ("bms_hdr", 4, 70, 24, 76, 9.8),                                                   # JST-XH 7 cell taps
             ("bms_hdr", 30, 70, 50, 76, 4.3), ("bms_hdr", 4, 84, 16, 90, 11), ("bms_hdr", 20, 84, 32, 90, 11),
             ("comp_metal", 3, 92, 11, 100, 7), ("comp_metal", 23, 92, 31, 100, 7), ("comp_metal", 43, 92, 51, 100, 7)]
    if along == "x":
        comps = [(s, v0, u0, v1, u1, h) for (s, u0, v0, u1, v1, h) in comps]
        return horizontal("bank", x0, z0, x0 + l, z0 + w, y_base, comps)
    return horizontal("bank", x0, z0, x0 + w, z0 + l, y_base, comps)


def ctrl_standing(x_board, z_rear, y_base, rj45_y, facing=-1):
    """CTRL standing on edge (board plane YZ at x_board, parts towards `facing` X), held by two right-angle
    brackets on the plane below. RJ45 magjack at its rear edge. Returns parts, bracket holes (x, z)."""
    h, l = SIZE["CTRL"]
    parts = {}
    xb0, xb1 = (x_board, x_board + T_PCB) if facing < 0 else (x_board - T_PCB, x_board)
    yb = y_base + 2.0
    parts["pcb@ctrl"] = box(xb0, yb, z_rear, xb1, yb + h, z_rear + l)
    xs = xb0 if facing < 0 else xb1

    def comp(st, y0, z0, y1, z1, d):
        xa, xc = (xs - d, xs) if facing < 0 else (xs, xs + d)
        _add(parts, f"{st}@ctrl", box(xa, y0, z0, xc, y1, z1))
    comp("comp_metal", rj45_y - 6.8, z_rear, rj45_y + 6.8, z_rear + 21, 16)       # RJ45 magjack
    comp("comp_metal", yb + 10, z_rear + 30, yb + 35.5, z_rear + 48, 3.1)          # ESP32-S3-WROOM-1
    comp("comp_black", yb + 3, z_rear + 30, yb + 9, z_rear + 36, 1.0)              # W5500
    comp("bms_hdr", yb + 3, z_rear + 52, yb + 24, z_rear + 57, 4.3)                # JST-GH 15 (PWR)
    comp("bms_hdr", yb + 26, z_rear + 52, yb + 38, z_rear + 57, 4.3)               # JST-GH 8
    comp("bms_hdr", yb + 3, z_rear + 60, yb + 24, z_rear + 65, 4.3)                # JST-GH 15 (FRONT)
    comp("bms_hdr", yb + 26, z_rear + 60, yb + 38, z_rear + 65, 4.3)               # JST-GH 6 (CAN)
    holes = []
    for zc in (z_rear + 15, z_rear + l - 10):                                       # right-angle brackets
        xa, xc = (xb0 - 10, xb0) if facing < 0 else (xb1, xb1 + 10)
        _add(parts, "comp_metal@ctrl_brk", box(xa, y_base, zc - 3.5, xc, yb + 10, zc + 3.5))
        holes.append(((xa + xc) / 2, zc))
    return parts, holes


def breaker(x, y, z_panel, depth=30.0):
    """40 A DC panel breaker envelope (26 x 20 face) behind a rear panel at z_panel (going +Z inside)."""
    return {"breaker@bat": box(x - 13, y - 10, z_panel, x + 13, y + 10, z_panel + depth),
            "breaker_lever@bat": box(x - 8, y - 6, z_panel - 6, x + 8, y + 6, z_panel)}
