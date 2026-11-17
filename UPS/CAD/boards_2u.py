"""
The routed boards (UPS/PCB/*) placed in the 2U chassis. One parts kit everywhere (UPS/INTERCONNECT.md).

Outlines, mounting holes, cut-outs and component envelopes come from the KiCad files, via
boards_kicad.json (regenerate with `/usr/bin/python3 UPS/CAD/kicad_boards.py`). Each component is its
courtyard box at a datasheet height; parts under 2 mm are left out.

Board frame (KiCad): origin top-left, x right, y down, seen from the component (top) side.
A flat board is placed with `rot` (0/90/180/270, a proper rotation seen from above, never a mirror):
    rot   0: X = x0 + bx,      Z = z0 + by          rot 180: X = x0 + W - bx, Z = z0 + H - by
    rot  90: X = x0 + by,      Z = z0 + W - bx      rot 270: X = x0 + H - by, Z = z0 + bx
(World: X across, Y up, Z depth with +Z to the front; seen from above, +Z is "down" like KiCad's y.)

Each placement returns render parts and the mounting holes it needs in the sheet metal, world (x, z)
points for PEM SO-M3 standoffs or the M3 hole of a right-angle bracket foot.

Board sizes (mm): PWR 54 x 150, CTRL 39 x 110 (standing), BANK 54 x 100, IO 191 x 49, DC 70 x 74,
FRONT-L 30 x 81 (parallel to the front panel), FRONT-U 24 x 20 (horizontal, on an L-bracket).
"""
import json
from pathlib import Path

from build123d import Align, Compound, Cylinder, Pos, Rot

from ups_cad import box, cyl_z

KICAD = json.loads((Path(__file__).resolve().parent / "boards_kicad.json").read_text())
STANDOFF = 5.0          # PEM SO-M3-5 under every flat board
T_PCB = 1.6
T_BRK = 1.5             # bracket sheet
SIZE = {"PWR": tuple(KICAD["pwr"]["size"]), "CTRL": tuple(reversed(KICAD["ctrl"]["size"])),
        "BANK": tuple(KICAD["bank"]["size"]), "IO": tuple(KICAD["io"]["size"]), "DC": tuple(KICAD["dc"]["size"]),
        "FRONT_L": tuple(KICAD["front_l"]["size"]), "FRONT_U": tuple(KICAD["front_u"]["size"])}


def _add(parts, key, shape):
    parts.setdefault(key, []).append(shape)


def _close(parts):
    return {k: (v[0] if len(v) == 1 else Compound(children=v)) for k, v in parts.items()}


def _corner_holes(x0, z0, x1, z1, inset=4.0):
    return [(x0 + inset, z0 + inset), (x1 - inset, z0 + inset), (x0 + inset, z1 - inset), (x1 - inset, z1 - inset)]


def _rot(rot, W, H):
    """Board (bx, by) -> world offset (dx, dz), and the placed extent (along X, along Z)."""
    f = {0: lambda bx, by: (bx, by), 90: lambda bx, by: (by, W - bx),
         180: lambda bx, by: (W - bx, H - by), 270: lambda bx, by: (H - by, bx)}[rot]
    return f, ((W, H) if rot in (0, 180) else (H, W))


def flat(key, tag, x0, z0, y_base, rot=0, standoff=STANDOFF):
    """A KiCad board lying flat (component side up) on standoffs. x0, z0: the placed board's min corner.
    Returns (parts, holes) with holes as world (x, z)."""
    kb = KICAD[key]
    W, H = kb["size"]
    f, (ex, ez) = _rot(rot, W, H)
    yb = y_base + standoff
    parts = {}
    _add(parts, f"pcb@{tag}", box(x0, yb, z0, x0 + ex, yb + T_PCB, z0 + ez))
    for c in kb["comps"]:
        u0, v0, u1, v1 = c["box"]
        (a0, b0), (a1, b1) = f(u0, v0), f(u1, v1)
        y0, y1 = (yb + T_PCB, yb + T_PCB + c["h"]) if c["side"] == "F" else (yb - c["h"], yb)
        _add(parts, f"{c['style']}@{tag}", box(x0 + min(a0, a1), y0, z0 + min(b0, b1), x0 + max(a0, a1), y1, z0 + max(b0, b1)))
    holes = []
    for (hx, hy) in kb["holes"]:
        dx, dz = f(hx, hy)
        holes.append((x0 + dx, z0 + dz))
        so = Pos(x0 + dx, y_base, z0 + dz) * Rot(-90, 0, 0) * Cylinder(2.5, standoff, align=(Align.CENTER, Align.CENTER, Align.MIN))
        _add(parts, f"comp_metal@{tag}_so", so)
    return _close(parts), holes


