"""
DC wrapper (copied from bank/pcbgen_local.py) around the shared UPS/PCB/tools/pcbgen.py (which stays untouched). Adds three things:

1. Project footprint libraries: footprints named "<lib>:<name>" whose <lib> is listed in this folder's
   fp-lib-table (here "dc" -> dc.pretty, the TPS55288 RPM0026A) are loaded from there.
2. Pre-route power copper: before the board goes to Freerouting, the converter power paths is drawn as wide, locked
   tracks (layout POWER_TRACKS) plus stitching vias (layout STITCH). Freerouting keeps existing locked
   wiring, so it routes the signals around the power path, and every power net is already complete.
3. Stitching via fields (STITCH): a grid of vias inside a rectangle, skipped wherever a via would come
   closer than the clearance to a pad, track or via of another net, or sit inside any pad.
After routing, the layout's ZONES_AFTER pours (priority > 0) cover the same areas on F.Cu / B.Cu / In2.

Run (system Python, has pcbnew):
    /usr/bin/python3 UPS/PCB/dc/pcbgen_local.py UPS/PCB/dc/dc_layout.py [--no-route]
"""
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import pcbgen  # noqa: E402
import pcbnew  # noqa: E402

MM = pcbnew.FromMM
V = pcbgen.V

# ----------------------------------------------------------------------------- 1. project footprint libs
_LIBS = {}
t = (HERE / "fp-lib-table").read_text() if (HERE / "fp-lib-table").exists() else ""
for name, uri in re.findall(r'\(name "([^"]+)"\)\(type "KiCad"\)\(uri "([^"]+)"\)', t):
    _LIBS[name] = Path(uri.replace("${KIPRJMOD}", str(HERE))).resolve()

_orig_fpload = pcbnew.FootprintLoad


def _fpload(path, name):
    lib = Path(path).name[:-len(".pretty")] if str(path).endswith(".pretty") else None
    if lib in _LIBS:
        path = str(_LIBS[lib])
    return _orig_fpload(path, name)


pcbgen.pcbnew.FootprintLoad = _fpload


# ----------------------------------------------------------------------------- 2./3. power copper
def _pad(board, spec):
    ref, num = spec.split(".")
    fp = board.FindFootprintByReference(ref)
    pads = [p for p in fp.Pads() if p.GetNumber() == num]
    if not pads:
        raise SystemExit(f"POWER_TRACKS: {spec} not found")
    # the pad closest to the footprint centre for multi-pad numbers (e.g. terminal legs): take the first
    p = pads[0].GetPosition()
    return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)


def _pt(board, p):
    return _pad(board, p) if isinstance(p, str) else p


