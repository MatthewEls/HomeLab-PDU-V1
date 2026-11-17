"""
19" 2U single chassis (main version, shell phase).

One sheet-metal chassis, one 2U front panel, an internal steel shelf:
  TOP    (electronics): 2 x HRP-450 on the outer edges (AC/fan end forward, his convention),
         output / UPS / DC boards in the middle (222 mm wide).
  BOTTOM (battery):     one standard 19" bank (6S5P, 30 x 32700, 576 Wh) + BMS/bank board, fuse,
         breaker; chain-out (BAT OUT / BUS OUT) at the rear for expansion banks.
Front: 3.5" IPS TFT (480x320) centred across both halves; PSU intake grilles and fans in symmetric
columns; one button with its LEDs above it (left), USB-C service (right). 2U ears with 6 slots each.
Rear: top = mains inlet / rocker at the outer ends, PSU exhausts, outputs in the middle;
bottom = battery chain-out, breaker, vents. Rear support brackets.

Dimensions (mm): body 441.8 wide x 300 deep, 88.1 tall incl. lid; panel 482.6 x 88.1.
World frame as the other scripts: X across, Y up (inner floor = 0), Z depth (+Z = front).

Run:  /opt/eda/bin/python UPS/CAD/ups_cad_2u_chassis.py
"""
import sys
from pathlib import Path

from build123d import Align, Axis, Cylinder, Location, Pos, Rot, export_step, fillet

sys.path.insert(0, str(Path(__file__).resolve().parent))
import boards_2u as B  # noqa: E402
import ups_cad as U  # noqa: E402
import ups_cad_2u as U2  # noqa: E402
import detail_parts as D  # noqa: E402
from ups_cad import box, cyl_z, fan40, fan_grille, hex_field, rounded_rect_z, slot_z, text_rear, text_z, wire, harness  # noqa: E402

# ---------------------------------------------------------------- chassis dimensions
T_SHEET, T_LID = 1.5, 1.2
W_IN = 438.8                     # inner width (same as his 19" lid)
X_IN = W_IN / 2                  # +-219.4
Z_REAR, Z_FRONT = -150.0, 150.0  # body depth 300
Y_TOP = 85.7                     # underside of the lid (inner height)
SHELF_Y = 42.0                   # shelf underside; top compartment floor = SHELF_Y + T_SHEET
Y2 = SHELF_Y + T_SHEET           # 43.5
PANEL_H = 88.1
EARS_2U = (6.35, 22.225, 38.1, 50.8, 66.675, 82.55)   # EIA-310 hole heights in a 2U panel
PSU_W, PSU_L, PSU_H = 105.0, 218.0, 41.0
PSU_A_X, PSU_B_X = -X_IN, X_IN - PSU_W                 # outer edges
PSU_Z_FRONT = 112.0                                     # body front (AC + fan end); AC terminals to +12
PSU_AX = PSU_A_X + PSU_W / 2                             # -166.9
SCREEN_Y = 43.0                                          # Waveshare ESP32-S3-Touch-LCD-4.3, centred (chosen)
FAN_COLS = (-PSU_AX, 90.0)                               # |X| of the fan / grille columns: 166.9, 90
TOP_Y, BOT_Y = 64.0, 21.0                                # centre heights of top / bottom rows
# board placements (INTERCONNECT.md, routed boards in UPS/PCB): PWR across the rear middle, CTRL standing behind
# the RJ45, IO along the rear (with the 100 W USB-C port 1 on its left end), DC in the middle, BANK beside the pack,
# FRONT-L / FRONT-U behind the panel
PWR_X0, PWR_Z0, PWR_ROT = -75.0, -92.0, 90               # 150 along X (PSU terminals at the left end), 54 along Z
CTRL_XB, CTRL_Z0 = 89.5, Z_REAR + 3.0                    # component face x 89.5 (board 87.9..89.5), parts face +X,
                                                         # board upside down; RJ45 x 89.5..103; 11 mm cable channel
                                                         # to PSU B. Rear edge 3 mm inside the panel, like IO
