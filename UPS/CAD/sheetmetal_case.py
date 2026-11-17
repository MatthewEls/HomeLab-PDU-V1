"""
Sheet-metal case parts (Matthew's build: laser cut, bent, powder coated).

For every 2U variant (19", 10" original depth, 10" deep) this produces, per part:
  - folded STEP        UPS/CAD/sheetmetal/<variant>/<part>.step
  - flat-pattern DXF   UPS/CAD/sheetmetal/<variant>/<part>_flat.dxf   (layers CUT and BEND)
  - flat-pattern SVG   (preview)
  - render scenes      sm_<variant>_<part>, sm_<variant>_exploded
and a parts table (sheetmetal/<variant>/PARTS.md).

Bend model: 90 deg bends, inside radius R = t, K-factor 0.44.
  bend allowance BA = pi/2 * (R + K t);  bend deduction BD = 2 (R + t) - BA.
A flange of outside length L (from the base's outer face to the flange tip) adds (L - BD) beyond the
base's outer edge in the flat. Holes on a flange at outside distance w sit at (edge + w - BD).
The shop should confirm R and K for their tooling; the DXFs are easy to regenerate.

Then a fit check per variant: every board hole must land on its plate, and every interior part (boards from
the KiCad files, PSUs, pack, fans, connectors, display) is clash-checked against every other part and the
sheet-metal parts as built. The result is printed and appended to PARTS.md.

Run after ups_cad_2u_chassis.py / ups_cad_2u_10in.py:
    /opt/eda/bin/python UPS/CAD/sheetmetal_case.py [--no-check]
"""
import math
import sys
from pathlib import Path

from build123d import (Align, ColorIndex, LineType, Axis, Circle, Cylinder, ExportDXF, ExportSVG, Edge, Location, Plane, Pos, Rectangle,
                       Rot, Unit, export_step)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ups_cad as U  # noqa: E402
import ups_cad_2u_chassis as C  # noqa: E402
import ups_cad_2u_10in as T10  # noqa: E402
import detail_parts as D  # noqa: E402
from ups_cad import box, cyl_z  # noqa: E402

K = 0.44
OUT = U.HERE / "sheetmetal"
U.COL.update({"sheet": dict(color="#30353b", metal=0.45, rough=0.5),
              "sheet_front": dict(color="#1c1e22", metal=0.2, rough=0.6)})


def bend_deduction(t, r=None):
    r = t if r is None else r
    return 2 * (r + t) - math.pi / 2 * (r + K * t)


def top_face(solid):
    return solid.faces().filter_by(Axis.Z).sort_by(Axis.Z)[-1]


def hole2d(x, y, d):
    return Pos(x, y) * Circle(d / 2)


