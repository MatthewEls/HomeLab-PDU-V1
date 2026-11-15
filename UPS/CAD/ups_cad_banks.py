"""
Expansion battery banks (daisy chain) for the 10" and 19" versions.

Each bank = cells + its own BMS + fuse + a small BANK BOARD:
  - discharge to the shared battery bus through an ideal diode (banks never back-feed each other),
  - charge from the bus through a current-limited switch (~5 A) so mismatched banks equalise slowly,
  - ESP32-C3 + CAN transceiver: reads its BMS, reports on the bank bus, takes its ID from its chain
    position, auto-terminates when nothing is plugged into BUS OUT.

Connectors (same X on every unit, so chain cables run straight down):
  10": XT90 BAT IN (y 10) / BAT OUT (y 31) at X 76 ; GX12-7 BUS IN (y 10) / BUS OUT (y 31) at X 10.
       The UPS unit's own expansion port = XT90 at (76, 31) + GX12 at (10, 31).
  19": XT90 BAT IN/OUT at X 103 ; GX12 BUS IN/OUT at X 76 (main unit's ports sit at y 20.5).

Run after ups_cad.py, ups_cad_2u.py, ups_cad_10in.py, ups_cad_main.py:
    /opt/eda/bin/python UPS/CAD/ups_cad_banks.py
"""
import sys
from pathlib import Path

from build123d import Align, Cylinder, Location, Pos, export_step

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ups_cad as U  # noqa: E402
import ups_cad_2u as U2  # noqa: E402
import ups_cad_10in as T  # noqa: E402
import ups_cad_main as M  # noqa: E402
from ups_cad import (BTN_Y, EAR10, HOLES_1U, LED_Y, box, cyl_z, fan40, fan_grille, hex_field, his_step,  # noqa: E402
                     latch_button, rounded_rect_z, slot_z, text_rear, text_z, wire)

U1 = 44.45
X76, GX10 = U.EXP10_XT90_X, U.BANK10_GX_X
YIN, YOUT = U.BANK_IN_Y, U.BANK_OUT_Y


# ---------------------------------------------------------------- 10" bank
def bank10_front():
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
    p += box(-105, 0.5, z0 - 6, 105, 2.5, z0) + box(-105, 38.5, z0 - 6, 105, 40.5, z0)
    lab = U2.merge(text_z("BATTERY BANK", 4.2, 0, 21, z1, 0.6),
                   text_z("6S2P", 3.0, U.USBC10_X, 27, z1, 0.6), text_z("230Wh", 3.0, U.USBC10_X, 19, z1, 0.6))
    return p, lab


def bank10_rear():
    z0, z1 = -115.2, -112.2
    p = box(-105.8, -1, z0, 105.8, 42, z1)
    c = None
    for y in (YIN, YOUT):
        c = U2.merge(c, U.xt90_cut_local(X76, y, z0 - 1, z1 + 1), cyl_z(GX10, y, 6.1, z0 - 1, z1 + 1))
    c = U2.merge(c, hex_field(-100, -2, 5, 37, 4.2, 2.0, z0 - 1, z1 + 1), hex_field(22, 56, 5, 37, 3.6, 1.8, z0 - 1, z1 + 1))
    p -= c
    p += box(-105.8, -1, z1, -102.8, 42, z1 + 8) + box(102.8, -1, z1, 105.8, 42, z1 + 8)
    labs = U2.merge(text_rear("BAT OUT", 2.2, X76, 39.8, z0, 0.5), text_rear("BAT IN", 2.2, X76, 1.6, z0, 0.5),
                    text_rear("BUS OUT", 2.2, GX10, 39.8, z0, 0.5), text_rear("BUS IN", 2.2, GX10, 1.6, z0, 0.5))
    return p, labs


