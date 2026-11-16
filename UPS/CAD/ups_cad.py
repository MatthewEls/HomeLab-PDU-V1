"""
HomeLab PDU – battery backup (UPS) module: concept CAD.

Builds our new parts on top of ShrikeLab's existing enclosures (his trays, lids and panel
outlines are reused as-is) and writes:
  UPS/CAD/step/   STEP files of the new parts (for printing / further CAD work)
  UPS/CAD/build/  STL files of every part placed in world coordinates, plus scene.json files
                  for the renderer (render/render.js)

World frame = his tray frame: X across (centred), Y up (tray floor top at Y=0), Z depth (+Z = front).
All dimensions in mm. This is a layout/fit study, not a manufacturing model: the PCB and BMS are
blocks with representative components, and cell holders are simplified.

Run:  /opt/eda/bin/python UPS/CAD/ups_cad.py
"""
import json
import math
import os
from pathlib import Path

from build123d import (Align, Axis, Box, Circle, Cylinder, Location, Plane, Pos, RegularPolygon,
                       Rot, Spline, Text, export_step, export_stl, extrude, fillet,
                       import_step, import_stl, sweep)

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
HIS = REPO / "ASSEMBLY" / "CAD"
BUILD = HERE / "build"
STEP = HERE / "step"
MIN = (Align.MIN, Align.MIN, Align.MIN)
CEN = (Align.CENTER, Align.CENTER, Align.CENTER)
FONT = "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"

# ---------------------------------------------------------------- cell / pack constants
CELL_D, CELL_L = 32.0, 70.5      # LiFePO4 32700 (typ. 32.2 x 70.5 incl. tab)
PITCH = 33.0                     # row pitch in holder (cell + 1 mm rib)
WALL = 3.0                       # holder wall thickness between cell ends
CELL_Y = 1.5 + CELL_D / 2        # cell axis height above tray floor (1.5 mm holder base)


def box(x0, y0, z0, x1, y1, z1):
    """Axis-aligned box from two corners."""
    return Pos(min(x0, x1), min(y0, y1), min(z0, z1)) * Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), align=MIN)


def cyl_z(cx, cy, r, z0, z1):
    return Pos(cx, cy, min(z0, z1)) * Cylinder(r, abs(z1 - z0), align=(Align.CENTER, Align.CENTER, Align.MIN))


def cyl_x(x0, x1, cy, cz, r):
    return Pos(min(x0, x1), cy, cz) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0), align=(Align.CENTER, Align.CENTER, Align.MIN))


def slot_z(cx, cy, length, width, z0, z1):
    """Obround through-slot along Z, long axis X."""
    s = box(cx - (length - width) / 2, cy - width / 2, z0, cx + (length - width) / 2, cy + width / 2, z1)
    for sx in (-1, 1):
        s += cyl_z(cx + sx * (length - width) / 2, cy, width / 2, z0, z1)
    return s


def rounded_rect_z(cx, cy, w, h, r, z0, z1):
    b = box(cx - w / 2, cy - h / 2, z0, cx + w / 2, cy + h / 2, z1)
    return fillet(b.edges().filter_by(Axis.Z), r) if r > 0 else b


def hex_field(x0, x1, y0, y1, r, gap, z0, z1):
    """Honeycomb vent cutters (pointy-top hexes) filling a rectangle, like his rear panels."""
    out = None
    dx = r * math.sqrt(3) + gap
    dy = 1.5 * r + gap * math.sqrt(3) / 2
    row, y = 0, y0 + r
    while y + r <= y1 + 1e-6:
        x = x0 + dx / 2 + (dx / 2 if row % 2 else 0)
        while x + dx / 2 <= x1 + 1e-6:
            h = extrude(Plane.XY.offset(z0) * Pos(x, y) * Rot(0, 0, 30) * RegularPolygon(r, 6), amount=z1 - z0)
            out = h if out is None else out + h
            x += dx
        y += dy
        row += 1
    return out


def vent_fill(x0, x1, y0, y1, keepouts, z0, z1, r=3.6, gap=1.7, margin=2.5):
    """Honeycomb vents over a whole panel area, skipping any hex that would touch a keep-out
    rectangle (connector cut-outs, screw holes, labels, stiffening bands) plus `margin`."""
    ko = [(a - margin, b - margin, c + margin, d + margin) for a, b, c, d in keepouts]
    hw, hh = r * math.sqrt(3) / 2, r
    dx = 2 * hw + gap
    dy = 1.5 * r + gap * math.sqrt(3) / 2
    out, row, y = None, 0, y0 + hh
    while y + hh <= y1 + 1e-6:
        x = x0 + hw + (dx / 2 if row % 2 else 0)
        while x + hw <= x1 + 1e-6:
            if not any(x + hw > a and x - hw < c and y + hh > b and y - hh < d for a, b, c, d in ko):
                h = extrude(Plane.XY.offset(z0) * Pos(x, y) * Rot(0, 0, 30) * RegularPolygon(r, 6), amount=z1 - z0)
                out = h if out is None else out + h
            x += dx
        y += dy
        row += 1
    return out


def fan_grille(cx, cy, z0, z1):
    """His front-panel fan grille style: three ring slots broken by four spokes."""
    rings = None
    for r1, r2 in ((5.5, 8.5), (11.0, 14.0), (16.5, 19.0)):
        ring = cyl_z(cx, cy, r2, z0, z1) - cyl_z(cx, cy, r1, z0 - 1, z1 + 1)
        rings = ring if rings is None else rings + ring
    for a in (45, 135):
        rings -= Pos(cx, cy, (z0 + z1) / 2) * Rot(0, 0, a) * Box(60, 3.0, z1 - z0 + 2)
    return rings


def text_z(s, size, cx, cy, z, depth):
    """Raised/engraved text on a plane facing +Z (front)."""
    try:
        t = Text(s, font_size=size, font_path=FONT, align=(Align.CENTER, Align.CENTER))
        return extrude(Plane.XY.offset(z) * Pos(cx, cy) * t, amount=depth)
    except Exception as e:  # font problems should never break the build
        print("text skipped:", e)
        return None