class Part:
    """A flat base (built in local XY, outer face at z = 0, material in -Z) plus 90 deg flanges
    bent towards -Z. Builds the folded solid (local) and the flat pattern."""

    def __init__(self, name, t, base_solid, qty=1, finish="powder coat", notes=""):
        self.name, self.t, self.qty, self.finish, self.notes = name, t, qty, finish, notes
        self.solid = base_solid
        self.flat = top_face(base_solid)
        self.flat = self.flat.moved(Location((0, 0, -self.flat.center().Z)))
        self.bends = []                         # (x0, y0, x1, y1) bend lines on the flat
        self.n_bends = 0
        self.holes = 0
        bb = self.flat.bounding_box()
        self.bb = (bb.min.X, bb.min.Y, bb.max.X, bb.max.Y)

    def flange(self, edge, L, a, b, holes=(), outward=False):
        """edge: top|bottom|left|right of the base; L: outside length; a..b: extent along the edge;
        holes: (u along the edge, w outside distance from the base face, diameter)."""
        t, bd = self.t, bend_deduction(self.t)
        x0, y0, x1, y1 = self.bb
        sgn = 1 if outward else -1             # bend direction: -Z (inward) or +Z
        zlo, zhi = (0, L) if outward else (-L, 0)
        if edge in ("top", "bottom"):
            ye = y1 if edge == "top" else y0
            ys = (ye - t, ye) if edge == "top" else (ye, ye + t)
            fl = box(a, ys[0], zlo, b, ys[1], zhi)
            ext = L - bd
            fy0, fy1 = (ye, ye + ext) if edge == "top" else (ye - ext, ye)
            rect = Pos(a, fy0) * Rectangle(b - a, fy1 - fy0, align=(Align.MIN, Align.MIN))
            self.bends.append((a, ye, b, ye))
            for (u, w, d) in holes:
                fl -= Pos(u, (ys[0] + ys[1]) / 2, sgn * w) * Rot(90, 0, 0) * Cylinder(d / 2, t + 2)
                fy = ye + (w - bd) if edge == "top" else ye - (w - bd)
                rect -= hole2d(u, fy, d)
                self.holes += 1
        else:
            xe = x1 if edge == "right" else x0
            xs = (xe - t, xe) if edge == "right" else (xe, xe + t)
            fl = box(xs[0], a, zlo, xs[1], b, zhi)
            ext = L - bd
            fx0, fx1 = (xe, xe + ext) if edge == "right" else (xe - ext, xe)
            rect = Pos(fx0, a) * Rectangle(fx1 - fx0, b - a, align=(Align.MIN, Align.MIN))
            self.bends.append((xe, a, xe, b))
            for (u, w, d) in holes:
                fl -= Pos((xs[0] + xs[1]) / 2, u, sgn * w) * Rot(0, 90, 0) * Cylinder(d / 2, t + 2)
                fx = xe + (w - bd) if edge == "right" else xe - (w - bd)
                rect -= hole2d(fx, u, d)
                self.holes += 1
        self.solid = self.solid + fl
        self.flat = self.flat + rect
        self.n_bends += 1
        return self

    def export(self, folder, world_loc):
        folder.mkdir(parents=True, exist_ok=True)
        self.world = world_loc(self.solid)
        export_step(self.world, str(folder / f"{self.name}.step"))
        dxf = ExportDXF(unit=Unit.MM)
        dxf.add_layer("CUT")
        dxf.add_layer("BEND", color=ColorIndex.RED, line_type=LineType.DASHED)
        dxf.add_shape(self.flat, layer="CUT")
        for (xa, ya, xb, yb) in self.bends:
            dxf.add_shape(Edge.make_line((xa, ya, 0), (xb, yb, 0)), layer="BEND")
        dxf.write(str(folder / f"{self.name}_flat.dxf"))
        svg = ExportSVG(unit=Unit.MM, line_weight=0.25)
        svg.add_layer("CUT", line_color=(20, 20, 20))
        svg.add_layer("BEND", line_color=(220, 60, 40))
        svg.add_shape(self.flat, layer="CUT")
        for (xa, ya, xb, yb) in self.bends:
            svg.add_shape(Edge.make_line((xa, ya, 0), (xb, yb, 0)), layer="BEND")
        svg.write(str(folder / f"{self.name}_flat.svg"))
        fb = self.flat.bounding_box()
        self.flat_size = (fb.max.X - fb.min.X, fb.max.Y - fb.min.Y)
        return self.world


# ---------------------------------------------------------------- variant definitions
def variant_19():
    return dict(
        key="19in_2U", interior=lambda: C.build(lid=False), x_in=C.X_IN, zr=C.Z_REAR, zf=C.Z_FRONT, y_top=C.Y_TOP, shelf_y=C.SHELF_Y, ear=U.EAR19,
        front_plate=lambda: C.front_2u()[0], rear_plate=lambda: C.rear_2u()[0],
        fan_xy=[(sx * cx, y) for cx in C.FAN_COLS for sx in (-1, 1) for y in (C.TOP_Y, C.BOT_Y)],
        display=("wvs4.3", 0.0, C.SCREEN_Y),
        psus=[(C.PSU_A_X + C.PSU_W / 2, C.PSU_Z_FRONT - 218.0, 63.5, 152.4, 32.8),       # cx, DC-end z, cross, pitch, offset
              (C.PSU_B_X + C.PSU_W / 2, C.PSU_Z_FRONT - 218.0, 63.5, 152.4, 32.8)],
        board_holes=C.mount_holes()["shelf"], floor_holes=C.mount_holes()["floor"],
        grommet=C.GROMMET19,
        holder_holes=[(x, z) for x in (-200.0, -110.0, -20.0, 100.0) for z in (-118.0, -45.0, 30.0, 98.0)],
        # tray tabs (x, width, stud height from the floor's outer face), clear of fans, LEDs and the FRONT boards;
        # the left one carries FRONT-L's lower inner hole on its stud (+ 1.5 mm spacer)
        front_tabs=[(C.FRONTL_TAB[0], 7.0, C.FRONTL_TAB[1] + 1.5), (-118.5, 14.0, 6.0), (118.5, 14.0, 6.0),
                    (190.5, 7.0, 6.0)],
        lid_tabs=[(-118.5, 14.0), (118.5, 14.0), (190.5, 7.0)],                          # FRONT-L fills the left end
        front_holes=C.front_holes(),
        rear_top_gaps=C.REAR_TOP_GAPS,                   # CTRL stands 0.6 mm into the top return's height
    )


