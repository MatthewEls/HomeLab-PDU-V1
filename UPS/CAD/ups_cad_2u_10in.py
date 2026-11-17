"""
10" 2U single chassis, two depths (shell phase).

  "orig": his 10" depth (230.5 mm) with the HRP-300 (his PSU)
  "deep": 300 mm with the HRP-450

One chassis, one 2U front (254 x 88.1), an internal shelf; everything wired inside:
  TOP    = his PDU layout: PSU on the right (fan end at the front grille, his convention),
           smart PDU board (his 90 x 130 outline) on the left, his 5 USB-C modules at the rear.
  BOTTOM = our 10" UPS layout: 6S2P pack (230 Wh) + UPS board + BMS column; LAN on the board edge;
           BAT OUT / BUS OUT at the rear for expansion banks (same positions as the 10" banks).
Front: 2.8" IPS (320x240) centred across both halves; fans at X = +-52 in two rows (the top-right
grille sits in front of the PSU's own fan); two buttons, each with its LEDs above it
(left = system, right = battery); USB-C service under the screen.

Run after ups_cad.py:  /opt/eda/bin/python UPS/CAD/ups_cad_2u_10in.py
"""
import sys
from pathlib import Path

from build123d import Align, Cylinder, Location, Pos, export_step

sys.path.insert(0, str(Path(__file__).resolve().parent))
import boards_2u as B  # noqa: E402
import ups_cad as U  # noqa: E402
import ups_cad_2u as U2  # noqa: E402
import ups_cad_2u_chassis as C  # noqa: E402  (colours)
import detail_parts as D  # noqa: E402
from ups_cad import box, cyl_z, fan40, fan_grille, hex_field, rounded_rect_z, slot_z, text_rear, text_z, wire, harness  # noqa: E402

T = 1.5
X_IN = 105.8                      # his 10" inner half-width
Y_TOP, SHELF_Y = 85.7, 42.0
Y2 = SHELF_Y + T
PANEL_H = 88.1
FAN_X = 52.0                      # fan columns (moved out from his +-47.5 to clear the screen)
TOP_Y, BOT_Y = 64.0, 21.0
BTN_X = 92.0
SCR_Y = 43.0                                # 2.8" 240x320 IPS, portrait (locked)
USBC_Y = 40.8                               # USB-C service: FRONT-U 2.2 mm lower than the 19" (PCB top 39.2) so
                                            # its parts stay under the HRP-300 overhanging the shelf (orig depth)
DEPTH = {"orig": 230.5, "deep": 300.0}
# bottom compartment (INTERCONNECT.md): pack against the rear, CTRL (standing) then PWR in the right-hand column,
# BANK 0 in front of the pack, breaker under BAT OUT
PACK_X0, PACK_DZ = -104.0, 11.0             # pack from x -104 (clear of the GX12 body), starting zr + 11 (clear of the rear returns)
CTRL10_XB, CTRL10_DZ = 100.0, 3.0           # CTRL component face x 100 (board 100..101.6), parts face -X;
                                            # bracket leg on the back (101.6..103.1), clear of the shelf flange
PWR10_X0 = 49.0                             # 54 along X, 150 along Z (PSU terminals at the rear end)
PWR10_DZ = {"deep": 115.0,                  # 2 mm in front of CTRL (zr + 113), 13 mm behind the fans
            "orig": DEPTH["orig"] - 22.0 - 2.0 - 150.0}   # does NOT fit: as far forward as the fans allow,
                                                          # it still overlaps CTRL by 56 mm (see the clash check)
LAN10_X, LAN10_Y, LAN10_CUT = B.ctrl_rj45(CTRL10_XB, 0.0, facing=-1)   # (93.25, 15.0), cut-out 14.0 x 16.6
BRK10_X, BRK10_Y = 63.0, 12.0               # 40 A battery breaker
BANK10_X0, BANK10_DZF, BANK10_ROT = -103.0, 32.0, 270   # 100 along X, 54 along Z, front edge at zf - 32;
                                                        # M4 terminals at the right end (towards PWR)