def build_bank10(dy=0.0, lid=True):
    p = {}
    p["tray"] = his_step("10in_Single/Metal_Tray.STEP")
    if lid:
        p["lid"] = his_step("10in_Single/Metal_Lid.STEP", y=43)
    pk, ext = U.pack(-105.0, -96.0, cols=2, rows=6)                     # 6S2P, same holder as the UPS
    p.update(pk)
    px0, px1 = ext["x1"] + 3.0, 104.5
    p["bms_board"], p["bms_sink"], p["bms_hdr"] = U.bms_block(px0 + 1, 22, px1 - 1, 82)
    # bank board: ideal-diode FET (discharge), current-limited charge switch, ESP32-C3, CAN transceiver
    p["pcb@bank"] = box(px0, 5, -70, px1, 6.6, 12)
    p["comp_black@bank"] = U2.merge(box(px0 + 4, 6.6, -60, px0 + 10, 7.7, -55), box(px0 + 4, 6.6, -50, px0 + 10, 7.7, -45),
                                    box(px0 + 14, 6.6, -60, px0 + 18, 7.6, -56), box(px0 + 24, 6.6, -20, px0 + 29, 8.2, -16))
    p["comp_metal@bank"] = box(px0 + 30, 6.6, -40, px0 + 43.2, 9.0, -23.4)            # ESP32-C3-MINI-1
    p["fuse"] = box(px0 + 6, 6.6, -10, px0 + 46, 18, 8)                                  # MIDI 40 A
    p["busbar"] = box(px0 + 10, 18, -6, px0 + 42, 19.5, 4)
    fans = [fan40(fx, 21, *U.FAN10_Z) for fx in U.FANS10_X]
    p["fan_frame"], p["fan_hub"] = fans[0][0] + fans[1][0], fans[0][1] + fans[1][1]
    p["panel"], p["label"] = bank10_front()
    p["panel@rear"], p["label@rear"] = bank10_rear()
    p["button"] = latch_button(U.BTN10_X, BTN_Y, 118.2)
    for x, k in zip(U.LEDS10_X, ("led_g", "led_a", "led_r")):
        p[k] = cyl_z(x, LED_Y, 1.5, 112.2, 118.8)
    p["plug"] = U2.merge(*[box(X76 - 10.5, y - 5.5, -112.2, X76 + 10.5, y + 5.5, -94) for y in (YIN, YOUT)])
    p["gx12"] = U2.merge(*[Pos(GX10, y, -112.2) * Cylinder(6, 15, align=(Align.CENTER, Align.CENTER, Align.MIN))
                           for y in (YIN, YOUT)])
    yt = ext["top"] + 2.2
    p["wire_red"] = U2.merge(wire([(ext["x1"] - 6, yt, ext["z1"] - 4), (px0 + 4, yt, 90), (px0 + 9, 12, 80)]),
                             wire([(px0 + 26, 18, -2), (px0 + 22, 20, -60), (X76, 20, -95)], r=2.8))
    p["wire_black"] = U2.merge(wire([(ext["x1"] - 16, yt, ext["z1"] - 3), (px0 + 2, yt + 1.5, 92), (px0 + 20, 12, 82)]),
                               wire([(px0 + 36, 9, -40), (30, 36, -90), (GX10, 30, -97)], r=1.6))
    if dy:
        p = {k: v.moved(Location((0, dy, 0))) for k, v in p.items()}
    return p


# ---------------------------------------------------------------- chain cables
def xt90_chain(x, y_top, y_bot, z_face):
    plugs = U2.merge(box(x - 10.5, y_top - 5.5, z_face - 24, x + 10.5, y_top + 5.5, z_face),
                     box(x - 10.5, y_bot - 5.5, z_face - 24, x + 10.5, y_bot + 5.5, z_face))
    cab = wire([(x, y_top, z_face - 23), (x, y_top - 6, z_face - 38), (x, y_bot + 6, z_face - 38), (x, y_bot, z_face - 23)], r=4.5)
    return plugs, cab


