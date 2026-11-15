"""
MAIN VERSION (Matthew's build): 19" 2U = 1U PDU-UPS + 1U battery shelf.

Top 1U, top view (front at the bottom of the page):

    +--------------------------------------------------------------+
    | ELECTRONICS + ALL OUTPUTS       |  PSU A        |  PSU B       |   rear: outputs | inputs
    |  output board (5 USB-C, 5 USB-A)|  HRP-300      |  HRP-300     |
    |  UPS board (BQ25822, LTC4370,   |               |              |
    |  ESP32-S3), DC board (6 barrels)|               |              |
    +--------------------------------------------------------------+   front: symmetric, 4 fans

- Two HRP-300-24 PSUs side by side, current-balanced through an LTC4370 diode-OR controller:
  ~600 W usable with both, ~300 W with one (firmware sheds the lowest-priority outputs).
- Mains: single input. One fused + switched IEC C14 inlet, split internally to both PSUs, each
  PSU behind its own T3.15A fuse so a PSU fault doesn't take the other one down.
- Rear, seen from behind: INPUTS on the left (AC IN, battery XT90, BMS GX12, LAN),
  OUTPUTS on the right (5 x USB-C, 5 x USB-A, 6 x barrel).

Run after ups_cad.py / his_panel_mods.py / ups_cad_2u.py:
    /opt/eda/bin/python UPS/CAD/ups_cad_main.py
"""
import sys
from pathlib import Path

from build123d import Align, Cylinder, Location, Pos, export_step

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ups_cad as U  # noqa: E402
import ups_cad_2u as U2  # noqa: E402
from ups_cad import box, cyl_z, fan40, hex_field, his_psu, his_step, rounded_rect_z, text_rear, wire  # noqa: E402
from his_panel_mods import xt90_cut, rj45_cut  # noqa: E402

U1 = 44.45
PSU_A_X, PSU_B_X = -58.0, 82.0              # PSU min-X; each is 137 wide
USBC_X0, USBC_PITCH = -205.0, 17.3          # his XPM52C modules, 5 in a row (his 86.6 mm window)
USBA_COLS = (-110.0, -95.0, -80.0)          # 5 x USB-A: 3 over 2
BARREL_X = (-66.0, -54.0, -42.0)            # 6 x barrel: 2 rows of 3 (5.5 x 2.1, M8)
IEC_X = 150.0                               # single IEC inlet (fused + switched) window min-X, 60 x 34.5
RJ45_X, GX12_X, XT90_X = -18.0, 2.0, 25.0   # inputs side, left of IEC A (seen from the front)


def usba_cut(cx, cy, z0, z1):
    return rounded_rect_z(cx, cy, 14.2, 6.6, 0.6, z0, z1)


def main_rear():
    """One-piece rear (sheet metal). Seen from behind: inputs left, outputs right."""
    z0, z1 = -135.0, -132.0
    p = box(-219.4, -1, z0, 219.4, 42, z1)
    c = rounded_rect_z(USBC_X0 + 2 * USBC_PITCH, 20.5, 86.6, 23.2, 2.0, z0 - 1, z1 + 1)     # USB-C window
    for x in USBA_COLS:
        c += usba_cut(x, 29.0, z0 - 1, z1 + 1)
    for x in USBA_COLS[:2]:
        c += usba_cut(x + 7.5, 13.0, z0 - 1, z1 + 1)
    for x in BARREL_X:
        for y in U.JACK_Y:
            c += cyl_z(x, y, U.JACK_D / 2, z0 - 1, z1 + 1)
    c += rj45_cut(RJ45_X, 20.5, z0 - 1, z1 + 1)
    c += cyl_z(GX12_X, 20.5, 6.1, z0 - 1, z1 + 1)
    c += xt90_cut(XT90_X, 20.5, z0 - 1, z1 + 1)
    c += rounded_rect_z(IEC_X + 30, 22.0, 60.0, 34.5, 2.0, z0 - 1, z1 + 1)
    for sx in (-1, 1):
        c += cyl_z(IEC_X + 30 + sx * 34, 22.0, 1.65, z0 - 1, z1 + 1)
    c += hex_field(42, 140, 5, 37, 3.6, 1.8, z0 - 1, z1 + 1)          # PSU exhaust where IEC B was
    p -= c
    labs = None
    for t, x in (("USB-C", USBC_X0 + 2 * USBC_PITCH), ("USB-A", -95.0), ("DC", -54.0), ("LAN", RJ45_X),
                 ("BMS", GX12_X), ("BATTERY", XT90_X), ("AC IN", IEC_X + 30)):
        tt = text_rear(t, 2.8, x, 38.5, z0, 0.5)
        labs = tt if labs is None else labs + tt
    return p, labs