GROMMET10 = (-12.0, -70.0, -1.0, -40.0)     # shelf grommet x0, z0, x1, z1 (between his board and the PSU)
FRONTL_XR, FRONTU_X0 = -75.0, 80.0          # FRONT-L spans x -105..-75, FRONT-U x 80..104
LED_PITCH = 8.0                             # FRONT-L LED pitch (same board as the 19")
FRONTL_TAB = (FRONTL_XR - 3.6, 83.0 - 77.4) # (-78.6, 5.6): FRONT-L lower hole on the tray-tab stud


def spdu_z_edge(variant):
    return -DEPTH[variant] / 2 + 34.0


def mount_holes(variant):
    zr, zf = -DEPTH[variant] / 2, DEPTH[variant] / 2
    floor = B.pwr(PWR10_X0, zr + PWR10_DZ[variant], 0.0)[1]
    bz1 = zf - BANK10_DZF
    floor += B.bank(BANK10_X0, bz1 - 54, 0.0, BANK10_ROT)[1]
    floor += B.ctrl_standing(CTRL10_XB, zr + CTRL10_DZ, 0.0, facing=-1)[1]
    shelf = [D.his_to_world(hx, hy, -104.0, spdu_z_edge(variant)) for (hx, hy) in D.SPDU_HOLES]
    return {"floor": floor, "shelf": shelf}


def front_holes():
    """Front-panel holes for the FRONT boards, (x, y, d): as the 19" (ups_cad_2u_chassis.front_holes)."""
    fl = B.front_left(FRONTL_XR, 0.0)[1]
    fu = B.front_usb(FRONTU_X0, 0.0, USBC_Y - 1.6)[1]
    return [(x, y, 4.2) for (x, y) in fl if (x, y) != FRONTL_TAB] + [(x, y, 3.0) for (x, y) in fu]


U.COL.setdefault("pcb_smart", dict(color="#1b5e3a", rough=0.55))


def front(zf, screen="2.8p"):
    """screen: "2.8p" (portrait, centred) | "bar-top" | "bar-bottom" (1.9\" IPS bar)."""
    z0, z1 = zf, zf + 3.0
    p = rounded_rect_z(0, PANEL_H / 2 - T, 254.0, PANEL_H, 3, z0, z1)
    for sx in (-1, 1):
        for hy in C.EARS_2U:
            p -= slot_z(sx * U.EAR10, -T + hy, 8, 5, z0 - 1, z1 + 1)
        for y in (TOP_Y, BOT_Y):
            p -= fan_grille(sx * FAN_X, y, z0 - 1, z1 + 1)
    kind = "2.8p" if screen == "2.8p" else "1.9"
    sy = SCR_Y if screen == "2.8p" else (TOP_Y if screen == "bar-top" else BOT_Y + 1.0)
    ww, wh = D.lcd_window(kind)
    p -= rounded_rect_z(0, sy, ww, wh, 1.0, z0 - 1, z1 + 1)
    ui, btn = {}, None
    bx = -BTN_X
    for by, key in ((TOP_Y, "S"), (BOT_Y + 1.0, "B")):    # top: system | bottom: battery
        p -= cyl_z(bx, by, 8, z0 - 1, z1 + 1)
        b = U.latch_button(bx, by, z1)
        btn = b if btn is None else btn + b
        for i, k in enumerate(("led_g", "led_a", "led_r")):
            p -= cyl_z(bx + (i - 1) * LED_PITCH, by + 14.0, 1.7, z0 - 1, z1 + 1)
            ui[f"{k}@{key}"] = cyl_z(bx + (i - 1) * LED_PITCH, by + 14.0, 1.5, z0 - 3, z1 + 0.6)
    ui["button"] = btn
    p -= rounded_rect_z(BTN_X, USBC_Y, 9.4, 3.6, 1.6, z0 - 1, z1 + 1)          # USB-C service, right end
    ly = 6.0 if screen == "2.8p" else (BOT_Y + 1.0 if screen == "bar-top" else TOP_Y)
    lab = U2.merge(text_z("HOMELAB PDU + UPS", 2.4 if screen == "2.8p" else 3.0, 0, ly, z1, 0.6),
                   text_z("SYSTEM", 2.0, bx, TOP_Y + 19.5, z1, 0.5), text_z("BATTERY", 2.0, bx, BOT_Y + 20.5, z1, 0.5),
                   text_z("SERVICE", 2.0, BTN_X, USBC_Y + 6, z1, 0.5))
    for k, v in D.lcd_display(kind, 0, sy, z0).items():
        ui[k + ("@disp" if "@" not in k else "")] = v
    return p, lab, ui


