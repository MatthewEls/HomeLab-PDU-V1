"""
PD30 - 30 W USB-C PD carrier card for IO port 5 (19" 2U).

Same outline and mounting as the XPM52C 65 W modules (43.8 x 20 mm, standing vertically on the IO board,
USB-C at the rear end, two input pins VIN / GND at the far end, 8.7 mm apart), so port 5 uses the same
pads, bracket and panel cut-out as ports 2..4. Input comes from the IO board's TPS16630 eFuse (2.0 A).

IP6520T_30W_PPS (Injoinic, ESOP-8): 7.3-32 V in, sync buck 115 kHz with internal FETs, PD 3.0 + PPS
(5V/3A, 9V/3A, 12V/2.5A, PPS 3.3-11V/3A), QC/AFC/FCP/BC1.2. Circuit = datasheet figure 1 / section 13 BOM.

Run:  /opt/eda/bin/python UPS/PCB/io/pd30/pd30_design.py      -> pd30.kicad_sch
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
IO = HERE.parent
sys.path.insert(0, str(IO.parent / "tools"))
sys.path.insert(0, str(IO))
os.environ["PICK_CACHE"] = str(HERE / "passives.json")
import pick  # noqa: E402
import symbols  # noqa: E402
from kigen import Design  # noqa: E402

Design.picker = staticmethod(pick.pick)


def build():
    symbols.write(HERE / "io.kicad_sym")
    d = Design("pd30", "PD30 - 30W USB-C PD card (IP6520T) for IO port 5", rev="0.1", paper="A3", lib_dirs=[HERE])
    R, C = d.R, d.C
    blk = d.block("PD30", "IP6520T per datasheet fig. 1: Cin 100uF/35V + 100nF, BST 2.2uF, snubber 2R + 1nF, "
                          "L 22uH (>=4.5A), Cout 100uF + 100nF. Input fuse F1 of the datasheet = TPS16630 on IO (2.0 A)")
    pad = "TestPoint:TestPoint_THTPad_2.0x2.0mm_Drill1.0mm"
    d.part("Connector:TestPoint", "TP", "VIN (to IO +24V_C5)", pad, block=blk).conn({"1": "VIN"})
    d.part("Connector:TestPoint", "TP", "GND (to IO GND)", pad, block=blk).conn({"1": "GND"})
    d.part("Device:C_Polarized", "C", "100uF/35V", "Capacitor_SMD:CP_Elec_6.3x7.7", lcsc="C72478", block=blk).conn(
        {"1": "VIN", "2": "GND"})
    C("100nF/50V", "VIN", "GND", size="0603", block=blk)
    u = d.part("io:IP6520T", "U", "IP6520T_30W_PPS", symbols.SYMS["IP6520T"][0], lcsc="C20606461", block=blk)
    u.conn(VIN="VIN", SW="SW", BST="BST", VOUT="VBUS", DM="DM", DP="DP", CC1="CC1", CC2="CC2", PGND="GND")
    C("2.2uF/25V", "BST", "SW", size="0603", block=blk)
    R("2.2R", "SW", "SNUB", size="0603", block=blk)                     # datasheet 2R 5 %; 2.2R 1 % is the stocked value
    C("1nF/50V", "SNUB", "GND", size="0603", block=blk)
    d.part("Device:L", "L", "22uH 9A TMPC1265HP-220", "Inductor_SMD:L_TaiTech_TMPC1265_13.5x12.5mm", lcsc="C305224",
           block=blk).conn({"1": "SW", "2": "VBUS"})
    d.part("Device:C_Polarized", "C", "100uF/16V polymer", "Capacitor_SMD:CP_Elec_6.3x7.7", lcsc="C48971042",
           block=blk).conn({"1": "VBUS", "2": "GND"})
    C("100nF/25V", "VBUS", "GND", size="0603", block=blk)                 # C5, close to pin 1
    j = d.part("Connector:USB_C_Receptacle_USB2.0_16P", "J", "USB-C (TYPE-C-31-M-12)",
               "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", lcsc="C165948", block=blk)
    j.conn({"VBUS": "VBUS", "GND": "GND", "SHIELD": "GND", "CC1": "CC1", "CC2": "CC2", "D+": "DP", "D-": "DM"})
    j.NC("SBU1", "SBU2")
    for net in ("VIN", "GND", "VBUS"):
        d.part("power:PWR_FLAG", "#FLG", "PWR_FLAG", "", block=blk).conn({"1": net})
    d.note("PD30 v0.1\n- Card outline = XPM52C module (43.8 x 20 mm), USB-C centred on the 20 mm end.\n"
           "- VBUS is live (5 V) whenever VIN is present, as on the XPM52C and the datasheet circuit.\n"
           "- IP6520T EPAD must be soldered to a large GND pour with vias (40 C/W).")
    return d


if __name__ == "__main__":
    import io_design
    d = build()
    io_design.check_pads(d)
    print("wrote", d.write(HERE))