def build_main(dy=0.0, lid=True):
    p = {}
    p["tray"] = his_step("19in_Single/19in_Single-Tray.stp")
    if lid:
        p["lid"] = his_step("19in_Single/19in_Single-Lid.stp", y=43)
    p["psu"] = his_psu(PSU_A_X, -104.0) + his_psu(PSU_B_X, -104.0)
    # front: symmetric, 4 fans, one button with LEDs above, OLED centre, USB-C service right
    p["panel@front"], p["label@front"], ui = U.front19_full(label="HOMELAB PDU + UPS")
    p.update(ui)
    fans = [fan40(fx, 21, *U.FAN19_Z) for fx in U.FANS19_X]
    p["fan_frame"] = fans[0][0] + fans[1][0] + fans[2][0] + fans[3][0]
    p["fan_hub"] = fans[0][1] + fans[1][1] + fans[2][1] + fans[3][1]
    # rear
    p["panel@rear"], p["label@rear"] = main_rear()
    # output board along the rear of the electronics side: 5 PD modules + 5 USB-A + per-port eFuses
    p["pcb@out"] = box(-217, 5, -129, -62, 6.6, -70)
    p["pd_module"] = U2.merge(*[box(USBC_X0 + i * USBC_PITCH - 8, 6.6, -131, USBC_X0 + i * USBC_PITCH + 8, 18, -106)
                                for i in range(5)])
    usba = [box(x - 7, 6.6, -132, x + 7, 21.6, -118) for x in USBA_COLS]
    usba += [box(x + 7.5 - 7, 6.6, -132, x + 7.5 + 7, 21.6, -118) for x in USBA_COLS[:2]]
    p["comp_metal@usba"] = U2.merge(*[box(x - 6.6, 25.7, -132, x + 6.6, 32.3, -116) for x in USBA_COLS],
                                    *[box(x + 0.9, 9.7, -132, x + 14.1, 16.3, -116) for x in USBA_COLS[:2]])
    p["comp_black@out"] = U2.merge(*[box(-210 + i * 14, 6.6, -100, -205 + i * 14, 7.7, -94) for i in range(10)],
                                   box(-140, 6.6, -96, -122, 13, -78))          # 5V/12A buck + eFuses
    # UPS board (charger/backup, LTC4370 sharing, LM5069, ESP32-S3, W5500) across the middle
    for k, v in U.main_pcb(-217.0, -64.0, -62.0, -6.0, along="x", connectors=False).items():
        p[k + "@ups"] = v
    # DC board at the front of the electronics side, barrels on the rear panel
    for k, v in U.dc_out_board(-140.0, 2.0, -70.0, 76.0).items():
        p[k] = v
    jb, jn = U.barrel_jacks(BARREL_X, U.JACK_Y, -132.0, -135.0)
    p["comp_black@jacks"], p["comp_metal@jacknuts"] = jb, jn
    # input-side panel parts: IEC inlets + switches, XT90, GX12, RJ45
    iec = sw = None
    x0 = IEC_X        # single inlet; internal split with a T3.15A fuse per PSU
    iec = box(x0 + 2, 5, -137, x0 + 36, 37, -120) - box(x0 + 7, 11, -138, x0 + 31, 31, -134)
    sw = box(x0 + 42, 13, -137.5, x0 + 56, 29, -128)
    p["fuse@psu"] = box(60, 2, -118, 80, 14, -108) + box(95, 2, -118, 115, 14, -108)
    p["breaker"], p["breaker_lever"] = iec, sw
    p["plug"] = box(XT90_X - 10.5, 14.0, -132, XT90_X + 10.5, 25.0, -114)
    p["gx12"] = Pos(GX12_X, 20.5, -132) * Cylinder(6, 18, align=(Align.CENTER, Align.CENTER, Align.MIN))
    p["comp_metal@rj45"] = box(RJ45_X - 8, 13.7, -132, RJ45_X + 8, 27.3, -110)
    # 24V wiring: PSU A + PSU B terminals -> UPS board (LTC4370) ; battery -> UPS board ; bus -> outputs
    p["wire_red"] = U2.merge(
        wire([(10, 12, -108), (-30, 10, -112), (-60, 9, -60), (-80, 9, -40)], r=2.6),
        wire([(150, 12, -108), (60, 9, -116), (-20, 9, -116), (-60, 10, -50), (-90, 9, -35)], r=2.6),
        wire([(XT90_X, 20, -114), (0, 14, -100), (-62, 10, -30)], r=2.8),
        wire([(-120, 9, -64), (-125, 14, -69)], r=2.2), wire([(-100, 9, -6), (-100, 14, 4)], r=2.2))
    p["wire_black"] = U2.merge(wire([(GX12_X, 20.5, -114), (-20, 12, -95), (-64, 9, -40)], r=1.6))
    if dy:
        p = {k: v.moved(Location((0, dy, 0))) for k, v in p.items()}
    return p