def rear(zr, variant):
    z0, z1 = zr - 3.0, zr
    p = box(-X_IN, -T, z0, X_IN, Y_TOP + 1.2, z1)
    c = rounded_rect_z(-54.0, TOP_Y, 88.6, 24.6, 2.0, z0 - 1, z1 + 1)          # his 5 x USB-C window (top)
    c += rounded_rect_z(88.0, TOP_Y - 6, 26.0, 28.0, 1.5, z0 - 1, z1 + 1)    # fused C14 inlet (PSU side)
    c += rounded_rect_z(88.0, TOP_Y + 14.5, 19.0, 12.5, 1.2, z0 - 1, z1 + 1)    # small 2-pole mains rocker
    # bottom: LAN (UPS board edge), BAT OUT + BUS OUT (bank chain positions)
    c += rounded_rect_z(LAN10_X, LAN10_Y, LAN10_CUT[0], LAN10_CUT[1], 0.8, z0 - 1, z1 + 1)   # jack on its side
    c += rounded_rect_z(BRK10_X, BRK10_Y, 27.0, 21.0, 0.6, z0 - 1, z1 + 1)       # battery breaker
    c += U.xt90_cut_local(U.EXP10_XT90_X, U.BANK_OUT_Y, z0 - 1, z1 + 1)
    c += cyl_z(U.BANK10_GX_X, U.BANK_OUT_Y, 6.1, z0 - 1, z1 + 1)
    xe, xg, yo = U.EXP10_XT90_X, U.BANK10_GX_X, U.BANK_OUT_Y
    keep = [
        (-98.3, TOP_Y - 12.3, -9.7, TOP_Y + 12.3), (-82, TOP_Y + 13, -26, TOP_Y + 18),                 # USB-C + label
        (75, TOP_Y - 20, 101, TOP_Y + 8), (80, TOP_Y - 24, 96, TOP_Y - 20),                           # AC inlet + label
        (78.5, TOP_Y + 8.25, 97.5, Y_TOP + 1.2),                                                     # rocker + label
        (LAN10_X - LAN10_CUT[0] / 2, LAN10_Y - LAN10_CUT[1] / 2, LAN10_X + LAN10_CUT[0] / 2, LAN10_Y + LAN10_CUT[1] / 2),
        (LAN10_X - 5, LAN10_Y + 9.2, LAN10_X + 5, LAN10_Y + 12.2),                                    # LAN
        (BRK10_X - 13.2, BRK10_Y - 10.2, BRK10_X + 13.2, BRK10_Y + 10.2),                              # breaker
        (xe - 16.65, yo - 5.75, xe + 16.65, yo + 5.75), (xe - 11, yo + 7, xe + 11, yo + 10.6),         # BAT OUT
        (xg - 6.1, yo - 6.1, xg + 6.1, yo + 6.1), (xg - 10, yo + 7, xg + 10, yo + 10.6),               # BUS OUT
        (-X_IN, SHELF_Y - 1.5, X_IN, Y2 + 1.5),                                                      # shelf band
    ]
    c += U.vent_fill(-X_IN + 5, X_IN - 5, -T + 4, Y_TOP + 1.2 - 4, keep, z0 - 1, z1 + 1)
    p -= c
    labs = U2.merge(*[text_rear(t, 2.2, x, y, z0, 0.5) for t, x, y in (
        ("USB-C 5 x 65W", -54.0, TOP_Y + 15.5), ("AC IN", 88.0, TOP_Y - 22), ("POWER", 88.0, TOP_Y + 22.5),
        ("LAN", LAN10_X, LAN10_Y + 10.7), ("BAT OUT", U.EXP10_XT90_X, 39.8), ("BUS OUT", U.BANK10_GX_X, 39.8))])
    return p, labs