def add_power_copper(board, L):
    layers = {n: board.GetLayerID(n) for n in ("F.Cu", "B.Cu", "In1.Cu", "In2.Cu")}
    for (net, lyrs, width, pts) in getattr(L, "POWER_TRACKS", []):
        ni = board.FindNet(net)
        xy = [_pt(board, p) for p in pts]
        for lyr in lyrs:
            for a, b in zip(xy, xy[1:]):
                tr = pcbnew.PCB_TRACK(board)
                tr.SetStart(V(*a))
                tr.SetEnd(V(*b))
                tr.SetWidth(MM(width))
                tr.SetLayer(layers[lyr])
                tr.SetNet(ni)
                tr.SetLocked(True)
                board.Add(tr)
    for (net, (x, y), *opt) in getattr(L, "POWER_VIAS", []):
        via_d, drill = (opt[0] if opt else (0.8, 0.4))
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(V(x, y))
        v.SetWidth(MM(via_d))
        v.SetDrill(MM(drill))
        v.SetNet(board.FindNet(net))
        v.SetLocked(True)
        board.Add(v)
    board.BuildConnectivity()
    n_via = 0
    for (net, rect, pitch, *opt) in getattr(L, "STITCH", []):
        via_d, drill = (opt[0] if opt else (0.6, 0.3))
        ni = board.FindNet(net)
        clr = 0.25
        obstacles = []          # (x0, y0, x1, y1, same_net)
        for fp in board.GetFootprints():
            for p in fp.Pads():
                bb = p.GetBoundingBox()
                same = p.GetNetname() == net
                obstacles.append((pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()),
                                  pcbnew.ToMM(bb.GetBottom()), same, p.HasHole()))
        tracks = [(t_, t_.GetNetname() == net) for t_ in board.GetTracks()]
        x0, y0, x1, y1 = rect
        nx, ny = max(1, int((x1 - x0) / pitch)), max(1, int((y1 - y0) / pitch))
        for i in range(nx + 1):
            for j in range(ny + 1):
                x = x0 + (x1 - x0) * i / nx
                y = y0 + (y1 - y0) * j / ny
                r = via_d / 2
                ok = True
                for (a0, b0, a1, b1, same, hole) in obstacles:
                    m = (clr + r) if not same else (r + 0.15 if not hole else r + 0.5)
                    if a0 - m < x < a1 + m and b0 - m < y < b1 + m:
                        if not same or True:      # never put a via in a pad (assembly) or next to a hole
                            ok = False
                            break
                if not ok:
                    continue
                pos = V(x, y)
                for (t_, same) in tracks:
                    if same:
                        continue
                    if t_.GetType() == pcbnew.PCB_VIA_T or isinstance(t_, pcbnew.PCB_VIA):
                        d = math.hypot(pcbnew.ToMM(t_.GetPosition().x) - x, pcbnew.ToMM(t_.GetPosition().y) - y)
                        if d < r + pcbnew.ToMM(t_.GetWidth()) / 2 + clr:
                            ok = False
                            break
                    else:
                        d = pcbnew.ToMM(_seg_dist(t_, pos))
                        if d < r + pcbnew.ToMM(t_.GetWidth()) / 2 + clr:
                            ok = False
                            break
                if not ok:
                    continue
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(pos)
                v.SetWidth(MM(via_d))
                v.SetDrill(MM(drill))
                v.SetNet(ni)
                v.SetLocked(True)
                board.Add(v)
                tracks.append((v, True))
                n_via += 1
    print(f"power copper: {len(getattr(L, 'POWER_TRACKS', []))} paths, {n_via} stitching vias", flush=True)


def _seg_dist(t_, p):
    a, b = t_.GetStart(), t_.GetEnd()
    ax, ay, bx, by, px, py = a.x, a.y, b.x, b.y, p.x, p.y
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2))
    return int(math.hypot(ax + u * dx - px, ay + u * dy - py))


_orig_route = pcbgen.Builder.route


def _route(self, base):
    if not getattr(self, "_power_done", False):        # pcbgen routes in several rounds: draw the copper once
        add_power_copper(self.board, self.L)
        self.board.Save(str(base.with_suffix(".kicad_pcb")))
        self._power_done = True
    return _orig_route(self, base)


pcbgen.Builder.route = _route

# ----------------------------------------------------------------------------- 5. power pours connect pads solidly
_orig_zones_fn = pcbgen.Builder.zones


def _zones_solid(self, key="ZONES"):
    before = set(id(z) for z in self.board.Zones())
    r = _orig_zones_fn(self, key)
    if key == "ZONES_AFTER":
        for z in self.board.Zones():
            if id(z) not in before and not z.GetIsRuleArea() and z.GetAssignedPriority() > 0:
                z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    return r


pcbgen.Builder.zones = _zones_solid


# ----------------------------------------------------------------------------- 4. finer default rules (layout DEFAULT_CLASS)
_orig_rules = pcbgen.Builder.rules


def _rules(self):
    _orig_rules(self)
    spec = getattr(self.L, "DEFAULT_CLASS", None)
    if spec:
        ds = self.board.GetDesignSettings()
        ds.m_TrackMinWidth = MM(min(0.127, spec["width"]))
        ds.m_MinClearance = MM(min(0.127, spec["clearance"]))
        ds.m_ViasMinSize = MM(min(0.45, spec["via"]))
        d = ds.m_NetSettings.GetDefaultNetclass()
        d.SetTrackWidth(MM(spec["width"]))
        d.SetClearance(MM(spec["clearance"]))
        d.SetViaDiameter(MM(spec["via"]))
        d.SetViaDrill(MM(spec["drill"]))
        ds.m_NetSettings.RecomputeEffectiveNetclasses()


pcbgen.Builder.rules = _rules

if __name__ == "__main__":
    if "--no-route" in sys.argv:          # still draw the power copper so the placement can be reviewed
        _orig_zones = pcbgen.Builder.zones

        def _zones(self, key="ZONES"):
            if key == "ZONES_AFTER":
                add_power_copper(self.board, self.L)
            return _orig_zones(self, key)
        pcbgen.Builder.zones = _zones
    pcbgen.main(sys.argv[1])