def variant_10(depth):
    d = T10.DEPTH[depth]
    zr, zf = -d / 2, d / 2
    psu_cx = T10.X_IN - 105.0 / 2
    if depth == "orig":       # his HRP-300: 168.5 hole pitch (row spacing assumed 75 - verify on the PSU)
        psu = (psu_cx, zf - 4.0 - 214.5 + 17.0, 75.0, 168.5, 15.0)
    else:                     # HRP-450 per Mean Well drawing
        psu = (psu_cx, zf - 24.0 - 218.0, 63.5, 152.4, 32.8)
    holes = T10.mount_holes(depth)
    return dict(
        key=f"10in_2U_{depth}", interior=lambda: T10.build(depth, lid=False), x_in=T10.X_IN, zr=zr, zf=zf, y_top=T10.Y_TOP, shelf_y=T10.SHELF_Y, ear=U.EAR10,
        front_plate=lambda: T10.front(zf)[0], rear_plate=lambda: T10.rear(zr, depth)[0],
        fan_xy=[(sx * T10.FAN_X, y) for sx in (-1, 1) for y in (T10.TOP_Y, T10.BOT_Y)],
        display=("2.8p", 0.0, T10.SCR_Y),
        psus=[psu], board_holes=holes["shelf"], floor_holes=holes["floor"],
        grommet=(T10.GROMMET10[0], T10.GROMMET10[1], T10.GROMMET10[2], T10.GROMMET10[3]),
        holder_holes=[(x, zr + z) for x in (-95.0, -30.0, 35.0) for z in (25.0, 100.0, 175.0) if zr + z < zf - 30],
        front_tabs=[(T10.FRONTL_TAB[0], 7.0, T10.FRONTL_TAB[1] + 1.5), (77.3, 7.0, 6.0)],   # left: FRONT-L's stud
        lid_tabs=[(77.3, 7.0)],                          # the left end is FRONT-L, the middle the display
        front_holes=T10.front_holes(),
        rear_top_gaps=[(78.0, 98.0)],                    # notch in the rear top return for the mains rocker body
    )


# ---------------------------------------------------------------- part builders
def section_plate(plate, z_mid, t, flip=False, clip=(-400, -50, 400, 200)):
    """Take a world-space panel (made by the concept scripts) and return a local base solid of
    thickness t (z from -t to 0) whose top face carries every cut-out. clip = (x0, y0, x1, y1)."""
    sl = plate & box(clip[0], clip[1], z_mid - 0.2, clip[2], clip[3], z_mid + 0.2)
    f = sl.faces().filter_by(Axis.Z).sort_by(Axis.Z)[-1]
    f = f.moved(Location((0, 0, -f.center().Z)))
    if flip:
        f = f.mirror(Plane.YZ)
    sol = __import__("build123d").extrude(f, amount=t)
    return sol.moved(Location((0, 0, -sol.bounding_box().max.Z)))


