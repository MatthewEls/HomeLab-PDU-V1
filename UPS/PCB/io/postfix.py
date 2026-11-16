"""Post-process a routed IO/PD30 board: drop power-net vias that touch neither a track nor filled copper of their own
net (stitching vias stranded where routed tracks cut a pour), refill, re-run the outputs.

    /usr/bin/python3 UPS/PCB/io/postfix.py UPS/PCB/io/io_layout.py
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import pcbnew  # noqa: E402
import pcbgen  # noqa: E402

lp = Path(sys.argv[1]).resolve()
spec = importlib.util.spec_from_file_location("layout", lp)
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
folder, name = lp.parent, L.NAME
pcb = folder / f"{name}.kicad_pcb"
board = pcbnew.LoadBoard(str(pcb))
if getattr(L, "GND_SOLID", False):                 # outer GND pours: solid pad connections (no starved spokes)
    for z in board.Zones():
        if not z.GetIsRuleArea() and z.GetNetname() == "GND":
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
board.BuildConnectivity()
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
power = {s[0] for s in getattr(L, "STITCH", [])}
dead = []
for t in board.GetTracks():
    if not isinstance(t, pcbnew.PCB_VIA) or t.GetNetname() not in power or t.IsLocked():
        continue
    pos = t.GetPosition()
    ok = any(z.GetNetCode() == t.GetNetCode() and not z.GetIsRuleArea()
             and any(z.HitTestFilledArea(l, pos) for l in z.GetLayerSet().Seq()) for z in board.Zones())
    if not ok:
        ok = any(o is not t and o.GetNetCode() == t.GetNetCode() and not isinstance(o, pcbnew.PCB_VIA)
                 and (o.GetStart() == pos or o.GetEnd() == pos) for o in board.GetTracks())
    if not ok:
        dead.append(t)
for t in dead:
    board.Remove(t)
board.BuildConnectivity()
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.Save(str(pcb))
print("removed stranded vias:", len(dead))
print(pcbgen.outputs(pcb, folder, name, folder / f"{name}.kicad_sch")[-600:])
