"""
pcbgen - turn a kigen schematic into a routed KiCad 9 PCB and production files.

Run with the system Python (it has KiCad's pcbnew module):
    /usr/bin/python3 UPS/PCB/tools/pcbgen.py UPS/PCB/ctrl/ctrl_layout.py

The board's layout file (e.g. ctrl_layout.py) defines:
    NAME = "ctrl"; W, H = 90, 38                      # board size (mm), origin at the top-left corner
    LAYERS = 4
    FIXED = {"J1": (x, y, rot), ...}                  # parts placed by hand (connectors, big ICs, holes)
    KEEPOUT = [(x0, y0, x1, y1), ...]                 # areas auto-placement must avoid (e.g. antenna)
    ZONES = [("GND", "In1.Cu"), ("+3V3", "In2.Cu"), ("GND", "B.Cu"), ...]   # pours (whole board)
    NETCLASSES = {"Power": dict(width=0.8, clearance=0.2, nets=["+24V*", "+12V", "GND"]), ...}

Steps: netlist from the schematic (kicad-cli) -> footprints from the KiCad libraries -> fixed parts ->
auto-placement of the rest next to the parts they connect to -> outline, holes, zones, net classes ->
Freerouting (headless) -> zone fill -> DRC report -> Gerbers, drill, pick-and-place, BOM, STEP, renders.
"""
import fnmatch
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kigen import find, parse, uq  # noqa: E402

