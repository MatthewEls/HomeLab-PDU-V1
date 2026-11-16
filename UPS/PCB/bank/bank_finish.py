"""
Finish the connections Freerouting leaves open (usually 1-3 on BANK) with a small grid router on In2.

For every unconnected pair that KiCad DRC reports (two items of the same net in different copper islands):
  1. start/end anchor: a THT pad or via can be entered on In2 directly; an SMD pad or a track end on F.Cu/B.Cu
     gets a short stub on its own layer to the nearest spot where a via fits (clear on F, In2 and B);
  2. an 8-connected A* search on a 0.1 mm grid of In2 joins the two anchors, keeping clearance + half the track
     width from every other-net track, via, THT pad and the board edge;
  3. the stubs, vias (0.6/0.3 mm) and In2 path are added; DRC runs again, up to three passes.
In1 is the GND plane (no tracks), so In2 is the free signal layer; only same-net copper may be touched.
"""
import heapq
import json
import math
import subprocess

import numpy as np
import pcbnew

RES = 0.1                 # grid (mm)
CLR = 0.2                 # clearance used for the finishing tracks (>= every class clearance on the signal nets)
TW = 0.2                  # track width
VIA, DRILL = 0.6, 0.3
SKIP = {"GND"}            # plane net: connected by the zones


def _mm(v):
    return pcbnew.ToMM(v)


def _drc_pairs(board, base):
    tmp = base.with_name(base.name + "-fin.kicad_pcb")
    out = base.with_name(base.name + "-fin.json")
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())      # fresh fills, or new tracks clash with stale pours
    board.Save(str(tmp))
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-error", "-o", str(out), str(tmp)],
                   capture_output=True)
    data = json.loads(out.read_text()) if out.exists() else {}
    for f in (tmp, out, tmp.with_suffix(".kicad_prl"), tmp.with_suffix(".kicad_pro")):
        f.unlink(missing_ok=True)
    _drc_pairs.violations = [v for v in data.get("violations", [])
                             if v.get("type") in ("clearance", "shorting_items", "tracks_crossing")]
    pairs = []
    for u in data.get("unconnected_items", []):
        items = u.get("items", [])
        if len(items) == 2:
            pairs.append((items[0]["uuid"], items[1]["uuid"]))
    return pairs


def _by_uuid(board):
    idx = {}
    for t in board.GetTracks():
        idx[t.m_Uuid.AsString()] = t
    for fp in board.GetFootprints():
        for p in fp.Pads():
            idx[p.m_Uuid.AsString()] = p
    return idx