def chassis(zr, zf):
    floor = box(-X_IN - T, -T, zr, X_IN + T, 0, zf)
    walls = box(-X_IN - T, 0, zr, -X_IN, Y_TOP, zf) + box(X_IN, 0, zr, X_IN + T, Y_TOP, zf)
    lid = box(-X_IN - T, Y_TOP, zr, X_IN + T, Y_TOP + 1.2, zf)
    g = GROMMET10
    shelf = box(-X_IN, SHELF_Y, zr + 4, X_IN, Y2, zf - 22) - box(g[0], SHELF_Y - 1, g[1], g[2], Y2 + 1, g[3])
    br = None
    for sx in (-1, 1):
        b = box(sx * (X_IN + T), 8, zr + 10, sx * (X_IN + T + 3), Y_TOP - 8, zr + 80)
        br = b if br is None else br + b
    return floor + walls, lid, shelf, br


def build(variant, lid=True, screen="2.8p"):
    d = DEPTH[variant]
    zr, zf = -d / 2, d / 2
    p = {}
    tray, lid_, shelf, br = chassis(zr, zf)
    p["chassis"], p["shelf"], p["bracket"] = tray, shelf, br
    if lid:
        p["lid"] = lid_
    # ---------------- top: his PDU layout
    psu_x0 = X_IN - 105.0
    psu_dc_z = (zf - 4.0 - 214.5) if variant == "orig" else (zf - 24.0 - 218.0)    # rear (DC) end of the PSU
    if variant == "orig":
        p["psu"] = U.his_psu(psu_x0 - 16.0, zf - 4.0 - 214.5).moved(Location((0, Y2, 0)))   # HRP-300 (his model)
    else:
        for k, v in D.hrp450(psu_x0, zf - 24.0, Y2, FAN_X).items():
            p[f"{k}@psu"] = v
    tf = fan40(-FAN_X, TOP_Y, zf - 22, zf - 2)                                            # board-side fan
    p["fan_frame@top"], p["fan_hub@top"] = tf
    # smart PDU board v2 on his outline, with his components where they stay; USB-C modules at the rear
    z_edge = spdu_z_edge(variant)
    for k, v in D.board_to_world(D.his_pdu_board(smart=True), -104.0, Y2 + 6.0, z_edge).items():
        p[k + "@board"] = v
    for i in range(5):                       # his 5 channels: board x 61..129 -> world X = -104 + 141.8 - x
        xw = -104.0 + 141.8 - (61.0 + i * 17.0)
        for k, v in D.xpm52c_module(xw, TOP_Y, zr + 1.0).items():
            p[f"{k}@pd{i}"] = v
    p["breaker"] = box(88 - 12, TOP_Y - 19, zr - 2, 88 + 12, TOP_Y + 7, zr + 22)            # C14 inlet body
    p["breaker_lever"] = box(88 - 8.5, TOP_Y + 9, zr - 4, 88 + 8.5, TOP_Y + 20, zr + 14)   # rocker
    # ---------------- bottom: battery (BANK 0), PWR and CTRL - the shared boards (INTERCONNECT.md)
    pk, ext = U.pack(PACK_X0, zr + PACK_DZ, cols=2, rows=6)
    p.update(pk)
    p.update(B.pwr(PWR10_X0, zr + PWR10_DZ[variant], 0.0)[0])
    p.update(B.ctrl_standing(CTRL10_XB, zr + CTRL10_DZ, 0.0, facing=-1)[0])
    bz1 = zf - BANK10_DZF
    p.update(B.bank(BANK10_X0, bz1 - 54, 0.0, BANK10_ROT)[0])
    p.update(B.breaker(BRK10_X, BRK10_Y, zr))
    p["plug"] = box(U.EXP10_XT90_X - 10.5, U.BANK_OUT_Y - 5.5, zr + 1.5, U.EXP10_XT90_X + 10.5, U.BANK_OUT_Y + 5.5, zr + 18)
    p["gx12"] = Pos(U.BANK10_GX_X, U.BANK_OUT_Y, zr) * Cylinder(6, 15, align=(Align.CENTER, Align.CENTER, Align.MIN))
    bf = [fan40(sx * FAN_X, BOT_Y, zf - 22, zf - 2) for sx in (-1, 1)]                      # NF-A4x20 (his fan)
    p["fan_frame@bot"], p["fan_hub@bot"] = bf[0][0] + bf[1][0], bf[0][1] + bf[1][1]
    # internal wiring (representative): PSU DC (rear end, top) -> grommet -> PWR PSU-A; PWR BUS_SW -> grommet
    # -> his J1; pack -> BANK; BANK BUS -> PWR BAT. Below the shelf the wires run at y 37, over the pack.
    gx, gz = (GROMMET10[0] + GROMMET10[2]) / 2, (GROMMET10[1] + GROMMET10[3]) / 2
    pz0, bz0 = zr + PWR10_DZ[variant], bz1 - 54                      # PWR M4: PSU A+ (62, pz0 + 7.6),
    p["wire_red"] = U2.merge(                                         # BAT+ (62, pz0 + 142.4), BUS_SW+ (76, pz0 + 142.4)
        harness([(35, Y2 + 27, psu_dc_z - 20), (gx - 2, Y2 + 20, psu_dc_z - 14), (gx - 2, Y2 + 6, gz - 4),
              (gx - 2, SHELF_Y - 6, gz - 4), (30, 38.5, gz), (62, 38.5, pz0 + 2), (62, 16, pz0 + 7.6)], r=2.6),  # PSU -> PWR
        harness([(76, 16, pz0 + 142.4), (76, 38.5, pz0 + 130), (40, 38.5, pz0 + 90), (gx + 2, 38.5, gz + 4),
              (gx + 2, Y2 + 6, gz + 4), (-20, Y2 + 14, gz + 10)], r=2.6),                         # BUS_SW -> his J1
        harness([(-18, 16, bz0 + 46.5), (-18, 30, bz0 + 44), (25, 38.5, bz0 + 40), (62, 30, pz0 + 145), (62, 16, pz0 + 142.4)], r=3.0))  # BANK BUS+ -> PWR BAT
    p["wire_black"] = harness([(ext["x1"] - 8, 30, ext["z1"] + 1), (20, 36, bz0 + 4), (-18, 16, bz0 + 7.5)], r=3.0)   # pack -> PACK+
    # front + rear
    f, lab, ui = front(zf, screen)
    p["panel@front"], p["label@front"] = f, lab
    p.update(ui)
    p.update(B.front_left(FRONTL_XR, zf, tab=FRONTL_TAB)[0])
    p.update(B.front_usb(FRONTU_X0, zf, USBC_Y - 1.6)[0])
    r, rl = rear(zr, variant)
    p["panel@rear"], p["label@rear"] = r, rl
    return p


