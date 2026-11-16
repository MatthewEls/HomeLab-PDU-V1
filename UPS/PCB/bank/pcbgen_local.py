"""
BANK wrapper around the shared UPS/PCB/tools/pcbgen.py (which stays untouched). Adds three things:

1. Project footprint libraries: footprints named "<lib>:<name>" whose <lib> is listed in this folder's
   fp-lib-table (here "pwr" -> ../pwr/pwr.pretty, the XFCN T44007 M4 terminal) are loaded from there.
2. Pre-route power copper: before the board goes to Freerouting, the 32 A path is drawn as wide, locked
   tracks (layout POWER_TRACKS) plus stitching vias (layout STITCH). Freerouting keeps existing locked
   wiring, so it routes the signals around the power path, and every power net is already complete.
3. Stitching via fields (STITCH): a grid of vias inside a rectangle, skipped wherever a via would come
   closer than the clearance to a pad, track or via of another net, or sit inside any pad.
After routing, the layout's ZONES_AFTER pours (priority > 0) cover the same areas on F.Cu / B.Cu / In2.

Run (system Python, has pcbnew):
    /usr/bin/python3 UPS/PCB/bank/pcbgen_local.py UPS/PCB/bank/bank_layout.py [--no-route]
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
    """(x, y), "REF.PAD" or "REF.PAD@dx,dy" (pad position plus an offset)."""
    if not isinstance(p, str):
        return p
    spec, _, off = p.partition("@")
    x, y = _pad(board, spec)
    if off:
        dx, dy = (float(v) for v in off.split(","))
        x, y = x + dx, y + dy
    return x, y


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
                    if t_.Type() == pcbnew.PCB_VIA_T:
                        d = math.hypot(pcbnew.ToMM(t_.GetPosition().x) - x, pcbnew.ToMM(t_.GetPosition().y) - y)
                        if d < r + pcbnew.ToMM(t_.GetWidth(pcbnew.F_Cu)) / 2 + clr:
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


# Freerouting 1.9 routes BANK in ~10 min, then its optimiser can run for another 30+ min. Stop the optimiser once
# a pass improves the score by less than ROUTE_OIT percent (Freerouting 1.9 "-oit").
_orig_run = pcbgen.subprocess.run


def _run(cmd, *a, **kw):
    if isinstance(cmd, list) and any(str(c).endswith("freerouting.jar") for c in cmd) and "-oit" not in cmd:
        cmd = list(cmd) + ["-oit", str(_ROUTE_OIT[0])]
    return _orig_run(cmd, *a, **kw)


_ROUTE_OIT = [2.0]
_REPAIR_OPEN = [False]     # also rip up nets left open (layout REPAIR_OPEN); off: it diverged on BANK
pcbgen.subprocess.run = _run


_orig_route = pcbgen.Builder.route


def _drc_offenders(board, base):
    """Run KiCad DRC on the routed (unfilled) board and return the unlocked tracks/vias that short or violate
    clearance with another net. Freerouting 1.9 occasionally leaves tiny overlapping stubs at fine-pitch pads."""
    import subprocess
    tmp = base.with_name(base.name + "-chk.kicad_pcb")
    rpt = base.with_name(base.name + "-chk.rpt")
    board.Save(str(tmp))
    subprocess.run(["kicad-cli", "pcb", "drc", "--severity-error", "-o", str(rpt), str(tmp)], capture_output=True)
    text = rpt.read_text() if rpt.exists() else ""
    for f in (tmp, rpt, tmp.with_suffix(".kicad_prl"), tmp.with_suffix(".kicad_pro")):
        f.unlink(missing_ok=True)
    bad = set()
    open_nets = set()
    for block in re.split(r"\n(?=\[)", text):
        if block.startswith("[unconnected_items]") and _REPAIR_OPEN[0]:
            open_nets |= {n for n in re.findall(r"(?:Pad \S+|Track|Via) \[([^\]]+)\]", block)
                          if n not in ("GND", "VSS", "BAT_F", "BUS_P", "DSG_P", "PACK_POS")}
            continue
        if not re.match(r"\[(shorting_items|clearance|tracks_crossing|hole_clearance)\]", block):
            continue
        for m in re.finditer(r"@\(([-\d.]+) mm, ([-\d.]+) mm\): (Track|Via) \[([^\]]+)\]", block):
            bad.add((round(float(m.group(1)), 3), round(float(m.group(2)), 3), m.group(4)))
    victims = []
    for t_ in board.GetTracks():
        if t_.IsLocked():
            continue
        p = t_.GetPosition() if t_.Type() == pcbnew.PCB_VIA_T else t_.GetStart()
        key = (round(pcbnew.ToMM(p.x), 3), round(pcbnew.ToMM(p.y), 3), t_.GetNetname())
        if key in bad or t_.GetNetname() in open_nets:
            victims.append(t_)
    return victims


def _route(self, base):
    _ROUTE_OIT[0] = getattr(self.L, "ROUTE_OIT", 2.0)
    _REPAIR_OPEN[0] = getattr(self.L, "REPAIR_OPEN", False)
    if not getattr(self, "_power_done", False):        # main() may call route() several rounds
        add_power_copper(self.board, self.L)
        self._power_done = True
    self.board.Save(str(base.with_suffix(".kicad_pcb")))
    _orig_route(self, base)
    for attempt in range(getattr(self.L, "REPAIR_TRIES", 3)):
        victims = _drc_offenders(self.board, base)
        if not victims:
            break
        nets = sorted({v.GetNetname() for v in victims})
        print(f"  repair {attempt + 1}: deleting {len(victims)} offending segments on {nets}", flush=True)
        # delete only the offending segments/vias (whole-net and neighbourhood rip-ups diverged on BANK);
        # the next router pass reconnects the gap with fresh wiring
        for t_ in victims:
            self.board.Delete(t_)              # Delete (not Remove): frees the item, keeps SWIG's tables sane
        base.with_suffix(".ses").unlink(missing_ok=True)
        _orig_route(self, base)


pcbgen.Builder.route = _route

_orig_fill = pcbgen.Builder.fill


def _fill(self):
    """Remove isolated copper islands (pieces of the GND pours trapped between power copper) before filling."""
    for z in self.board.Zones():
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    return _orig_fill(self)


pcbgen.Builder.fill = _fill



# ----------------------------------------------------------------------------- 4. auto-placement override
# Same algorithm as the shared pcbgen, but the "small parts may go on the back" rule is configurable:
# the layout sets SMALL_REFS (regex on the reference) and SMALL_AREA (mm^2).
from pcbgen import MM  # noqa: E402,F401
import re  # noqa: E402,F811


def auto_place(self, nets):
    """Copy of pcbgen.Builder.auto_place; small actives (SOT-23 etc.) may also go on the back (SMALL_REFS/SMALL_AREA)."""
    """Big parts first, then passives; each goes as close as possible to the pads it shares signal
    nets with. Small SMD passives may go on the back side (BACK_OK) when the front is full."""
    ignore = set(getattr(self.L, "IGNORE_NETS", [])) | {n for n in nets if n == "GND" or n.startswith("+") or n == "CGND"}
    placed = set(self.L.FIXED)
    boxes = {"F": [], "B": []}
    for r in placed:
        fp = self.fps[r]
        tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())
        for side in (("F", "B") if tht else (("B",) if fp.IsFlipped() else ("F",))):
            boxes[side].append(self.bbox(fp))
    keep = list(getattr(self.L, "KEEPOUT", []))
    W, H = self.L.W, self.L.H
    back_ok = getattr(self.L, "BACK_OK", False)
    ref_nets = {}
    for name, nodes in nets.items():
        if name in ignore:
            continue
        for (ref, _) in nodes:
            ref_nets.setdefault(ref, set()).add(name)
    hint = getattr(self.L, "NEAR", {})
    small = getattr(self.L, "SMALL_AREA", 12.0)
    passive = lambda r: (re.match(getattr(self.L, "SMALL_REFS", r"(R|C|FB|D)\d"), r)
                         and self.fps[r].GetArea() < MM(1) * MM(small))
    todo = [r for r in self.fps if r not in placed]

    def anchor(ref):
        if ref in hint:
            tgt = hint[ref]
            if isinstance(tgt, tuple):
                return tgt
            p = self.fps[tgt].GetPosition()
            return (pcbnew.ToMM(p.x), pcbnew.ToMM(p.y))
        pts = []
        for n in ref_nets.get(ref, ()):
            for (r2, pin) in nets[n]:
                if r2 in placed and r2 != ref:
                    for pad in self.fps[r2].Pads():
                        if pad.GetNumber() == pin:
                            q_ = pad.GetPosition()
                            pts.append((pcbnew.ToMM(q_.x), pcbnew.ToMM(q_.y)))
        if not pts:
            return None
        return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))

    def free(b, side):
        if b[0] < 0.4 or b[1] < 0.4 or b[2] > W - 0.4 or b[3] > H - 0.4:
            return False
        for o in boxes[side] + keep:
            if not (b[2] <= o[0] or b[0] >= o[2] or b[3] <= o[1] or b[1] >= o[3]):
                return False
        return True

    def search(fp, ax, ay, side):
        best = None
        for rot in (0, 90):
            fp.SetOrientationDegrees(rot)
            fp.SetPosition(V(0, 0))
            bx0, by0, bx1, by1 = self.bbox(fp)
            for ring in range(0, 300):
                r_ = ring * 0.5
                steps = max(8, int(2 * math.pi * r_ / 0.5))
                hit = None
                for k in range(steps):
                    a = 2 * math.pi * k / steps
                    x, y = ax + r_ * math.cos(a), ay + r_ * math.sin(a)
                    b = (bx0 + x, by0 + y, bx1 + x, by1 + y)
                    if free(b, side):
                        hit = (r_, x, y, rot, b)
                        break
                if hit:
                    if best is None or hit[0] < best[0]:
                        best = hit
                    break
        return best

    for phase in ("big", "passive"):
        group = [r for r in todo if (not passive(r)) == (phase == "big")]
        while group:
            scored = [(r, anchor(r)) for r in group]
            withpos = [(r, a) for (r, a) in scored if a]
            if withpos:
                ref, (ax, ay) = max(withpos, key=lambda ra: len([n for n in ref_nets.get(ra[0], ()) if any(r2 in placed for r2, _ in nets[n])]))
            else:
                ref, (ax, ay) = group[0], (W / 2, H / 2)
            fp = self.fps[ref]
            best, side = search(fp, ax, ay, "F"), "F"
            if (best is None or best[0] > getattr(self.L, "BACK_IF_FARTHER", 6.0)) and back_ok and passive(ref):
                fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
                bb = search(fp, ax, ay, "B")
                if bb is not None and (best is None or bb[0] < best[0]):
                    best, side = bb, "B"
                else:
                    fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            if best is None:
                raise SystemExit(f"auto-place: no room for {ref} - board too small or too crowded")
            _, x, y, rot, b = best
            fp.SetOrientationDegrees(rot)
            fp.SetPosition(V(round(x, 2), round(y, 2)))
            tht = any(p_.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p_ in fp.Pads())
            for sd in (("F", "B") if tht else (side,)):
                boxes[sd].append(b)
            placed.add(ref)
            group.remove(ref)
            todo.remove(ref)



pcbgen.Builder.auto_place = auto_place

# ----------------------------------------------------------------------------- 5. hand-finished connections
# FINAL_TRACKS in the layout: [(net, layer, width, [points...])] drawn after the last routing round, before the
# final pours. For the odd connection Freerouting leaves open (its result is deterministic for a given input).
_orig_zones2 = pcbgen.Builder.zones


def _zones_final(self, key="ZONES"):
    if key == "ZONES_AFTER" and "--no-route" not in sys.argv:
        if getattr(self.L, "FINISH", False):
            import bank_finish
            left = bank_finish.finish(self.board, self.folder / self.L.NAME, self.L.W, self.L.H,
                                      edge=getattr(self.L, "EDGE_KEEPOUT", 0.45))
            print(f"finish: {left} connections still open", flush=True)
        n = 0
        for (net, lyr, width, pts) in getattr(self.L, "FINAL_TRACKS", []):
            xy = [_pt(self.board, p) for p in pts]
            for a, b in zip(xy, xy[1:]):
                tr = pcbnew.PCB_TRACK(self.board)
                tr.SetStart(V(*a))
                tr.SetEnd(V(*b))
                tr.SetWidth(MM(width))
                tr.SetLayer(self.board.GetLayerID(lyr))
                tr.SetNet(self.board.FindNet(net))
                self.board.Add(tr)
                n += 1
        if n:
            print(f"final tracks: {n} segments added by hand", flush=True)
    return _orig_zones2(self, key)


pcbgen.Builder.zones = _zones_final

if __name__ == "__main__":
    if "--no-route" in sys.argv:          # still draw the power copper so the placement can be reviewed
        _orig_zones = pcbgen.Builder.zones

        def _zones(self, key="ZONES"):
            if key == "ZONES_AFTER":
                add_power_copper(self.board, self.L)
            return _orig_zones(self, key)
        pcbgen.Builder.zones = _zones
    pcbgen.main(sys.argv[1])