def build_parts(v):
    xi, zr, zf, yt, sy = v["x_in"], v["zr"], v["zf"], v["y_top"], v["shelf_y"]
    parts = []
    # 1. FRONT PANEL (2.0 mm), from the concept panel; add fan + display-standoff holes; top/bottom returns
    tf = 2.0
    plate = v["front_plate"]()
    base = section_plate(plate, zf + 1.5, tf)
    for (fx, fy) in v["fan_xy"]:
        for sx in (-1, 1):
            for sy_ in (-1, 1):
                base -= cyl_z(fx + sx * 16, fy + sy_ * 16, 1.7, -5, 5)                      # fan screws (M3)
    kind, dx, dy = v["display"]
    if kind == "wvs4.3":
        bw, bh, _ = D.LCD[kind]["mod"]
        offs = [(sx * (bw / 2 - 3.5), sy_ * (bh / 2 - 3.5)) for sx in (-1, 1) for sy_ in (-1, 1)]
        dhole = 4.2                                                                          # PEM SO-M2.5 standoff
    else:
        mw, mh, _ = D.LCD[kind]["mod"]
        bw, bh = mw + 8, mh + 6
        offs = [(sx * (bw / 2 - 3), sy_ * (bh / 2 - 3)) for sx in (-1, 1) for sy_ in (-1, 1)]
        dhole = 5.4                                                                          # PEM SO-M3 standoff
    for (ox, oy) in offs:
        base -= cyl_z(dx + ox, dy + oy, dhole / 2, -5, 5)
    tt, tl = 1.5, 1.2
    for (tx, _, w) in v["front_tabs"]:
        base -= cyl_z(tx, -tt + w, 1.5, -5, 5)                                               # PEM FH-M3 stud (blind fixing)
    for (tx, _) in v["lid_tabs"]:
        base -= cyl_z(tx, yt + tl - 6.0, 1.5, -5, 5)
    for (hx, hy, d) in v["front_holes"]:
        base -= cyl_z(hx, hy, d / 2, -5, 5)                                                  # FRONT-L standoffs, FRONT-U studs
    fr = Part("01_front_panel", tf, base,
              notes="flat 2 mm faceplate, ears with 6 rack slots per side; PEM FH-M3 studs into the tray/lid tabs; "
                    "PEM standoffs for the display; fans screw to the back")
    parts.append((fr, lambda s, zf=zf: s.moved(Location((0, 0, zf + tf)))))
    # 2. REAR PANEL (1.5), inside the walls, returns on all four sides
    tr = 1.5
    rplate = v["rear_plate"]()
    cl = 0.3                                                              # fit clearance inside the box
    rbase = section_plate(rplate, zr - 1.5, tr, flip=True, clip=(-xi + cl, cl, xi - cl, yt - cl))
    rbb = top_face(rbase).bounding_box()
    rp = Part("02_rear_panel", tr, rbase, notes="vent field; connector cut-outs; returns screw to tray/lid")
    rx0, ry0, rx1, ry1 = rbb.min.X, rbb.min.Y, rbb.max.X, rbb.max.Y
    L = 10.0
    rh_x = [(u, 5.5, 3.4) for u in (-xi * 0.6, 0.0, xi * 0.6)]
    rh_y = [(u, 5.5, 3.4) for u in (20.0, yt - 20.0)]
    spans = [(rx0 + L, rx1 - L)]
    for (gx0, gx1) in v.get("rear_top_gaps", []):          # world x -> local x = -world x
        lo, hi = -gx1, -gx0
        spans = [seg for (a, b) in spans for seg in ((a, min(b, lo)), (max(a, hi), b)) if seg[1] - seg[0] > 5]
    for (a, b) in spans:
        rp.flange("top", L, a, b, holes=[h for h in rh_x if a + 4 < h[0] < b - 4])
    rp.flange("bottom", L, rx0 + L, rx1 - L, holes=rh_x)
    rp.flange("left", L, ry0 + L, ry1 - L, holes=rh_y).flange("right", L, ry0 + L, ry1 - L, holes=rh_y)
    parts.append((rp, lambda s, zr=zr: s.rotate(Axis.Y, 180).moved(Location((0, 0, zr)))))
    # 3. BASE TRAY (1.5): floor + both walls
    floor = box(-xi - tt, zr, -tt, xi + tt, zf, 0)                       # local: x = X, y = Z
    for (fx, fz) in [(sx * (xi - 20), z) for sx in (-1, 1) for z in (zr + 20, zf - 20)]:
        floor -= cyl_z(fx, fz, 2.1, -5, 5)                                # rubber feet (M4 PEM nuts)
    for (hx, hz) in v["holder_holes"]:
        floor -= cyl_z(hx, hz, 1.7, -5, 5)                                # cell holders (M3)
    for (hx, hz) in v["floor_holes"]:
        floor -= cyl_z(hx, hz, 2.1, -5, 5)                                # board standoffs / brackets (PEM SO-M3)
    for u in (-xi * 0.6, 0.0, xi * 0.6):
        floor -= cyl_z(u, zr + 5.5, 2.1, -5, 5)                           # rear-panel bottom return (PEM S-M3)
    tray = Part("03_base_tray", tt, floor, notes="U-section; PEM nuts for lid, shelf, rear brackets, panels")
    wall_holes = [(z, yt - 6 + tt, 4.2) for z in (zr + 30, 0.0, zf - 30)]                       # lid screws (PEM S-M3)
    ts = 1.5
    shelf_z = (zr + 30, zr + (zf - zr) * 0.45, zf - 40)
    wall_holes += [(z, sy + ts - 7 + tt, 4.2) for z in shelf_z]                                   # shelf flange screws
    wall_holes += [(zr + 35, w, 5.4) for w in (25.0, 65.0)]                                       # rear bracket (PEM S-M4)
    wall_holes += [(zr + 5.5, w + tt, 4.2) for w in (20.0, yt - 20)]                             # rear-panel side returns
    tray.flange("left", yt + tt, zr, zf, holes=wall_holes).flange("right", yt + tt, zr, zf, holes=wall_holes)
    for (tx, tw, w) in v["front_tabs"]:                                                           # front tabs (studs)
        tray.flange("top", 12.0, tx - tw / 2, tx + tw / 2, holes=[(tx, w, 3.4)])
    # Rx(+90): local (x, y, z) -> world (x, -z, y); walls rise to +Y, inside floor surface at Y = 0
    parts.append((tray, lambda s, tt=tt: s.rotate(Axis.X, 90).moved(Location((0, -tt, 0)))))
    # 4. LID (1.2): side flanges overlap the walls outside
    tl = 1.2
    lid = box(-xi - tt - tl, -zf, -tl, xi + tt + tl, -zr, 0)              # local y = -Z
    for u in (-xi * 0.6, 0.0, xi * 0.6):
        lid -= cyl_z(u, -(zr + 5.5), 1.7, -5, 5)                           # to the rear top return
    lp = Part("04_lid", tl, lid, notes="side flanges overlap the walls; screws into wall PEM nuts")
    lid_holes = [(-z, 6.0 + tl, 3.4) for z in (zr + 30, 0.0, zf - 30)]
    lp.flange("left", 12.0, -zf, -zr, holes=lid_holes).flange("right", 12.0, -zf, -zr, holes=lid_holes)
    for (tx, tw) in v["lid_tabs"]:                                         # front tabs (local bottom = world front)
        lp.flange("bottom", 12.0, tx - tw / 2, tx + tw / 2, holes=[(tx, 6.0, 3.4)])
    parts.append((lp, lambda s, yt=yt: s.rotate(Axis.X, -90).moved(Location((0, yt + tl, 0)))))
    # 5. SHELF (1.5): PSUs, boards, grommet; flanged down on all sides
    z0s, z1s = zr + 4.0, zf - 22.0                                       # rear edge 2.5 mm off the rear panel
    sh = box(-xi + 0.5, -z1s, -ts, xi - 0.5, -z0s, 0)                     # local y = -Z
    for sx in (-1, 1):                                                    # notches for the rear panel's side returns
        sh -= box(sx * (xi - 2.5), -(zr + 11.5), -5, sx * (xi + 1), -(zr + 1), 5)
    for (cx, zdc, cross, pitch, off) in v["psus"]:
        for sx in (-1, 1):
            for zz in (zdc + off, zdc + off + pitch):
                sh -= cyl_z(cx + sx * cross / 2, -zz, 2.25, -5, 5)        # PSU M4 (from below)
    for (bx, bz) in v["board_holes"]:
        sh -= cyl_z(bx, -bz, 2.1, -5, 5)                                  # PEM SO-M3 board standoffs
    g = v["grommet"]
    sh -= box(g[0], -g[3], -5, g[2], -g[1], 5)
    sp = Part("05_shelf", ts, sh, notes="carries the PSUs and boards; heat/fire barrier over the battery; "
                                          "side flanges only (the battery compartment needs the front and rear edges clear)")
    sh_holes = [(-z, 7.0, 3.4) for z in shelf_z]
    sp.flange("left", 15.0, -z1s + 15, -z0s - 15, holes=sh_holes)
    sp.flange("right", 15.0, -z1s + 15, -z0s - 15, holes=sh_holes)
    parts.append((sp, lambda s, sy=sy: s.rotate(Axis.X, -90).moved(Location((0, sy + ts, 0)))))
    # 6. REAR RACK BRACKETS (1.5, qty 2): slotted plate on the wall + rack flange with 2U slots
    tb = 1.5
    br = box(0, 8, -tb, 80, yt - 14, 0)                                    # stays under the lid flange
    for w in (25.0, 65.0):
        br -= box(10, w - 2.75, -5, 70, w + 2.75, 5)                       # adjustment slots (M4)
    bp = Part("06_rear_bracket", tb, br, qty=2, notes="adjustable rear support (pair, mirror the second)")
    bp.flange("left", 22.0, 8, yt - 14, holes=[(-tt + h, 12.0, 6.6) for h in C.EARS_2U if 12 < h - tt < yt - 18], outward=True)
    # Ry(-90) then mirror: local x -> world +Z (plate runs forward along the wall), flange points outward (+X)
    parts.append((bp, lambda s, xi=xi, zr=zr, tt=tt, tb=tb:
                  s.rotate(Axis.Y, -90).mirror(Plane.YZ).moved(Location((xi + tt + tb, 0, zr - 15)))))
    return parts



