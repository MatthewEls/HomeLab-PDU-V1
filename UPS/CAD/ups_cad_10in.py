"""
10" stack brought up to the main version (Matthew's build): sheet-metal one-piece panels for his
10" PDU, a drop-in SMART PDU board, and both fronts on one grid.

  - His 10" front grid: fans at X = +-47.5 mm (symmetric), button at -89 mm. Both 10" units use it:
        PDU: [LEDs/button] . fan . "HOMELAB PDU" . fan . [USB-C service]
        UPS: [LEDs/button] . fan .     OLED      . fan . [label / USB-C service]
  - Smart PDU board: his exact outline (90 x 130 mm, from his Edge_Cuts) and connector positions
    (from his PCBWay position file). Q1 + gate network removed; 5 x eFuse (one per USB-C channel,
    switch + current limit + current monitor), ESP32-C3-MINI-1, RS-485 link to the UPS (GX12-4
    'CTRL' on both rears), PWM on his two fan headers, front LED header.
  - PDU rear (sheet metal): his USB-C window, XT60 PSU OUT / 24V IN + GX12 CTRL low, intake vents
    above (behind the PSU's terminal end).

Run after ups_cad.py:  /opt/eda/bin/python UPS/CAD/ups_cad_10in.py
"""
import csv
import sys
from pathlib import Path

from build123d import Align, Cylinder, Location, Pos, export_step, extrude, fillet, Plane, Rectangle, Circle, Axis

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ups_cad as U  # noqa: E402
import ups_cad_2u as U2  # noqa: E402
from ups_cad import (BTN_Y, EAR10, HOLES_1U, LED_Y, box, cyl_z, fan_grille, hex_field, his_step,  # noqa: E402
                     latch_button, rounded_rect_z, slot_z, text_rear, text_z, wire)
from his_panel_mods import xt60_cut  # noqa: E402

U1 = 44.45
POS = U.REPO / "PCB" / "PCBWay" / "HomeLab-PSU-V1_positions.csv"
PDU_PSU_OUT_X, PDU_IN_X, PDU_CTRL_X, PDU_CONN_Y = 31.0, 76.0, 53.5, 10.0
U.COL.update({"pcb_smart": dict(color="#1b5e3a", rough=0.55), "silk": dict(color="#f2f2f2", rough=0.6, noedges=True)})


# ---------------------------------------------------------------- panels
def pdu10_front():
    """His 10" PDU front as one-piece sheet metal, main-version rules (LEDs above the button)."""
    z0, z1 = 115.2, 118.2
    p = rounded_rect_z(0, 21, 254, 44, 3, z0, z1)
    for sx in (-1, 1):
        for hy in HOLES_1U:
            p -= slot_z(sx * EAR10, hy, 8, 5, z0 - 1, z1 + 1)
    for fx in U.FANS10_X:
        p -= fan_grille(fx, 21, z0 - 1, z1 + 1)
    for x in U.LEDS10_X:
        p -= cyl_z(x, LED_Y, 1.7, z0 - 1, z1 + 1)
    p -= cyl_z(U.BTN10_X, BTN_Y, 8, z0 - 1, z1 + 1)
    p -= rounded_rect_z(U.USBC10_X, BTN_Y, 9.4, 3.6, 1.6, z0 - 1, z1 + 1)
    p += box(-105, 0.5, z0 - 6, 105, 2.5, z0) + box(-105, 38.5, z0 - 6, 105, 40.5, z0)
    lab = text_z("HOMELAB PDU", 4.2, 0, 21, z1, 0.6)
    ui = {"button": latch_button(U.BTN10_X, BTN_Y, z1)}
    for x, k in zip(U.LEDS10_X, ("led_g", "led_a", "led_r")):
        ui[k] = cyl_z(x, LED_Y, 1.5, z0 - 3, z1 + 0.6)
    ui["comp_black@usbc"] = box(U.USBC10_X - 4.5, BTN_Y - 1.6, 101, U.USBC10_X + 4.5, BTN_Y + 1.6, 115.2)
    return p, lab, ui


def pdu10_rear():
    """His 10" PDU rear as one-piece sheet metal: his USB-C window kept; XT60 PSU OUT / 24V IN and
    GX12-4 CTRL along the bottom; intake vents above them (behind the PSU's terminal end)."""
    z0, z1 = -115.2, -112.2
    p = box(-105.8, -1, z0, 105.8, 42, z1)
    c = rounded_rect_z(-54.0, 19.5, 88.6, 24.6, 2.0, z0 - 1, z1 + 1)       # his USB-C window (world X -98.3..-9.7)
    c += xt60_cut(PDU_PSU_OUT_X, PDU_CONN_Y, z0 - 1, z1 + 1)
    c += xt60_cut(PDU_IN_X, PDU_CONN_Y, z0 - 1, z1 + 1)
    c += cyl_z(PDU_CTRL_X, PDU_CONN_Y, 6.1, z0 - 1, z1 + 1)
    c += hex_field(10, 102, 22, 40, 3.2, 1.6, z0 - 1, z1 + 1)
    p -= c
    p += box(-105.8, -1, z1, -102.8, 42, z1 + 8) + box(102.8, -1, z1, 105.8, 42, z1 + 8)
    labs = None
    for t, x in (("PSU OUT", PDU_PSU_OUT_X), ("CTRL", PDU_CTRL_X), ("24V IN", PDU_IN_X), ("USB-C", -54.0)):
        tt = text_rear(t, 2.6, x, 17.0 if t != "USB-C" else 35.5, z0, 0.5)
        labs = tt if labs is None else labs + tt
    return p, labs