IO_XZ = (-105.0, -147.0, 86.0, -98.0)                    # x0, z0, x1, z1 (191 x 49, rear edge at z -147)
DC_XZ = (-105.0, -22.0, -35.0, 52.0)                     # 70 x 74, harness edge to the rear (rot 180)
BANK_X0, BANK_Z0, BANK_ROT = 140.0, -105.0, 180          # 54 along X, 100 along Z, M4 terminals at the front end
GROMMET19 = (-20.0, -36.0, 20.0, -24.0)                  # shelf grommet between PWR and the DC board
FRONTL_XR, FRONTU_X0 = -188.0, 193.0                     # FRONT-L spans x -218..-188, FRONT-U x 193..217
REAR_TOP_GAPS = [(85.0, 92.0)]                           # notch in the rear panel's top return for the CTRL board


def mount_holes():
    """World (x, z) holes for board standoffs/brackets: shelf (top compartment) and floor (battery)."""
    shelf = B.pwr(PWR_X0, PWR_Z0, Y2, PWR_ROT)[1] + B.io(IO_XZ[0], IO_XZ[1], Y2)[1] + B.dc(DC_XZ[0], DC_XZ[1], Y2)[1]
    shelf += B.ctrl_standing(CTRL_XB, CTRL_Z0, Y2, facing=1)[1]
    floor = B.bank(BANK_X0, BANK_Z0, 0.0, BANK_ROT)[1]
    return {"shelf": shelf, "floor": floor}


def front_holes():
    """Front-panel holes for the FRONT boards, (x, y, d): PEM SO-M3-3 standoffs for FRONT-L (the lower inner
    hole is the tray-tab stud instead, see sheetmetal_case.py) and PEM FH-M3 studs for the FRONT-U bracket."""
    fl = B.front_left(FRONTL_XR, Z_FRONT)[1]
    fu = B.front_usb(FRONTU_X0, Z_FRONT)[1]
    return [(x, y, 4.2) for (x, y) in fl if (x, y) != FRONTL_TAB] + [(x, y, 3.0) for (x, y) in fu]


FRONTL_TAB = (FRONTL_XR - 3.6, 83.0 - 77.4)              # (-191.6, 5.6): FRONT-L lower hole on the tray tab stud

U.COL.update({
    "chassis": dict(color="#2f343a", metal=0.45, rough=0.5),
    "lid": dict(color="#2f343a", metal=0.45, rough=0.5),
    "shelf": dict(color="#8a939c", metal=0.6, rough=0.4, opacity=0.35, noedges=True),
    "screen": dict(color="#06090c", metal=0.3, rough=0.12),
    "screen_px": dict(color="#38d6ff", rough=0.4, noedges=True),
    "screen_ok": dict(color="#29e36a", rough=0.4, noedges=True),
    "screen_warn": dict(color="#ffb020", rough=0.4, noedges=True),
    "bracket": dict(color="#2f343a", metal=0.45, rough=0.5),
    "wire_mains": dict(color="#7a4a1e", rough=0.5, noedges=True),
})


# ---------------------------------------------------------------- parts
def hrp450(x0, z_front, y0, fan_cx):
    """Mean Well HRP-450 envelope: body 105 x 41 x 218, fan + AC terminals on the FRONT end face,
    6-way DC terminal block on the rear end (+18). Representative, from the datasheet drawing."""
    zb = z_front - PSU_L
    body = box(x0, y0, zb, x0 + PSU_W, y0 + PSU_H, z_front)
    for i in range(14):                                   # perforated top
        body -= box(x0 + 12, y0 + PSU_H - 0.8, zb + 30 + i * 11, x0 + PSU_W - 12, y0 + PSU_H + 1, zb + 34 + i * 11)
    fan = cyl_z(fan_cx, y0 + 21, 17, z_front - 1, z_front + 0.6)          # fan centred on its front grille
    fan -= cyl_z(fan_cx, y0 + 21, 6, z_front - 2, z_front + 1)
    ac = box(x0 + 8, y0 + 3, z_front, x0 + 38, y0 + 18, z_front + 12)          # 3-way AC terminal
    dc = box(x0 + 18, y0 + 8, zb - 18, x0 + PSU_W - 18, y0 + 33, zb)           # 6-way DC terminal
    return body, fan, ac + dc