def gx12_chain(x, y_top, y_bot, z_face):
    plugs = U2.merge(Pos(x, y_top, z_face - 22) * Cylinder(7, 22, align=(Align.CENTER, Align.CENTER, Align.MIN)),
                     Pos(x, y_bot, z_face - 22) * Cylinder(7, 22, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    cab = wire([(x, y_top, z_face - 21), (x, y_top - 6, z_face - 34), (x, y_bot + 6, z_face - 34), (x, y_bot, z_face - 21)], r=2.6)
    return plugs, cab


def scene(name, parts, **cam):
    sc = U.Scene(name)
    for k, v in parts.items():
        style = k.split(":", 1)[1].split("@")[0] if ":" in k else k.split("@")[0]
        sc.add(k.replace("@", "_").replace(":", "_"), v, style=style)
    sc.write(**cam)


def prefixed(prefix, parts):
    return {f"{prefix}:{k}": v for k, v in parts.items()}


def main():
    # ---- 10": PDU (3U) / UPS (2U) / bank 1 (1U) / bank 2 (0)
    ups, ext, conn = U.build_ups10()
    ups = {k: v.moved(Location((0, 2 * U1, 0))) for k, v in ups.items()}
    pdu = T.build_pdu10_smart(U1)
    pdu.update(T.stack_cables(conn))
    pdu = {k: v.moved(Location((0, 2 * U1, 0))) for k, v in pdu.items()}
    b1, b2 = build_bank10(U1), build_bank10(0.0)
    cab = {}
    zf = -115.2
    for i, (yt, yb) in enumerate(((YOUT + 2 * U1, YIN + U1), (YOUT + U1, YIN))):
        pl, cb = xt90_chain(X76, yt, yb, zf)
        gp, gc = gx12_chain(GX10, yt, yb, zf)
        cab[f"plug@c{i}"], cab[f"wire_red@c{i}"], cab[f"gx12@c{i}"], cab[f"cable@c{i}"] = pl, cb, gp, gc
    allp = {**prefixed("ups", ups), **prefixed("pdu", pdu), **prefixed("b1", b1), **prefixed("b2", b2),
            **prefixed("cab", cab)}
    scene("chain10_front", allp, width=1400, height=1000, view=[0, 0.12, 1], fov=18, dist=0.78, ground=False)
    scene("chain10_rear", allp, width=1600, height=1300, view=[0.55, 0.35, -1.0], fov=24, dist=0.92)
    scene("bank10_internal", {k: v for k, v in build_bank10(lid=False).items()},
          width=1600, height=1000, view=[-0.75, 1.05, 1.0], fov=26, dist=0.92)

    # ---- 19": main (2U) / shelf 1 (1U) / shelf 2 (0)
    top = M.build_main(dy=2 * U1)
    s1 = U2.build_shelf(dy=U1, xt90_x=M.XT90_X, gx12_x=M.GX12_X, vents=M.SHELF_VENTS)
    s2 = U2.build_shelf(dy=0.0, xt90_x=M.XT90_X, gx12_x=M.GX12_X, vents=M.SHELF_VENTS)
    cab = {}
    zf = -135.0
    for i, (yt, yb) in enumerate(((20.5 + 2 * U1, YIN + U1), (YOUT + U1, YIN))):
        pl, cb = xt90_chain(M.XT90_X, yt, yb, zf)
        gp, gc = gx12_chain(M.GX12_X, yt, yb, zf)
        cab[f"plug@c{i}"], cab[f"wire_red@c{i}"], cab[f"gx12@c{i}"], cab[f"cable@c{i}"] = pl, cb, gp, gc
    allp = {**prefixed("top", top), **prefixed("s1", s1), **prefixed("s2", s2), **prefixed("cab", cab)}
    scene("chain19_front", allp, width=1800, height=800, view=[0, 0.12, 1], fov=18, dist=0.62, ground=False)
    scene("chain19_rear", allp, width=1800, height=1200, view=[0.5, 0.38, -1.0], fov=24, dist=0.9)

    f, _ = bank10_front()
    r, _ = bank10_rear()
    export_step(f, str(U.STEP / "10in_Bank-Front.step"))
    export_step(r, str(U.STEP / "10in_Bank-Rear.step"))
    print("done")


if __name__ == "__main__":
    main()
