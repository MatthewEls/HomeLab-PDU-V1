"""
PWR-local extensions of UPS/PCB/tools/pcbgen.py (the shared tool is not edited).

    /usr/bin/python3 UPS/PCB/pwr/pcbgen_local.py UPS/PCB/pwr/pwr_layout.py [--no-route]   (runs tools/pcbgen.py main with hooks)

Adds to the shared flow:
  1. footprints from project libraries (pwr:XFCN_T44007_M4 lives in pwr/pwr.pretty);
  2. high-current pours: ZONES_AFTER entries may give a list of rectangles (one zone polygon each) and connect
     pads SOLID (no thermal spokes) when POWER_ZONES_SOLID is set;
  3. stitching vias: STITCH = [(net, (x0, y0, x1, y1), pitch)] drops a via grid into each rectangle, skipping any
     spot that would come closer than VIA_CLEAR to a pad, track or via of another net (checked against the routed
     board), so the F.Cu / In2 / B.Cu pours of a power net are tied together;
  4. after-route pours on In2.Cu (signal layer during routing) are allowed like any other layer.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import pcbnew  # noqa: E402
import pcbgen  # noqa: E402
from pcbgen import MM, V  # noqa: E402

LOCAL_LIBS = {"pwr": HERE / "pwr.pretty"}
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
    """Like Builder.zones('ZONES_AFTER') but each spec's 3rd item may be a rectangle or a list of rectangles;
    the rectangles of one spec are merged into one zone outline. Power zones (priority > 0) connect pads solidly."""
    W, H = self.L.W, self.L.H
    solid = getattr(self.L, "POWER_ZONES_SOLID", True)
    for spec in getattr(self.L, "ZONES_AFTER", []):
        net, layer = spec[:2]
        rects = spec[2] if len(spec) > 2 and spec[2] else [(0.3, 0.3, W - 0.3, H - 0.3)]
        if isinstance(rects[0], (int, float)):
            rects = [rects]
        prio = spec[3] if len(spec) > 3 else 0
        poly = pcbnew.SHAPE_POLY_SET()
        for rect in rects:
            r = pcbnew.SHAPE_POLY_SET()
            r.NewOutline()
            for (x, y) in ((rect[0], rect[1]), (rect[2], rect[1]), (rect[2], rect[3]), (rect[0], rect[3])):
                r.Append(MM(x), MM(y))
            poly.BooleanAdd(r)
        poly.Simplify()
        z = pcbnew.ZONE(self.board)
        z.SetLayer(self.board.GetLayerID(layer))
        z.SetNet(self.board.FindNet(net))
        z.SetMinThickness(MM(0.2))
        z.SetLocalClearance(MM(0.3 if prio else 0.25))
        if prio and solid:
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        else:   # GND pours: SMD pads solid (thermal pads, FET sources), through-hole pads with thermals
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
            z.SetThermalReliefGap(MM(0.3))
            z.SetThermalReliefSpokeWidth(MM(0.5))
        z.SetAssignedPriority(prio)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)   # no floating copper
        o = z.Outline()                         # copy into the zone's own outline (SetOutline keeps a pointer
        for i in range(poly.OutlineCount()):    # to the Python-owned set -> crash after GC)
            o.NewOutline()
            ch = poly.COutline(i)
            for k in range(ch.PointCount()):
                pt = ch.CPoint(k)
                o.Append(pt.x, pt.y)
        self.board.Add(z)


def edge_keepout(self, w=0.6):
    """Rule areas (no tracks, no vias) along the board edge so the router keeps the 0.3 mm edge clearance."""
    W, H = self.L.W, self.L.H
    for (x0, y0, x1, y1) in ((0, 0, W, w), (0, H - w, W, H), (0, 0, w, H), (W - w, 0, W, H)):
        z = pcbnew.ZONE(self.board)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetDoNotAllowCopperPour(False)
        ls = pcbnew.LSET()
        for ln in ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"):
            ls.AddLayer(self.board.GetLayerID(ln))
        z.SetLayerSet(ls)
        o = z.Outline()
        o.NewOutline()
        for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            o.Append(MM(x), MM(y))
        self.board.Add(z)


def solid_pads(self):
    """Pads that must join the GND pours solidly (exposed thermal pads with via arrays, etc.)."""
    for ref_or_val in getattr(self.L, "SOLID_PADS", []):
        for fp in self.board.GetFootprints():
            if fp.GetReference() == ref_or_val or "=" + fp.GetValue() == ref_or_val:
                for pad in fp.Pads():
                    if pad.GetNetname() == "GND":
                        pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)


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
    avoid = getattr(self.L, "PWR_RECTS", {})
    for (net, rect, pitch) in getattr(self.L, "STITCH", []):
        ni = self.board.FindNet(net)
        edge = vd / 2 + 0.6                     # keep vias off the board edge
        x = max(rect[0] + vd / 2 + 0.3, edge)
        while x <= min(rect[2] - vd / 2 - 0.3, self.L.W - edge) + 1e-6:
            y = max(rect[1] + vd / 2 + 0.3, edge)
            while y <= min(rect[3] - vd / 2 - 0.3, self.L.H - edge) + 1e-6:
                ok = not any(n3 != net and any(q[0] <= x <= q[2] and q[1] <= y <= q[3] for q in rs)
                             for n3, rs in avoid.items())        # GND grid stays out of the power pours
                for (n2, x0, y0, x1, y1, through) in (items if ok else ()):
                    r = vd / 2 + (clr if n2 != net else 0.05)  # same net: no via-in-pad, may sit next to it
                    if x0 - r < x < x1 + r and y0 - r < y < y1 + r:
                        ok = False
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
                    self._stitched = getattr(self, "_stitched", []) + [v]
                    placed.append((x, y))
                    count += 1
                y += pitch
            x += pitch
    print(f"stitching vias: {count}", flush=True)


_orig_route = pcbgen.Builder.route


def route(self, base):
    """Later routing rounds only patch leftovers; if Freerouting hangs there (no .ses before ROUTE_TIMEOUT),
    keep the wiring from the earlier rounds instead of aborting the whole run."""
    self._round = getattr(self, "_round", 0) + 1
    try:
        _orig_route(self, base)
    except SystemExit as e:
        if self._round == 1:
            raise
        print(f"  round {self._round}: {e} - keeping the previous wiring", flush=True)


pcbgen.Builder.route = route
_orig_zones = pcbgen.Builder.zones


def prune_stitch(self):
    """Fill, then drop stitching vias that touch their net's copper on fewer than two layers (they would be
    dangling after other nets carved the pour), and fill again."""
    self.fill()
    zl = {}
    for z in self.board.Zones():
        if not z.GetIsRuleArea():
            zl.setdefault(z.GetNetname(), []).append(z)
    gone = 0
    for v in getattr(self, "_stitched", []):
        hits = sum(1 for z in zl.get(v.GetNetname(), []) if z.HitTestFilledArea(z.GetLayer(), v.GetPosition(), 0))
        if hits < 2:
            self.board.Remove(v)
            gone += 1
    print(f"stitching vias removed (not tied to two pour layers): {gone}", flush=True)
    self.fill()


def route_keepouts(self):
    """ROUTE_KEEPOUT = [(layer, (x0, y0, x1, y1))]: no tracks or vias there while routing, so signal wiring
    cannot cut a narrow power pour. Registered in self.keepouts, which tools/pcbgen.py drops before the pours."""
    for (layer, (x0, y0, x1, y1)) in getattr(self.L, "ROUTE_KEEPOUT", []):
        z = pcbnew.ZONE(self.board)
        z.SetIsRuleArea(True)
        z.SetZoneName("pwr_route_keepout")
        z.SetLayer(self.board.GetLayerID(layer))
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowCopperPour(False)
        z.SetDoNotAllowFootprints(False)
        o = z.Outline()
        o.NewOutline()
        for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            o.Append(MM(x), MM(y))
        self.board.Add(z)
        self.keepouts = getattr(self, "keepouts", []) + [z]


def zones(self, key="ZONES"):
    """Hook into tools/pcbgen.py main(): routing-time zones also get the edge keep-out; the after-route step
    sets solid GND pads, drops the stitching vias and pours the merged power rectangles."""
    if key == "ZONES":
        _orig_zones(self, key)                  # (the edge keep-out is now built into tools/pcbgen.py)
        route_keepouts(self)
    elif key == "ZONES_AFTER":
        for z in list(self.board.Zones()):      # routing-time spine keep-outs (they survive the board reload)
            if z.GetIsRuleArea() and z.GetZoneName() == "pwr_route_keepout":
                self.board.Remove(z)
        self.board.Save(str(Path(self.board.GetFileName()).with_name(self.L.NAME + "-routed.kicad_pcb")))
        solid_pads(self)
        stitch(self)
        zones_after(self)
        prune_stitch(self)
    else:
        _orig_zones(self, key)


pcbgen.Builder.zones = zones


if __name__ == "__main__":
    pcbgen.main(sys.argv[1])          # the shared flow (routing rounds, plane keep-outs, outputs) with the hooks above