class Grid:
    def __init__(self, board, W, H, net, edge):
        self.nx, self.ny = int(W / RES) + 1, int(H / RES) + 1
        self.W, self.H = W, H
        self.board = board
        self.lid = {n: board.GetLayerID(n) for n in ("F.Cu", "In2.Cu", "B.Cu")}
        # obstacles per layer: list of ("seg", x0, y0, x1, y1, r) or ("rect", x0, y0, x1, y1)
        obs = {n: [] for n in self.lid}
        for t in board.GetTracks():
            if t.GetNetname() == net:
                continue
            if t.Type() == pcbnew.PCB_VIA_T:
                x, y, r = _mm(t.GetPosition().x), _mm(t.GetPosition().y), _mm(t.GetWidth(pcbnew.F_Cu)) / 2
                for n in obs:
                    obs[n].append(("seg", x, y, x, y, r))
            else:
                n = board.GetLayerName(t.GetLayer())
                if n in obs:
                    obs[n].append(("seg", _mm(t.GetStart().x), _mm(t.GetStart().y), _mm(t.GetEnd().x),
                                   _mm(t.GetEnd().y), _mm(t.GetWidth()) / 2))
        for fp in board.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname() == net and net:
                    continue
                bb = p.GetBoundingBox()
                r = ("rect", _mm(bb.GetLeft()), _mm(bb.GetTop()), _mm(bb.GetRight()), _mm(bb.GetBottom()))
                for n, lid in self.lid.items():
                    if p.IsOnLayer(lid) or p.HasHole():
                        obs[n].append(r)
        self.track_ok = {n: self._raster(o, CLR + TW / 2, edge + TW / 2) for n, o in obs.items()}
        self.via_ok = {n: self._raster(o, CLR + VIA / 2, edge + VIA / 2) for n, o in obs.items()}

    def _raster(self, obs, infl, edge):
        free = np.ones((self.ny, self.nx), dtype=bool)
        e = int(math.ceil(edge / RES))
        free[:e, :] = free[-e:, :] = False
        free[:, :e] = free[:, -e:] = False
        gx = np.arange(self.nx) * RES
        gy = np.arange(self.ny) * RES
        for o in obs:
            if o[0] == "rect":
                _, x0, y0, x1, y1 = o
                i0, i1 = max(0, int((x0 - infl) / RES)), min(self.nx, int(math.ceil((x1 + infl) / RES)) + 1)
                j0, j1 = max(0, int((y0 - infl) / RES)), min(self.ny, int(math.ceil((y1 + infl) / RES)) + 1)
                free[j0:j1, i0:i1] = False
            else:
                _, x0, y0, x1, y1, r = o
                R = r + infl
                i0, i1 = max(0, int((min(x0, x1) - R) / RES)), min(self.nx, int(math.ceil((max(x0, x1) + R) / RES)) + 1)
                j0, j1 = max(0, int((min(y0, y1) - R) / RES)), min(self.ny, int(math.ceil((max(y0, y1) + R) / RES)) + 1)
                if i0 >= i1 or j0 >= j1:
                    continue
                X, Y = np.meshgrid(gx[i0:i1], gy[j0:j1])
                dx, dy = x1 - x0, y1 - y0
                L2 = dx * dx + dy * dy
                u = np.zeros_like(X) if L2 == 0 else np.clip(((X - x0) * dx + (Y - y0) * dy) / L2, 0, 1)
                d = np.hypot(x0 + u * dx - X, y0 + u * dy - Y)
                free[j0:j1, i0:i1] &= d >= R
        return free

    def cell(self, x, y):
        return int(round(y / RES)), int(round(x / RES))

    def via_free(self, x, y):
        j, i = self.cell(x, y)
        if not (0 <= j < self.ny and 0 <= i < self.nx):
            return False
        return all(self.via_ok[n][j, i] for n in self.via_ok)

    def seg_free(self, layer, a, b):
        n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / (RES / 2)))
        m = self.track_ok[layer]
        for k in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
            j, i = self.cell(x, y)
            if not (0 <= j < self.ny and 0 <= i < self.nx) or not m[j, i]:
                return False
        return True

    def astar(self, a, b, layer="In2.Cu"):
        m = self.track_ok[layer].copy()
        sa, sb = self.cell(*a), self.cell(*b)
        for (j, i) in (sa, sb):              # anchors sit in own-net copper / vias: open a small disc
            m[max(0, j - 3):j + 4, max(0, i - 3):i + 4] = True
        nb = [(-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 1), (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414)]
        h = lambda c: math.hypot(c[0] - sb[0], c[1] - sb[1])
        openq = [(h(sa), 0.0, sa, None)]
        came, cost = {}, {sa: 0.0}
        while openq:
            f, g, c, par = heapq.heappop(openq)
            if c in came:
                continue
            came[c] = par
            if c == sb:
                path = [c]
                while came[path[-1]] is not None:
                    path.append(came[path[-1]])
                return [(i * RES, j * RES) for (j, i) in reversed(path)]
            for dj, di, w in nb:
                q = (c[0] + dj, c[1] + di)
                if not (0 <= q[0] < self.ny and 0 <= q[1] < self.nx) or not m[q]:
                    continue
                ng = g + w + (0.2 if par and (c[0] - par[0], c[1] - par[1]) != (dj, di) else 0)   # few bends
                if ng < cost.get(q, 1e18):
                    cost[q] = ng
                    heapq.heappush(openq, (ng + h(q), ng, q, c))
        return None


LAYERS = ("F.Cu", "In2.Cu", "B.Cu")


def _terminals(board, item):
    """[(layer index, x, y)] where a finishing route may start/end on this item."""
    if item.Type() == pcbnew.PCB_VIA_T or (item.Type() == pcbnew.PCB_PAD_T and item.HasHole()):
        p = item.GetPosition()
        return [(k, _mm(p.x), _mm(p.y)) for k in range(3)]
    if item.Type() == pcbnew.PCB_PAD_T:
        p = item.GetPosition()
        return [(0 if item.IsOnLayer(pcbnew.F_Cu) else 2, _mm(p.x), _mm(p.y))]
    n = board.GetLayerName(item.GetLayer())
    if n not in LAYERS:
        return []
    k = LAYERS.index(n)
    return [(k, _mm(item.GetStart().x), _mm(item.GetStart().y)), (k, _mm(item.GetEnd().x), _mm(item.GetEnd().y))]