def board_scene(name, smart):
    """Close-up of his PDU board (or smart v2) with its five USB-C modules, as built (no chassis)."""
    p = {}
    for k, v in D.board_to_world(D.his_pdu_board(smart=smart), -45.0, 0.0, -65.0).items():
        p[k + "@board"] = v
    for i in range(5):
        xw = -45.0 + 141.8 - (61.0 + i * 17.0)
        for k, v in D.xpm52c_module(xw, 12.6, -98.0).items():
            p[f"{k}@pd{i}"] = v
    C.scene(name, p, width=1600, height=1100, view=[0.35, 1.1, 0.75], fov=24, dist=0.82)


def main():
    board_scene("board_his_detail", smart=False)
    board_scene("board_smart_detail", smart=True)
    for v in ("orig", "deep"):
        full = build(v)
        C.scene(f"c10_{v}_front_straight", full, width=1300, height=620, view=[0, 0.08, 1], fov=16, dist=0.66, ground=False)
        C.scene(f"c10_{v}_rear_straight", full, width=1300, height=620, view=[0, 0.08, -1], fov=16, dist=0.66, ground=False)
        C.scene(f"c10_{v}_internal", build(v, lid=False), width=1600, height=1100, view=[-0.45, 1.3, 0.95], fov=24, dist=0.9)
        C.scene(f"c10_{v}_front", full, width=1600, height=1100, view=[-0.6, 0.45, 1.0], fov=24, dist=0.95)
        if v == "orig":
            for scr in ("bar-top", "bar-bottom"):
                C.scene(f"c10_orig_front_straight_{scr}", build(v, screen=scr), width=1300, height=620,
                        view=[0, 0.08, 1], fov=16, dist=0.66, ground=False)
        f, _, _ = front(DEPTH[v] / 2)
        r, _ = rear(-DEPTH[v] / 2, v)
        export_step(f, str(U.STEP / f"10in_2U_{v}-Front.step"))
        export_step(r, str(U.STEP / f"10in_2U_{v}-Rear.step"))
    print("done")


if __name__ == "__main__":
    main()