def tft35(cx, cy, z_face):
    """3.5" IPS 480x320 module behind the window, with a sample status screen."""
    mod = box(cx - 47.5, cy - 28, z_face - 6, cx + 47.5, cy + 28, z_face - 0.3)
    glass = box(cx - 37.5, cy - 25, z_face - 0.5, cx + 37.5, cy + 25, z_face - 0.3)
    px = None
    zt = (z_face - 0.4, z_face - 0.25)
    def r(x0, y0, x1, y1):
        return box(cx + x0, cy + y0, zt[0], cx + x1, cy + y1, zt[1])
    # big battery gauge + 5 bars, three text lines, port strip
    px = U2.merge(r(-33, 8, -2, 21) - r(-32.2, 8.8, -2.8, 20.2), r(-2, 12, 0, 17))
    bars = U2.merge(*[r(-31 + i * 5.7, 10, -27 + i * 5.7, 19) for i in range(5)])
    lines = U2.merge(r(3, 17, 33, 19.5), r(3, 12, 27, 14), r(3, 7, 30, 9), r(-33, 1, 33, 2))
    ok = U2.merge(*[r(-33 + i * 13.6, -20, -24 + i * 13.6, -12) for i in range(4)])
    warn = r(21.4, -20, 30.4, -12)
    graph = U2.merge(*[r(-33 + i * 3.3, -8, -31.4 + i * 3.3, -8 + 2 + (i * 7 % 9)) for i in range(20)])
    return mod, glass, U2.merge(px, lines, graph), bars + ok, warn


def front_2u(screen="wvs4.3"):
    """screen: "wvs4.3" (Waveshare ESP32-S3-Touch-LCD-4.3, default) | "5.0" | "bar-top" | "bar-bottom" (1.9\" IPS bar)."""
    z0, z1 = Z_FRONT, Z_FRONT + 3.0
    p = rounded_rect_z(0, PANEL_H / 2 - T_SHEET, 482.6, PANEL_H, 3, z0, z1)
    y_base = -T_SHEET                                     # panel bottom edge
    for sx in (-1, 1):
        for hy in EARS_2U:
            p -= slot_z(sx * U.EAR19, y_base + hy, 8, 5, z0 - 1, z1 + 1)
    for cx in FAN_COLS:
        for sx in (-1, 1):
            p -= fan_grille(sx * cx, TOP_Y, z0 - 1, z1 + 1)
            p -= fan_grille(sx * cx, BOT_Y, z0 - 1, z1 + 1)
    kind = screen if screen in ("5.0", "wvs4.3") else "1.9"
    sy = SCREEN_Y if kind != "1.9" else (TOP_Y if screen == "bar-top" else BOT_Y + 1.0)
    ww, wh = D.lcd_window(kind)
    p -= rounded_rect_z(0, sy, ww, wh, 1.0, z0 - 1, z1 + 1)
    ui, btn = {}, None
    bx = -205.0
    for by, key in ((TOP_Y, "S"), (BOT_Y + 1.0, "B")):    # top: system (PDU + UPS) | bottom: battery (BMS)
        p -= cyl_z(bx, by, 8, z0 - 1, z1 + 1)
        b = U.latch_button(bx, by, z1)
        btn = b if btn is None else btn + b
        for i, k in enumerate(("led_g", "led_a", "led_r")):
            p -= cyl_z(bx + (i - 1) * 8, by + 14.0, 1.7, z0 - 1, z1 + 1)  # its LEDs, directly above it
            ui[f"{k}@{key}"] = cyl_z(bx + (i - 1) * 8, by + 14.0, 1.5, z0 - 3, z1 + 0.6)
    ui["button"] = btn
    p -= rounded_rect_z(205.0, SCREEN_Y, 9.4, 3.6, 1.6, z0 - 1, z1 + 1)      # USB-C service, right end
    ly = 4.6 if kind != "1.9" else (BOT_Y + 1.0 if screen == "bar-top" else TOP_Y)
    lab = U2.merge(text_z("HOMELAB PDU + UPS", 2.8 if kind != "1.9" else 4.0, 0, ly, z1, 0.6),
                   text_z("SYSTEM", 2.2, bx, TOP_Y + 19.5, z1, 0.5), text_z("BATTERY", 2.2, bx, BOT_Y + 20.5, z1, 0.5),
                   text_z("SERVICE", 2.2, 205.0, SCREEN_Y + 6, z1, 0.5))
    ui["_screen"] = (kind, sy)
    return p, lab, ui


