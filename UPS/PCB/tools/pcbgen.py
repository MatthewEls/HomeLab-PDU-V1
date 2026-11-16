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
FREEROUTING_19 = os.path.expanduser("~/.local/eda/freerouting.jar")     # v1.9.0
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
        # plane layers (default: every layer that has a pre-route zone) are typed "power" so the router
        # never runs tracks through them
        self.planes = getattr(self.L, "PLANE_LAYERS", [z[1] for z in getattr(self.L, "ZONES", []) if z[1].startswith("In")])

    def plane_keepouts(self):
        """A track keep-out over each plane layer: the router may drop vias into the plane but never run
        tracks on it (typing the layer as 'power' instead makes Freerouting skip GND fan-out vias)."""
        W, H = self.L.W, self.L.H
        for ln in self.planes:
            z = pcbnew.ZONE(self.board)
            z.SetIsRuleArea(True)
            z.SetLayer(self.board.GetLayerID(ln))
            z.SetDoNotAllowTracks(True)
            z.SetDoNotAllowVias(False)
            z.SetDoNotAllowPads(False)
            z.SetDoNotAllowCopperPour(False)
            z.SetDoNotAllowFootprints(False)
            o = z.Outline()
            o.NewOutline()
            for (x, y) in ((0, 0), (W, 0), (W, H), (0, H)):
                o.Append(MM(x), MM(y))
            self.board.Add(z)
            self.keepouts = getattr(self, "keepouts", []) + [z]

    def edge_keepout(self):
        """A 0.45 mm track/via keep-out band inside the board edge (FRONT agent): Freerouting doesn't know
        KiCad's 0.3 mm copper-to-edge clearance. Pads and pours are still allowed in the band."""
        W, H, e = self.L.W, self.L.H, getattr(self.L, "EDGE_KEEPOUT", 0.45)
        for (x0, y0, x1, y1) in ((0, 0, W, e), (0, H - e, W, H), (0, 0, e, H), (W - e, 0, W, H)):
            z = pcbnew.ZONE(self.board)
            z.SetIsRuleArea(True)
            z.SetLayerSet(pcbnew.LSET.AllCuMask(self.board.GetCopperLayerCount()))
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

    def drop_keepouts(self):
        for z in getattr(self, "keepouts", []):
            self.board.Delete(z)
        self.keepouts = []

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
        fp.Reference().SetTextSize(V(0.8, 0.8))          # JLC minimum silkscreen text height
        fp.Reference().SetTextThickness(MM(0.15))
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

    def zones(self, key="ZONES"):
        W, H = self.L.W, self.L.H
        for spec in getattr(self.L, key, []):
            net, layer = spec[:2]
            rect = spec[2] if len(spec) > 2 and spec[2] else (0.3, 0.3, W - 0.3, H - 0.3)
            z = pcbnew.ZONE(self.board)
            z.SetLayer(self.board.GetLayerID(layer))
            z.SetNet(self.board.FindNet(net) if not self.netinfo.get(net) or key != "ZONES" else self.netinfo[net])
            z.SetIsRuleArea(False)
            z.SetMinThickness(MM(0.2))
            z.SetLocalClearance(MM(0.25)) if hasattr(z, "SetLocalClearance") else None
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
            z.SetThermalReliefGap(MM(0.3))
            z.SetThermalReliefSpokeWidth(MM(0.4))
            z.SetAssignedPriority(spec[3] if len(spec) > 3 else 0)
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)     # no floating copper islands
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
        # Keep tracks off the plane layers without blocking vias: restrict every net class to the other
        # copper layers (Freerouting honours "use_layer"; a KiCad keep-out is read as a via keep-out too).
        planes = getattr(self, "planes", [])
        if planes:
            n = self.board.GetCopperLayerCount()
            ids = [pcbnew.F_Cu] + [getattr(pcbnew, f"In{i}_Cu") for i in range(1, n - 1)] + [pcbnew.B_Cu]
            names = [self.board.GetLayerName(l) for l in ids]          # (LSET.Seq() is flaky under SWIG)
            allowed = " ".join(x for x in names if x not in planes)
            txt = dsn.read_text()
            # plane nets (e.g. GND) get their own class that may use the plane layer, so the router still
            # drops fan-out vias / short stubs into the plane; every other class is kept off it
            plane_nets = {z[0] for z in getattr(self.L, "ZONES", []) if z[1] in planes}
            for pn in plane_nets:
                m_ = re.search(r"\n    \(class (\S+)((?:(?!\n    \(class ).)*?)\n    \)", txt, flags=re.S)
                blocks = list(re.finditer(r"\n    \(class (?:(?!\n    \(class ).)*?\n    \)", txt, flags=re.S))
                for blk in blocks:
                    head_end = blk.group(0).find("(circuit")
                    head = blk.group(0)[:head_end]
                    if re.search(rf"(?<=[\s(]){re.escape(pn)}(?=[\s)])", head):
                        new_head = re.sub(rf"(?<=\s){re.escape(pn)}(?=\s)", "", head)
                        body = blk.group(0)[head_end:]
                        own = f"\n    (class PLANE_{pn} {pn}\n      " + body.lstrip()
                        txt = txt.replace(blk.group(0), new_head + body + own.replace("(class PLANE_", "(class PLANE_", 1))
                        break
            txt = re.sub(r"(\(class (?:(?!\n    \(class ).)*?)\(circuit\n",
                         lambda m_: m_.group(0) if m_.group(1).lstrip().startswith("(class PLANE_") else m_.group(1) + f"(circuit\n        (use_layer {allowed})\n", txt, flags=re.S)
            dsn.write_text(txt)
        # Freerouting 2.1 does not honour a pass limit from the CLI or its settings file (it only stops when
        # everything is routed), so use 1.9, which honours -mp and -mt. 1.9 needs a display: a shared Xvfb.
        disp = os.environ.get("FR_DISPLAY", ":99")
        if subprocess.run(["pgrep", "-f", f"Xvfb {disp}"], capture_output=True).returncode != 0:
            subprocess.Popen(["Xvfb", disp, "-screen", "0", "1280x1024x24"], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
            import time
            time.sleep(2)
        cmd = [JAVA, "-Xmx" + os.environ.get("FR_HEAP", "4g"), "-jar", FREEROUTING_19, "-de", str(dsn), "-do", str(ses),
               "-mp", str(getattr(self.L, "ROUTE_PASSES", 100)), "-mt", str(getattr(self.L, "ROUTE_THREADS", 1)),
               "-oit", str(getattr(self.L, "ROUTE_OIT", 2))]   # stop optimising below 2 % gain (BANK agent)
        for nc in getattr(self.L, "NO_ROUTE_CLASSES", []):          # e.g. pour-only power nets
            cmd += ["-inc", nc]
        env = {**os.environ, "DISPLAY": disp}
        with open(base.parent / "freerouting.log", "w") as log:
            try:
                subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env, timeout=getattr(self.L, "ROUTE_TIMEOUT", 2400))
            except subprocess.TimeoutExpired:
                log.write("\nTIMEOUT\n")
        if not ses.exists():
            raise SystemExit("Freerouting produced no .ses - see freerouting.log")
        pcbnew.ImportSpecctraSES(self.board, str(ses))