def astar3(g, starts, goals, margin=12.0, via_cost=8.0):
    """3-layer A* (F, In2, B) on the grid, via moves where a via fits; returns [(layer, x, y)] or None."""
    xs = [t[1] for t in starts + goals]
    ys = [t[2] for t in starts + goals]
    i_lo, i_hi = max(0, int((min(xs) - margin) / RES)), min(g.nx - 1, int((max(xs) + margin) / RES))
    j_lo, j_hi = max(0, int((min(ys) - margin) / RES)), min(g.ny - 1, int((max(ys) + margin) / RES))
    tm = [g.track_ok[n].copy() for n in LAYERS]
    vm = g.via_ok[LAYERS[0]] & g.via_ok[LAYERS[1]] & g.via_ok[LAYERS[2]]
    for (k, x, y) in starts + goals:          # terminals sit in own-net copper: open a small disc there
        j, i = g.cell(x, y)
        tm[k][max(0, j - 2):j + 3, max(0, i - 2):i + 3] = True
    goal = {(k,) + g.cell(x, y) for (k, x, y) in goals}
    gx = [g.cell(x, y) for (_, x, y) in goals]
    h = lambda j, i: min(math.hypot(j - a, i - b) for (a, b) in gx)
    nb = [(-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 1), (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414)]
    openq, came, cost = [], {}, {}
    for (k, x, y) in starts:
        c = (k,) + g.cell(x, y)
        cost[c] = 0.0
        heapq.heappush(openq, (h(c[1], c[2]), 0.0, c, None))
    while openq:
        f, gc, c, par = heapq.heappop(openq)
        if c in came:
            continue
        came[c] = par
        if c in goal:
            path = [c]
            while came[path[-1]] is not None:
                path.append(came[path[-1]])
            return [(k, i * RES, j * RES) for (k, j, i) in reversed(path)]
        k, j, i = c
        steps = []
        for dj, di, w in nb:
            q = (k, j + dj, i + di)
            if j_lo <= q[1] <= j_hi and i_lo <= q[2] <= i_hi and tm[k][q[1], q[2]]:
                bend = 0.2 if par and par[0] == k and (j - par[1], i - par[2]) != (dj, di) else 0.0
                steps.append((q, w + bend + (0.3 if k != 1 else 0.0)))     # prefer In2 for long runs
        if vm[j, i]:
            for k2 in range(3):
                if k2 != k and tm[k2][j, i]:
                    steps.append(((k2, j, i), via_cost))
        for q, w in steps:
            ng = gc + w
            if ng < cost.get(q, 1e18):
                cost[q] = ng
                heapq.heappush(openq, (ng + h(q[1], q[2]), ng, q, c))
    return None


def _emit3(board, net, path):
    ni = board.FindNet(net)
    run = [path[0]]
    for p in path[1:]:
        if p[0] != run[-1][0]:                 # layer change: finish the run, drop a via
            pts = _simplify([(x, y) for (_, x, y) in run])
            for a, b in zip(pts, pts[1:]):
                _add_track(board, ni, LAYERS[run[-1][0]], a, b)
            _add_via(board, ni, p[1], p[2])
            run = [p]
        else:
            run.append(p)
    pts = _simplify([(x, y) for (_, x, y) in run])
    for a, b in zip(pts, pts[1:]):
        _add_track(board, ni, LAYERS[run[-1][0]], a, b)


def _simplify(pts):
    out = [pts[0]]
    for k in range(1, len(pts) - 1):
        a, b, c = out[-1], pts[k], pts[k + 1]
        if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-9:
            out.append(b)
    out.append(pts[-1])
    return out


def _anchor(board, g, item):
    """-> (x, y, stub_layer or None): a point on In2 reachable from the item, plus a stub on its layer if needed."""
    if item.Type() == pcbnew.PCB_VIA_T or (item.Type() == pcbnew.PCB_PAD_T and item.HasHole()):
        p = item.GetPosition()
        return [(_mm(p.x), _mm(p.y), None, None)]
    if item.Type() == pcbnew.PCB_PAD_T:
        p = item.GetPosition()
        pts = [(_mm(p.x), _mm(p.y))]
        layer = "F.Cu" if item.IsOnLayer(pcbnew.F_Cu) else "B.Cu"
    else:
        pts = [(_mm(item.GetStart().x), _mm(item.GetStart().y)), (_mm(item.GetEnd().x), _mm(item.GetEnd().y))]
        layer = board.GetLayerName(item.GetLayer())
        if layer == "In2.Cu":
            return [(x, y, None, None) for (x, y) in pts]
    cands = []
    for (x0, y0) in pts:
        r0 = 0.6 if item.Type() == pcbnew.PCB_PAD_T else 0.0     # no via inside an SMD pad
        for r in np.arange(r0, 3.1, 0.1):
            for k in range(max(1, int(2 * math.pi * r / 0.1))):
                a = 2 * math.pi * k / max(1, int(2 * math.pi * r / 0.1))
                x, y = x0 + r * math.cos(a), y0 + r * math.sin(a)
                if g.via_free(x, y) and (r == 0 or g.seg_free(layer, (x0, y0), (x, y))):
                    cands.append((r, x, y, layer, (x0, y0)))
            if cands:
                break
    cands.sort()
    return [(x, y, lyr, src) for (_, x, y, lyr, src) in cands[:6]]