# ---------------------------------------------------------------- smart PDU board
def board_outline():
    """His Edge_Cuts: 90 x 130 mm, r2 corners, a 1.6 mm half-round notch in each long side."""
    b = Rectangle(90, 130)
    b = Plane.XY * Pos(96.8, -103.3) * b
    sk = extrude(b, amount=1.6)
    sk = fillet(sk.edges().filter_by(Axis.Z), 2.0)
    for x in (51.8, 141.8):
        sk -= Pos(x, -156.95, -1) * Cylinder(1.6, 4, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return sk


def smart_board():
    """Return parts in BOARD coordinates (x 51.8..141.8, y -168.3..-38.3, z up), mapped to the
    renderer frame as X = x - 96.8, Z = y + 103.3 (board top facing +Y)."""
    pos = {r["designator"]: (float(r["pos_x"]), float(r["pos_y"])) for r in csv.DictReader(open(POS, encoding="utf-8-sig"))}

    def at(x, y, w, d, h, z=1.6):
        return box(x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + h)

    parts = {"pcb_smart": board_outline()}
    kept = []
    # his connectors, same positions: J1 power in, J2 button, J17/J18 fans, J19, J20 sense, J21/J22
    kept += [at(*pos["J1"], 9.6, 13.5, 11), at(*pos["J2"], 9.6, 13.5, 11)]
    kept += [at(*pos[k], 7.6, 2.5, 8.5) for k in ("J17", "J18")] + [at(*pos[k], 5.1, 2.5, 8.5) for k in ("J19", "J21", "J22")]
    kept += [at(*pos["J20"], 6, 4.5, 6)]
    caps = [Pos(*pos[k], 1.6) * Cylinder(5, 10.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
            for k in ("C1", "C2", "C5", "C6", "C7", "C8", "C9")]
    black = [at(*pos[k], 4.6, 3.6, 2.3) for k in ("D1", "D2", "D3", "D4", "D5", "D6")]
    black += [at(*pos[k], 3.2, 1.6, 1.0) for k in ("C10", "C11", "C12", "C13", "C14")]
    red = [at(*pos["F1"], 6.1, 2.5, 3)]
    # NEW: per-channel eFuse in place of F2..F6 (+ sense/limit resistors), Q1 + gate network removed
    efuse = [at(pos[k][0], pos[k][1] + 1.0, 4.0, 4.0, 0.9) for k in ("F2", "F3", "F4", "F5", "F6")]
    efuse += [at(pos[k][0] + 4.5, pos[k][1] + 1.0, 1.6, 0.8, 0.5) for k in ("F2", "F3", "F4", "F5", "F6")]
    # NEW: ESP32-C3-MINI-1 + 3V3 buck + RS-485 transceiver + CTRL JST-PH 4 + front LED/USB header
    metal = [at(104.0, -82.0, 13.2, 16.6, 2.4)]                         # ESP32-C3-MINI-1 (shielded)
    black += [at(88.0, -72.0, 3, 3, 1.0), at(88.0, -79.0, 4, 4, 2.5)]  # 3V3 buck + inductor
    black += [at(118.0, -66.0, 5, 4, 1.6)]                             # RS-485 transceiver (SOIC-8)
    black += [at(66.0, -106.7, 2.9, 2.9, 0.9), at(73.0, -106.7, 2.9, 2.9, 0.9)]   # fan PWM FETs (where Q1 was)
    white = [at(118.0, -48.0, 9.9, 4.5, 6.0),                          # CTRL: JST-PH 4 (A, B, GND, wake)
             at(104.0, -96.0, 12.4, 4.5, 6.0)]                         # FRONT: LEDs + USB D+/D- to the front panel
    parts["comp_black"] = U2.merge(*black, *efuse)
    parts["comp_cap"] = U2.merge(*caps)
    parts["comp_metal"] = U2.merge(*metal)
    parts["comp_red"] = U2.merge(*red)
    parts["bms_hdr"] = U2.merge(*kept, *white)
    t1 = text_z("SMART PDU v2", 3.0, 96.8, -62.0, 1.6, 0.05)
    t2 = text_z("drop-in for ShrikeLab HomeLab PDU", 1.8, 96.8, -146.5, 1.6, 0.05)
    t3 = text_z("ESP32-C3", 1.6, 104.0, -72.0, 4.0, 0.05)
    parts["silk"] = U2.merge(t1, t2, t3)
    # map to renderer frame: board XY plane -> world XZ (top facing +Y)
    out = {}
    for k, v in parts.items():
        if v is None:
            continue
        out[k] = v.rotate(Axis.X, -90).moved(Location((-96.8, 0, -103.3)))
    return out


# ---------------------------------------------------------------- assemblies
def build_pdu10_smart(dy):
    p = {}
    p["tray"] = his_step("10in_Single/Metal_Tray.STEP")
    p["lid"] = his_step("10in_Single/Metal_Lid.STEP", y=43)
    f, lab, ui = pdu10_front()
    p["panel@front"], p["label@front"] = f, lab
    for k, v in ui.items():
        p[k + "@pdu"] = v
    r, rl = pdu10_rear()
    p["panel@rear"], p["label@rear"] = r, rl
    p["pd_module"] = U2.merge(*[box(-90 + i * 17.3 - 7.5, 6.6, -114, -90 + i * 17.3 + 7.5, 18, -92) for i in range(5)])
    p["gx12@ctrl"] = Pos(PDU_CTRL_X, PDU_CONN_Y, -112.2) * Cylinder(6, 15, align=(Align.CENTER, Align.CENTER, Align.MIN))
    p["comp_xt60@pdu"] = (box(PDU_PSU_OUT_X - 7.8, PDU_CONN_Y - 4.1, -112.2, PDU_PSU_OUT_X + 7.8, PDU_CONN_Y + 4.1, -95)
                          + box(PDU_IN_X - 7.8, PDU_CONN_Y - 4.1, -112.2, PDU_IN_X + 7.8, PDU_CONN_Y + 4.1, -95))
    if dy:
        p = {k: v.moved(Location((0, dy, 0))) for k, v in p.items()}
    return p


def stack_cables(conn):
    """XT60 jumpers (PDU PSU OUT -> UPS 24V IN, UPS 24V OUT -> PDU 24V IN) + GX12 CTRL cable."""
    xa, xb, _, yt = conn
    y_ups = yt + 4.1
    y_pdu = PDU_CONN_Y + U1
    c = {}
    c["plug"] = U2.merge(*[box(x - 7.8, y - 4.3, -136, x + 7.8, y + 4.3, -115.2)
                           for x, y in ((xa, y_ups), (xb, y_ups), (PDU_PSU_OUT_X, y_pdu), (PDU_IN_X, y_pdu))])
    c["gx12@plugs"] = U2.merge(Pos(PDU_CTRL_X, y_pdu, -137) * Cylinder(7, 22, align=(Align.CENTER, Align.CENTER, Align.MIN)),
                               Pos(U.CTRL10_X, U.CTRL10_Y, -137) * Cylinder(7, 22, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    c["wire_red@j"] = U2.merge(
        wire([(PDU_PSU_OUT_X, y_pdu, -135), (PDU_PSU_OUT_X, y_pdu - 8, -150), (xa, y_ups + 8, -150), (xa, y_ups, -135)], r=3.0),
        wire([(xb, y_ups, -135), (xb, y_ups + 8, -146), (PDU_IN_X, y_pdu - 8, -146), (PDU_IN_X, y_pdu, -135)], r=3.0))
    c["cable"] = wire([(PDU_CTRL_X, y_pdu, -136), (PDU_CTRL_X, y_pdu - 6, -150), (U.CTRL10_X, U.CTRL10_Y + 6, -150),
                       (U.CTRL10_X, U.CTRL10_Y, -136)], r=2.4)
    return c


def main():
    ups, ext, conn = U.build_ups10()
    pdu = build_pdu10_smart(U1)
    pdu.update(stack_cables(conn))
    U.write_scene("stack10", ups, extra=pdu, width=1600, height=1100, view=[-0.6, 0.5, 1.0], fov=26, dist=0.95)
    U.write_scene("stack10_rear", ups, extra=pdu, width=1600, height=1100, view=[0.6, 0.42, -1.0], fov=26, dist=0.9)
    U.write_scene("stack10_front_straight", ups, extra=pdu, width=1400, height=700, view=[0, 0.12, 1], fov=18,
                  dist=0.75, ground=False)
    U.write_scene("ups10_front", ups, width=1600, height=1000, view=[-0.65, 0.42, 1.0], fov=26, dist=0.95)
    U.write_scene("ups10_rear", ups, width=1600, height=1000, view=[0.7, 0.45, -1.0], fov=26, dist=0.95)
    inner = {k: v for k, v in ups.items() if k != "lid"}
    U.write_scene("ups10_internal", inner, width=1600, height=1000, view=[-0.75, 1.05, 1.0], fov=26, dist=0.92)
    sb = smart_board()
    sc = U.Scene("smart_pdu_board")
    for k, v in sb.items():
        sc.add(k.replace("@", "_"), v, style=k.split("@")[0])
    sc.write(width=1400, height=1100, view=[0.25, 1.4, 0.55], fov=22, dist=0.85)
    f, _, _ = pdu10_front()
    r, _ = pdu10_rear()
    export_step(f, str(U.STEP / "10in_PDU-Front_SheetMetal.step"))
    export_step(r, str(U.STEP / "10in_PDU-Rear_SheetMetal.step"))
    export_step(board_outline(), str(U.STEP / "SmartPDU_Board_Outline.step"))
    print("done")


if __name__ == "__main__":
    main()