def main():
    shelf = U2.build_shelf(xt90_x=XT90_X, gx12_x=GX12_X)
    top = build_main(dy=U1)
    allp = {**{"t_" + k: v for k, v in top.items()}, **{"s_" + k: v for k, v in shelf.items()}}

    def scene(name, parts, **cam):
        sc = U.Scene(name)
        for k, v in parts.items():
            sc.add(k.replace("@", "_"), v, style=k[2:].split("@")[0] if k[1] == "_" else k.split("@")[0])
        sc.write(**cam)

    scene("main_front", allp, width=1800, height=1100, view=[-0.55, 0.45, 1.0], fov=24, dist=0.92)
    scene("main_front_straight", allp, width=1800, height=600, view=[0, 0.12, 1], fov=18, dist=0.6, ground=False)
    cab = U2.rear_cables_2u()
    cab = {k: v.moved(Location((XT90_X - 29.0, 0, 0))) if k.startswith("plug") else
           v.moved(Location((GX12_X - 57.0, 0, 0))) if k.startswith("gx12") else v for k, v in cab.items()}
    cab["cable"] = U2.merge(
        wire([(XT90_X, 19.5 + U1, -159), (XT90_X, 13.5 + U1, -175), (XT90_X, 25.5, -175), (XT90_X, 19.5, -159)], r=4.5),
        wire([(GX12_X, 19.5 + U1, -157), (GX12_X, 13.5 + U1, -170), (GX12_X, 25.5, -170), (GX12_X, 19.5, -157)], r=2.6))
    scene("main_rear", {**allp, **{"c_" + k: v for k, v in cab.items()}},
          width=1800, height=1100, view=[0.5, 0.42, -1.0], fov=24, dist=0.9)
    scene("main_rear_straight", {**allp, **{"c_" + k: v for k, v in cab.items()}},
          width=1800, height=600, view=[0, 0.12, -1], fov=18, dist=0.6, ground=False)
    sc = U.Scene("main_top_internal")
    for k, v in build_main(lid=False).items():
        sc.add(k.replace("@", "_"), v, style=k.split("@")[0])
    sc.write(width=1800, height=1000, view=[0.35, 1.25, 0.9], fov=24, dist=0.88)
    rp, _ = main_rear()
    export_step(rp, str(U.STEP / "19in_Main-Rear.step"))
    export_step(top["panel@front"].moved(Location((0, -U1, 0))), str(U.STEP / "19in_Main-Front.step"))
    l, r, _ = U2.shelf_rear(XT90_X, GX12_X)
    export_step(l + r, str(U.STEP / "19in_Main-Battery-Rear.step"))
    print("done")


if __name__ == "__main__":
    main()
