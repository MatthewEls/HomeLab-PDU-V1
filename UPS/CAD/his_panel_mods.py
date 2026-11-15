"""
Modified versions of ShrikeLab's own printed panels (his STL files are edited, not redrawn).

Each modification works in HIS file's local coordinates, so the output STL is a drop-in replacement
for the original file. Method: union a solid patch over an existing vent/window area, cut the new
connector openings, add raised labels. Booleans use manifold3d via trimesh (his meshes are watertight).

Outputs: UPS/CAD/his_mods/*.stl  (printable, committed)

Connector cut-outs are nominal and MUST be checked against the actual parts before printing:
  XT60 panel socket (XT60E-M style)  16.4 x 9.0 body + 2 x M3 at 23.5 mm   (verify)
  XT90 panel socket (XT90E-M style)  21.5 x 11.5 body + 2 x M3 at 30 mm    (verify)
  GX12 4-pin aviation socket         12.2 mm round
  RJ45 bulkhead coupler              16.6 x 13.6 + 2 x M3 at 22 mm          (verify)
  DC barrel jack 5.5 x 2.1 (DC-099)  8.2 mm round (M8 thread)               (verify)
"""
import sys
import tempfile
from pathlib import Path

try:
    import trimesh
except ImportError:  # build123d venv + user-site trimesh/manifold3d
    sys.path.append(str(Path.home() / ".local/lib/python3.11/site-packages"))
    import trimesh

from build123d import Align, Plane, Pos, Rot, Text, export_stl, extrude

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ups_cad import FONT, box, cyl_z, fan_grille, rounded_rect_z  # noqa: E402

HERE = Path(__file__).resolve().parent
HIS = HERE.parent.parent / "ASSEMBLY" / "CAD"
OUT = HERE / "his_mods"


def tm(shape):
    with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as f:
        export_stl(shape, f.name, tolerance=0.03, angular_tolerance=0.1)
        return trimesh.load(f.name)


def text_on(s, size, cx, cy, z_face, outward, depth=0.6):
    """Raised text on a face at z_face; outward=+1 if the outer face points +Z, -1 if -Z."""
    t = Text(s, font_size=size, font_path=FONT, align=(Align.CENTER, Align.CENTER))
    if outward > 0:
        return extrude(Plane.XY.offset(z_face) * Pos(cx, cy) * t, amount=depth)
    pl = Plane(origin=(cx, cy, z_face), x_dir=(-1, 0, 0), z_dir=(0, 0, -1))
    return extrude(pl * t, amount=depth)


def xt60_cut(cx, cy, z0, z1, horizontal=True):
    c = rounded_rect_z(cx, cy, 16.4, 9.0, 1.6, z0, z1) if horizontal else rounded_rect_z(cx, cy, 9.0, 16.4, 1.6, z0, z1)
    for s in (-1, 1):
        c += cyl_z(cx + s * 11.75, cy, 1.65, z0, z1) if horizontal else cyl_z(cx, cy + s * 11.75, 1.65, z0, z1)
    return c


def xt90_cut(cx, cy, z0, z1):
    c = rounded_rect_z(cx, cy, 21.5, 11.5, 2.0, z0, z1)
    for s in (-1, 1):
        c += cyl_z(cx + s * 15.0, cy, 1.65, z0, z1)
    return c


def rj45_cut(cx, cy, z0, z1):
    c = rounded_rect_z(cx, cy, 16.6, 13.6, 0.8, z0, z1)
    for s in (-1, 1):
        c += cyl_z(cx + s * 11.0, cy, 1.65, z0, z1)
    return c


def modify(src_rel, out_name, patches=(), cuts=(), adds=()):
    m = trimesh.load(HIS / src_rel)
    for p in patches:
        m = m.union(tm(p), engine="manifold")
    for c in cuts:
        m = m.difference(tm(c), engine="manifold")
    for a in adds:
        m = m.union(tm(a), engine="manifold")
    OUT.mkdir(exist_ok=True)
    m.export(OUT / out_name)
    print(f"{out_name:40s} watertight={m.is_watertight} faces={len(m.faces)}")
    return OUT / out_name


def rear_10in_single():
    """His 10in_Single-Rear: hex vent area (local x 10..97) -> XT60 '24V IN' + XT60 'PSU OUT'.

    Plate is local z 27.5..32.3, outer face at 32.3. The vent area sits behind the PSU's output
    terminals, so PSU OUT is a short pigtail and 24V IN goes to the board's J1.
    """
    z0, z1 = 27.0, 33.0
    patch = box(8.0, 13.0, 27.5, 99.0, 38.5, 32.3)
    cuts = [xt60_cut(31.0, 24.0, z0, z1), xt60_cut(76.0, 24.0, z0, z1)]
    adds = [text_on("24V IN", 3.2, 31.0, 33.5, 32.3, +1), text_on("PSU OUT", 3.2, 76.0, 33.5, 32.3, +1)]
    return modify("10in_Single/10in_Single-Rear.stl", "10in_Single-Rear_UPS.stl", [patch], cuts, adds)