# rear port positions (X), top half centred on TOP_Y, bottom half on the bank chain heights
USBC_X0, USBC_PITCH = -91.6, 17.3          # 5 x USB-C: 100 W (receptacle on IO) | 65 | 65 | 65 | 30 (standing modules)
USBC1_Y = Y2 + 6.6 + 1.63                  # port 1: HRO TYPE-C-31-M-12 on the IO top copper (50.1), centre 1.63 above
USBC1_CUT = (10.0, 4.2, 1.8)               # w, h, corner r: plug shell 8.3 x 2.5 with clearance (face 5.2 mm behind)
USBC_MOD_C = USBC_X0 + 2.5 * USBC_PITCH    # window for the four standing modules (ports 2..5)
USBC_MOD_W = 86.6 - USBC_PITCH          # 69.2: the old 86.6 window minus the port-1 pitch
USBA_COLS = (6.5, 23.0, 39.5)             # IO J4..J6 (XDUF-0426-081 stacks), board x 111.5 / 128 / 144.5
USBA_Y = (Y2 + 6.6 + 3.5, Y2 + 6.6 + 11.9) # lower / upper port centres (53.6, 62.0): IO top copper + 3.5 / 11.9
BARREL_X = (55.0, 67.0, 79.0)
BARREL_Y = (59.5, 77.5)                    # rows: lugs clear IO (C29-C32 top 52.6) and the top return (83.9)
RJ45_X, RJ45_Y, RJ45_CUT = B.ctrl_rj45(CTRL_XB, Y2, facing=1)      # (96.25, 71.5), cut-out 14.0 x 16.6
IEC_X, ROCKER_X = 196.0, -197.0
BAT_XT90_X, BAT_GX12_X = 103.0, 76.0       # bank chain positions (same as the 19" banks)


def rear_2u():
    z0, z1 = Z_REAR - 3.0, Z_REAR
    p = box(-X_IN, -T_SHEET, z0, X_IN, Y_TOP + T_LID, z1)
    yc = TOP_Y
    c = rounded_rect_z(USBC_MOD_C, yc, USBC_MOD_W, 23.2, 2.0, z0 - 1, z1 + 1)                 # ports 2..5 (modules)
    c += rounded_rect_z(USBC_X0, USBC1_Y, *USBC1_CUT, z0 - 1, z1 + 1)                           # port 1 (on IO)
    for x in USBA_COLS:                                   # upper ports: USB-A 1..3
        c += rounded_rect_z(x, USBA_Y[1], 14.2, 6.6, 0.6, z0 - 1, z1 + 1)
    for x in USBA_COLS[:2]:                               # lower ports: USB-A 4, 5 (stack 3's lower port unused)
        c += rounded_rect_z(x, USBA_Y[0], 14.2, 6.6, 0.6, z0 - 1, z1 + 1)
    for x in BARREL_X:
        for y in BARREL_Y:
            c += cyl_z(x, y, U.JACK_D / 2, z0 - 1, z1 + 1)
    c += rounded_rect_z(RJ45_X, RJ45_Y, RJ45_CUT[0], RJ45_CUT[1], 0.8, z0 - 1, z1 + 1)   # jack on its side (CTRL standing)
    c += rounded_rect_z(IEC_X, yc, 28.0, 31.5, 1.5, z0 - 1, z1 + 1)
    c += rounded_rect_z(ROCKER_X, yc, 30.0, 22.0, 1.5, z0 - 1, z1 + 1)
    # bottom (battery): chain-out + breaker
    yo = U.BANK_OUT_Y
    c += U.xt90_cut_local(BAT_XT90_X, yo, z0 - 1, z1 + 1)
    c += cyl_z(BAT_GX12_X, yo, 6.1, z0 - 1, z1 + 1)
    c += rounded_rect_z(170.0, 19.5, 30.0, 22.0, 1.5, z0 - 1, z1 + 1)
    # maximum ventilation: honeycomb everywhere else
    pc = USBC_X0 + 2 * USBC_PITCH
    mw = USBC_MOD_W / 2
    keep = [
        (USBC_MOD_C - mw, yc - 11.6, USBC_MOD_C + mw, yc + 11.6), (pc - 33, yc + 12.5, pc + 33, yc + 17.5),  # USB-C + label
        (USBC_X0 - USBC1_CUT[0] / 2 - 1.5, USBC1_Y - USBC1_CUT[1] / 2 - 1.5,
         USBC_X0 + USBC1_CUT[0] / 2 + 1.5, yc - 11.6),                                               # port 1
        (USBA_COLS[0] - 7.1, USBA_Y[1] - 3.3, USBA_COLS[2] + 7.1, USBA_Y[1] + 3.3),                   # USB-A rows
        (USBA_COLS[0] - 7.1, USBA_Y[0] - 3.3, USBA_COLS[1] + 7.1, USBA_Y[0] + 3.3), (13, yc + 12.5, 33, yc + 17.5),
        (BARREL_X[0] - 6, BARREL_Y[0] - 6, BARREL_X[2] + 6, BARREL_Y[1] + 6), (62, BARREL_Y[0] + 6, 72, BARREL_Y[1] - 6),  # DC
        (RJ45_X - RJ45_CUT[0] / 2, RJ45_Y - RJ45_CUT[1] / 2, RJ45_X + RJ45_CUT[0] / 2, RJ45_Y + RJ45_CUT[1] / 2),
        (RJ45_X - 5, RJ45_Y + 9.2, RJ45_X + 5, RJ45_Y + 12.2),                                         # LAN
        (IEC_X - 14, yc - 15.75, IEC_X + 14, yc + 15.75), (IEC_X - 8, yc + 18, IEC_X + 8, yc + 22),     # AC inlet
        (ROCKER_X - 15, yc - 11, ROCKER_X + 15, yc + 11), (ROCKER_X - 9, yc + 13, ROCKER_X + 9, yc + 17),
        (BAT_XT90_X - 16.65, yo - 5.75, BAT_XT90_X + 16.65, yo + 5.75), (BAT_XT90_X - 11, yo + 7, BAT_XT90_X + 11, yo + 10.6),
        (BAT_GX12_X - 6.1, yo - 6.1, BAT_GX12_X + 6.1, yo + 6.1), (BAT_GX12_X - 10, yo + 7, BAT_GX12_X + 10, yo + 10.6),
        (155, 8.5, 185, 30.5), (155, 33, 185, 37),                                                    # breaker + label
        (-X_IN, SHELF_Y - 1.5, X_IN, Y2 + 1.5),                                                       # shelf band
    ]
    c += U.vent_fill(-X_IN + 5, X_IN - 5, -T_SHEET + 4, Y_TOP + T_LID - 4, keep, z0 - 1, z1 + 1)
    p -= c
    labs = U2.merge(*[text_rear(t, 2.4, x, y, z0, 0.5) for t, x, y in (
        ("USB-C  100W | 65W | 65W | 65W | 30W", USBC_X0 + 2 * USBC_PITCH, yc + 15), ("USB-A", 23.0, yc + 15),
        ("DC", 67.0, sum(BARREL_Y) / 2), ("LAN", RJ45_X, RJ45_Y + 10.7), ("AC IN", IEC_X, yc + 20), ("POWER", ROCKER_X, yc + 15),
        ("BAT OUT", BAT_XT90_X, 39.8), ("BUS OUT", BAT_GX12_X, 39.8), ("BREAKER 40A", 170.0, 35.0))])
    return p, labs


