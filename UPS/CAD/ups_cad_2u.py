"""
19" 2U model + external-UPS connections for his originals (concept CAD).

  Top 1U  "PDU-UPS": his 19in_Dual shell. Left half = his PDU assembly (PSU A + board, 5 outputs).
          Right half = PSU B + our UPS board. Both PSUs feed one 24V bus through ideal diodes, so
          either can carry the full 5-port load; each has its own IEC inlet (his rear panels).
  Bottom 1U "battery shelf": his 19in_Single tray/lid, 6S5P LiFePO4 (30 x 32700), BMS, fuse,
          breaker, XT90 + GX12 to the PDU-UPS above. No converter electronics in the shelf.

Also regenerates the 10" stack scenes with his modified 10in_Single rear (XT60 24V IN / PSU OUT)
and the two jumper cables to the 10" UPS unit.

Run after his_panel_mods.py:  /opt/eda/bin/python UPS/CAD/ups_cad_2u.py
"""
import sys
from pathlib import Path

from build123d import Align, Cylinder, Location, Pos, Rot, export_step, import_stl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ups_cad as U  # noqa: E402
from ups_cad import (CELL_D, CELL_L, CELL_Y, EAR19, HOLES_1U, PITCH, WALL, box, cyl_z, fan40,  # noqa: E402
                     hex_field, his_psu, his_step, his_stl, main_pcb, oled_and_leds, rounded_rect_z,
                     slot_z, text_rear, text_z, wire, write_scene)

HERE = Path(__file__).resolve().parent
MODS = HERE / "his_mods"
U1 = 44.45
SHELF_FANS_X = (-170.0, -95.0, 30.0, 160.0)
TOP_FANS_X = (-149.5, -60.5, 70.0, 159.0)      # behind his four front grilles (19in_Dual)

U.COL.update({
    "cable": dict(color="#151515", rough=0.55, noedges=True),
    "plug": dict(color="#f2c200", rough=0.45),
    "gx12": dict(color="#bfc5ca", metal=0.9, rough=0.3),
    "pd_module": dict(color="#3fae5a", rough=0.5),
    "busbar": dict(color="#c9874a", metal=0.9, rough=0.3),
    "fuse": dict(color="#e8e2d0", rough=0.5),
    "breaker": dict(color="#202225", rough=0.4),
    "breaker_lever": dict(color="#d0302b", rough=0.4),
})


def mod_stl(name, x=0.0, y=0.0, z=0.0, rot_y=0.0):
    s = import_stl(str(MODS / name))
    if rot_y:
        s = s.rotate(U.Axis.Y, rot_y)
    return s.moved(Location((x, y, z)))


def merge(*shapes):
    acc = None
    for s in shapes:
        if s is not None:
            acc = s if acc is None else acc + s
    return acc