def text_rear(s, size, cx, cy, z, depth):
    """Text readable from the rear (plane facing -Z)."""
    try:
        t = Text(s, font_size=size, font_path=FONT, align=(Align.CENTER, Align.CENTER))
        pl = Plane(origin=(cx, cy, z), x_dir=(-1, 0, 0), z_dir=(0, 0, -1))
        return extrude(pl * t, amount=depth)
    except Exception as e:
        print("text skipped:", e)
        return None


# ---------------------------------------------------------------- generic sub-parts
def lfp_cell_x(x0, cy, cz):
    """32700 cell lying along +X from x0: shrink wrap body + exposed end caps."""
    body = cyl_x(x0 + 0.6, x0 + CELL_L - 0.6, cy, cz, CELL_D / 2)
    caps = cyl_x(x0, x0 + 0.6, cy, cz, 6) + cyl_x(x0 + CELL_L - 0.6, x0 + CELL_L, cy, cz, 11)
    return body, caps


def fan40(cx, cy, z_back, z_front):
    """40 mm fan modelled on the Noctua NF-A4x20 / NF-A4x10 (axis along Z):
    rounded frame with a flared inlet and 4 x M3 corner holes at 32 mm pitch, 9 swept blades,
    a capped hub and 4 motor struts on the back. Returns (frame, rotor)."""
    t = z_front - z_back
    frame = box(cx - 20, cy - 20, z_back, cx + 20, cy + 20, z_front)
    frame = fillet(frame.edges().filter_by(Axis.Z), 3.0)
    frame -= cyl_z(cx, cy, 18.9, z_back - 1, z_front + 1)
    frame -= cyl_z(cx, cy, 19.6, z_front - 1.2, z_front + 1)                   # inlet flare
    for sx in (-1, 1):
        for sy in (-1, 1):
            frame -= cyl_z(cx + sx * 16, cy + sy * 16, 1.7, z_back - 1, z_front + 1)
            frame -= box(cx + sx * 16 - 3.2, cy + sy * 16 - 3.2, z_back + 2.2, cx + sx * 16 + 3.2, cy + sy * 16 + 3.2,
                         z_front - 2.2) - cyl_z(cx + sx * 16, cy + sy * 16, 3.0, z_back, z_front)   # pocketed corners
    for a in (45, 135, 225, 315):                                                # motor struts (rear)
        frame += Pos(cx, cy, z_back + 1.0) * Rot(0, 0, a) * Pos(12, 0, 0) * Box(15, 1.6, 2.0)
    frame += cyl_z(cx, cy, 8.6, z_back, z_back + 2.0)                            # motor mount
    rotor = cyl_z(cx, cy, 7.8, z_back + 2.2, z_front - 0.6)                      # hub
    rotor = fillet(rotor.edges().group_by(Axis.Z)[-1], 1.5)
    zm = (z_back + z_front) / 2
    bl = min(t - 3.0, 14.0)
    for i in range(9):                                                           # 9 swept blades
        a = i * 40.0
        rotor += Pos(cx, cy, zm) * Rot(0, 0, a) * Pos(13.2, 0, 0) * Rot(0, 0, 12) * Rot(34, 0, 0) * Box(10.6, 1.0, bl)
    return frame, rotor


def pcb_block(x0, z0, x1, z1, y_top_of_floor=0.0, standoff=5.0):
    """Board outline at a given standoff height. Returns (board, top_z_y)."""
    y0 = y_top_of_floor + standoff
    return box(x0, y0, z0, x1, y0 + 1.6, z1), y0 + 1.6


def xt60_pcb(cx, y, z_face, depth=20.0):
    """XT60 right-angle PCB socket, mating face pointing -Z (to the rear panel)."""
    body = box(cx - 7.8, y, z_face, cx + 7.8, y + 8.2, z_face + depth)
    body = fillet(body.edges().filter_by(Axis.Z).group_by(Axis.Y)[-1], 2.0)
    return body - box(cx - 6, y + 1.2, z_face - 1, cx + 6, y + 7.0, z_face + 6)


def rj45(cx, y, z_face):
    shell = box(cx - 8, y, z_face, cx + 8, y + 13.5, z_face + 21)
    return shell - box(cx - 5.9, y + 2.5, z_face - 1, cx + 5.9, y + 10.5, z_face + 10)


