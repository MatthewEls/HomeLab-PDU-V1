"""pcbgen with FRONT extras: round cut-outs in Edge.Cuts (layout CUTOUTS = [(cx, cy, d), ...]) and
per-board output names (two boards in one folder).

    /usr/bin/python3 UPS/PCB/front/pcbgen_local.py UPS/PCB/front/front_left_layout.py [--no-route]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import pcbgen  # noqa: E402
import pcbnew  # noqa: E402

_outline = pcbgen.Builder.outline


def outline(self):
    _outline(self)
    for (cx, cy, d) in getattr(self.L, "CUTOUTS", []):
        s = pcbnew.PCB_SHAPE(self.board)
        s.SetShape(pcbnew.SHAPE_T_CIRCLE)
        s.SetCenter(pcbgen.V(cx, cy))
        s.SetEnd(pcbgen.V(cx + d / 2, cy))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(pcbgen.MM(0.1))
        self.board.Add(s)
        _keepout(self, [(cx + (d / 2 + 0.5) * math.cos(2 * math.pi * k / 48),
                         cy + (d / 2 + 0.5) * math.sin(2 * math.pi * k / 48)) for k in range(48)])
    # 0.45 mm band along the outer edge: the DSN boundary alone lets Freerouting run 0.15 mm from the edge
    W, H, e = self.L.W, self.L.H, 0.45
    for (x0, y0, x1, y1) in ((0, 0, W, e), (0, H - e, W, H), (0, 0, e, H), (W - e, 0, W, H)):
        _keepout(self, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


import math  # noqa: E402


def _keepout(self, pts):
    if True:
        # rule area (no tracks / vias / copper) on all layers, 0.5 mm wider than the cut-out, so the router
        # keeps copper the 0.3 mm edge clearance away from the hole (DSN export does not treat the circle as edge)
        z = pcbnew.ZONE(self.board)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowCopperPour(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET()
        for i in range(getattr(self.L, "LAYERS", 4)):
            ls.AddLayer(self.board.GetLayerID(["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"][i] if getattr(self.L, "LAYERS", 4) == 4
                                                   else ["F.Cu", "B.Cu"][i]))
        z.SetLayerSet(ls)
        o = z.Outline()
        o.NewOutline()
        for (x, y) in pts:
            o.Append(pcbgen.MM(x), pcbgen.MM(y))
        self.board.Add(z)


pcbgen.Builder.outline = outline

# copper pours: drop isolated islands (they otherwise show up as unconnected GND fragments in DRC)
_zones = pcbgen.Builder.zones


def zones(self, key="ZONES"):
    _zones(self, key)
    for z in self.board.Zones():
        if not z.GetIsRuleArea():
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)


pcbgen.Builder.zones = zones


# two boards share this folder: keep each board's DRC report and fab/ apart (drc_<name>.rpt, fab_<name>/)
_outputs = pcbgen.outputs


def outputs(pcb, folder, name, sch):
    import shutil
    rpt = _outputs(pcb, folder, name, sch)
    dst = folder / f"fab_{name}"
    if dst.exists():
        shutil.rmtree(dst)
    (folder / "fab").rename(dst)
    (folder / "drc.rpt").replace(folder / f"drc_{name}.rpt")
    return rpt


pcbgen.outputs = outputs

if __name__ == "__main__":
    pcbgen.main(sys.argv[1])
