"""
Detailed models of the off-the-shelf / as-is parts (instead of placeholder blocks).

  his_pdu_board()   ShrikeLab's PDU board: his Edge_Cuts outline (90 x 130) with every component at
                    the position/rotation from his PCBWay position file, bodies sized from each
                    KiCad footprint; MP1584 buck module on headers; optional "smart" v2 changes.
  xpm52c_module()   the 65 W USB-C PD module his design uses (approx. 43.8 x 20 mm, mounted vertically
                    at the board edge, heatsink on the chip, per his assembly photos).
  hrp450()          Mean Well HRP-450 from the datasheet drawing (218 x 105 x 41, terminals at both
                    ends, fan + AC terminal on the AC end). Request Mean Well's STEP to replace it.
  (fans: ups_cad.fan40 is the detailed Noctua NF-A4x20-style fan.)

All parts return dicts of {style-key: shape}; style keys map to colours in ups_cad.COL.
"""
import csv
import math
import sys
from pathlib import Path

from build123d import Align, Axis, Cylinder, Location, Pos, Rot, fillet

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ups_cad as U  # noqa: E402
from ups_cad import box, cyl_z, text_z  # noqa: E402

POS = U.REPO / "PCB" / "PCBWay" / "HomeLab-PSU-V1_positions.csv"
U.COL.update({
    "pcb_his": dict(color="#1d7a46", rough=0.5),
    "pcb_black": dict(color="#15181b", rough=0.45),
    "mlcc": dict(color="#b98c5a", rough=0.6),
    "molex": dict(color="#f1efe8", rough=0.55),
    "pin": dict(color="#d4af37", metal=0.9, rough=0.3),
    "alu_cap": dict(color="#c9ced3", metal=0.85, rough=0.3),
    "heatsink": dict(color="#151515", metal=0.4, rough=0.45),
    "usbc": dict(color="#d6dadd", metal=0.95, rough=0.2),
    "psu_case": dict(color="#c5c9cc", metal=0.85, rough=0.32),
    "terminal": dict(color="#1a1a1a", rough=0.5),
    "screw": dict(color="#b0b5ba", metal=0.95, rough=0.25),
    "label_white": dict(color="#f4f4f4", rough=0.7, noedges=True),
})


def _merge(*shapes):
    acc = None
    for s in shapes:
        if s is not None:
            acc = s if acc is None else acc + s
    return acc


def _body(x, y, w, d, h, rot=0.0, z0=1.6):
    """Component body centred at (x, y) on the board top (z0), footprint-rotated."""
    b = Pos(x, y, z0) * Rot(0, 0, rot) * box(-w / 2, -d / 2, 0, w / 2, d / 2, h)
    return b


