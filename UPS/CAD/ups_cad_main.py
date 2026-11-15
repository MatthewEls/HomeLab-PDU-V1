"""
MAIN VERSION (Matthew's build): 19" 2U = 1U PDU-UPS + 1U battery shelf.

Top 1U, top view (front at the bottom of the page):

    +--------------------------------------------------------------+
    |  PSU A        | ELECTRONICS + CONNECTORS (middle)       |  PSU B       |
    |  HRP-300      |  output board (5 USB-C, 5 USB-A)        |  HRP-300     |
    |  (fans in     |  UPS board (BQ25822, LTC4370, ESP32-S3) |  (fans in    |
    |   front)      |  DC board (6 barrels)                   |   front)     |
    +--------------------------------------------------------------+   front: symmetric, 4 fans

- Two HRP-300-24 PSUs side by side, current-balanced through an LTC4370 diode-OR controller:
  ~600 W usable with both, ~300 W with one (firmware sheds the lowest-priority outputs).
- Mains: single input. One fused + switched IEC C14 inlet, split internally to both PSUs, each
  PSU behind its own T3.15A fuse so a PSU fault doesn't take the other one down.
- PSUs on the outer edges, each straight behind two front fans with open vents behind it.
  Rear, symmetric where possible: vents behind both PSUs' outer ends; USB-C behind PSU A's inner end,
  the mains inlet behind PSU B's inner end; USB-A, DC, LAN, BMS, battery in the middle.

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
U.COL["wire_mains"] = dict(color="#7a4a1e", rough=0.5, noedges=True)
# PSUs on the outer edges (each straight behind a pair of front fans), electronics in the middle
PSU_A_X, PSU_B_X = -219.0, 82.0             # PSU min-X; each is 137 wide -> A: -219..-82, B: 82..219
MID = (-79.0, 79.0)                         # electronics zone between the PSUs
# rear connectors, centred; short ones may sit in the 28 mm gap behind each PSU's inner end
# Airflow as in his design: PSUs mounted terminals-REAR, so each PSU's own fan sits right behind the
# front grilles at +-159 mm (no extra fans in front of the PSUs). 2 chassis fans (+-70) cool the middle,
# blowing the same way as the PSU fans. Rear vents behind the PSUs feed the PSUs' terminal end.
PSU_FAN_ZONE = (126.0, 175.0)               # |X| range behind each PSU's fan: rear vents only
USBC_X0, USBC_PITCH = -115.1, 17.3          # 5 x USB-C (his XPM52C modules), window -124..-37
USBA_COLS = (-30.0, -15.0, 0.0)             # 5 x USB-A: 3 over 2
BARREL_X = (13.0, 25.0, 37.0)               # 6 x barrel: 2 rows of 3
RJ45_X, GX12_X, XT90_X = 55.0, 76.0, 103.0
IEC_CX = 196.0                              # compact fused C14 inlet, PSU B outer end
SWITCH_CX = -197.0                          # 2-pole mains rocker, PSU A outer end (mirror of the inlet)
SHELF_VENTS = (125.0, 152.0)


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
    c += rounded_rect_z(IEC_CX, 21.0, 28.0, 31.5, 1.5, z0 - 1, z1 + 1)          # fused C14 snap-in
    c += rounded_rect_z(SWITCH_CX, 21.0, 30.0, 22.0, 1.5, z0 - 1, z1 + 1)       # mains rocker
    lo, hi = PSU_FAN_ZONE                                                          # PSU fan exhausts
    c += hex_field(-hi, -lo, 4, 38, 3.6, 1.6, z0 - 1, z1 + 1)
    c += hex_field(lo, hi, 4, 38, 3.6, 1.6, z0 - 1, z1 + 1)
    p -= c
    labs = None
    for t, x in (("USB-C", USBC_X0 + 2 * USBC_PITCH), ("USB-A", -15.0), ("DC", 25.0), ("LAN", RJ45_X),
                 ("BMS", GX12_X), ("BATTERY", XT90_X), ("AC IN", IEC_CX), ("POWER", SWITCH_CX)):
        tt = text_rear(t, 2.8, x, 38.5, z0, 0.5)
        labs = tt if labs is None else labs + tt
    return p, labs


def build_main(dy=0.0, lid=True):
    p = {}
    p["tray"] = his_step("19in_Single/19in_Single-Tray.stp")
    if lid:
        p["lid"] = his_step("19in_Single/19in_Single-Lid.stp", y=43)
    p["psu"] = his_psu(PSU_A_X, -84.0) + his_psu(PSU_B_X, -84.0)        # fan end at the front grille
    # front: symmetric, 4 fans, one button with LEDs above, OLED centre, USB-C service right
    p["panel@front"], p["label@front"], ui = U.front19_full(label="HOMELAB PDU + UPS")
    p.update(ui)
    fans = [fan40(fx, 21, *U.FAN19_Z) for fx in (-70.0, 70.0)]       # chassis fans: middle only
    p["fan_frame"] = fans[0][0] + fans[1][0]
    p["fan_hub"] = fans[0][1] + fans[1][1]
    # rear
    p["panel@rear"], p["label@rear"] = main_rear()
    # output board: PD-module carrier behind PSU A's rear end + main strip in the middle zone
    p["pcb@out"] = box(-126, 5, -131, -79, 6.6, -103) + box(-79, 5, -131, 45, 6.6, -80)
    p["pd_module"] = U2.merge(*[box(USBC_X0 + i * USBC_PITCH - 8, 6.6, -131, USBC_X0 + i * USBC_PITCH + 8, 18, -108)
                                for i in range(5)])
    p["comp_metal@usba"] = U2.merge(*[box(x - 6.6, 25.7, -132, x + 6.6, 32.3, -116) for x in USBA_COLS],
                                    *[box(x + 0.9, 9.7, -132, x + 14.1, 16.3, -116) for x in USBA_COLS[:2]])
    p["comp_black@out"] = U2.merge(*[box(-70 + i * 10, 6.6, -100, -66 + i * 10, 7.7, -95) for i in range(10)],
                                   box(20, 6.6, -102, 40, 13, -84))            # 5V/12A buck + eFuses
    # UPS board (charger/backup, LTC4370 sharing, LM5069, ESP32-S3, W5500) across the middle
    for k, v in U.main_pcb(MID[0] + 2, -74.0, MID[1] - 2, -16.0, along="x", connectors=False).items():
        p[k + "@ups"] = v
    # DC board at the front of the middle zone; barrels on the rear panel
    for k, v in U.dc_out_board(-35.0, 0.0, 35.0, 74.0).items():
        p[k] = v
    jb, jn = U.barrel_jacks(BARREL_X, U.JACK_Y, -132.0, -135.0)
    p["comp_black@jacks"], p["comp_metal@jacknuts"] = jb, jn
    # input-side panel parts: IEC inlets + switches, XT90, GX12, RJ45
    p["breaker"] = box(IEC_CX - 13, 6, -134, IEC_CX + 13, 36, -112)              # fused inlet body
    p["breaker_lever"] = box(SWITCH_CX - 13, 12, -137, SWITCH_CX + 13, 30, -116)  # rocker
    p["fuse@psu"] = box(-60, 2, -100, -45, 14, -88) + box(45, 2, -100, 60, 14, -88)  # T3.15A per PSU
    p["plug"] = box(XT90_X - 10.5, 14.0, -132, XT90_X + 10.5, 25.0, -114)
    p["gx12"] = Pos(GX12_X, 20.5, -132) * Cylinder(6, 18, align=(Align.CENTER, Align.CENTER, Align.MIN))
    p["comp_metal@rj45"] = box(RJ45_X - 8, 13.7, -132, RJ45_X + 8, 27.3, -110)
    # 24V: PSU terminals (rear ends) -> UPS board (LTC4370); battery -> UPS board
    p["wire_red"] = U2.merge(
        wire([(-90, 14, -88), (-82, 12, -80), (-72, 9, -60), (-68, 9, -45)], r=2.6),
        wire([(90, 14, -88), (82, 12, -80), (72, 9, -60), (68, 9, -45)], r=2.6),
        wire([(XT90_X, 20, -114), (80, 28, -100), (60, 12, -70)], r=2.8),
        wire([(0, 9, -16), (0, 14, -2)], r=2.2))
    p["wire_black"] = U2.merge(wire([(GX12_X, 20.5, -114), (70, 16, -100), (50, 9, -74)], r=1.6),
                               wire([(-120, 30, -88), (-90, 30, -84), (-60, 12, -45)], r=1.2),    # DC-OK A
                               wire([(120, 30, -88), (90, 30, -84), (60, 12, -45)], r=1.2))       # DC-OK B
    # mains: inlet -> rocker -> per-PSU fuses -> PSU terminals (all at the rear, short runs)
    p["wire_mains"] = U2.merge(
        wire([(IEC_CX, 20, -112), (175, 30, -104), (120, 32, -104), (0, 32, -104), (-120, 32, -104),
              (-175, 30, -104), (SWITCH_CX, 20, -116)], r=1.8),
        wire([(SWITCH_CX + 6, 20, -116), (-150, 30, -106), (-80, 30, -102), (-52, 12, -100)], r=1.8),
        wire([(SWITCH_CX + 10, 22, -116), (-140, 28, -108), (0, 28, -108), (52, 12, -100)], r=1.8),
        wire([(-52, 12, -88), (-75, 20, -86), (-100, 18, -86)], r=1.8),
        wire([(52, 12, -88), (75, 20, -86), (100, 18, -86)], r=1.8))
    if dy:
        p = {k: v.moved(Location((0, dy, 0))) for k, v in p.items()}
    return p


def main():
    shelf = U2.build_shelf(xt90_x=XT90_X, gx12_x=GX12_X, vents=SHELF_VENTS)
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
    sc = U.Scene("main_shelf_internal")
    for k, v in U2.build_shelf(lid=False, xt90_x=XT90_X, gx12_x=GX12_X, vents=SHELF_VENTS).items():
        sc.add(k.replace("@", "_"), v, style=k.split("@")[0])
    sc.write(width=1800, height=1000, view=[0.5, 1.15, 1.0], fov=24, dist=0.88)
    rp, _ = main_rear()
    export_step(rp, str(U.STEP / "19in_Main-Rear.step"))
    export_step(top["panel@front"].moved(Location((0, -U1, 0))), str(U.STEP / "19in_Main-Front.step"))
    l, r, _ = U2.shelf_rear(XT90_X, GX12_X, SHELF_VENTS)
    export_step(l + r, str(U.STEP / "19in_Main-Battery-Rear.step"))
    print("done")


if __name__ == "__main__":
    main()