def run_variant(v):
    folder = OUT / v["key"]
    parts = build_parts(v)
    world = {}
    rows = []
    for part, loc in parts:
        w = part.export(folder, loc)
        world[part.name] = w
        rows.append(part)
    # parts table
    lines = [f"# {v['key']} - sheet-metal parts", "",
             "Bends: 90 deg, inside radius = t, K = 0.44 (confirm with the bending shop). Finish: powder coat;",
             "mask PEM fasteners and the protective-earth stud.", "",
             "| # | Part | Qty | Material | Flat size (mm) | Bends | Holes on flanges | Files | Notes |",
             "|---|---|---|---|---|---|---|---|---|"]
    for p in rows:
        mat = f"{p.t:.1f} mm mild steel" if p.t >= 1.5 else f"{p.t:.1f} mm mild steel"
        lines.append(f"| {p.name[:2]} | {p.name[3:].replace('_', ' ')} | {p.qty} | {mat} | {p.flat_size[0]:.1f} × {p.flat_size[1]:.1f} | "
                     f"{p.n_bends} | {p.holes} | `{p.name}.step`, `{p.name}_flat.dxf` | {p.notes} |")
    (folder / "PARTS.md").write_text("\n".join(lines) + "\n")
    return world, rows


def scenes(v, world):
    key = v["key"]
    sty = {"01_front_panel": "sheet_front"}
    for name, shp in world.items():
        sc = U.Scene(f"sm_{key}_{name}")
        sc.add(name, shp, style=sty.get(name, "sheet"))
        view = [0.55, 0.5, -0.9] if name in ("02_rear_panel", "06_rear_bracket") else [-0.6, 0.55, 0.9]
        sc.write(width=1400, height=900, view=view, fov=24, dist=0.95)
    # exploded assembly
    off = {"01_front_panel": (0, 0, 90), "02_rear_panel": (0, 0, -90), "04_lid": (0, 110, 0), "05_shelf": (0, 55, 0),
           "03_base_tray": (0, -10, 0), "06_rear_bracket": (60, 0, -20)}
    sc = U.Scene(f"sm_{key}_exploded")
    for name, shp in world.items():
        sc.add(name, shp.moved(Location(off[name])), style=sty.get(name, "sheet"))
        if name == "06_rear_bracket":
            sc.add(name + "_b", shp.mirror(Plane.YZ).moved(Location((-off[name][0], 0, off[name][2]))), style="sheet")
    sc.write(width=1800, height=1200, view=[-0.65, 0.6, 0.85], fov=26, dist=0.95)