def _add_track(board, net, layer, a, b):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(float(a[0])), pcbnew.FromMM(float(a[1]))))
    t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(float(b[0])), pcbnew.FromMM(float(b[1]))))
    t.SetWidth(pcbnew.FromMM(TW))
    t.SetLayer(board.GetLayerID(layer))
    t.SetNet(net)
    board.Add(t)


def _add_via(board, net, x, y):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(float(x)), pcbnew.FromMM(float(y))))
    v.SetWidth(pcbnew.FromMM(VIA))
    v.SetDrill(pcbnew.FromMM(DRILL))
    v.SetNet(net)
    board.Add(v)


TIERS = [(0.2, 0.2, 0.6, 0.3), (0.15, 0.15, 0.45, 0.2)]   # (clearance, track, via, drill): normal, then fine


def finish(board, base, W, H, edge=0.8, passes=3):
    global CLR, TW, VIA, DRILL
    left = None
    for tier in TIERS:
        CLR, TW, VIA, DRILL = tier
        left = _finish(board, base, W, H, edge, passes)
        if not left:
            return 0
    return left


def _clean_violations(board):
    """Delete the router's own clearance/short offenders (Freerouting 1.9 leaves tiny overlapping stubs);
    the pieces of the net they leave open are then reconnected by the finisher. Plane-net (GND) and
    locked (pre-drawn power) items are kept: the other net's segment is removed instead."""
    idx = _by_uuid(board)
    kill = set()
    for v in getattr(_drc_pairs, "violations", []):
        items = [idx.get(it["uuid"]) for it in v.get("items", [])]
        items = [it for it in items if it is not None and it.Type() in (pcbnew.PCB_TRACE_T, pcbnew.PCB_VIA_T,
                                                                          pcbnew.PCB_ARC_T)]
        for it in items:
            if not it.IsLocked() and it.GetNetname() not in SKIP:
                kill.add(it.m_Uuid.AsString())
    for u in kill:
        board.Delete(idx[u])
    return len(kill)


def _finish(board, base, W, H, edge=0.8, passes=3):
    for ps in range(passes):
        pairs = _drc_pairs(board, base)
        if _drc_pairs.violations:
            n = _clean_violations(board)
            print(f"finish: removed {n} router segments with clearance/short errors", flush=True)
            if n:
                pairs = _drc_pairs(board, base)
        idx = _by_uuid(board)
        todo = [(idx.get(a), idx.get(b)) for a, b in pairs]
        todo = [(a, b) for a, b in todo if a is not None and b is not None and a.GetNetname() not in SKIP]
        if not todo:
            print(f"finish: nothing left (pass {ps + 1})", flush=True)
            return 0
        done = 0
        for (ia, ib) in todo:
            net = ia.GetNetname()
            g = Grid(board, W, H, net, edge)
            ok = False
            for (xa, ya, la, sa) in _anchor(board, g, ia):
                for (xb, yb, lb, sb) in _anchor(board, g, ib):
                    path = g.astar((xa, ya), (xb, yb))
                    if not path:
                        continue
                    ni = board.FindNet(net)
                    path = _simplify([(xa, ya)] + path[1:-1] + [(xb, yb)])
                    for a, b in zip(path, path[1:]):
                        _add_track(board, ni, "In2.Cu", a, b)
                    for (x, y, lyr, src) in ((xa, ya, la, sa), (xb, yb, lb, sb)):
                        if lyr is not None:
                            _add_via(board, ni, x, y)
                            if src and math.hypot(src[0] - x, src[1] - y) > 1e-6:
                                _add_track(board, ni, lyr, src, (x, y))
                    print(f"finish: {net}: {len(path) - 1} In2 segments", flush=True)
                    ok = True
                    break
                if ok:
                    break
            if not ok:                         # fall back to the 3-layer search (F / In2 / B with vias)
                path = astar3(g, _terminals(board, ia), _terminals(board, ib))
                if path:
                    _emit3(board, net, path)
                    print(f"finish: {net}: 3-layer path, {len(path)} cells", flush=True)
                    ok = True
            if ok:
                done += 1
            else:
                print(f"finish: {net}: no path found", flush=True)
        if not done:
            return len(todo)
    return len(_drc_pairs(board, base))