def rear_19in_single():
    """His 19in_Single-Rear_1: hex vents (local x 106..130, between USB and IEC windows) ->
    two XT60 stacked vertically. Plate local z 0..4.8, outer face at z=0 (faces -Z)."""
    z0, z1 = -1.0, 5.5
    patch = box(103.0, 4.0, 0.0, 133.0, 39.5, 4.8)
    cuts = [xt60_cut(118.0, 32.5, z0, z1), xt60_cut(118.0, 13.0, z0, z1)]
    adds = [text_on("PSU OUT", 2.6, 118.0, 25.0, 0.0, -1), text_on("24V IN", 2.6, 118.0, 5.6, 0.0, -1)]
    return modify("19in_Single/19in_Single-Rear_1.stl", "19in_Single-Rear_1_UPS.stl", [patch], cuts, adds)


def rear_19in_dual_ups_half():
    """His 19in_Dual-Rear_1 for the 2U model's UPS half: the USB-C window (local x 11.9..98.4,
    y 8.9..32.1) is filled and gets BATTERY (XT90), BMS (GX12) and LAN (RJ45). The IEC inlet and
    switch for PSU B stay as they are."""
    z0, z1 = -1.0, 5.5
    patch = box(11.0, 8.0, 0.0, 99.5, 33.0, 4.8)
    cuts = [xt90_cut(32.0, 20.5, z0, z1), cyl_z(60.0, 20.5, 6.1, z0, z1), rj45_cut(84.0, 20.5, z0, z1)]
    cuts += [cyl_z(x, y, 4.1, z0, z1) for x in (104.0, 116.0, 128.0) for y in (12.0, 31.0)]   # 6 x DC jacks
    adds = [text_on("BATTERY", 2.8, 32.0, 37.0, 0.0, -1), text_on("BMS", 2.8, 60.0, 37.0, 0.0, -1),
            text_on("LAN", 2.8, 84.0, 37.0, 0.0, -1)]
    return modify("19in_Dual/19in_Dual-Rear_1.stl", "19in_Dual-Rear_1_UPS.stl", [patch], cuts, adds)


def front_19in_dual_ups_half():
    """His 19in_Dual-Front_1 (right half) for the 2U model: keeps his button and fans, adds the
    OLED window (between the fans) and three status LEDs. Plate local z 135..138, face +Z."""
    z0, z1 = 134.0, 139.0
    cuts = [rounded_rect_z(116.0, 23.0, 33.0, 17.0, 1.5, z0, z1)]
    cuts += [cyl_z(x, 30.0, 1.7, z0, z1) for x in (196.0, 204.0, 212.0)]
    adds = [text_on("UPS", 4.5, 204.0, 15.0, 138.0, +1)]
    return modify("19in_Dual/19in_Dual-Front_1.stl", "19in_Dual-Front_1_UPS.stl", [], cuts, adds)


def divider_19in_dual_notch():
    """His 19in_Dual-Divider with a 14 x 16 mm cable notch near its rear end (24V from PSU A to
    the UPS board and back to the PDU board). Local: X 0..4, Y 0.8..41.2, Z 0..86 (Z=0 at rear)."""
    return modify("19in_Dual/19in_Dual-Divider.STL", "19in_Dual-Divider_UPS.stl", [],
                  [box(-1.0, 0.0, 6.0, 5.0, 16.0, 20.0)], [])


def front_19in_single_blank_fans():
    """His blank 19in_Single-Front_2 for the battery shelf: two 40 mm fan grilles (his ring style).
    Plate local z 135..138; world X = local - 241.1, so grilles land at world X -170 and -95."""
    return modify("19in_Single/19in_Single-Front_2.stl", "19in_Single-Front_2_Fans.stl", [],
                  [fan_grille(71.1, 22.0, 134.0, 139.0), fan_grille(146.1, 22.0, 134.0, 139.0)], [])


def internal_19in_single_notch():
    """His 19in_Single-Internal wall with a 16 x 18 mm harness notch near the front (DC-output
    harness from his half to the jacks on the UPS half). Local X 0..8, Y 0..41, Z 0..246.8."""
    return modify("19in_Single/19in_Single-Internal.STL", "19in_Single-Internal_UPS.stl", [],
                  [box(-1.0, 22.0, 200.0, 9.0, 42.0, 216.0)], [])


def main():
    internal_19in_single_notch()
    front_19in_single_blank_fans()
    divider_19in_dual_notch()
    rear_10in_single()
    rear_19in_single()
    rear_19in_dual_ups_half()
    front_19in_dual_ups_half()


if __name__ == "__main__":
    main()