# ---------------------------------------------------------------- battery shelf
def pack_z(x_left, z_rear, cols, rows):
    """Cells along Z: `rows` cells end-to-end in depth, `cols` side by side across X."""
    zs = [z_rear + i * (WALL + CELL_L) for i in range(rows + 1)]
    x_right = x_left + cols * PITCH + 2
    holders = box(x_left, 0, zs[0], x_right, 1.5, zs[-1] + WALL)
    for c in range(cols):
        holders -= box(x_left + 5 + c * PITCH, -1, zs[0] + 8, x_left + PITCH - 3 + c * PITCH, 3, zs[-1] - 5)
    cells = caps = nickel = None
    for zw in zs:
        wall = box(x_left, 0, zw, x_right, 26, zw + WALL)
        for c in range(cols):
            wall -= cyl_z(x_left + 1 + PITCH / 2 + c * PITCH, CELL_Y, CELL_D / 2 + 0.3, zw - 1, zw + WALL + 1)
        holders += wall
    for r in range(rows):
        z0 = zs[r] + WALL
        for c in range(cols):
            cx = x_left + 1 + PITCH / 2 + c * PITCH
            body = cyl_z(cx, CELL_Y, CELL_D / 2, z0 + 0.6, z0 + CELL_L - 0.6)
            cap = cyl_z(cx, CELL_Y, 6, z0, z0 + 0.6) + cyl_z(cx, CELL_Y, 11, z0 + CELL_L - 0.6, z0 + CELL_L)
            cells = merge(cells, body)
            caps = merge(caps, cap)
    # nickel strips across groups of 5 on the front and rear faces
    for zf in (zs[0] - 0.4, zs[-1] + WALL):
        for g in range(cols // 5):
            nickel = merge(nickel, box(x_left + 4 + g * 5 * PITCH, CELL_Y - 4, zf,
                                       x_left - 2 + (g + 1) * 5 * PITCH, CELL_Y + 4, zf + 0.4))
    ext = dict(x0=x_left, x1=x_right, z0=zs[0], z1=zs[-1] + WALL, top=CELL_Y + CELL_D / 2)
    return {"cells": cells, "cell_caps": caps, "holder": holders, "nickel": nickel}, ext


def shelf_front_right():
    """Right half of the shelf front (outline of his 19" Front_1: X -1.9..242.1, ears right)."""
    z0, z1 = 135.0, 138.0
    p = rounded_rect_z(120.1, 21, 244.0, 44, 3, z0, z1)
    for hy in (HOLES_1U[0], 22.225 - 1, HOLES_1U[1]):
        p -= slot_z(EAR19, hy, 8, 5, z0 - 1, z1 + 1)
    for fx in (30.0, 160.0):
        p -= U.fan_grille(fx, 21, z0 - 1, z1 + 1)
    p += box(4, 0.5, z0 - 4, 216, 2.5, z0) + box(4, 38.5, z0 - 4, 216, 40.5, z0)
    lab = merge(text_z("BATTERY PACK", 4.6, 95, 25, z1, 0.6),
                text_z("6S5P LiFePO4 19.2V 576Wh", 2.6, 95, 15, z1, 0.6))
    return p, lab


def shelf_rear(xt90_x=29.0, gx12_x=57.0, vents=(80, 140)):
    """Shelf / battery-bank rear (two halves split at X=-3). Daisy chain: BAT IN + BUS IN at y 10
    (from the unit above), BAT OUT + BUS OUT at y 31 (to the next bank below)."""
    z0, z1 = -135.0, -132.0
    left = box(-219.4, -1, z0, -3.0, 42, z1) - hex_field(-212, -10, 5, 37, 4.2, 2.0, z0 - 1, z1 + 1)
    right = box(-3.0, -1, z0, 219.4, 42, z1)
    from his_panel_mods import xt90_cut
    for y in (U.BANK_IN_Y, U.BANK_OUT_Y):
        right -= xt90_cut(xt90_x, y, z0 - 1, z1 + 1)
        right -= cyl_z(gx12_x, y, 6.1, z0 - 1, z1 + 1)
    right -= rounded_rect_z(170.0, 19.5, 30.0, 22.0, 1.5, z0 - 1, z1 + 1)      # DC breaker
    right -= hex_field(vents[0], vents[1], 5, 37, 4.2, 2.0, z0 - 1, z1 + 1)
    labs = merge(text_rear("BAT OUT", 2.2, xt90_x, 39.8, z0, 0.5), text_rear("BAT IN", 2.2, xt90_x, 1.6, z0, 0.5),
                 text_rear("BUS OUT", 2.2, gx12_x, 39.8, z0, 0.5), text_rear("BUS IN", 2.2, gx12_x, 1.6, z0, 0.5),
                 text_rear("BREAKER 40A", 2.8, 170.0, 36.0, z0, 0.5))
    return left, right, labs


def build_shelf(dy=0.0, lid=True, xt90_x=29.0, gx12_x=57.0, vents=(80, 140)):
    p = {}
    p["tray"] = his_step("19in_Single/19in_Single-Tray.stp")
    if lid:
        p["lid"] = his_step("19in_Single/19in_Single-Lid.stp", y=43)
    pk, ext = pack_z(-217.0, -106.0, cols=10, rows=3)          # 6S5P = 30 cells
    p.update(pk)
    # BMS (larger 6S unit), MIDI fuse, breaker body, panel connectors
    p["bms_board"] = box(124, 3, -62, 212, 4.6, 4)
    p["bms_sink"] = box(128, 4.6, -58, 208, 13, 0) - merge(*[box(131 + i * 5, 9, -60, 133 + i * 5, 14, 2) for i in range(15)])
    p["bms_hdr"] = box(126, 4.6, -2, 146, 10, 3)
    p["fuse"] = box(150, 0, 20, 190, 14, 48)
    p["busbar"] = box(155, 14, 26, 185, 15.5, 42)
    p["breaker"] = box(156, 9, -132, 184, 31, -102)
    p["breaker_lever"] = box(165, 14, -138, 175, 26, -135)
    p["plug"] = merge(*[box(xt90_x - 10.5, y - 5.5, -132, xt90_x + 10.5, y + 5.5, -114)       # XT90 IN / OUT
                        for y in (U.BANK_IN_Y, U.BANK_OUT_Y)])
    p["gx12"] = merge(*[Pos(gx12_x, y, -132) * Cylinder(6, 18, align=(Align.CENTER, Align.CENTER, Align.MIN))
                        for y in (U.BANK_IN_Y, U.BANK_OUT_Y)])
    # shelf: one button (BMS master on/off) under the left LEDs (state of charge); right LEDs = BMS status
    p["panel@frontR"], p["label"], ui = U.front19_full(usbc=False, oled=False, label="BATTERY PACK",
                                                     sublabel="6S5P LiFePO4  19.2V  576Wh")
    p.update(ui)
    shelf_fans = [fan40(fx, 21, 121.0, 131.0) for fx in U.FANS19_X]            # 4 x 40x10 mm, symmetric
    p["fan_frame"] = merge(*[f[0] for f in shelf_fans])
    p["fan_hub"] = merge(*[f[1] for f in shelf_fans])
    left, right, labs = shelf_rear(xt90_x, gx12_x, vents)
    p["panel@rearL"], p["panel@rearR"], p["label@rear"] = left, right, labs
    # main leads: pack (+/-) at its right edge -> BMS -> fuse -> breaker -> XT90 (behind the pack)
    yt = ext["top"] + 3
    p["wire_red"] = merge(wire([(ext["x1"] - 6, yt, ext["z1"] - 6), (150, yt, 60), (170, 15, 48)]),
                          wire([(185, 15, 22), (200, yt, -20), (170, 31, -100)]),
                          wire([(160, 30, -110), (100, 37, -118), (xt90_x + 11, 30, -116)], r=2.8))
    p["wire_black"] = merge(wire([(ext["x1"] - 6, yt, ext["z0"] + 6), (122, yt, -40), (130, 12, -30)]),
                            wire([(140, 12, -62), (120, 37, -112), (xt90_x - 9, 26, -116)], r=2.8),
                            wire([(146, 9, 0), (100, 37, -110), (gx12_x, 22, -114)], r=1.6))
    if dy:
        p = {k: v.moved(Location((0, dy, 0))) for k, v in p.items()}
    return p


# ---------------------------------------------------------------- top 1U PDU-UPS
def build_pdu_ups(dy=0.0, lid=True):
    p = {}
    p["tray"] = his_step("19in_Dual/19in_Dual-Tray.stp")
    if lid:
        p["lid"] = his_step("19in_Dual/19in_Dual-Lid.stp", y=43)
    p["panel_his@rearL"] = his_stl("19in_Dual/19in_Dual-Rear_2.stl", x=-219.4, y=-1, z=-135)
    p["his_internal"] = mod_stl("19in_Dual-Divider_UPS.stl", x=-2, z=-122)
    p["panel@front"], p["label@front"], ui = U.front19_full(label="HOMELAB PDU + UPS")
    p.update(ui)
    p["panel@rear"] = mod_stl("19in_Dual-Rear_1_UPS.stl", x=-3.0, y=-1, z=-135)
    # left half: his PDU assembly (PSU A + board with 5 PD modules) - simplified
    p["psu"] = merge(his_psu(-141.0, -102.0), his_psu(82.0, -102.0))       # PSU A, PSU B
    p["pdu_pcb"] = box(-214, 8, -118, -146, 9.6, 20)
    p["pd_module"] = merge(*[box(-212 + i * 13.5, 9.6, -120, -201 + i * 13.5, 20, -96) for i in range(5)])
    top_fans = [fan40(fx, 21, *U.FAN19_Z) for fx in U.FANS19_X]            # 4 x 40x20 mm, symmetric
    p["fan_frame"] = merge(*[f[0] for f in top_fans])
    p["fan_hub"] = merge(*[f[1] for f in top_fans])
    # right half: our UPS board where his second PDU board would be
    board = main_pcb(6.0, -110.5, 63.0, 22.0, connectors=False)
    p.update(board)
    p["plug"] = box(29 - 10.5, 14.0, -132, 29 + 10.5, 25.0, -114)          # XT90 socket body
    p["gx12"] = Pos(57, 19.5, -132) * Cylinder(6, 18, align=(Align.CENTER, Align.CENTER, Align.MIN))
    p["comp_metal@rj45"] = box(73, 12.7, -132, 89, 26.3, -110)
    # DC-output board in front of the UPS board; 6 jacks in his rear (Rear_1 local x 104/116/128)
    for k, v in U.dc_out_board(8.0, 30.0, 78.0, 104.0).items():
        p[k] = v
    jb, jn = U.barrel_jacks((101.0, 113.0, 125.0), (11.0, 30.0), -132.0, -135.0)
    p["comp_black@jacks"], p["comp_metal@jacknuts"] = jb, jn
    p["wire_black@dcharness"] = wire([(43, 15, 97), (72, 30, 80), (78, 30, 0), (80, 30, -90), (110, 28, -116),
                                      (113, 22, -120)], r=3.2)
    # IEC inlet + rocker switch (one per PSU) in his rear windows
    iec = None
    sw = None
    for x0 in (-76.9, 140.4):
        iec = merge(iec, box(x0 + 2, 5, -137, x0 + 36, 37, -120) - box(x0 + 7, 11, -138, x0 + 31, 31, -134))
        sw = merge(sw, box(x0 + 42, 13, -137.5, x0 + 56, 29, -128))
    p["breaker"] = iec
    p["breaker_lever"] = sw
    # 24V wiring (kept low, behind the PSUs, through the divider notch):
    #   PSU A + PSU B -> UPS board IN (ideal diodes);  UPS board OUT -> PDU board J1
    p["wire_red"] = merge(
        wire([(-60, 10, -106), (-20, 9, -113), (0, 9, -113), (14, 9, -100)], r=2.6),
        wire([(120, 10, -106), (80, 9, -114), (55, 9, -104)], r=2.6),
        wire([(24, 9, -98), (6, 12, -110), (0, 12, -110), (-80, 12, -114), (-150, 12, -108), (-170, 11, -95)], r=2.6),
        wire([(29, 20, -114), (24, 14, -104), (34, 9, -96)], r=2.8))
    p["wire_black"] = merge(wire([(57, 19.5, -114), (50, 14, -104), (45, 9, -92)], r=1.6))
    if dy:
        p = {k: v.moved(Location((0, dy, 0))) for k, v in p.items()}
    return p


def rear_cables_2u():
    """XT90 battery cable and GX12 BMS cable between shelf (Y 0) and PDU-UPS (Y +1U)."""
    c = {}
    yb, yt = 19.5, 19.5 + U1
    c["plug@bot"] = box(18.5, yb - 5.5, -160, 39.5, yb + 5.5, -135)
    c["plug@top"] = box(18.5, yt - 5.5, -160, 39.5, yt + 5.5, -135)
    c["gx12@bot"] = Pos(57, yb, -158) * Cylinder(7, 23, align=(Align.CENTER, Align.CENTER, Align.MIN))
    c["gx12@top"] = Pos(57, yt, -158) * Cylinder(7, 23, align=(Align.CENTER, Align.CENTER, Align.MIN))
    c["cable"] = merge(wire([(29, yt, -159), (29, yt - 6, -175), (29, yb + 6, -175), (29, yb, -159)], r=4.5),
                       wire([(57, yt, -157), (57, yt - 6, -170), (57, yb + 6, -170), (57, yb, -157)], r=2.6))
    return c


# ---------------------------------------------------------------- 10" stack with modified rear + jumpers
def build_pdu10_mod(dy):
    p = {}
    p["tray"] = his_step("10in_Single/Metal_Tray.STEP", y=dy)
    p["lid"] = his_step("10in_Single/Metal_Lid.STEP", y=dy + 43)
    p["panel_his"] = his_stl("10in_Single/10in_Single-Front.stl", x=-127, y=dy - 1)
    p["panel_his@rear"] = mod_stl("10in_Single-Rear_UPS.stl", rot_y=180, x=107, y=dy - 1, z=-82.9)
    return p


def jumpers10(conn, dy):
    """PDU 'PSU OUT' -> UPS '24V IN', UPS '24V OUT' -> PDU '24V IN' (XT60 jumper cables)."""
    xa, xb, _, yt = conn                     # UPS IN, UPS OUT
    y_ups = yt + 4.1
    y_pdu = 24.0 - 1 + dy
    pdu_out_x, pdu_in_x = 107 - 76.0, 107 - 31.0
    c = {}
    plugs = []
    for x, y in ((xa, y_ups), (xb, y_ups), (pdu_out_x, y_pdu), (pdu_in_x, y_pdu)):
        plugs.append(box(x - 7.8, y - 4.3, -136, x + 7.8, y + 4.3, -115.2))
    c["plug"] = merge(*plugs)
    c["wire_red@j"] = merge(
        wire([(pdu_out_x, y_pdu, -135), (pdu_out_x, y_pdu - 8, -150), (xa, y_ups + 8, -150), (xa, y_ups, -135)], r=3.0),
        wire([(xb, y_ups, -135), (xb, y_ups + 8, -146), (pdu_in_x, y_pdu - 8, -146), (pdu_in_x, y_pdu, -135)], r=3.0))
    return c


def main():
    # 10" stack, regenerated with the modified PDU rear and jumper cables
    ups, ext, conn = U.build_ups10()
    pdu = build_pdu10_mod(U1)
    pdu.update(jumpers10(conn, U1))
    write_scene("stack10", ups, extra=pdu, width=1600, height=1100, view=[-0.6, 0.5, 1.0], fov=26, dist=0.95)
    write_scene("stack10_rear", ups, extra=pdu, width=1600, height=1100, view=[0.6, 0.42, -1.0], fov=26, dist=0.9)

    # 19" 2U
    top = build_pdu_ups(dy=U1)
    shelf = build_shelf()
    allp = {**{"t_" + k: v for k, v in top.items()}, **{"s_" + k: v for k, v in shelf.items()}}
    allp_style = {k: v for k, v in allp.items()}
    sc = U.Scene("u2_front")
    for k, v in allp_style.items():
        sc.add(k.replace("@", "_"), v, style=k[2:].split("@")[0])
    sc.write(width=1800, height=1100, view=[-0.55, 0.45, 1.0], fov=24, dist=0.92)
    cab = rear_cables_2u()
    sc = U.Scene("u2_rear")
    for k, v in {**allp_style, **{"c_" + k: v for k, v in cab.items()}}.items():
        sc.add(k.replace("@", "_"), v, style=k[2:].split("@")[0])
    sc.write(width=1800, height=1100, view=[0.55, 0.42, -1.0], fov=24, dist=0.9)

    sc = U.Scene("u2_top_internal")
    for k, v in build_pdu_ups(lid=False).items():
        sc.add(k.replace("@", "_"), v, style=k.split("@")[0])
    sc.write(width=1800, height=1000, view=[0.5, 1.15, 1.0], fov=24, dist=0.88)

    sc = U.Scene("u2_shelf_internal")
    for k, v in build_shelf(lid=False).items():
        sc.add(k.replace("@", "_"), v, style=k.split("@")[0])
    sc.write(width=1800, height=1000, view=[0.5, 1.15, 1.0], fov=24, dist=0.88)

    export_step(shelf["panel@frontR"], str(U.STEP / "19in_Battery-Front_Symmetric.step"))
    l, r, _ = shelf_rear()
    export_step(l, str(U.STEP / "19in_Battery-Rear_Left.step"))
    export_step(r, str(U.STEP / "19in_Battery-Rear_Right.step"))
    export_step(shelf["holder"], str(U.STEP / "Battery-CellHolder_6S5P.step"))
    print("done")


if __name__ == "__main__":
    main()