# ---------------------------------------------------------------- fit checks
def hole_check(v):
    """Every board hole must land on its plate: floor holes inside the tray floor, shelf holes on the shelf
    (inside its outline, off the grommet and the rear notches). A hole off the plate is silently not cut."""
    xi, zr, zf = v["x_in"], v["zr"], v["zf"]
    bad = []
    for (x, z) in v["floor_holes"]:
        if not (-xi + 3 < x < xi - 3 and zr + 3 < z < zf - 3):
            bad.append(("floor", x, z))
    g = v["grommet"]
    for (x, z) in v["board_holes"]:
        on = -xi + 3 < x < xi - 3 and zr + 6.5 < z < zf - 25
        on &= not (g[0] - 3 < x < g[2] + 3 and g[1] - 3 < z < g[3] + 3)
        on &= not (abs(x) > xi - 5.5 and z < zr + 14.5)
        if not on:
            bad.append(("shelf", x, z))
    return bad


SKIP_KEYS = ("chassis", "lid", "shelf", "bracket", "panel@front", "panel@rear", "label@front", "label@rear")
PACK_KEYS = {"cells", "cell_caps", "holder", "nickel"}
DISPLAY = {"glass", "lcd", "esp", "hdr", "disp"}           # one bought-in display assembly


def _group(k):
    if k in PACK_KEYS:
        return "pack"
    g = k.split("@", 1)[1] if "@" in k else k
    g = g.split("@")[0].split("_")[0]
    return "disp" if g in DISPLAY else g


