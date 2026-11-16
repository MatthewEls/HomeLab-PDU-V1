"""SPDU additions to tools/pcbgen.py (the shared file is not edited):

- outline(): his exact Edge_Cuts (from PCB/PCBWay/HomeLab-PSU-V1_gerber.zip, Edge_Cuts layer), shifted into the
  pcbgen frame (X = x_his - 51.8, Y = -y_his - 38.3): 90 x 130 with R2 corners and the two 3.2 mm side slots
  (R1.6 end, R1 entry fillets) at Y 117.05..120.25.
- zones("ZONES"): the layout's POWER rectangles become track/via keepouts while Freerouting runs, so no signal
  crosses the 24 V copper; the Power net class (pour-only nets) is not routed at all (Freerouting -inc Power).
- routing itself is the shared pcbgen route() (Freerouting 1.9, NO_ROUTE_CLASSES = ["Power"]).
- fill(): remove those keepouts, add the POWER pours (solid pad connection), then drop stitching vias into the layout's STITCH rectangles (+24V pours on F/B)
  and thermal vias into every eFuse exposed pad (EP_VIAS), skipping any spot that would clash with other copper.

Run:  /usr/bin/python3 UPS/PCB/spdu/pcbgen_local.py UPS/PCB/spdu/spdu_layout.py [--no-route]
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import pcbgen  # noqa: E402
import pcbnew  # noqa: E402

MM, V = pcbnew.FromMM, pcbgen.V

# (kind, points): "L" = segment (a, b); "A" = arc (start, mid, end)
OUTLINE = [
    ("A", (0, 2), (2 - 2 ** .5, 2 - 2 ** .5), (2, 0)),
    ("L", (2, 0), (88, 0)),
    ("A", (88, 0), (88 + 2 ** .5, 2 - 2 ** .5), (90, 2)),
    ("L", (90, 2), (90, 116.05)),
    ("A", (90, 116.05), (89 + .5 ** .5, 116.05 + .5 ** .5), (89, 117.05)),
    ("L", (89, 117.05), (88, 117.05)),
    ("A", (88, 117.05), (86.4, 118.65), (88, 120.25)),
    ("L", (88, 120.25), (89, 120.25)),
    ("A", (89, 120.25), (89 + .5 ** .5, 121.25 - .5 ** .5), (90, 121.25)),
    ("L", (90, 121.25), (90, 128)),
    ("A", (90, 128), (88 + 2 ** .5, 128 + 2 ** .5), (88, 130)),
    ("L", (88, 130), (2, 130)),
    ("A", (2, 130), (2 - 2 ** .5, 128 + 2 ** .5), (0, 128)),
    ("L", (0, 128), (0, 121.25)),
    ("A", (0, 121.25), (1 - .5 ** .5, 121.25 - .5 ** .5), (1, 120.25)),
    ("L", (1, 120.25), (2, 120.25)),
    ("A", (2, 120.25), (3.6, 118.65), (2, 117.05)),
    ("L", (2, 117.05), (1, 117.05)),
    ("A", (1, 117.05), (1 - .5 ** .5, 116.05 + .5 ** .5), (0, 116.05)),
    ("L", (0, 116.05), (0, 2)),
]


def outline(self):
    for seg in OUTLINE:
        s = pcbnew.PCB_SHAPE(self.board)
        if seg[0] == "L":
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(V(*seg[1]))
            s.SetEnd(V(*seg[2]))
        else:
            s.SetShape(pcbnew.SHAPE_T_ARC)
            s.SetArcGeometry(V(*seg[1]), V(*seg[2]), V(*seg[3]))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(MM(0.1))
        self.board.Add(s)


def _obstacles(board, net_name):
    """Copper of other nets (or no net) as (layer-set, shape) for clearance checks."""
    obs = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() != net_name or not net_name:
                obs.append(p)
    for t in board.GetTracks():
        if t.GetNetname() != net_name:
            obs.append(t)
    return obs


def _clear(obs, x, y, r, layers):
    pt = V(x, y)
    for o in obs:
        for ly in layers:
            if not o.IsOnLayer(ly):
                continue
            sh = o.GetEffectiveShape(ly)
            if sh.Collide(pt, MM(r)):
                return False
    return True


def add_vias(board, L):
    n_st = 0
    holes = [fp for fp in board.GetFootprints() if fp.GetReference().startswith("H")]
    drilled = [p for fp in board.GetFootprints() for p in fp.Pads() if p.GetDrillSize().x > 0]
    for (net, rect, pitch) in getattr(L, "STITCH", []):
        ni = board.FindNet(net)
        obs = _obstacles(board, net)
        x0, y0, x1, y1 = rect
        y = y0
        while y <= y1 + 1e-6:
            x = x0
            while x <= x1 + 1e-6:
                ok = all(math.hypot(x - pcbnew.ToMM(h.GetPosition().x), y - pcbnew.ToMM(h.GetPosition().y)) > 4.2
                         for h in holes)
                ok = ok and all(math.hypot(x - pcbnew.ToMM(p.GetPosition().x), y - pcbnew.ToMM(p.GetPosition().y))
                                > pcbnew.ToMM(max(p.GetDrillSize().x, p.GetSize().x)) / 2 + 0.4 + 0.3
                                for p in drilled)        # no via in or next to any THT pad, same net or not
                if ok and _clear(obs, x, y, 0.4 + 0.3, [pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu]):
                    v = pcbnew.PCB_VIA(board)
                    v.SetPosition(V(x, y))
                    v.SetWidth(MM(0.8))
                    v.SetDrill(MM(0.4))
                    v.SetNet(ni)
                    board.Add(v)
                    obs.append(v) if False else None
                    n_st += 1
                x += pitch
            y += pitch
    n_ep = 0
    for ref in getattr(L, "EP_VIAS", []):
        fp = board.FindFootprintByReference(ref)
        ep = [p for p in fp.Pads() if p.GetNumber() == "21"][0]
        c = ep.GetPosition()
        horiz = fp.GetOrientationDegrees() % 180 != 0
        obs = _obstacles(board, ep.GetNetname())
        for i in (-2, -1, 0, 1, 2):
            for j in (-0.6, 0.6):
                dx, dy = (i * 1.1, j * 1.0) if horiz else (j * 1.0, i * 1.1)
                x, y = pcbnew.ToMM(c.x) + dx, pcbnew.ToMM(c.y) + dy
                if not _clear(obs, x, y, 0.3 + 0.2, [pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]):
                    continue                      # a routed track passes under the pad here
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(pcbnew.VECTOR2I(c.x + MM(dx), c.y + MM(dy)))
                v.SetWidth(MM(0.6))
                v.SetDrill(MM(0.3))
                v.SetNet(ep.GetNet())
                board.Add(v)
                n_ep += 1
    print(f"pcbgen_local: {n_st} stitching vias, {n_ep} eFuse EP vias", flush=True)


_fill = pcbgen.Builder.fill


def fill(self):
    """pcbgen calls fill() after every routing round and once at the end: swap keepouts for pours only once."""
    if getattr(self, "_power_done", False):
        return _fill(self)
    self._power_done = True
    for z in list(self.board.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName() == "PWR_KEEPOUT":
            self.board.Remove(z)
    _zones(self, "POWER")
    for z in self.board.Zones():
        if not z.GetIsRuleArea() and z.GetNetname() not in ("GND", ""):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    add_vias(self.board, self.L)
    _fill(self)


_zones = pcbgen.Builder.zones


def zones(self, key="ZONES"):
    _zones(self, key)
    if key == "ZONES":
        for (net, layer, r, prio) in getattr(self.L, "POWER", []):
            k = pcbnew.ZONE(self.board)
            k.SetIsRuleArea(True)
            k.SetLayer(self.board.GetLayerID(layer))
            k.SetDoNotAllowTracks(True)
            k.SetDoNotAllowVias(True)
            k.SetDoNotAllowPads(False)
            k.SetDoNotAllowFootprints(False)
            k.SetDoNotAllowCopperPour(False)
            k.SetZoneName("PWR_KEEPOUT")
            o = k.Outline()
            o.NewOutline()
            for (x, y) in ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])):
                o.Append(MM(x), MM(y))
            self.board.Add(k)
    for z in self.board.Zones():          # power pours: solid pad connection (no thermal spokes)
        if not z.GetIsRuleArea() and z.GetNetname() not in ("GND", ""):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)


pcbgen.Builder.outline = outline
pcbgen.Builder.zones = zones
pcbgen.Builder.fill = fill

if __name__ == "__main__":
    pcbgen.main(sys.argv[1])