# ---------------------------------------------------------------- the UPS electronics
def main_pcb(x0, z0, x1, z1, along="z", connectors=True, rj45_u=None):
    """Main UPS board with representative components (layout study, not the real PCB).

    Components are placed in board-local (u, v): u runs along the board's long axis, v across it.
    along="z": u = depth from the rear edge (10" column board). along="x": u = X from the left end,
    v = depth back from the front edge (19" strip board). Returns dict of part-name -> shape.
    """
    parts = {}
    board, yt = pcb_block(x0, z0, x1, z1)
    W = (x1 - x0) if along == "z" else (z1 - z0)

    def m(u, v):
        return (x0 + v, z0 + u) if along == "z" else (x0 + u, z1 - v)

    def blk(u0, v0, du, dv, h):
        (ax, az), (bx, bz) = m(u0, v0), m(u0 + du, v0 + dv)
        return box(ax, yt, az, bx, yt + h, bz)

    def cap(u, v, r=5.0, h=10.5):
        cx, cz = m(u, v)
        return Pos(cx, yt, cz) * Rot(-90, 0, 0) * Cylinder(r, h, align=(Align.CENTER, Align.CENTER, Align.MIN))

    for (u, v) in ((3, 3), (3, W - 3)):
        cx, cz = m(u, v)
        board -= box(cx - 1.6, yt - 2, cz - 1.6, cx + 1.6, yt + 1, cz + 1.6)
    parts["pcb"] = board
    black, caps, mag, ylw, metal, red = [], [], [], [], [], []
    if connectors:                       # rear edge: XT60 24V IN, XT60 24V OUT, RJ45
        xa, xb, xc = x0 + 9.5, x0 + 28.5, x1 - 9.5
        ylw += [xt60_pcb(xa, yt, z0 - 2), xt60_pcb(xb, yt, z0 - 2)]
        metal.append(rj45(xc, yt, z0 - 2))
        parts["_conn_x"] = (xa, xb, xc, yt)
    if rj45_u is not None:               # 19": RJ45 on the rear edge of a strip board
        cx, _ = m(rj45_u, 0)
        metal.append(rj45(cx, yt, z0 - 2))
    # BQ25822 charge/backup stage
    mag.append(fillet(blk(30, 4, 17, 17, 10).edges().filter_by(Axis.Y), 2))
    for (u, v) in ((30, 24), (39, 24), (30, 31), (39, 31)):
        black.append(blk(u, v, 6, 5, 1.1))                       # power FETs (5x6)
    black.append(blk(49, 24, 6, 6, 0.9))                         # BQ25822 (VQFN-36)
    metal += [blk(30, 38, 3.2, 6.3, 0.8), blk(36, 38, 3.2, 6.3, 0.8)]   # 2.5 mOhm shunts
    caps += [cap(57, 6), cap(57, 17), cap(68, 6), cap(68, 17)]   # bulk caps
    # LM74700 ideal diode + FET, LM5069 hot-swap + FET + shunt, INA228
    black += [blk(75, 4, 6, 5, 1.1), blk(77, 11, 3, 3, 1.0)]
    black += [blk(75, 22, 6, 5, 1.1), blk(76, 29, 4, 4, 1.0)]
    metal.append(blk(84, 22, 3.2, 6.3, 0.8))
    black.append(blk(84, 31, 3, 3, 0.9))
    red.append(blk(88, 4, 5, 11, 9))                              # pack fuse holder
    # controller: ESP32-S3-WROOM-1, W5500, 3V3 buck
    metal.append(blk(96, W - 21, 25.5, 18, 3.1))
    black.append(blk(24, W - 16, 7, 7, 0.9))
    black.append(blk(84, 38, 4, 4, 1.4))
    for k, v in (("comp_black", black), ("comp_cap", caps), ("comp_inductor", mag), ("comp_xt60", ylw),
                 ("comp_metal", metal), ("comp_red", red)):
        acc = None
        for s in v:
            acc = s if acc is None else acc + s
        if acc is not None:
            parts[k] = acc
    return parts


JACK_D = 8.2          # 5.5 x 2.1 mm panel barrel jack, M8 thread (DC-099 style) - verify part