def _allowed(ga, gb):
    """Intended contacts: the USB-C modules are soldered to the board they stand on."""
    pair = {ga, gb}
    return any(g.startswith("pd") and g[2:].isdigit() for g in pair) and bool(pair & {"io", "board"})


def clash_check(v, world, tol=0.05):
    """Every interior part (boards, PSUs, pack, fans, connectors, display) against every other part and against
    the sheet-metal parts as built (front/rear panel with their cut-outs, tray, lid, shelf, rear brackets).
    Wires are representative and not checked. Returns [(part a, part b, overlap volume mm^3, overlap bbox)]."""
    items = []
    for k, shp in v["interior"]().items():
        if shp is None or k in SKIP_KEYS or k.startswith("wire"):
            continue
        items.append((k, _group(k), shp))
    for n, shp in world.items():
        items.append((f"sheet:{n}", n, shp))
    items.append(("sheet:06_rear_bracket(mirror)", "06_rear_bracket_m", world["06_rear_bracket"].mirror(Plane.YZ)))
    sol = []
    for k, g, shp in items:
        for so in shp.solids():
            b = so.bounding_box()
            sol.append((k, g, so, (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z)))
    hits = {}
    e = 0.02
    for i in range(len(sol)):
        ka, ga, sa, ba = sol[i]
        for j in range(i + 1, len(sol)):
            kb, gb, sb, bb = sol[j]
            if ga == gb or _allowed(ga, gb):
                continue
            if any(ba[n] >= bb[n + 3] - e or bb[n] >= ba[n + 3] - e for n in range(3)):
                continue
            inter = sa & sb
            vol = inter.volume if inter is not None else 0.0
            if vol > tol:
                ib = inter.bounding_box()
                key = tuple(sorted((ka, kb)))
                v0, b0 = hits.get(key, (0.0, None))
                box_ = (ib.min.X, ib.min.Y, ib.min.Z, ib.max.X, ib.max.Y, ib.max.Z)
                if b0 is not None:
                    box_ = tuple(min(b0[n], box_[n]) for n in range(3)) + tuple(max(b0[n], box_[n]) for n in range(3, 6))
                hits[key] = (v0 + vol, box_)
    return [(a, b, vol, bx) for (a, b), (vol, bx) in sorted(hits.items())]


def fit_report(v, world):
    lines = ["", "## Fit check", ""]
    bad = hole_check(v)
    lines.append("Board holes off their plate: " + ("none" if not bad else
                 ", ".join(f"{p} ({x:.1f}, {z:.1f})" for p, x, z in bad)))
    hits = clash_check(v, world)
    lines.append(f"Clashes (overlap > 0.05 mm^3; wires not checked): {len(hits) if hits else 'none'}")
    for a, b, vol, bx in hits:
        lines.append(f"- {a} x {b}: {vol:.1f} mm^3, x {bx[0]:.1f}..{bx[3]:.1f}, y {bx[1]:.1f}..{bx[4]:.1f}, "
                     f"z {bx[2]:.1f}..{bx[5]:.1f}")
    folder = OUT / v["key"]
    (folder / "PARTS.md").write_text((folder / "PARTS.md").read_text() + "\n".join(lines) + "\n")
    return bad, hits


def main(check=True):
    for v in (variant_19(), variant_10("orig"), variant_10("deep")):
        world, rows = run_variant(v)
        scenes(v, world)
        print(v["key"], "->", ", ".join(f"{p.name}:{p.flat_size[0]:.0f}x{p.flat_size[1]:.0f}" for p in rows))
        if check:
            bad, hits = fit_report(v, world)
            print(f"  holes off plate: {bad or 'none'}")
            print(f"  clashes: {len(hits) if hits else 'none'}")
            for a, b, vol, bx in hits:
                print(f"    {a} x {b}: {vol:.1f} mm3  x {bx[0]:.1f}..{bx[3]:.1f} y {bx[1]:.1f}..{bx[4]:.1f} "
                      f"z {bx[2]:.1f}..{bx[5]:.1f}")
    print("done")


if __name__ == "__main__":
    main(check="--no-check" not in sys.argv)