def chassis():
    """U-tray (floor + side walls), lid, internal shelf, rear support brackets."""
    floor = box(-X_IN - T_SHEET, -T_SHEET, Z_REAR, X_IN + T_SHEET, 0, Z_FRONT)
    walls = (box(-X_IN - T_SHEET, 0, Z_REAR, -X_IN, Y_TOP, Z_FRONT) + box(X_IN, 0, Z_REAR, X_IN + T_SHEET, Y_TOP, Z_FRONT))
    for sx in (-1, 1):                                   # side vent slots near the PSUs
        for i in range(8):
            walls -= box(sx * (X_IN + 3) - 4, Y2 + 8, -60 + i * 14, sx * (X_IN - 3) + 4, Y2 + 30, -54 + i * 14)
    lid = box(-X_IN - T_SHEET, Y_TOP, Z_REAR, X_IN + T_SHEET, Y_TOP + T_LID, Z_FRONT)
    shelf = box(-X_IN, SHELF_Y, Z_REAR + 4, X_IN, Y2, Z_FRONT - 22)
    shelf -= box(GROMMET19[0], SHELF_Y - 1, GROMMET19[1], GROMMET19[2], Y2 + 1, GROMMET19[3])        # grommet: internal battery bus to the top
    br = None
    for sx in (-1, 1):                                   # rear rack-support brackets (slotted, adjustable)
        b = box(sx * (X_IN + T_SHEET), 8, Z_REAR + 10, sx * (X_IN + T_SHEET + 3), Y_TOP - 8, Z_REAR + 90)
        for i in range(3):
            b -= box(sx * (X_IN + T_SHEET) - 2, 20 + i * 18, Z_REAR + 20, sx * (X_IN + T_SHEET + 3) + 2, 25 + i * 18, Z_REAR + 80)
        br = b if br is None else br + b
    return floor + walls, lid, shelf, br


