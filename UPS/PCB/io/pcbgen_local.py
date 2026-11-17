"""
(Copied from UPS/PCB/pwr/pcbgen_local.py, only the library name changed.)
IO-local extensions of UPS/PCB/tools/pcbgen.py (the shared tool is not edited).

    /usr/bin/python3 UPS/PCB/io/pcbgen_local.py UPS/PCB/io/io_layout.py [--no-route]

Adds to the shared flow:
  1. footprints from project libraries (io:XFCN_T44007_M4, io:USB_A_Stacked_LianXin_XDUF-0426-081 in io/io.pretty);
  2. high-current pours: ZONES_AFTER entries may give a list of rectangles (one zone polygon each) and connect
     pads SOLID (no thermal spokes) when POWER_ZONES_SOLID is set;
  3. stitching vias: STITCH = [(net, (x0, y0, x1, y1), pitch)] drops a via grid into each rectangle, skipping any
     spot that would come closer than VIA_CLEAR to a pad, track or via of another net (checked against the routed
     board), so the F.Cu / In2 / B.Cu pours of a power net are tied together;
  4. after-route pours on In2.Cu (signal layer during routing) are allowed like any other layer;
  5. (IO) TRACK_KEEPOUTS: per-layer track keep-out rule areas under those In2 pours while routing;
  6. (IO) PREROUTE = [(net, layer, width, [(x, y), ...])]: locked tracks drawn before routing (USB-C D+/D- ties).
  7. (IO) POWER_TRACKS = [(net, [layers], width, [(x, y) | "REF.PAD", ...])] and POWER_VIAS = [(net, (x, y)[, (d, drill)])]:
     the DC board's format (dc/pcbgen_local.py), used for the port-1 TPS55288 fan-out copied from DC's AUX1.
The flow itself is tools/pcbgen.main (routing rounds, plane keep-outs, outputs); this file only patches Builder.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import pcbnew  # noqa: E402
import pcbgen  # noqa: E402
from pcbgen import MM, V  # noqa: E402

LOCAL_LIBS = {"io": HERE / "io.pretty"}
_orig_load = pcbgen.Builder.load_fp


def load_fp(self, ref, comp):
    lib = comp["fp"].split(":", 1)[0]
    if lib in LOCAL_LIBS:
        old = pcbgen.FP_DIR
        try:
            pcbgen.FP_DIR = LOCAL_LIBS[lib].parent
            comp = dict(comp, fp=f"{LOCAL_LIBS[lib].stem}:{comp['fp'].split(':', 1)[1]}")
            return _orig_load(self, ref, comp)
        finally:
            pcbgen.FP_DIR = old
    return _orig_load(self, ref, comp)


pcbgen.Builder.load_fp = load_fp
_orig_zones = pcbgen.Builder.zones


def zones(self, key="ZONES"):
    """IO: with the routing-time zones also add TRACK_KEEPOUTS = [(layer, (x0, y0, x1, y1))]: rule areas that keep
    tracks (not vias) off a layer, so the power pours poured there after routing stay in one piece."""
    _orig_zones(self, key)
    if key != "ZONES":
        return
    for (layer, r) in getattr(self.L, "TRACK_KEEPOUTS", []):
        k = pcbnew.ZONE(self.board)
        k.SetLayer(self.board.GetLayerID(layer))
        k.SetIsRuleArea(True)
        k.SetDoNotAllowTracks(True)
        k.SetDoNotAllowVias(False)
        k.SetDoNotAllowPads(False)
        k.SetDoNotAllowFootprints(False)
        k.SetDoNotAllowCopperPour(False)
        k.SetZoneName("POUR_KEEPOUT")
        o = k.Outline()
        o.NewOutline()
        for (x, y) in ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])):
            o.Append(MM(x), MM(y))
        self.board.Add(k)


pcbgen.Builder.zones = zones


def _patch_auto_place():
    """Per-side keep-outs: KEEPOUT_F / KEEPOUT_B (rectangles) in addition to KEEPOUT (both sides)."""
    import inspect
    import textwrap
    src = textwrap.dedent(inspect.getsource(pcbgen.Builder.auto_place))
    src = src.replace("for o in boxes[side] + keep:",
                      "for o in boxes[side] + keep + list(getattr(self.L, 'KEEPOUT_' + side, [])):")
    ns = {}
    exec(compile(src, "pcbgen_auto_place_patched", "exec"), pcbgen.__dict__, ns)
    pcbgen.Builder.auto_place = ns["auto_place"]


_patch_auto_place()


def zones_after(self):
    """Like Builder.zones('ZONES_AFTER') but each spec's 3rd item may be a rectangle or a list of rectangles,
    and power zones (priority > 0) connect pads solidly."""
    W, H = self.L.W, self.L.H
    solid = getattr(self.L, "POWER_ZONES_SOLID", True)
    for spec in getattr(self.L, "ZONES_AFTER", []):
        net, layer = spec[:2]
        rects = spec[2] if len(spec) > 2 and spec[2] else [(0.3, 0.3, W - 0.3, H - 0.3)]
        if isinstance(rects[0], (int, float)):
            rects = [rects]
        prio = spec[3] if len(spec) > 3 else 0
        poly = pcbnew.SHAPE_POLY_SET()           # IO change: one zone per spec, the union of its rectangles
        for rect in rects:
            r_ = pcbnew.SHAPE_POLY_SET()
            r_.NewOutline()
            for (x, y) in ((rect[0], rect[1]), (rect[2], rect[1]), (rect[2], rect[3]), (rect[0], rect[3])):
                r_.Append(MM(x), MM(y))
            poly.BooleanAdd(r_)
        poly.Simplify()
        for k in range(poly.OutlineCount()):
            z = pcbnew.ZONE(self.board)
            z.SetLayer(self.board.GetLayerID(layer))
            z.SetNet(self.board.FindNet(net))
            z.SetMinThickness(MM(0.2))
            z.SetLocalClearance(MM(0.3 if prio else 0.25))
            if (prio and solid) or (net == "GND" and getattr(self.L, "GND_SOLID", False)):
                z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
            else:
                z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
                z.SetThermalReliefGap(MM(0.3))
                z.SetThermalReliefSpokeWidth(MM(0.4))
            z.SetAssignedPriority(prio)
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)   # no floating copper islands
            chain = poly.Outline(k)
            o = z.Outline()
            o.NewOutline()
            for i_ in range(chain.PointCount()):
                pt = chain.CPoint(i_)
                o.Append(pt.x, pt.y)
            self.board.Add(z)


def stitch(self):
    """Drop via grids into power rectangles, keeping VIA_CLEAR from every other-net copper item."""
    clr = getattr(self.L, "VIA_CLEAR", 0.35)
    vd, dr = getattr(self.L, "STITCH_VIA", (0.8, 0.4))
    items = []                                   # (netname, bbox in mm) of copper that a via must avoid
    for fp in self.board.GetFootprints():
        for pad in fp.Pads():
            b = pad.GetBoundingBox()
            items.append((pad.GetNetname(), pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()),
                          pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom()),
                          pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)))
    for t in self.board.GetTracks():
        b = t.GetBoundingBox()
        items.append((t.GetNetname(), pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()),
                      pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom()), isinstance(t, pcbnew.PCB_VIA)))
    holes = [(x, y) for (x, y) in getattr(self.L, "HOLES", [])]
    count = 0
    placed = []
    for (net, rect, pitch) in getattr(self.L, "STITCH", []):
        ni = self.board.FindNet(net)
        x = rect[0]
        while x <= rect[2] + 1e-6:
            y = rect[1]
            while y <= rect[3] + 1e-6:
                r = vd / 2 + clr
                ok = True
                for (n2, x0, y0, x1, y1, through) in items:
                    if n2 == net and not through:
                        continue                # same-net SMD pad: a via in it is fine (via-in-pad avoided below)
                    if x0 - r < x < x1 + r and y0 - r < y < y1 + r:
                        if n2 == net and through:
                            ok = False          # don't stack on a same-net hole/via
                        elif n2 != net:
                            ok = False
                        if not ok:
                            break
                if ok:
                    for (px, py) in placed:
                        if (px - x) ** 2 + (py - y) ** 2 < (vd + 0.3) ** 2:
                            ok = False
                            break
                if ok:
                    v = pcbnew.PCB_VIA(self.board)
                    v.SetPosition(V(x, y))
                    v.SetWidth(MM(vd))
                    v.SetDrill(MM(dr))
                    v.SetNet(ni)
                    self.board.Add(v)
                    self.stitched = getattr(self, "stitched", []) + [v]
                    placed.append((x, y))
                    count += 1
                y += pitch
            x += pitch
    print(f"stitching vias: {count}", flush=True)


_orig_zones2 = pcbgen.Builder.zones


def zones_hook(self, key="ZONES"):
    """ZONES_AFTER goes through the IO version (unions, solid power pads) preceded by the stitching vias."""
    if key == "ZONES_AFTER":
        print("step: stitch + pours", flush=True)
        stitch(self)
        zones_after(self)
        return
    _orig_zones2(self, key)
    for (net, layer, width, pts) in getattr(self.L, "PREROUTE", []):     # locked hand-drawn tracks
        for (a, b) in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.board)
            t.SetStart(V(*a))
            t.SetEnd(V(*b))
            t.SetWidth(MM(width))
            t.SetLayer(self.board.GetLayerID(layer))
            t.SetNet(self.board.FindNet(net))
            t.SetLocked(True)
            self.board.Add(t)
    for (net, lyrs, width, pts) in getattr(self.L, "POWER_TRACKS", []):   # DC-style power copper (pad refs)
        xy = [_pad_xy(self.board, q) if isinstance(q, str) else q for q in pts]
        for lyr in lyrs:
            for (a, b) in zip(xy, xy[1:]):
                t = pcbnew.PCB_TRACK(self.board)
                t.SetStart(V(*a))
                t.SetEnd(V(*b))
                t.SetWidth(MM(width))
                t.SetLayer(self.board.GetLayerID(lyr))
                t.SetNet(self.board.FindNet(net))
                t.SetLocked(True)
                self.board.Add(t)
    for (net, (x, y), *opt) in getattr(self.L, "POWER_VIAS", []):
        d_, dr = opt[0] if opt else (0.8, 0.4)
        v = pcbnew.PCB_VIA(self.board)
        v.SetPosition(V(x, y))
        v.SetWidth(MM(d_))
        v.SetDrill(MM(dr))
        v.SetNet(self.board.FindNet(net))
        v.SetLocked(True)
        self.board.Add(v)
    for (net, x, y, *size) in getattr(self.L, "PREVIAS", []):             # locked vias for those tracks
        v = pcbnew.PCB_VIA(self.board)
        v.SetPosition(V(x, y))
        v.SetWidth(MM(size[0] if size else 0.6))
        v.SetDrill(MM(size[1] if size else 0.3))
        v.SetNet(self.board.FindNet(net))
        v.SetLocked(True)
        self.board.Add(v)


def _pad_xy(board, spec):
    ref, num = spec.split(".")
    pads = [q for q in board.FindFootprintByReference(ref).Pads() if q.GetNumber() == num]
    if not pads:
        raise SystemExit(f"POWER_TRACKS: {spec} not found")
    pos = pads[0].GetPosition()
    return pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)


pcbgen.Builder.zones = zones_hook
_orig_fill = pcbgen.Builder.fill


def fill(self):
    """After the final fill, drop stitching vias that ended up in no filled copper of their net (the routed tracks
    cut the pour there), then fill again."""
    _orig_fill(self)
    vias = getattr(self, "stitched", [])
    if not vias:
        return
    dead = []
    for v in vias:
        hit = False
        for z in self.board.Zones():
            if z.GetIsRuleArea() or z.GetNetCode() != v.GetNetCode():
                continue
            for lid in z.GetLayerSet().Seq():
                if z.HitTestFilledArea(lid, v.GetPosition()):
                    hit = True
                    break
            if hit:
                break
        if not hit:
            dead.append(v)
    for v in dead:
        self.board.Remove(v)
    self.stitched = []
    print(f"stitching vias removed (no pour around them): {len(dead)}", flush=True)
    _orig_fill(self)


pcbgen.Builder.fill = fill

if __name__ == "__main__":
    pcbgen.main(sys.argv[1])                         # the shared flow (routing rounds, plane keep-outs, outputs)