def pwr(x0, z0, y_base, rot=0):
    """PWR, 54 x 150. M4 terminals: PSU A+ | GND | PSU B+ at the y = 0 end, BAT+ | BUS_SW+ | GND at y = 150."""
    return flat("pwr", "pwr", x0, z0, y_base, rot)


def bank(x0, z0, y_base, rot=0):
    """BANK, 54 x 100. Four M4 terminals (PACK+ | PACK- | BUS- | BUS+) in a row at y = 15."""
    return flat("bank", "bank", x0, z0, y_base, rot)


def io(x0, z0, y_base):
    """IO, 191 x 49, rear edge (y = 0) at z0. USB-A stacks at board x 111.5 / 128 / 144.5."""
    return flat("io", "io", x0, z0, y_base, 0)


def dc(x0, z0, y_base, rot=180):
    """DC, 70 x 74. Harness edge (y = 74: jacks + 24 V Micro-Fits) towards the rear with rot 180."""
    return flat("dc", "dc", x0, z0, y_base, rot)


# ---------------------------------------------------------------- CTRL (standing)
CTRL_GAP = 2.0          # board bottom edge above the plane it stands on (the bracket foot passes under it)


def _ctrl_map(x_board, z_rear, y_base, facing):
    """CTRL board (bx, by) -> world (z, y). x = 0 is the rear edge (RJ45 opening). The component side faces
    `facing` X. A proper placement puts layout y = 0 (the top edge) at the top only when the parts face -X;
    facing +X the board stands upside down (layout top edge on the shelf)."""
    h = SIZE["CTRL"][0]
    yb = y_base + CTRL_GAP
    if facing < 0:
        return lambda bx, by: (z_rear + bx, yb + h - by)
    return lambda bx, by: (z_rear + bx, yb + by)


def ctrl_rj45(x_board, y_base, facing):
    """World (x, y) of the RJ45 opening centre and the panel cut-out (w along X, h along Y)."""
    j = next(c for c in KICAD["ctrl"]["comps"] if c["fp"].startswith("RJ45"))
    m = _ctrl_map(x_board, 0.0, y_base, facing)
    _, y0 = m(0, j["box"][1])
    _, y1 = m(0, j["box"][3])
    return x_board + facing * j["h"] / 2, (y0 + y1) / 2, (j["h"] + 0.5, abs(y1 - y0) + 0.5)


def ctrl_standing(x_board, z_rear, y_base, facing=-1):
    """CTRL on edge, board plane YZ, component side at x = x_board facing `facing` X, rear edge at z_rear.
    One right-angle bracket at the front end takes both M3 holes (board x 105.5): its leg is on the back of
    the board, its foot runs under the board's bottom edge to the component side. RJ45 at the rear edge
    locates the board in the panel cut-out. Returns (parts, bracket foot holes as world (x, z))."""
    kb = KICAD["ctrl"]
    h, l = SIZE["CTRL"]
    m = _ctrl_map(x_board, z_rear, y_base, facing)
    yb = y_base + CTRL_GAP
    xb0, xb1 = (x_board, x_board + T_PCB) if facing < 0 else (x_board - T_PCB, x_board)
    xs, xback = (xb0, xb1) if facing < 0 else (xb1, xb0)
    parts = {}
    _add(parts, "pcb@ctrl", box(xb0, yb, z_rear, xb1, yb + h, z_rear + l))
    for c in kb["comps"]:
        (za, ya), (zb, yb_) = m(c["box"][0], c["box"][1]), m(c["box"][2], c["box"][3])
        xa, xc = (xs - c["h"], xs) if facing < 0 else (xs, xs + c["h"])
        _add(parts, f"{c['style']}@ctrl", box(xa, min(ya, yb_), min(za, zb), xc, max(ya, yb_), max(za, zb)))
    zc = z_rear + kb["holes"][0][0]
    ys = [m(hx, hy)[1] for hx, hy in kb["holes"]]
    xl0, xl1 = (xback, xback + T_BRK) if facing < 0 else (xback - T_BRK, xback)
    leg = box(xl0, y_base, zc - 4.5, xl1, max(ys) + 4.5, zc + 4.5)
    xf = (xl1 - 14.0, xl1) if facing < 0 else (xl0, xl0 + 14.0)
    foot = box(xf[0], y_base, zc - 4.5, xf[1], y_base + T_BRK, zc + 4.5)
    _add(parts, "comp_metal@ctrl_brk", leg + foot)
    x_hole = (xf[0] + 4.5) if facing < 0 else (xf[1] - 4.5)
    return _close(parts), [(x_hole, zc)]