def build(lid=True, screen="wvs4.3"):
    p = {}
    tray, lid_, shelf, br = chassis()
    p["chassis"], p["shelf"], p["bracket"] = tray, shelf, br
    if lid:
        p["lid"] = lid_
    # ---------------- top compartment
    for tag, x0, fx in (("A", PSU_A_X, -FAN_COLS[0]), ("B", PSU_B_X, FAN_COLS[0])):
        for k, v in D.hrp450(x0, PSU_Z_FRONT, Y2, fx).items():           # detailed HRP-450 (datasheet)
            p[f"{k}@psu{tag}"] = v
    top_fans = [fan40(sx * 90.0, TOP_Y, Z_FRONT - 22, Z_FRONT - 2) for sx in (-1, 1)]
    p["fan_frame@top"] = top_fans[0][0] + top_fans[1][0]
    p["fan_hub@top"] = top_fans[0][1] + top_fans[1][1]
    p.update(B.pwr(PWR_X0, PWR_Z0, Y2, PWR_ROT)[0])                                           # PWR (shared)
    p.update(B.ctrl_standing(CTRL_XB, CTRL_Z0, Y2, facing=1)[0])                              # CTRL behind the RJ45
    p.update(B.dc(DC_XZ[0], DC_XZ[1], Y2)[0])                                                 # DC board
    # output board along the rear: 5 USB-C (100 on IO, 65/65/65/30 standing modules), 5 USB-A; barrels + RJ45 on the panel
    p.update(B.io(IO_XZ[0], IO_XZ[1], Y2)[0])                                                 # IO (USB-A stacks on it)
    for i in range(1, 5):                                                # USB-C modules 2..5, standing at the rear
        for k, v in D.xpm52c_module(USBC_X0 + i * USBC_PITCH, TOP_Y, -147.0).items():
            p[f"{k}@pd{i}"] = v
    jb, jn = U.barrel_jacks(BARREL_X, BARREL_Y, Z_REAR, Z_REAR - 3)
    p["comp_black@jacks"], p["comp_metal@jacknuts"] = jb, jn
    p["breaker"] = box(IEC_X - 13, TOP_Y - 15, -153, IEC_X + 13, TOP_Y + 15, -130)
    p["breaker_lever"] = box(ROCKER_X - 13, TOP_Y - 9, -154, ROCKER_X + 13, TOP_Y + 9, -132)
    # front: screen module, button, LEDs, USB-C
    f, lab, ui = front_2u(screen)
    kind, sy = ui.pop("_screen")
    p["panel@front"], p["label@front"] = f, lab
    p.update(ui)
    for k, v in D.lcd_display(kind, 0, sy, Z_FRONT).items():
        p[k + ("@disp" if "@" not in k else "")] = v
    p.update(B.front_left(FRONTL_XR, Z_FRONT, tab=FRONTL_TAB)[0])                             # buttons, LEDs, display link
    p.update(B.front_usb(FRONTU_X0, Z_FRONT)[0])                                              # USB-C service, L-bracket
    r, rl = rear_2u()
    p["panel@rear"], p["label@rear"] = r, rl
    # wiring (representative). 24V: each PSU's DC end (rear) -> PWR, PSU B through the channel between
    # CTRL and the PSU. Mains: inlet (right) and rocker (left) along the rear, then forward along the inner
    # side of each PSU to its AC terminals at the front; the inlet-rocker link crosses in front of CTRL.
    ch = PSU_B_X - 5.0                                                     # 109.4: channel centre
    yc = Y2 + 36.0                                                         # 79.5: above the boards
    yo = Y2 + 31.0                                                         # 74.5: over the PWR parts
    p["wire_red"] = U2.merge(                                              # ends sit on the M4 terminals
        harness([(-150, Y2 + 27, -126), (-ch, yo, -128), (-ch, yo, -51), (-80, yo, -51), (-67.4, Y2 + 16, -51)], r=2.6),
        harness([(150, Y2 + 27, -126), (ch, yo, -128), (ch, yo, -30), (-82, yo, -30), (-82, yo, -79),
              (-67.4, Y2 + 16, -79)], r=2.6),                                             # PSU B, in front of CTRL
        harness([(67.4, Y2 + 16, -51), (67.4, yo, -51), (20, yo, -40), (0, yo - 10, -30), (0, SHELF_Y - 6, -30),
              (60, 38.5, -40), (125, 38.5, -80), (170, 31, -117)], r=3.0))                # BAT via grommet -> breaker
    p["wire_mains"] = U2.merge(
        wire([(IEC_X, TOP_Y + 8, -132), (150, yc, -131), (ch + 1, yc, -125), (ch + 1, yc, -40), (ch + 1, yc, 60),
              (ch + 1, Y2 + 30, 110), (135, Y2 + 12, 120)], r=1.8),                       # inlet -> fuse -> PSU B
        wire([(IEC_X - 4, TOP_Y + 8, -132), (150, yc - 1, -129), (ch - 1, yc, -110), (ch - 1, yc, -28),
              (0, yc, -26), (-ch + 1, yc, -28), (-ch + 1, yc, -110), (-150, yc - 1, -129),
              (ROCKER_X, TOP_Y + 8, -133)], r=1.8),                                          # inlet -> rocker
        wire([(ROCKER_X + 5, TOP_Y + 8, -133), (-150, yc, -131), (-ch - 1, yc, -125), (-ch - 1, yc, 60),
              (-ch - 1, Y2 + 30, 110), (-135, Y2 + 12, 120)], r=1.8))                     # rocker -> fuse -> PSU A
    # ---------------- bottom compartment: one standard 19" bank
    pk, ext = U2.pack_z(-217.0, -122.0, cols=10, rows=3)
    p.update(pk)
    p.update(B.bank(BANK_X0, BANK_Z0, 0.0, BANK_ROT)[0])                                      # BANK 0 (shared)
    p["fuse"] = box(150, 0, 0, 190, 14, 28)
    p["busbar"] = box(155, 14, 6, 185, 15.5, 22)
    p["breaker@bat"] = box(156, 8.5, -147, 184, 30.5, -118)
    p["plug"] = box(BAT_XT90_X - 10.5, U.BANK_OUT_Y - 5.5, -147, BAT_XT90_X + 10.5, U.BANK_OUT_Y + 5.5, -129)
    p["gx12"] = Pos(BAT_GX12_X, U.BANK_OUT_Y, -147) * Cylinder(6, 18, align=(Align.CENTER, Align.CENTER, Align.MIN))
    bot_fans = [fan40(sx * cx, BOT_Y, Z_FRONT - 22, Z_FRONT - 2) for cx in FAN_COLS for sx in (-1, 1)]
    p["fan_frame@bot"] = U2.merge(*[f_[0] for f_ in bot_fans])
    p["fan_hub@bot"] = U2.merge(*[f_[1] for f_ in bot_fans])
    p["wire_black@bat"] = U2.merge(harness([(ext["x1"] - 6, 30, ext["z1"] - 6), (140, 30, 40), (160, 16, 20)]),   # pack -> fuse
                                   harness([(180, 16, 6), (188, 16, -3), (186.5, 16, -20)]))                         # fuse -> BANK
    return p


