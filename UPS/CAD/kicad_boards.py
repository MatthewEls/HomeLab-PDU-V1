"""
Read the routed KiCad boards and write their outlines, holes and component envelopes for the CAD.

Run with the system Python (it needs pcbnew), after any board changes:
    /usr/bin/python3 UPS/CAD/kicad_boards.py
Writes UPS/CAD/boards_kicad.json, which boards_2u.py reads (build123d side, /opt/eda/bin/python).

Board frame = KiCad's, origin at the top-left corner of Edge.Cuts: x right, y down, viewed from the top side.
Each component is its courtyard box (board coordinates), its side (F/B) and a height above the board surface.
There are no KiCad 3D models on this machine, so heights come from the part table below (datasheet values;
the values in brackets after a footprint name are what the BOM fits). Parts lower than MIN_H are left out:
they never decide a clash.
"""
import json
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
PCB = HERE.parent / "PCB"
BOARDS = {"ctrl": "ctrl/ctrl", "pwr": "pwr/pwr", "bank": "bank/bank", "io": "io/io", "dc": "dc/dc",
          "front_l": "front/front_left", "front_u": "front/front_usb", "spdu": "spdu/spdu"}
MIN_H = 2.0
SKIP = ("MountingHole", "TestPoint", "NetTie", "SolderJumper")
HEIGHT = [                          # (footprint-name fragment, height above the board, render style)
    ("RJ45_Hanrun_HR911105A", 13.5, "comp_metal"),
    ("USB_A_Stacked", 15.6, "comp_metal"),          # XDUF-0426-081: ports 3.5 / 11.9 above the copper
    ("USB_C_Receptacle", 3.3, "comp_metal"),
    ("XFCN_T44007", 8.0, "comp_metal"),             # M4 PCB terminal (ring lug and screw on top)
    ("Micro-Fit_3.0", 9.7, "bms_hdr"),
    ("Mini-Fit_Jr", 13.0, "bms_hdr"),
    ("KK-254", 9.0, "bms_hdr"),
    ("FanPinHeader", 11.0, "bms_hdr"),
    ("JST_GH", 4.25, "bms_hdr"),
    ("JST_PH", 6.0, "bms_hdr"),
    ("JST_XH", 7.0, "bms_hdr"),
    ("PinHeader_1x01_P2.54", 8.5, "bms_hdr"),
    ("P1.27mm_Vertical_SMD", 4.0, "bms_hdr"),         # bottom-side DNP header, under a 5 mm standoff
    ("PinHeader", 5.0, "bms_hdr"),
    ("ESP32-S3-WROOM", 3.3, "comp_metal"),
    ("ESP32-S2-MINI", 2.6, "comp_metal"),
    ("CP_Radial_D10.0mm", 20.0, "comp_cap"),        # ERS1HM471G20OT 10 x 20
    ("CP_Elec", 10.5, "comp_cap"),
    ("CP_EIA-7343", 3.1, "comp_black"),
    ("L_Pulse_PA4344", 7.0, "comp_inductor"),       # TMPC1707HP
    ("L_TaiTech_TMPC1265", 6.5, "comp_inductor"),
    ("L_Bourns_SRP1245A", 6.5, "comp_inductor"),    # SRP1265A
    ("L_Bourns_SRP7028A", 2.8, "comp_inductor"),
    ("L_Sunlord_MWSA1004S", 4.0, "comp_inductor"),
    ("L_Sunlord_SWPA4030S", 3.0, "comp_inductor"),
    ("L_Changjiang_FNR6045S", 4.5, "comp_inductor"),
    ("L_Changjiang_FNR5040S", 4.0, "comp_inductor"),
    ("L_Changjiang_FNR4030S", 3.0, "comp_inductor"),
    ("Fuse_Littelfuse-NANO2-885", 4.5, "comp_black"),
    ("Fuse_Littelfuse-NANO2-451", 2.7, "comp_black"),
    ("TO-263", 4.6, "comp_black"),
    ("TO-252", 2.4, "comp_black"),
    ("D_SMC", 2.4, "comp_black"),
    ("D_SMB", 2.4, "comp_black"),
    ("D_SMA", 2.3, "comp_black"),
    ("C_1210", 2.5, "comp_black"),
    ("SOIC", 1.75, "comp_black"),
]


def mm(v):
    return round(pcbnew.ToMM(v), 3)


def part_info(name):
    for frag, h, style in HEIGHT:
        if frag in name:
            return h, style
    return 1.0, "comp_black"


def layer_box(fp, layers):
    box = None
    for it in fp.GraphicalItems():
        if it.GetLayerName() in layers:
            r = it.GetBoundingBox()
            b = (r.GetX(), r.GetY(), r.GetRight(), r.GetBottom())
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    return box


def read(path):
    b = pcbnew.LoadBoard(str(path))
    edge = [d for d in b.GetDrawings() if d.GetLayerName() == "Edge.Cuts"]
    pts = [(p.x, p.y) for d in edge for p in (d.GetStart(), d.GetEnd())]
    x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
    x1, y1 = max(p[0] for p in pts), max(p[1] for p in pts)
    out = {"size": [mm(x1 - x0), mm(y1 - y0)], "holes": [], "cutouts": [], "comps": []}
    for d in edge:                                   # internal round cut-outs (FRONT-L button holes)
        if d.GetShapeStr() == "Circle":
            c = d.GetCenter()
            out["cutouts"].append([mm(c.x - x0), mm(c.y - y0), mm(d.GetRadius())])
    for fp in sorted(b.GetFootprints(), key=lambda m: m.GetReference()):
        name = str(fp.GetFPID().GetLibItemName())
        p = fp.GetPosition()
        if "MountingHole" in name:
            out["holes"].append([mm(p.x - x0), mm(p.y - y0)])
            continue
        if any(s in name for s in SKIP):
            continue
        h, style = part_info(name)
        if h < MIN_H:
            continue
        side = "B" if fp.IsFlipped() else "F"
        bb = (layer_box(fp, ("F.CrtYd", "B.CrtYd")) or layer_box(fp, ("F.Fab", "B.Fab")))
        if bb is None:
            r = fp.GetBoundingBox(False)
            bb = (r.GetX(), r.GetY(), r.GetRight(), r.GetBottom())
        out["comps"].append({"ref": fp.GetReference(), "fp": name, "side": side, "h": h, "style": style,
                             "box": [mm(bb[0] - x0), mm(bb[1] - y0), mm(bb[2] - x0), mm(bb[3] - y0)],
                             "at": [mm(p.x - x0), mm(p.y - y0)], "rot": round(fp.GetOrientationDegrees(), 1)})
    return out


def main():
    data = {k: read(PCB / f"{v}.kicad_pcb") for k, v in BOARDS.items()}
    (HERE / "boards_kicad.json").write_text(json.dumps(data, indent=1) + "\n")
    for k, v in data.items():
        print(f"{k:8s} {v['size'][0]:6.1f} x {v['size'][1]:6.1f}  holes {v['holes']}  parts {len(v['comps'])}")


if __name__ == "__main__":
    sys.exit(main())