# ---------------------------------------------------------------- FRONT boards
FRONT_GAP = 3.0         # FRONT-L panel side 3 mm behind the panel's inner face (LED light-pipe length)


def front_left(x_right, z_panel, y_top=83.0, tab=None, t_tab=1.5):
    """FRONT-L parallel to the front panel (inner face at z_panel), seen from the rear as in the layout:
    panel x = x_right - bx, y = y_top - by (x_right = -188 on the 19", -75 on the 10"). Panel side = B.Cu.
    Returns (parts, panel holes as (x, y)); the holes take PEM SO-M3-3 standoffs, except `tab` (x, y): that hole
    sits on a tray front tab (t_tab thick) whose panel stud carries the board on a spacer instead."""
    kb = KICAD["front_l"]
    W, H = kb["size"]
    zb1 = z_panel - FRONT_GAP
    zb0 = zb1 - T_PCB
    pcb = box(x_right - W, y_top - H, zb0, x_right, y_top, zb1)
    for (cx, cy, r) in kb["cutouts"]:
        pcb -= cyl_z(x_right - cx, y_top - cy, r, zb0 - 1, zb1 + 1)
    parts = {}
    _add(parts, "pcb@frontl", pcb)
    for c in kb["comps"]:
        u0, v0, u1, v1 = c["box"]
        z0, z1 = (zb0 - c["h"], zb0) if c["side"] == "F" else (zb1, zb1 + c["h"])
        _add(parts, f"{c['style']}@frontl", box(x_right - u1, y_top - v1, z0, x_right - u0, y_top - v0, z1))
    holes = [(x_right - hx, y_top - hy) for (hx, hy) in kb["holes"]]
    for (hx, hy) in holes:
        zs = z_panel - t_tab if tab is not None and abs(hx - tab[0]) < 0.01 and abs(hy - tab[1]) < 0.01 else z_panel
        _add(parts, "comp_metal@frontl_so", cyl_z(hx, hy, 2.5, zb1, zs))
    return _close(parts), holes


def front_usb(x_left, z_panel, y_pcb_top=41.4, spacer=3.0):
    """FRONT-U lying flat, component side up, USB-C on the panel edge (layout y = 0), PCB top at y_pcb_top
    (USB-C centre ~1.6 above it). Held at its two rear M3 holes on 3 mm spacers by a 1.5 mm L-bracket whose
    upright is fixed to the panel on two PEM FH-M3 studs. Returns (parts, panel stud holes as (x, y))."""
    kb = KICAD["front_u"]
    W, H = kb["size"]
    z0 = z_panel - 0.75 - H                            # courtyard of the receptacle mouth stays off the panel
    f, _ = _rot(180, W, H)
    yb = y_pcb_top - T_PCB
    parts = {}
    _add(parts, "pcb@frontu", box(x_left, yb, z0, x_left + W, y_pcb_top, z0 + H))
    for c in kb["comps"]:
        (a0, b0), (a1, b1) = f(c["box"][0], c["box"][1]), f(c["box"][2], c["box"][3])
        y0, y1 = (y_pcb_top, y_pcb_top + c["h"]) if c["side"] == "F" else (yb - c["h"], yb)
        _add(parts, f"{c['style']}@frontu", box(x_left + min(a0, a1), y0, z0 + min(b0, b1), x_left + max(a0, a1), y1, z0 + max(b0, b1)))
    yt = yb - spacer                                   # bracket top
    zh = min(z0 + f(hx, hy)[1] for hx, hy in kb["holes"])
    brk = box(x_left, yt - T_BRK, zh - 4.0, x_left + W, yt, z_panel)                    # under the board
    brk += box(x_left, yt - 12.0, z_panel - T_BRK, x_left + W, yt, z_panel)              # upright on the panel
    _add(parts, "comp_metal@frontu_brk", brk)
    for (hx, hy) in kb["holes"]:
        dx, dz = f(hx, hy)
        _add(parts, "comp_metal@frontu_so",
             Pos(x_left + dx, yt, z0 + dz) * Rot(-90, 0, 0) * Cylinder(2.5, spacer, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    studs = [(x_left + 6.0, yt - 6.0), (x_left + W - 6.0, yt - 6.0)]
    return _close(parts), studs


def breaker(x, y, z_panel, depth=30.0):
    """40 A DC panel breaker envelope (26 x 20 face) behind a rear panel at z_panel (going +Z inside)."""
    return {"breaker@bat": box(x - 13, y - 10, z_panel, x + 13, y + 10, z_panel + depth),
            "breaker_lever@bat": box(x - 8, y - 6, z_panel - 6, x + 8, y + 6, z_panel)}