def scene(name, parts, **cam):
    sc = U.Scene(name)
    for k, v in parts.items():
        sc.add(k.replace("@", "_"), v, style=k.split("@")[0])
    sc.write(**cam)


def main():
    full = build()
    scene("c2u_front_straight", full, width=1800, height=620, view=[0, 0.08, 1], fov=16, dist=0.62, ground=False)
    scene("c2u_rear_straight", full, width=1800, height=620, view=[0, 0.08, -1], fov=16, dist=0.62, ground=False)
    scene("c2u_front", full, width=1800, height=1100, view=[-0.55, 0.45, 1.0], fov=24, dist=0.92)
    scene("c2u_internal", build(lid=False), width=1800, height=1100, view=[0.35, 1.3, 0.95], fov=24, dist=0.9)
    for scr in ("bar-top", "bar-bottom"):
        scene(f"c2u_front_straight_{scr}", build(screen=scr), width=1800, height=620, view=[0, 0.08, 1], fov=16,
              dist=0.62, ground=False)
    f, _, _ = front_2u()
    r, _ = rear_2u()
    export_step(f, str(U.STEP / "19in_2U-Front.step"))
    export_step(r, str(U.STEP / "19in_2U-Rear.step"))
    print("done")


if __name__ == "__main__":
    main()