def dc_out_board(x0, z0, x1, z1):
    """DC-output board (~70 x 74 mm): 53.5V boost (LM5155 + FET), 12V buck (LMR33630),
    2 x AUX buck-boost (TPS55288, I2C 0.8-22V), 6 x eFuse (TPS1663), harness header.
    Representative blocks only. Returns dict of part-name -> shape."""
    board, yt = pcb_block(x0, z0, x1, z1)
    p = {"pcb@dc": board}
    mag = [fillet(box(x0 + 4, yt, z0 + 6, x0 + 26, yt + 12, z0 + 28).edges().filter_by(Axis.Y), 2),   # boost L
           box(x0 + 32, yt, z0 + 6, x0 + 42, yt + 5, z0 + 16),                                       # 12V L
           box(x0 + 48, yt, z0 + 6, x0 + 55, yt + 5, z0 + 13), box(x0 + 48, yt, z0 + 18, x0 + 55, yt + 5, z0 + 25)]
    caps = [Pos(x0 + 10 + i * 12, yt, z0 + 40) * Rot(-90, 0, 0) * Cylinder(5, 12.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
            for i in range(2)]
    blk = [box(x0 + 30, yt, z0 + 22, x0 + 35, yt + 1.1, z0 + 28), box(x0 + 30, yt, z0 + 30, x0 + 36, yt + 2.3, z0 + 34)]
    blk += [box(x0 + 40 + (i % 3) * 9, yt, z0 + 34 + (i // 3) * 8, x0 + 44 + (i % 3) * 9, yt + 1.0, z0 + 37 + (i // 3) * 8)
            for i in range(6)]                                                                    # 6 x eFuse
    blk += [box(x0 + 36, yt, z0 + 18, x0 + 39, yt + 0.9, z0 + 21), box(x0 + 57, yt, z0 + 16, x0 + 60, yt + 0.9, z0 + 19)]
    hdr = box(x0 + 8, yt, z1 - 10, x1 - 8, yt + 9, z1 - 3)                                         # harness header
    for k, v in (("comp_inductor@dc", mag), ("comp_cap@dc", caps), ("comp_black@dc", blk)):
        acc = None
        for sh in v:
            acc = sh if acc is None else acc + sh
        p[k] = acc
    p["bms_hdr@dc"] = hdr
    return p


def barrel_jacks(xs, ys, z_panel_inner, z_panel_outer, inward=True):
    """Panel barrel jack bodies (behind the panel) + nuts (outside). Panel faces -Z (rear)."""
    bodies = nuts = None
    for x in xs:
        for y in ys:
            b = cyl_z(x, y, 4.0, z_panel_inner, z_panel_inner + 12) + box(x - 2, y - 6, z_panel_inner + 4, x + 2, y + 6, z_panel_inner + 13)
            n = Pos(x, y, z_panel_outer - 2.5) * Cylinder(5.6, 2.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
            n -= cyl_z(x, y, 3.2, z_panel_outer - 3, z_panel_outer + 1)
            bodies = b if bodies is None else bodies + b
            nuts = n if nuts is None else nuts + n
    return bodies, nuts


def bms_block(x0, z0, x1, z1):
    """Off-the-shelf smart BMS (JK-style): board + aluminium heatsink + balance header."""
    board = box(x0, 3, z0, x1, 4.6, z1)
    sink = box(x0 + 3, 4.6, z0 + 3, x1 - 3, 11, z1 - 3)
    for i in range(int((x1 - x0 - 8) // 4)):
        sink -= box(x0 + 5 + i * 4, 8, z0 + 2, x0 + 6.5 + i * 4, 12, z1 - 2)
    hdr = box(x0 + 2, 4.6, z1 - 6, x0 + 18, 10, z1 - 1)
    return board, sink, hdr


def pack(x_left, z_rear, cols, rows):
    """cols cells end-to-end along X, rows rows along Z. Returns parts dict + pack extents."""
    cells, caps, nickel = None, None, None
    holders = None
    x = x_left
    xs = []
    for c in range(cols + 1):
        xs.append(x)
        x += WALL + (CELL_L if c < cols else 0)
    z_front = z_rear + rows * PITCH + 2
    for i, hx in enumerate(xs):
        wall = box(hx, 0, z_rear, hx + WALL, 26, z_front)
        for r in range(rows):
            wall -= cyl_x(hx - 1, hx + WALL + 1, CELL_Y, z_rear + 1 + PITCH / 2 + r * PITCH, CELL_D / 2 + 0.3)
        holders = wall if holders is None else holders + wall
    base = box(xs[0], 0, z_rear, xs[-1] + WALL, 1.5, z_front)
    for r in range(rows):
        base -= box(xs[0] + 6, -1, z_rear + 6 + r * PITCH, xs[-1] - 3, 3, z_rear + PITCH - 4 + r * PITCH)
    holders += base
    for c in range(cols):
        for r in range(rows):
            b, e = lfp_cell_x(xs[c] + WALL, CELL_Y, z_rear + 1 + PITCH / 2 + r * PITCH)
            cells = b if cells is None else cells + b
            caps = e if caps is None else caps + e
    # nickel strips on the two outer faces (pairs of rows) – decorative but representative
    for i, hx in enumerate((xs[0] - 0.4, xs[-1] + WALL)):
        for r in range(0 if i == 0 else 1, rows - 1, 2):
            zc0 = z_rear + 1 + PITCH / 2 + r * PITCH
            s = box(hx, CELL_Y - 4, zc0 - 4, hx + 0.4, CELL_Y + 4, zc0 + PITCH + 4)
            nickel = s if nickel is None else nickel + s
    ext = dict(x0=xs[0], x1=xs[-1] + WALL, z0=z_rear, z1=z_front, top=CELL_Y + CELL_D / 2)
    return {"cells": cells, "cell_caps": caps, "holder": holders, "nickel": nickel}, ext


def wire(points, r=2.6):
    path = Spline(*points)
    prof = Plane(origin=path @ 0, z_dir=path % 0) * Circle(r)
    return sweep(prof, path)


def harness(points, r=2.6):
    """A routed cable: straight runs between the waypoints with a rounded bend at each one. Unlike
    wire() (a spline), it never bulges past its waypoints, so it can be clash-checked."""
    from build123d import Sphere, Vector
    out = None
    for a_, b_ in zip(points[:-1], points[1:]):
        va, vb = Vector(*a_), Vector(*b_)
        d = vb - va
        if d.length < 1e-6:
            continue
        seg = Plane(origin=va, z_dir=d) * Cylinder(r, d.length, align=(Align.CENTER, Align.CENTER, Align.MIN))
        out = seg if out is None else out + seg
    for p_ in points[1:-1]:
        out += Pos(*p_) * Sphere(r)
    return out


# ---------------------------------------------------------------- panels (our new parts)
EAR10 = 118.25          # 10" rack hole half-spacing (236.5 mm)
FANS10_X = (-47.5, 47.5)  # 10": his fan positions (symmetric), shared by the PDU and the UPS unit
LEDS10_X = (-97.0, -89.0, -81.0)
BTN10_X = -89.0           # his button position
USBC10_X = 89.0           # USB-C service port, mirror of the button
CTRL10_X, CTRL10_Y = 30.0, 31.0   # UPS rear: GX12-4 control link to the smart PDU board (RS-485)
BANK10_GX_X = 50.0                 # GX12-7 battery-bank bus (CAN), in the electronics column - IN y 10 / OUT y 31
EXP10_XT90_X = 76.0                # XT90 battery expansion (UPS: y 31; banks: IN y 10, OUT y 31)
BANK_IN_Y, BANK_OUT_Y = 10.0, 31.0
FAN10_Z = (104.5, 114.5)           # 10 mm fans (NF-A4x10) so the pack can sit 10 mm forward
FANS19L_X = (-90.0, -38.0)  # 19" Single UPS half
JACKS19S_X = (-105.0, -93.0, -81.0)   # 19" Single: DC jacks on our left rear panel
JACK_Y = (11.0, 30.0)
EAR19 = 232.55          # 19" rack hole half-spacing (465.1 mm)
HOLES_1U = (6.35 - 1, 38.1 - 1)   # EIA 1U hole heights, minus 1 mm because Y=0 is the floor top


def front10():
    """10" UPS front (one-piece sheet metal), on the same grid as his 10" PDU front so the stack lines up:
    [ear] LEDs/button (his button spot) . fan . OLED . fan . label/USB-C [ear]."""
    z0, z1 = 115.2, 118.2
    p = rounded_rect_z(0, 21, 254, 44, 3, z0, z1)
    for sx in (-1, 1):
        for hy in HOLES_1U:
            p -= slot_z(sx * EAR10, hy, 8, 5, z0 - 1, z1 + 1)
    for fx in FANS10_X:
        p -= fan_grille(fx, 21, z0 - 1, z1 + 1)
    p -= rounded_rect_z(0, 23, 43.72, 23.7, 1.0, z0 - 1, z1 + 1) # 1.9" 170x320 IPS bar (locked)
    for x in LEDS10_X:
        p -= cyl_z(x, LED_Y, 1.7, z0 - 1, z1 + 1)                # status LEDs above the button
    p -= cyl_z(BTN10_X, BTN_Y, 8, z0 - 1, z1 + 1)
    p -= rounded_rect_z(USBC10_X, BTN_Y, 9.4, 3.6, 1.6, z0 - 1, z1 + 1)   # USB-C service
    p += box(-105, 0.5, z0 - 6, 105, 2.5, z0) + box(-105, 38.5, z0 - 6, 105, 40.5, z0)
    lab = text_z("BATTERY", 3.2, USBC10_X, 33, z1, 0.6)
    t = text_z("BACKUP", 3.2, USBC10_X, 27, z1, 0.6)
    lab = t if lab is None else (lab + t if t is not None else lab)
    return p, lab


def xt90_cut_local(cx, cy, z0, z1):
    c = rounded_rect_z(cx, cy, 21.5, 11.5, 2.0, z0, z1)
    for s_ in (-1, 1):
        c += cyl_z(cx + s_ * 15.0, cy, 1.65, z0, z1)
    return c


def rear10(conn_x, y_pcb_top):
    """10" UPS rear panel – fits inside the tray like his rear (214 wide), our connector set."""
    z0, z1 = -115.2, -112.2
    p = box(-105.8, -1, z0, 105.8, 42, z1)
    xa, xb, xc = conn_x
    for x in (xa, xb):
        p -= rounded_rect_z(x, y_pcb_top + 4.1, 16.4, 9.0, 1.5, z0 - 1, z1 + 1)
    p -= rounded_rect_z(xc, y_pcb_top + 6.25, 16.6, 13.6, 0.8, z0 - 1, z1 + 1)
    vents = hex_field(-100, -4, 6, 36, 4.2, 2.0, z0 - 1, z1 + 1)          # battery bay
    vents += cyl_z(CTRL10_X, CTRL10_Y, 6.1, z0 - 1, z1 + 1)               # GX12-4 CTRL (RS-485 to the PDU)
    vents += cyl_z(BANK10_GX_X, BANK_OUT_Y, 6.1, z0 - 1, z1 + 1)          # GX12-7 BANK bus (CAN)
    vents += xt90_cut_local(EXP10_XT90_X, BANK_OUT_Y, z0 - 1, z1 + 1)     # XT90 battery expansion
    p -= vents
    p += box(-105.8, -1, z1, -102.8, 42, z1 + 8) + box(102.8, -1, z1, 105.8, 42, z1 + 8)
    labs = None
    for s, x, y in (("24V IN", xa, 23.2), ("24V OUT", xb, 23.2), ("LAN", xc, 23.2), ("CTRL", CTRL10_X, 22.0),
                    ("BANK", BANK10_GX_X, 22.0), ("BATTERY EXP", EXP10_XT90_X, 39.6)):
        t = text_rear(s, 2.8, x, y, z0, 0.5)
        if t is not None:
            labs = t if labs is None else labs + t
    return p, labs


def front19_left(fans_x=FANS19L_X):
    """19" left-half front panel (replaces his blank 19in_Single-Front_2): ears + UPS features, 2 fans."""
    z0, z1 = 135.0, 138.0
    p = rounded_rect_z(-119.6, 21, 243.0, 44, 3, z0, z1)      # X -241.1 .. 1.9, like his Front_2
    for hy in (HOLES_1U[0], 22.225 - 1, HOLES_1U[1]):
        p -= slot_z(-EAR19, hy, 8, 5, z0 - 1, z1 + 1)
    p -= cyl_z(-200, 21, 8, z0 - 1, z1 + 1)                    # button
    p -= rounded_rect_z(-165, 23, 33, 17, 1.5, z0 - 1, z1 + 1)  # OLED
    for x in (-137, -129, -121):
        p -= cyl_z(x, 30, 1.7, z0 - 1, z1 + 1)
    for fx in fans_x:
        p -= fan_grille(fx, 21, z0 - 1, z1 + 1)
    p += box(-216, 0.5, z0 - 4, -6, 2.5, z0) + box(-216, 38.5, z0 - 4, -6, 40.5, z0)
    lab = text_z("BATTERY BACKUP", 3.2, -133, 9.5, z1, 0.6)
    return p, lab


FANS19_X = (-159.0, -70.0, 70.0, 159.0)     # symmetric 19" front fans (his right-half positions, mirrored)
END19_X = 204.0          # LED group / button / USB-C column at each end
LED_Y, BTN_Y = 31.5, 12.0
FAN19_Z = (113.0, 133.0)


def usbc_cut(cx, cy, z0, z1):
    return rounded_rect_z(cx, cy, 9.4, 3.6, 1.6, z0, z1)


def latch_button(cx, cy, z_face):
    """16 mm metal latching button: bezel ring proud of the panel + cap."""
    return cyl_z(cx, cy, 9.5, z_face, z_face + 1.2) - cyl_z(cx, cy, 6.2, z_face + 0.6, z_face + 1.5) \
        + cyl_z(cx, cy, 6.0, z_face - 20, z_face + 0.9)


def front19_full(button=True, usbc=True, oled=True, leds=True, label=None, sublabel=None):
    """One-piece 19" front (Matthew's sheet-metal build), mirror-symmetric about X=0:

        [ear] LEDs/button . fan . fan | OLED | fan . fan . USB-C [ear]

    One button per unit with its LEDs above it (left end); a USB-C service port at the right end."""
    z0, z1 = 135.0, 138.0
    p = rounded_rect_z(0, 21, 483.2, 44, 3, z0, z1)
    for sx in (-1, 1):
        for hy in (HOLES_1U[0], 22.225 - 1, HOLES_1U[1]):
            p -= slot_z(sx * EAR19, hy, 8, 5, z0 - 1, z1 + 1)
    for fx in FANS19_X:
        p -= fan_grille(fx, 21, z0 - 1, z1 + 1)
    ui = {}
    if button:
        p -= cyl_z(-END19_X, BTN_Y, 8, z0 - 1, z1 + 1)
        ui["button"] = latch_button(-END19_X, BTN_Y, z1)
    if usbc:
        p -= usbc_cut(END19_X, BTN_Y, z0 - 1, z1 + 1)
        ui["comp_black@usbc"] = box(END19_X - 4.5, BTN_Y - 1.6, z0 - 14, END19_X + 4.5, BTN_Y + 1.6, z0)
        ui["comp_metal@usbc"] = box(END19_X - 6.5, BTN_Y - 4.5, z0 - 16, END19_X + 6.5, BTN_Y + 4.5, z0 - 2)
    if oled:
        p -= rounded_rect_z(0, 23, 43.72, 23.7, 1.0, z0 - 1, z1 + 1)   # 1.9" IPS bar (locked)
        for k, v in oled_and_leds(0, 23, z0, (), 30):
            ui[k] = v
    if leds:     # one LED group, above the button only
        for i, key in enumerate(("led_g", "led_a", "led_r")):
            x = -END19_X + (i - 1) * 8
            p -= cyl_z(x, LED_Y, 1.7, z0 - 1, z1 + 1)
            ui[f"{key}@L"] = cyl_z(x, LED_Y, 1.5, z0 - 3, z1 + 0.6)
    p += box(-216, 0.5, z0 - 4, 216, 2.5, z0) + box(-216, 38.5, z0 - 4, 216, 40.5, z0)
    lab = None
    if label:
        lab = text_z(label, 4.2 if not oled else 3.0, 0, 9 if oled else 25, z1, 0.6)
    if sublabel:
        t = text_z(sublabel, 2.6, 0, 15, z1, 0.6)
        lab = t if lab is None else lab + t
    return p, lab, ui


def rear19_left(conn_x, y_pcb_top):
    """19" left-half rear panel (mirror of his Rear_1 position): XT60 IN/OUT, LAN, vents."""
    z0, z1 = -135.0, -132.0
    p = box(-219.4, -1, z0, -4.0, 42, z1)
    xa, xb, xc = conn_x
    for x in (xa, xb):
        p -= rounded_rect_z(x, y_pcb_top + 4.1, 16.4, 9.0, 1.5, z0 - 1, z1 + 1)
    p -= rounded_rect_z(xc, y_pcb_top + 6.25, 16.6, 13.6, 0.8, z0 - 1, z1 + 1)
    p -= hex_field(-212, -114, 6, 36, 4.2, 2.0, z0 - 1, z1 + 1)
    for x in JACKS19S_X:
        for y in JACK_Y:
            p -= cyl_z(x, y, JACK_D / 2, z0 - 1, z1 + 1)
    p -= hex_field(-66, -8, 27, 39, 3.6, 1.8, z0 - 1, z1 + 1)
    labs = None
    for t_, x in (("24V IN", xa), ("24V OUT", xb), ("LAN", xc)):
        t = text_rear(t_, 2.8, x, 23.2, z0, 0.5)
        if t is not None:
            labs = t if labs is None else labs + t
    return p, labs


# ---------------------------------------------------------------- his parts (reused unchanged)
def his_step(rel, **mv):
    s = import_step(str(HIS / rel))
    return s.moved(Location((mv.get("x", 0), mv.get("y", 0), mv.get("z", 0))))


def his_stl(rel, x=0.0, y=0.0, z=0.0, rot_y=0.0):
    s = import_stl(str(HIS / rel))
    if rot_y:
        s = s.rotate(Axis.Y, rot_y)
    return s.moved(Location((x, y, z)))


def his_psu(x0, z0, terminals="rear"):
    """HRP-300 model, long axis along Z, placed with min corner at (x0, 0, z0).

    Mean Well: the fan is at the end opposite the terminal block and air flows terminal end -> fan end.
    terminals="rear" (his layout): fan blows out of the front.  terminals="front": fan exhausts at the rear."""
    s = import_step(str(HIS / "Universal" / "HRP-300.stp")).rotate(Axis.X, -90).rotate(Axis.Y, -90)  # terminals to the rear
    if terminals == "front":
        s = s.rotate(Axis.Y, 180)
    b = s.bounding_box()
    return s.moved(Location((x0 - b.min.X, -b.min.Y, z0 - b.min.Z)))


# ---------------------------------------------------------------- assemblies
COL = {
    "tray": dict(color="#4a5059", metal=0.55, rough=0.45),
    "lid": dict(color="#4a5059", metal=0.55, rough=0.45),
    "lid_glass": dict(color="#9fb3c8", opacity=0.18, metal=0.0, rough=0.1, noedges=True, nobox=True),
    "panel": dict(color="#1c1e22", metal=0.0, rough=0.7),
    "panel_his": dict(color="#1c1e22", metal=0.0, rough=0.7),
    "label": dict(color="#e8eef3", rough=0.5, noedges=True),
    "cells": dict(color="#1f86c7", metal=0.15, rough=0.35),
    "cell_caps": dict(color="#c9ced3", metal=0.9, rough=0.3),
    "holder": dict(color="#f08a24", rough=0.65),
    "nickel": dict(color="#d9dde0", metal=0.95, rough=0.25),
    "pcb": dict(color="#1d7a46", rough=0.55),
    "comp_black": dict(color="#151515", rough=0.5),
    "comp_cap": dict(color="#7a8691", metal=0.7, rough=0.3),
    "comp_inductor": dict(color="#2e3236", metal=0.3, rough=0.5),
    "comp_xt60": dict(color="#f2c200", rough=0.45),
    "comp_metal": dict(color="#cfd4d8", metal=0.9, rough=0.25),
    "comp_red": dict(color="#d0302b", rough=0.5),
    "bms_board": dict(color="#1d3f8f", rough=0.5),
    "bms_sink": dict(color="#b8bec4", metal=0.85, rough=0.35),
    "bms_hdr": dict(color="#f4f4f0", rough=0.6),
    "fan_frame": dict(color="#b98d74", rough=0.6),
    "fan_hub": dict(color="#6a4a3c", rough=0.6),
    "wire_red": dict(color="#c4161c", rough=0.5, noedges=True),
    "wire_black": dict(color="#1a1a1a", rough=0.5, noedges=True),
    "oled": dict(color="#05080b", metal=0.2, rough=0.15),
    "oled_px": dict(color="#38d6ff", rough=0.4, noedges=True),
    "led_g": dict(color="#29e36a", rough=0.3, noedges=True),
    "led_a": dict(color="#ffb020", rough=0.3, noedges=True),
    "led_r": dict(color="#ff3b3b", rough=0.3, noedges=True),
    "button": dict(color="#c8ccd0", metal=0.9, rough=0.25),
    "psu": dict(color="#c7cacd", metal=0.8, rough=0.35),
    "pdu_pcb": dict(color="#2e8b57", rough=0.55),
    "his_internal": dict(color="#47a8e0", rough=0.6),
}


class Scene:
    def __init__(self, name):
        self.name, self.parts = name, []
        (BUILD / name).mkdir(parents=True, exist_ok=True)

    def add(self, key, shape, style=None, dy=0.0):
        if shape is None:
            return
        if dy:
            shape = shape.moved(Location((0, dy, 0)))
        f = f"{key}.stl"
        export_stl(shape, str(BUILD / self.name / f), tolerance=0.05, angular_tolerance=0.15)
        entry = {"file": f, **COL.get(style or key, COL.get(key.split("@")[0], {}))}
        self.parts.append(entry)

    def write(self, **cam):
        (BUILD / self.name / "scene.json").write_text(json.dumps({**cam, "parts": self.parts}, indent=1))


def oled_and_leds(cx, cy, z_face, led_xs, led_y):
    """Front display (1.9" 170x320 IPS bar - no OLED, no burn-in) + LED light pipes.
    Returns list of (key, shape)."""
    import detail_parts as D
    out = [(k + ("@disp" if "@" not in k else ""), v) for k, v in D.lcd_display("1.9", cx, cy, z_face).items()]
    for x, key in zip(led_xs, ("led_g", "led_a", "led_r")):
        out.append((key, cyl_z(x, led_y, 1.5, z_face - 3, z_face + 3.6)))
    return out


def build_core(dx=0.0, dz=0.0, pack_dz=0.0):
    """The UPS core shared by both form factors: 6S2P pack, main board, BMS and wiring.

    Laid out in the 10" frame (pack on the left, 57 mm electronics column on the right, board
    connectors on the rear edge), then shifted by (dx, dz).
    """
    parts = {}
    pk, ext = pack(-105.0, -106.0, cols=2, rows=6)            # 6S2P, 12 cells (front at Z 94: room for 20 mm fans)
    parts.update(pk)
    px0, px1 = ext["x1"] + 3.0, 104.5                         # electronics column
    board = main_pcb(px0, -110.5, px1, 22.0)
    conn = board.pop("_conn_x")
    parts.update(board)
    parts["bms_board"], parts["bms_sink"], parts["bms_hdr"] = bms_block(px0 + 1, 27, px1 - 1, 86)
    yt = ext["top"] + 2.2
    parts["wire_red"] = wire([(ext["x1"] - 6, yt, ext["z1"] - 4), (px0 + 4, yt, ext["z1"] - 6), (px0 + 9, 12, 84)])
    parts["wire_black"] = (wire([(ext["x1"] - 16, yt, ext["z1"] - 3), (px0 + 2, yt + 1.5, ext["z1"] - 1),
                                 (px0 + 20, 12, 85)])
                           + wire([(px0 + 30, 11, 28), (px0 + 30, 12, 24), (px0 + 26, 9, 18)], r=2.2))
    if pack_dz:     # move only the pack (and its leads' start) forward, e.g. to clear rear jacks
        for k in ("cells", "cell_caps", "holder", "nickel"):
            parts[k] = parts[k].moved(Location((0, 0, pack_dz)))
        parts["wire_red"] = wire([(ext["x1"] - 6, yt, ext["z1"] - 4 + pack_dz), (px0 + 4, yt, 86), (px0 + 9, 12, 84)])
        parts["wire_black"] = (wire([(ext["x1"] - 16, yt, ext["z1"] - 3 + pack_dz), (px0 + 2, yt + 1.5, 88),
                                     (px0 + 20, 12, 85)])
                               + wire([(px0 + 30, 11, 28), (px0 + 30, 12, 24), (px0 + 26, 9, 18)], r=2.2))
        ext = {**ext, "z0": ext["z0"] + pack_dz, "z1": ext["z1"] + pack_dz}
    if dx or dz:
        parts = {k: v.moved(Location((dx, 0, dz))) for k, v in parts.items()}
    ext = {**ext, "x0": ext["x0"] + dx, "x1": ext["x1"] + dx, "z0": ext["z0"] + dz, "z1": ext["z1"] + dz}
    conn = (conn[0] + dx, conn[1] + dx, conn[2] + dx, conn[3])
    return parts, ext, conn


def build_ups10():
    """10" stand-alone UPS unit in his 10in_Single tray (230.5 deep)."""
    parts = {}
    parts["tray"] = his_step("10in_Single/Metal_Tray.STEP")
    parts["lid"] = his_step("10in_Single/Metal_Lid.STEP", y=43)
    core, ext, conn = build_core(pack_dz=10.0)        # pack forward: room for expansion connectors behind it
    parts.update(core)
    fans = [fan40(fx, 21, *FAN10_Z) for fx in FANS10_X]
    parts["fan_frame"], parts["fan_hub"] = fans[0][0] + fans[1][0], fans[0][1] + fans[1][1]
    parts["panel"], parts["label"] = front10()
    parts["panel@rear"], parts["label@rear"] = rear10(conn[:3], conn[3])
    for k, v in oled_and_leds(0, 23, 115.2, LEDS10_X, LED_Y):
        parts[k] = v
    parts["button"] = latch_button(BTN10_X, BTN_Y, 118.2)
    parts["comp_black@usbc"] = box(USBC10_X - 4.5, BTN_Y - 1.6, 101, USBC10_X + 4.5, BTN_Y + 1.6, 115.2)
    parts["comp_metal@usbc"] = box(USBC10_X - 6.5, BTN_Y - 4.5, 99, USBC10_X + 6.5, BTN_Y + 4.5, 113.2)
    parts["gx12@ctrl"] = (Pos(CTRL10_X, CTRL10_Y, -112.2) * Cylinder(6, 15, align=(Align.CENTER, Align.CENTER, Align.MIN))
                          + Pos(BANK10_GX_X, BANK_OUT_Y, -112.2) * Cylinder(6, 15, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    parts["comp_xt60@exp"] = box(EXP10_XT90_X - 10.5, BANK_OUT_Y - 5.5, -112.2, EXP10_XT90_X + 10.5, BANK_OUT_Y + 5.5, -94)
    return parts, ext, conn


def build_pdu10(dy):
    """His 10" Single PDU, closed, placed dy above (for the stack render)."""
    p = {}
    p["tray"] = his_step("10in_Single/Metal_Tray.STEP", y=dy)
    p["lid"] = his_step("10in_Single/Metal_Lid.STEP", y=dy + 43)
    p["panel_his"] = his_stl("10in_Single/10in_Single-Front.stl", x=-127, y=dy - 1)
    p["panel_his@rear"] = his_stl("10in_Single/10in_Single-Rear.stl", rot_y=180, x=107, y=dy - 1, z=-82.9)
    return p


def build_19():
    """His 19in_Single with the same UPS core in the empty left half (interior X -219..-4)."""
    parts = {}
    parts["tray"] = his_step("19in_Single/19in_Single-Tray.stp")
    parts["lid_glass"] = his_step("19in_Single/19in_Single-Lid.stp", y=43)
    # his PDU half (right): rear, internal wall, PSU, simplified PDU board (front is our one-piece panel)
    parts["panel_his@rear"] = his_stl("19in_Single/19in_Single-Rear_1.stl", x=-3.0, z=-135)
    parts["his_internal"] = import_stl(str(HERE / "his_mods" / "19in_Single-Internal_UPS.stl")).moved(Location((-4, 0, -122)))
    parts["psu"] = his_psu(82.0, -104.0)
    parts["pdu_pcb"] = box(12, 8, -118, 78, 9.6, 30)
    # UPS half (left): same core as the 10" unit
    core, ext, conn = build_core(dx=-114.0, dz=-19.5, pack_dz=13.0)
    parts.update(core)
    fans = [fan40(fx, 21, *FAN19_Z) for fx in FANS19_X]
    parts["fan_frame"] = fans[0][0] + fans[1][0] + fans[2][0] + fans[3][0]
    parts["fan_hub"] = fans[0][1] + fans[1][1] + fans[2][1] + fans[3][1]
    parts["panel"], parts["label"], ui = front19_full(label="HOMELAB PDU + BATTERY BACKUP")
    parts.update(ui)
    parts["panel@rear"], parts["label@rear"] = rear19_left(conn[:3], conn[3])
    # DC-output board in the free front area of his PDU half; jacks on our left rear panel
    for k, v in dc_out_board(6.0, 34.0, 76.0, 106.0).items():
        parts[k] = v
    jb, jn = barrel_jacks(JACKS19S_X, JACK_Y, -132.0, -135.0)
    parts["comp_black@jacks"], parts["comp_metal@jacknuts"] = jb, jn
    parts["wire_black@dcharness"] = wire([(40, 15, 99), (10, 30, 92), (-4, 30, 85), (-30, 37, 60), (-66, 37, -40),
                                          (-90, 36, -110), (-93, 30, -118)], r=3.2)
    # internal 24V links: PSU -> UPS IN, UPS OUT -> PDU board (over the internal wall)
    xa, xb = conn[0], conn[1]
    parts["wire_red@link"] = (wire([(xa, 12, -127), (xa + 10, 37, -126), (40, 37, -126), (95, 20, -104)], r=2.4)
                              + wire([(xb, 16, -127), (xb + 10, 38, -129), (20, 38, -124), (30, 12, -112)], r=2.4))
    return parts, ext


def write_scene(name, parts, dy=0.0, extra=None, **cam):
    sc = Scene(name)
    for k, v in parts.items():
        style = k.split("@")[0]
        sc.add(k.replace("@", "_"), v, style=style, dy=dy)
    if extra:
        for k, v in extra.items():
            sc.add("pdu_" + k.replace("@", "_"), v, style=k.split("@")[0])
    sc.write(**cam)


def main():
    BUILD.mkdir(exist_ok=True)
    STEP.mkdir(exist_ok=True)
    ups, ext, conn = build_ups10()
    print("10in pack extents:", {k: round(v, 1) for k, v in ext.items()})
    print("10in connectors x:", [round(c, 1) for c in conn[:3]])
    # STEP files of our new printable/mechanical parts
    export_step(ups["panel"], str(STEP / "10in_UPS-Front.step"))
    export_step(ups["panel@rear"], str(STEP / "10in_UPS-Rear.step"))
    export_step(ups["holder"], str(STEP / "UPS-CellHolder_6S2P.step"))

    inner = {k: v for k, v in ups.items() if k != "lid"}
    write_scene("ups10_internal", inner, width=1600, height=1000, view=[-0.75, 1.05, 1.0], fov=26, dist=0.92)
    write_scene("ups10_front", ups, width=1600, height=1000, view=[-0.65, 0.42, 1.0], fov=26, dist=0.95)
    write_scene("ups10_rear", ups, width=1600, height=1000, view=[0.7, 0.45, -1.0], fov=26, dist=0.95)
    write_scene("stack10", ups, extra=build_pdu10(44.45), width=1600, height=1100, view=[-0.6, 0.5, 1.0], fov=26, dist=0.95)
    write_scene("stack10_rear", ups, extra=build_pdu10(44.45), width=1600, height=1100, view=[0.6, 0.45, -1.0], fov=26, dist=0.95)

    p19, ext19 = build_19()
    print("19in pack extents:", {k: round(v, 1) for k, v in ext19.items()})
    export_step(p19["panel"], str(STEP / "19in_Front_Symmetric_UPS.step"))
    export_step(p19["panel@rear"], str(STEP / "19in_UPS-Rear_Left.step"))
    
    write_scene("ups19_internal", p19, width=1800, height=1000, view=[-0.55, 1.1, 1.0], fov=24, dist=0.9)
    print("done")


if __name__ == "__main__":
    main()