def drc_unconnected(board, path):
    """Unrouted connections as KiCad's DRC counts them (more reliable than the connectivity API here)."""
    board.Save(str(path))
    rpt = path.with_suffix(".tmp.json")
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "-o", str(rpt), str(path)], capture_output=True)
    try:
        data = json.loads(rpt.read_text())
        return len(data.get("unconnected_items", []))
    finally:
        rpt.unlink(missing_ok=True)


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


def finish(layout_path):
    """Pick up a saved, (mostly) routed board: one more routing round if anything is left, then silkscreen
    fix-up, after-route pours, fill and outputs. Usage: pcbgen.py <layout.py> --finish"""
    layout_path = Path(layout_path).resolve()
    spec = importlib.util.spec_from_file_location("layout", layout_path)
    L = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L)
    folder, name = layout_path.parent, L.NAME
    pcb, sch = folder / f"{name}.kicad_pcb", folder / f"{name}.kicad_sch"
    b = Builder(L, folder)
    b.board = pcbnew.LoadBoard(str(pcb))
    b.planes = getattr(L, "PLANE_LAYERS", [z[1] for z in getattr(L, "ZONES", []) if z[1].startswith("In")])
    for fp in b.board.GetFootprints():
        fp.Reference().SetTextSize(V(0.8, 0.8))
        fp.Reference().SetTextThickness(MM(0.15))
    rip = set(next((a_[6:] for a_ in sys.argv if a_.startswith("--rip=")), "").split(",")) - {""}
    doomed = [t for t in b.board.GetTracks() if t.GetNetname() in rip]   # rip up named nets: routed again below
    for t in doomed:
        b.board.Delete(t)                                 # Delete frees the item; Remove leaves SWIG dangling
    after = [z for z in b.board.Zones() if not z.GetIsRuleArea() and not z.GetLayerName().startswith("In")]
    for z in after:                                          # outer pours off while routing
        b.board.Delete(z)
    if getattr(L, "EDGE_KEEPOUT", 0.45):
        b.edge_keepout()
    b.fill()
    if drc_unconnected(b.board, pcb):
        print("finish: routing the remaining connections", flush=True)
        b.route(folder / name)
        b.fill()
    for z in list(b.board.Zones()):                          # drop the edge band again
        if z.GetIsRuleArea():
            b.board.Delete(z)
    b.zones("ZONES_AFTER")
    b.fill()
    b.board.Save(str(pcb))
    print(outputs(pcb, folder, name, sch)[-1500:])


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
    if getattr(b.L, "EDGE_KEEPOUT", 0.45):
        b.edge_keepout()
    if "--no-route" not in sys.argv:
        # Freerouting can leave a few nets out of its session file; route again (existing wiring is kept
        # as-is in the next .dsn) until KiCad's own connectivity says nothing is left.
        for rnd in range(getattr(b.L, "ROUTE_ROUNDS", 4)):
            print(f'step: route round {rnd + 1}', flush=True)
            for f in (folder / f"{name}.ses",):
                f.unlink(missing_ok=True)
            b.route(folder / name)
            b.fill()                                     # planes/pours connect GND before counting what's left
            left = drc_unconnected(b.board, folder / f"{name}.kicad_pcb")
            print(f'  unconnected after round {rnd + 1}: {left}', flush=True)
            if left == 0:
                break
    print('step: fill', flush=True)
    b.drop_keepouts()
    b.zones("ZONES_AFTER")                          # pours added after routing (e.g. B.Cu GND), so the router
    b.fill()                                        # gives every pad its own via to the plane
    b.board.Save(str(pcb))
    print('step: outputs', flush=True)
    rpt = outputs(pcb, folder, name, sch)
    print(rpt[-1500:])


if __name__ == "__main__":
    finish(sys.argv[1]) if "--finish" in sys.argv else main(sys.argv[1])