FP_DIR = Path(os.environ.get("KICAD9_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
JAVA = os.path.expanduser("~/.local/eda/py/jdk4py/java-runtime/bin/java")
FREEROUTING = os.path.expanduser("~/.local/eda/freerouting-2.1.0.jar")
MM = pcbnew.FromMM


def V(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


# ----------------------------------------------------------------------------- netlist
def read_netlist(sch, out):
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(out), str(sch)],
                   check=True, capture_output=True)
    t = parse(out.read_text())
    comps = {}
    for c in find(find(t, "components")[0], "comp"):
        ref = uq(find(c, "ref")[0][1])
        fp = uq(find(c, "footprint")[0][1]) if find(c, "footprint") else ""
        val = uq(find(c, "value")[0][1])
        fields = {}
        for f in find(find(c, "fields")[0], "field") if find(c, "fields") else []:
            fields[uq(find(f, "name")[0][1])] = uq(f[-1]) if isinstance(f[-1], str) else ""
        props = {uq(find(p, "name")[0][1]): uq(find(p, "value")[0][1]) for p in find(c, "property") if find(p, "value")}
        comps[ref] = dict(fp=fp, value=val, fields={**fields, **props})
    nets = {}
    for n in find(find(t, "nets")[0], "net"):
        name = uq(find(n, "name")[0][1])
        name = name[1:] if name.startswith("/") and name.count("/") == 1 else name     # root-sheet local labels
        nets[name] = [(uq(find(nd, "ref")[0][1]), uq(find(nd, "pin")[0][1])) for nd in find(n, "node")]
    return comps, nets


# ----------------------------------------------------------------------------- board
class Builder:
    def __init__(self, layout, folder):
        self.L, self.folder = layout, folder
        self.board = pcbnew.CreateEmptyBoard()
        self.board.SetCopperLayerCount(getattr(layout, "LAYERS", 4))
        self.fps = {}
        self.netinfo = {}

    def nets(self, nets):
        for name in nets:
            ni = pcbnew.NETINFO_ITEM(self.board, name)
            self.board.Add(ni)
            self.netinfo[name] = ni
        self.pad_net = {}
        for name, nodes in nets.items():
            for (ref, pin) in nodes:
                self.pad_net[(ref, pin)] = name

    def rules(self):
        ds = self.board.GetDesignSettings()
        ds.m_TrackMinWidth = MM(0.127)
        ds.m_MinClearance = MM(0.127)
        ds.m_ViasMinSize = MM(0.45)
        ds.m_MinThroughDrill = MM(0.2)        # JLC 4-layer: 0.2 mm (module thermal vias)
        ds.m_HoleToHoleMin = MM(0.25)
        ds.m_CopperEdgeClearance = MM(0.3)
        ns = ds.m_NetSettings
        dflt = ns.GetDefaultNetclass()
        dflt.SetTrackWidth(MM(0.2))
        dflt.SetClearance(MM(0.15))
        dflt.SetViaDiameter(MM(0.6))
        dflt.SetViaDrill(MM(0.3))
        for cname, spec in getattr(self.L, "NETCLASSES", {}).items():
            nc = pcbnew.NETCLASS(cname)
            nc.SetTrackWidth(MM(spec.get("width", 0.4)))
            nc.SetClearance(MM(spec.get("clearance", 0.2)))
            nc.SetViaDiameter(MM(spec.get("via", 0.8)))
            nc.SetViaDrill(MM(spec.get("drill", 0.4)))
            ns.SetNetclass(cname, nc)
            for pat in spec["nets"]:
                ns.SetNetclassPatternAssignment(pat, cname)
        ns.RecomputeEffectiveNetclasses()

    def load_fp(self, ref, comp):
        lib, name = comp["fp"].split(":", 1)
        fp = pcbnew.FootprintLoad(str(FP_DIR / f"{lib}.pretty"), name)
        if fp is None:
            raise SystemExit(f"{ref}: footprint {comp['fp']} not found")
        fp.SetReference(ref)
        fp.SetValue(comp["value"])
        for k in ("LCSC", "MPN"):
            if comp["fields"].get(k):
                fp.SetField(k, comp["fields"][k])
                f = fp.GetFieldByName(k)
                if f:
                    f.SetVisible(False)
        fp.Reference().SetTextSize(V(0.6, 0.6))
        fp.Reference().SetTextThickness(MM(0.1))
        fp.Value().SetVisible(False)
        self.board.Add(fp)
        for pad in fp.Pads():
            net = self.pad_net.get((ref, pad.GetNumber()))
            if net:
                pad.SetNet(self.netinfo[net])
        self.fps[ref] = fp
        return fp

    def outline(self):
        W, H = self.L.W, self.L.H
        r = getattr(self.L, "CORNER", 1.0)
        pts = [(0, 0), (W, 0), (W, H), (0, H)]
        for (a, b) in zip(pts, pts[1:] + pts[:1]):
            s = pcbnew.PCB_SHAPE(self.board)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(V(*a))
            s.SetEnd(V(*b))
            s.SetLayer(pcbnew.Edge_Cuts)
            s.SetWidth(MM(0.1))
            self.board.Add(s)

    def resolve(self, comps):
        """FIXED/NEAR keys may be a reference ("J3") or "=Value" / "=Value#n" (n-th part with that value)."""
        def one(key):
            if not key.startswith("="):
                return key
            val, _, n = key[1:].partition("#")
            refs = sorted([r for r, c in comps.items() if c["value"] == val], key=lambda r: int(re.sub(r"\D", "", r) or 0))
            if not refs:
                raise SystemExit(f"layout: no part with value {val!r}")
            return refs[int(n) - 1 if n else 0]
        self.L.FIXED = {one(k): v for k, v in self.L.FIXED.items()}
        self.L.NEAR = {one(k): (one(v) if isinstance(v, str) else v) for k, v in getattr(self.L, "NEAR", {}).items()}

    def place_fixed(self):
        for ref, spec in self.L.FIXED.items():
            x, y, rot = spec[:3]
            side = spec[3] if len(spec) > 3 else "F"
            fp = self.fps[ref]
            if side == "B" and not fp.IsFlipped():
                fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT if hasattr(pcbnew, "FLIP_DIRECTION_LEFT_RIGHT") else False)
            fp.SetOrientationDegrees(rot)
            fp.SetPosition(V(x, y))

    # -- auto placement: each part goes as close as possible to the centroid of the pads it shares
    #    signal nets with (power/ground nets ignored), without overlapping courtyards.
    def bbox(self, fp, margin=None):
        margin = getattr(self.L, 'SPACING', 0.6) if margin is None else margin
        b = fp.GetCourtyard(pcbnew.F_CrtYd).BBox() if fp.GetCourtyard(pcbnew.F_CrtYd).OutlineCount() else fp.GetBoundingBox(False)
        return (pcbnew.ToMM(b.GetLeft()) - margin, pcbnew.ToMM(b.GetTop()) - margin,
                pcbnew.ToMM(b.GetRight()) + margin, pcbnew.ToMM(b.GetBottom()) + margin)

    def auto_place(self, nets):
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
        passive = lambda r: re.match(r"(R|C|FB|D)\d", r) and self.fps[r].GetArea() < MM(4) * MM(3)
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

    def zones(self):
        W, H = self.L.W, self.L.H
        for spec in getattr(self.L, "ZONES", []):
            net, layer = spec[:2]
            rect = spec[2] if len(spec) > 2 and spec[2] else (0.3, 0.3, W - 0.3, H - 0.3)
            z = pcbnew.ZONE(self.board)
            z.SetLayer(self.board.GetLayerID(layer))
            z.SetNet(self.netinfo[net])
            z.SetIsRuleArea(False)
            z.SetMinThickness(MM(0.2))
            z.SetLocalClearance(MM(0.25)) if hasattr(z, "SetLocalClearance") else None
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
            z.SetThermalReliefGap(MM(0.3))
            z.SetThermalReliefSpokeWidth(MM(0.4))
            z.SetAssignedPriority(spec[3] if len(spec) > 3 else 0)
            o = z.Outline()
            o.NewOutline()
            for (x, y) in ((rect[0], rect[1]), (rect[2], rect[1]), (rect[2], rect[3]), (rect[0], rect[3])):
                o.Append(MM(x), MM(y))
            self.board.Add(z)

    def fill(self):
        self.board.BuildConnectivity()
        pcbnew.ZONE_FILLER(self.board).Fill(self.board.Zones())

    def route(self, base):
        dsn, ses = base.with_suffix(".dsn"), base.with_suffix(".ses")
        pcbnew.ExportSpecctraDSN(self.board, str(dsn))
        cmd = [JAVA, "-Djava.awt.headless=true", "-jar", FREEROUTING, "-de", str(dsn), "-do", str(ses),
               "-mp", str(getattr(self.L, "ROUTE_PASSES", 40)), "--gui.enabled=false"]
        with open(base.parent / "freerouting.log", "w") as log:
            try:
                subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, timeout=getattr(self.L, "ROUTE_TIMEOUT", 2400))
            except subprocess.TimeoutExpired:
                log.write("\nTIMEOUT\n")
        if not ses.exists():
            raise SystemExit("Freerouting produced no .ses - see freerouting.log")
        pcbnew.ImportSpecctraSES(self.board, str(ses))