def _cap_10x10(x, y):
    can = Pos(x, y, 1.6 + 1.4) * Cylinder(5.0, 9.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    can = fillet(can.edges().group_by(Axis.Z)[-1], 0.6)
    base = _body(x, y, 10.3, 10.3, 1.4)
    return can, base


# ---------------------------------------------------------------- his PDU board
# His frame (KiCad, y up): board x 51.8..141.8, y -168.3..-38.3. Read from UPS/PCB/spdu/spdu.kicad_pcb (his outline,
# board origin = (51.8, -38.3), y flipped): four M3 holes, and a 3.2 mm wide side slot 3.6 deep in each long edge
# at y -156.95 (a 2 mm straight run plus the R 1.6 end).
SPDU_HOLES = ((116.73, -47.38), (116.73, -99.38), (76.88, -47.38), (76.88, -99.38))
SPDU_SLOT_Y, SPDU_SLOT_W, SPDU_SLOT_D = -156.95, 3.2, 3.6


def his_to_world(hx, hy, x_left, z_pd_edge):
    """A point in his frame -> world (x, z), with the board placed by board_to_world()."""
    return x_left + 141.8 - hx, z_pd_edge + 168.3 + hy


def his_pdu_board(smart=False):
    """Board coordinates: x 51.8..141.8, y -168.3..-38.3 (his KiCad frame), board top at z = 1.6.
    The PD-module edge is y = -168.3."""
    pos = {r["designator"]: (float(r["pos_x"]), float(r["pos_y"]), float(r["rotation"]), r["footprint"])
           for r in csv.DictReader(open(POS, encoding="utf-8-sig"))}
    out = {k: [] for k in ("pcb", "alu_cap", "comp_black", "mlcc", "molex", "pin", "comp_red", "screw", "label_white",
                           "pcb_bk")}
    # outline: his Edge_Cuts
    b = box(51.8, -168.3, 0, 141.8, -38.3, 1.6)
    b = fillet(b.edges().filter_by(Axis.Z), 2.0)
    r = SPDU_SLOT_W / 2
    for x, d in ((51.8, 1), (141.8, -1)):                                      # side slots, 3.6 deep
        xe = x + d * (SPDU_SLOT_D - r)
        b -= box(min(x, xe) - (0.1 if d > 0 else 0), SPDU_SLOT_Y - r, -1, max(x, xe) + (0.1 if d < 0 else 0), SPDU_SLOT_Y + r, 4)
        b -= Pos(xe, SPDU_SLOT_Y, -1) * Cylinder(r, 5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    for (hx, hy) in SPDU_HOLES:                                                # M3 mounting holes
        b -= Pos(hx, hy, -1) * Cylinder(1.6, 4, align=(Align.CENTER, Align.CENTER, Align.MIN))
    out["pcb"].append(b)
    for ref, (x, y, rot, fp) in pos.items():
        if smart and ref in ("Q1", "R2", "R3", "R4", "D7", "C4") + ("F2", "F3", "F4", "F5", "F6"):
            continue                                          # removed / replaced in v2
        if fp.startswith("CP_Elec_10x10"):
            can, base = _cap_10x10(x, y)
            out["alu_cap"].append(can)
            out["comp_black"].append(base)
        elif fp.startswith("C_1206"):
            out["mlcc"].append(_body(x, y, 3.2, 1.6, 1.2, rot))
        elif fp.startswith("C_0603"):
            out["mlcc"].append(_body(x, y, 1.6, 0.8, 0.8, rot))
        elif fp.startswith("R_1206"):
            out["comp_black"].append(_body(x, y, 3.2, 1.6, 0.6, rot))
        elif fp.startswith("R_0603"):
            out["comp_black"].append(_body(x, y, 1.6, 0.8, 0.5, rot))
        elif fp.startswith("D_SMB-SMC"):
            out["comp_black"].append(_body(x, y, 6.9, 5.9, 2.3, rot))
        elif fp.startswith("D_SMB"):
            out["comp_black"].append(_body(x, y, 4.6, 3.6, 2.3, rot))
        elif fp.startswith("D_SOD-123"):
            out["comp_black"].append(_body(x, y, 2.7, 1.6, 1.1, rot))
        elif fp.startswith("2410"):
            out["comp_red"].append(_body(x, y, 6.1, 2.7, 2.6, rot))
        elif fp.startswith("Fuse_1206"):
            out["label_white"].append(_body(x, y, 3.2, 1.6, 1.0, rot))
        elif fp.startswith("TO-263"):
            out["comp_black"].append(_body(x, y + 1.5, 10.2, 9.0, 4.5, rot))
            out["screw"].append(_body(x, y - 4.2, 10.2, 2.6, 1.3, rot))
        elif fp.startswith("Molex_Mini-Fit_Jr"):
            hsg = _body(x + 4.2, y + 3.0, 13.6, 12.5, 10.0, rot)
            for i in range(3):
                for j in range(2):
                    hsg -= Pos(x + i * 4.2, y + 4 + j * 4.2, 11.6 - 6) * box(-1.6, -1.6, 0, 1.6, 1.6, 7)
            out["molex"].append(hsg)
        elif fp.startswith("PinHeader_1x03"):
            out["comp_black"].append(_body(x, y + 2.54, 2.54, 7.62, 2.5, 0))
            for i in range(3):
                out["pin"].append(_body(x, y + i * 2.54, 0.64, 0.64, 8.5, 0))
        elif fp.startswith("PinSocket_1x02"):
            out["comp_black"].append(_body(x, y + 1.27, 2.54, 5.08, 8.5, 0))
        elif fp.startswith("JST_PH_B2B"):
            out["molex"].append(_body(x + 1.0, y, 6.0, 4.5, 6.0, rot))
    # MP1584 buck module on 4 headers (middle of the board, per his photos)
    bx, by = 97.0, -72.0
    out["pcb"].append(box(bx - 11, by - 8.5, 1.6 + 5, bx + 11, by + 8.5, 1.6 + 6.6))
    out["comp_black"] += [box(bx - 4, by - 2.5, 8.2, bx + 2, by + 2.5, 9.7), box(bx + 3, by - 3.5, 8.2, bx + 10, by + 3.5, 11.2)]
    out["pin"] += [box(bx + sx * 9.5 - 0.4, by + sy * 6 - 0.4, 1.6, bx + sx * 9.5 + 0.4, by + sy * 6 + 0.4, 9) for sx in (-1, 1) for sy in (-1, 1)]
    if smart:   # v2: eFuses where F2..F6 were, ESP32-C3-MINI-1, RS-485, CTRL header
        for k in ("F2", "F3", "F4", "F5", "F6"):
            x, y = pos[k][0], pos[k][1]
            out["comp_black"].append(box(x - 2, y - 1, 1.6, x + 2, y + 3, 2.5))
        out["screw"].append(box(104 - 6.6, -90.3, 1.6, 104 + 6.6, -73.7, 4.0))           # ESP32-C3-MINI-1 can
        out["comp_black"] += [box(115.5, -68, 1.6, 120.5, -64, 3.2), box(64, -108.2, 1.6, 67, -105.2, 2.5)]
        out["molex"].append(box(113, -50.2, 1.6, 123, -45.8, 7.6))
        out["label_white"].append(text_z("SMART PDU v2", 2.6, 96.8, -150, 1.6, 0.05))
    else:
        out["label_white"].append(text_z("HomeLab PDU V1", 2.6, 96.8, -150, 1.6, 0.05))
    return {("pcb_his" if k == "pcb" else k): _merge(*v) for k, v in out.items() if v}


def board_to_world(parts, x_left, y_floor, z_pd_edge):
    """Place the board flat, PD-module edge facing the rear (-Z): world X = x_left + (141.8 - x),
    Z = z_pd_edge + (y + 168.3), board bottom at y_floor. (Proper rotation, not a mirror.)"""
    out = {}
    for k, v in parts.items():
        s = v.rotate(Axis.X, -90).rotate(Axis.Y, 180)       # (x, y, z) -> (-x, z, y)
        out[k] = s.moved(Location((x_left + 141.8, y_floor, z_pd_edge + 168.3)))
    return out


# ---------------------------------------------------------------- PD module (XPM52C, 65 W)
def xpm52c_module(x_center, y_center, z_face, facing=-1):
    """Module standing vertically: PCB in the YZ plane (1.6 thick in X), 20 tall (Y), 43.8 long (Z),
    USB-C at the end facing `facing` (-1 = rear). Components on +X."""
    L, H = 43.8, 20.0
    z0, z1 = (z_face, z_face + L) if facing < 0 else (z_face - L, z_face)

    def zz(a, b):        # distance from the USB-C end -> world Z range
        return (z0 + a, z0 + b) if facing < 0 else (z1 - b, z1 - a)
    x0, yb = x_center - 0.8, y_center - H / 2
    p = {}
    p["pcb_black"] = box(x0, yb, z0, x0 + 1.6, yb + H, z1)
    za = zz(-1.0, 6.4)
    p["usbc"] = fillet(box(x0 + 1.6, y_center - 4.47, za[0], x0 + 4.8, y_center + 4.47, za[1]).edges().filter_by(Axis.Z), 1.2)
    zh = zz(9.0, 19.0)
    hs = box(x0 + 1.6, yb + 5, zh[0], x0 + 3.0, yb + 15, zh[1])
    for i in range(4):
        hs += box(x0 + 3.0, yb + 5 + i * 3.0, zh[0], x0 + 10.5, yb + 6.2 + i * 3.0, zh[1])
    p["heatsink"] = hs
    zi = zz(21.0, 33.0)
    p["comp_inductor"] = box(x0 + 1.6, yb + 4, zi[0], x0 + 8.6, yb + 16, zi[1])
    caps = None
    for yc in (yb + 5.0, yb + 15.0):
        zc = sum(zz(35.0, 41.3)) / 2
        c = Pos(x0 + 1.6, yc, zc) * Rot(0, 90, 0) * Cylinder(3.15, 7.7, align=(Align.CENTER, Align.CENTER, Align.MIN))
        caps = c if caps is None else caps + c
    p["alu_cap"] = caps
    return p


# ---------------------------------------------------------------- Mean Well HRP-450
def hrp450(x0, z_front, y0, fan_cx):
    """HRP-450 from the datasheet: 105 W x 41 H x 218 L body; AC end (+12) at z_front with the fan;
    DC end (+18) at the rear. Returns (case, fan, terminals) like the old block, plus screws/label."""
    W, H, L = 105.0, 41.0, 218.0
    zb = z_front - L
    case = box(x0, y0, zb, x0 + W, y0 + H, z_front)
    case = fillet(case.edges().filter_by(Axis.Z), 1.0)
    for i in range(13):                                    # perforated top cover (round holes)
        for j in range(8):
            case -= Pos(x0 + 14 + j * 11, y0 + H - 1.2, zb + 40 + i * 11) * Cylinder(2.0, 3, align=(Align.CENTER, Align.CENTER, Align.MIN))
    for sx in (0, 1):                                      # side louvres
        xs = x0 if sx == 0 else x0 + W - 0.8
        for i in range(10):
            case -= box(xs - 0.2, y0 + 10, zb + 50 + i * 12, xs + 1.0, y0 + 30, zb + 53 + i * 12)
    # fan guard on the AC end face
    yc = y0 + 21
    guard = None
    for r1, r2 in ((5, 7), (10, 12), (15, 17)):
        ring = cyl_z(fan_cx, yc, r2, z_front, z_front + 0.8) - cyl_z(fan_cx, yc, r1, z_front - 1, z_front + 2)
        guard = ring if guard is None else guard + ring
    for a in (0, 90):
        guard += Pos(fan_cx, yc, z_front + 0.4) * Rot(0, 0, a) * box(-17, -0.8, -0.4, 17, 0.8, 0.4)
    case -= cyl_z(fan_cx, yc, 17, z_front - 3, z_front + 1)
    blades = cyl_z(fan_cx, yc, 5.5, z_front - 8, z_front - 1)
    for i in range(7):
        blades += Pos(fan_cx, yc, z_front - 4.5) * Rot(0, 0, i * 360 / 7) * Pos(11, 0, 0) * Rot(30, 0, 0) * box(-5.5, -0.5, -3, 5.5, 0.5, 3)
    # terminals: AC 3-way (front, lower), DC 6-way (rear, full height) with barriers and screws
    term = screws = None
    xa = x0 + 10
    ac = box(xa, y0 + 2, z_front, xa + 30, y0 + 17, z_front + 12)
    for i in range(3):
        ac -= box(xa + 2 + i * 9.6, y0 + 9, z_front + 2, xa + 9 + i * 9.6, y0 + 18, z_front + 13)
        screws = _merge(screws, Pos(xa + 5.5 + i * 9.6, y0 + 9.5, z_front + 6) * Rot(-90, 0, 0) * Cylinder(2.6, 2, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    xd = x0 + 20
    dc = box(xd, y0 + 4, zb - 18, xd + 66, y0 + 34, zb)
    for i in range(6):
        dc -= box(xd + 1.5 + i * 11, y0 + 4 + 13, zb - 19, xd + 9.5 + i * 11, y0 + 35, zb - 5)
        screws = _merge(screws, Pos(xd + 5.5 + i * 11, y0 + 17.5, zb - 12) * Rot(-90, 0, 0) * Cylinder(2.8, 2, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    term = ac + dc
    label = box(x0 + 20, y0 + H - 0.05, zb + 20, x0 + 85, y0 + H + 0.25, zb + 34)
    return {"psu_case": case, "fan_hub": blades, "heatsink": guard, "terminal": term, "screw": screws, "label_white": label}


# ---------------------------------------------------------------- IPS LCD front displays (locked)
LCD = {   # active area (w, h), module outline (w, h, t), window = active + 1 mm
    "5.0":  dict(aa=(108.0, 64.8), mod=(120.7, 75.8, 3.0), res="800x480 IPS, RGB"),
    # Waveshare ESP32-S3-Touch-LCD-4.3 (touch version): its own ESP32-S3 + PSRAM, 5-point touch.
    # Board 106.1 x 67.8 (Waveshare docs); 4.3" 800x480 active area 95.04 x 53.86 (standard panel).
    "wvs4.3": dict(aa=(95.04, 53.86), mod=(106.1, 67.8, 1.1), res="Waveshare ESP32-S3-Touch-LCD-4.3, 800x480, touch"),
    "2.8p": dict(aa=(43.2, 57.6), mod=(50.0, 69.2, 2.45), res="240x320 IPS portrait, SPI"),
    "1.9":  dict(aa=(42.72, 22.7), mod=(49.72, 25.8, 1.4), res="170x320 IPS bar, SPI"),
}
U.COL.update({
    "lens": dict(color="#9fb3c8", opacity=0.22, metal=0.0, rough=0.05, noedges=True),
    "pcb_disp": dict(color="#14402a", rough=0.55),
    "screen": dict(color="#06090c", metal=0.3, rough=0.12),
    "screen_px": dict(color="#38d6ff", rough=0.4, noedges=True),
    "screen_ok": dict(color="#29e36a", rough=0.4, noedges=True),
    "screen_warn": dict(color="#ffb020", rough=0.4, noedges=True),
})


def lcd_window(kind):
    aw, ah = LCD[kind]["aa"]
    return aw + 1.0, ah + 1.0


def waveshare_43(cx, cy, z_face):
    """Waveshare ESP32-S3-Touch-LCD-4.3 behind the panel: touch glass (front surface, no extra lens),
    LCD, board with the ESP32-S3 module and connectors on the back, on 4 x M2.5 press-in standoffs.
    Hole positions are assumed 3.5 mm in from the corners - confirm from Waveshare's outline drawing."""
    aw, ah = LCD["wvs4.3"]["aa"]
    bw, bh, gt = LCD["wvs4.3"]["mod"]
    z = z_face - 0.3
    out = {"comp_black@glass": box(cx - bw / 2 + 0.4, cy - bh / 2 + 0.4, z - gt, cx + bw / 2 - 0.4, cy + bh / 2 - 0.4, z),
           "screen": box(cx - aw / 2, cy - ah / 2, z - 0.06, cx + aw / 2, cy + ah / 2, z + 0.0)}
    z -= gt
    out["comp_black@lcd"] = box(cx - bw / 2 + 2, cy - bh / 2 + 2, z - 3.2, cx + bw / 2 - 2, cy + bh / 2 - 2, z)
    z -= 3.2
    out["pcb_disp"] = box(cx - bw / 2, cy - bh / 2, z - 1.6, cx + bw / 2, cy + bh / 2, z)
    z -= 1.6
    out["usbc"] = U.box(cx + 18, cy - 22, z - 3.2, cx + 26.9, cy - 14.5, z)                       # USB-C (approx.)
    out["screw@esp"] = U.box(cx - 30, cy - 9, z - 3.1, cx - 12, cy + 16.5, z)                   # ESP32-S3 module can
    out["molex@hdr"] = U.box(cx + 30, cy + 10, z - 6, cx + 46, cy + 16, z)                      # I/O header
    so = None
    for sx in (-1, 1):
        for sy in (-1, 1):
            s_ = cyl_z(cx + sx * (bw / 2 - 3.5), cy + sy * (bh / 2 - 3.5), 2.2, z, z_face)
            so = s_ if so is None else so + s_
    out["screw"] = so
    return out


def lcd_display(kind, cx, cy, z_face, panel_t=1.5):
    """Window-side stack behind a front panel whose inner face is at z_face:
    cover lens (1.5) -> LCD module -> display PCB on 4 x M3 press-in standoffs (PEM-style).
    Returns {style: shape} including a sample UI drawn in the active area."""
    aw, ah = LCD[kind]["aa"]
    mw, mh, mt = LCD[kind]["mod"]
    z = z_face
    out = {}
    if kind == "wvs4.3":
        out = waveshare_43(cx, cy, z_face)
        z_face = z_face + 1.2              # UI drawn on the touch glass face
        return _ui(out, aw, ah, cx, cy, z_face)
    out["lens"] = box(cx - mw / 2 + 1, cy - mh / 2 + 1, z - 1.5, cx + mw / 2 - 1, cy + mh / 2 - 1, z)
    z -= 1.5
    out["comp_black@lcd"] = box(cx - mw / 2, cy - mh / 2, z - mt, cx + mw / 2, cy + mh / 2, z)
    out["screen"] = box(cx - aw / 2, cy - ah / 2, z - 0.15, cx + aw / 2, cy + ah / 2, z - 0.05)
    z -= mt
    bw, bh = (mw + 4, mh + 4) if kind == "1.9" else (mw + 8, mh + 6)
    out["pcb_disp"] = box(cx - bw / 2, cy - bh / 2, z - 3.6, cx + bw / 2, cy + bh / 2, z - 2.0)
    so = None
    for sx in (-1, 1):
        for sy in (-1, 1):
            s = cyl_z(cx + sx * (bw / 2 - 3), cy + sy * (bh / 2 - 3), 2.5, z - 3.6, z_face)
            so = s if so is None else so + s
    out["screw"] = so
    return _ui(out, aw, ah, cx, cy, z_face)


def _ui(out, aw, ah, cx, cy, z_face):
    # sample UI (dark theme): battery gauge, readouts, history graph, port tiles
    zt = (z_face - 1.5 - 0.06, z_face - 1.5 + 0.0)

    def r(fx0, fy0, fx1, fy1):          # fractions of the active area
        return box(cx - aw / 2 + fx0 * aw, cy - ah / 2 + fy0 * ah, zt[0], cx - aw / 2 + fx1 * aw, cy - ah / 2 + fy1 * ah, zt[1])
    portrait = ah > aw
    if portrait:
        px = _merge(r(0.06, 0.80, 0.80, 0.94) - r(0.08, 0.82, 0.78, 0.92), r(0.80, 0.84, 0.86, 0.90),
                    r(0.06, 0.70, 0.90, 0.73), r(0.06, 0.64, 0.70, 0.67), r(0.06, 0.58, 0.80, 0.61),
                    *[r(0.06 + i * 0.075, 0.36, 0.11 + i * 0.075, 0.38 + (i * 7 % 9) * 0.017) for i in range(12)])
        ok = _merge(*[r(0.10 + i * 0.135, 0.835, 0.21 + i * 0.135, 0.885) for i in range(5)],
                    *[r(0.06 + (i % 3) * 0.31, 0.06 + (i // 3) * 0.14, 0.32 + (i % 3) * 0.31, 0.17 + (i // 3) * 0.14) for i in range(5)])
        warn = r(0.68, 0.20, 0.94, 0.31)
    else:
        px = _merge(r(0.04, 0.68, 0.40, 0.92) - r(0.055, 0.70, 0.385, 0.90), r(0.40, 0.75, 0.43, 0.85),
                    r(0.50, 0.86, 0.96, 0.90), r(0.50, 0.77, 0.86, 0.81), r(0.50, 0.68, 0.92, 0.72), r(0.04, 0.60, 0.96, 0.61),
                    *[r(0.04 + i * 0.031, 0.30, 0.055 + i * 0.031, 0.32 + (i * 7 % 9) * 0.028) for i in range(30)])
        ok = _merge(*[r(0.06 + i * 0.066, 0.71, 0.115 + i * 0.066, 0.89) for i in range(5)],
                    *[r(0.04 + i * 0.16, 0.06, 0.18 + i * 0.16, 0.22) for i in range(5)])
        warn = r(0.84, 0.06, 0.96, 0.22)
    out["screen_px"], out["screen_ok"], out["screen_warn"] = px, ok, warn
    return out