def outputs(pcb, folder, name, sch):
    fab = folder / "fab"
    if fab.exists():
        shutil.rmtree(fab)
    fab.mkdir()
    run = lambda *a: subprocess.run(["kicad-cli", *a], capture_output=True, text=True)
    r = run("pcb", "drc", "--severity-error", "--schematic-parity", "-o", str(folder / "drc.rpt"), str(pcb))
    run("pcb", "export", "gerbers", "-o", str(fab / "gerbers") + "/", str(pcb))
    run("pcb", "export", "drill", "-o", str(fab / "gerbers") + "/", str(pcb))
    run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", str(fab / f"{name}-pos.csv"), str(pcb))
    run("sch", "export", "bom", "--fields", "Reference,Value,Footprint,LCSC,MPN,${QUANTITY},${DNP}",
        "--group-by", "Value,Footprint,LCSC", "-o", str(fab / f"{name}-bom.csv"), str(sch))
    run("pcb", "export", "step", "--subst-models", "-f", "-o", str(fab / f"{name}.step"), str(pcb))
    for side, extra in (("top", ["--side", "top"]), ("iso", ["--rotate", "-35,0,40"])):
        run("pcb", "render", *extra, "--quality", "high", "--width", "1600", "--height", "1000", "--zoom", "0.95",
            "-o", str(folder / f"{name}-{side}.png"), str(pcb))
    shutil.make_archive(str(fab / f"{name}-gerbers"), "zip", fab / "gerbers")
    return (folder / "drc.rpt").read_text() if (folder / "drc.rpt").exists() else r.stdout


def main(layout_path):
    layout_path = Path(layout_path).resolve()
    spec = importlib.util.spec_from_file_location("layout", layout_path)
    L = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L)
    folder = layout_path.parent
    name = L.NAME
    sch = folder / f"{name}.kicad_sch"
    comps, nets = read_netlist(sch, folder / f"{name}.net")
    b = Builder(L, folder)
    print('step: b.nets(nets)', flush=True)
    b.nets(nets)
    print('step: b.rules()', flush=True)
    b.rules()
    print('step: b.outline()', flush=True)
    b.outline()
    for ref, c in comps.items():
        if c["fp"]:
            b.load_fp(ref, c)
    print('step: b.resolve(comps)', flush=True)
    b.resolve(comps)
    print('step: b.place_fixed()', flush=True)
    b.place_fixed()
    print('step: b.auto_place(nets)', flush=True)
    b.auto_place(nets)
    print('step: b.zones()', flush=True)
    b.zones()
    pcb = folder / f"{name}.kicad_pcb"
    b.board.Save(str(pcb))
    b.board = pcbnew.LoadBoard(str(pcb))            # filling/routing a freshly built in-memory board crashes; reload
    if "--no-route" not in sys.argv:
        print('step: route', flush=True)
        b.route(folder / name)
    print('step: fill', flush=True)
    b.fill()
    b.board.Save(str(pcb))
    print('step: outputs', flush=True)
    rpt = outputs(pcb, folder, name, sch)
    print(rpt[-1500:])


if __name__ == "__main__":
    main(sys.argv[1])
