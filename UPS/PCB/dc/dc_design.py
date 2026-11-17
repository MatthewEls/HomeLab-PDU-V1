"""
DC - barrel-jack output board (19" 2U only). See UPS/INTERCONNECT.md (board DC, harnesses H5, H8, H12)
and UPS/README.md R11 / section 5A. Design calculations: UPS/PCB/dc/DESIGN.md.

Six identical 5.5 x 2.1 mm panel jacks, wired to this board through one Micro-Fit 2x6 (H12):
  DC1, DC2   12 V      LMR33630 buck (3 A)                       eFuse limit 1.5 A each
  DC3, DC4   53.5 V    LM5155 boost + 100 V FET (~80 W)          eFuse limit 1.6 A each
             (48 V by closing solder jumper JP1)
  AUX1, AUX2 5-22 V    one TPS55288 buck-boost each (I2C 0x74 / 0x75), eFuse limit 5.0 A each
100 W total across all six is a firmware budget (measured with the eFuse IMONs); the input eFuse is
the hardware back-stop (6.0 A at the 24 V input).

Every port has its own TPS16630 eFuse (SHDN from the TCA9535, IMON into an ADC128D818). Ports, the
12 V buck, the 53.5 V boost and the AUX outputs all come up OFF; DC_NRST low (default: pulled down
here) holds every port eFuse in UVLO and both TPS55288 in shutdown (registers reset, OE = 0).

Run:  /opt/eda/bin/python UPS/PCB/dc/dc_design.py      -> dc.kicad_sch, dc.kicad_pro, dc.kicad_sym

Connectors:
  J1  PWR IN (H5)  Micro-Fit 3.0 2x2 vertical 43045-0412: 1,2 +24V (always-on bus) / 3,4 GND
  J2  CTRL   (H8)  JST-GH 8 (mates CTRL J4): 1 +24V_DC 2 GND 3 GND 4 SDA 5 SCL 6 DC_INT 7 DC_NRST 8 GND
  J3  JACKS  (H12) Micro-Fit 3.0 2x6 vertical 43045-1212: top row 1..6 = + of DC1 DC2 DC3 DC4 AUX1 AUX2,
                   bottom row 7..12 = the matching returns (GND), so each jack's pair is one column.
I2C (CTRL mux channel "DC"): TCA9535 0x20, ADC128D818 0x1D (IMON) and 0x1F (voltages), TPS55288 0x74 / 0x75.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
os.environ["PICK_CACHE"] = str(HERE / "passives.json")
import pick  # noqa: E402
from kigen import Design  # noqa: E402

Design.picker = staticmethod(pick.pick)

FP = {
    "EFUSE": "Package_SO:HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm_Mask2.96x2.96mm_ThermalVias",  # TI PWP0020T
    # port eFuses sit on the back side: same land pattern without the through-hole thermal-via array (their vias
    # would land under the front-side converters); <= 0.8 W each, the EP still gets GND vias from the router
    "EFUSE_B": "Package_SO:HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm_Mask2.96x2.96mm",
    "LM5155": "Package_SON:WSON-12-1EP_3x2mm_P0.5mm_EP1x2.65_ThermalVias",                         # TI DSS0012B
    "TPS55288": "dc:Texas_RPM0026A_VQFN-HR-26_4x3.5mm",          # drawn here from TI RPM0026A land pattern (write_footprints)
    "LMR33630": "Package_SO:Texas_HSOP-8-1EP_3.9x4.9mm_P1.27mm_ThermalVias",
    "SOT23-6": "Package_TO_SOT_SMD:SOT-23-6", "TSSOP24": "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm",
    "TSSOP16": "Package_SO:TSSOP-16_4.4x5mm_P0.65mm", "SOIC8": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "TO252": "Package_TO_SOT_SMD:TO-252-2", "TDSON8": "Package_TO_SOT_SMD:TDSON-8-1", "SMC": "Diode_SMD:D_SMC", "SMB": "Diode_SMD:D_SMB", "SMA": "Diode_SMD:D_SMA",
    "L_BOOST": "Inductor_SMD:L_Bourns_SRP1245A", "L_AUX": "Inductor_SMD:L_Sunlord_MWSA1004S",
    "L_12V": "Inductor_SMD:L_Bourns_SRP7028A_7.3x6.6mm", "L_3V3": "Inductor_SMD:L_Sunlord_SWPA4030S",
    "R2512": "Resistor_SMD:R_2512_6332Metric", "F1206": "Fuse:Fuse_1206_3216Metric",
    "NTC": "Resistor_SMD:R_0603_1608Metric", "CP10": "Capacitor_SMD:CP_Elec_10x10", "CP8": "Capacitor_SMD:CP_Elec_8x10",
    "MF4": "Connector_Molex:Molex_Micro-Fit_3.0_43045-0412_2x02_P3.00mm_Vertical",
    "MF12": "Connector_Molex:Molex_Micro-Fit_3.0_43045-1212_2x06_P3.00mm_Vertical",
    "GH8": "Connector_JST:JST_GH_BM08B-GHS-TBT_1x08-1MP_P1.25mm_Vertical",
    "JP": "Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm", "HOLE": "MountingHole:MountingHole_3.2mm_M3_Pad_Via",
}
DS = {
    "TPS1663": "https://www.ti.com/lit/ds/symlink/tps1663.pdf", "LM5155": "https://www.ti.com/lit/ds/symlink/lm5155.pdf",
    "TPS55288": "https://www.ti.com/lit/ds/symlink/tps55288.pdf", "LMR33630": "https://www.ti.com/lit/ds/symlink/lmr33630.pdf",
}

# ----------------------------------------------------------------------------- project symbols (dc.kicad_sym)
# Pins from the datasheet pin tables: TPS1663 Table 5-1 (HTSSOP column, TPS16630), LM5155 Table 7-1,
# TPS55288 Table 5-1 (RPM, 26 pins). (name, number, type); left list / right list.
SYMS = {
    "TPS16630PWP": ("U", "TPS16630PWP", FP["EFUSE"], DS["TPS1663"],
                    [("IN", "1", "power_in"), ("IN", "2", "passive"), ("IN", "3", "passive"), ("P_IN", "6", "passive"),
                     ("UVLO", "7", "input"), ("OVP", "8", "input"), ("SHDN", "13", "input"), ("MODE", "12", "passive"),
                     ("dVdT", "10", "passive"), ("ILIM", "11", "passive"), ("NC", "4", "no_connect"), ("NC", "5", "no_connect")],
                    [("OUT", "18", "power_out"), ("OUT", "19", "passive"), ("OUT", "20", "passive"), ("IMON", "14", "output"),
                     ("FLT", "15", "open_collector"), ("PGOOD", "16", "open_collector"), ("NC", "17", "no_connect"),
                     ("GND", "9", "power_in"), ("EP", "21", "passive")]),
    "LM5155DSS": ("U", "LM5155DSS", FP["LM5155"], DS["LM5155"],
                  [("BIAS", "1", "power_in"), ("UVLO/EN/SYNC", "12", "input"), ("FB", "8", "input"), ("SS", "9", "passive"),
                   ("RT", "10", "passive"), ("COMP", "6", "passive")],
                  [("VCC", "2", "power_out"), ("GATE", "3", "output"), ("CS", "5", "input"), ("PGOOD", "11", "open_collector"),
                   ("PGND", "4", "power_in"), ("AGND", "7", "passive"), ("EP", "13", "passive")]),
    "TPS55288RPM": ("U", "TPS55288RPM", FP["TPS55288"], DS["TPS55288"],
                    [("VIN", "3", "power_in"), ("EN/UVLO", "4", "input"), ("SCL", "5", "input"), ("SDA", "6", "bidirectional"),
                     ("DITH/SYNC", "7", "passive"), ("FSW", "8", "passive"), ("MODE", "15", "passive"), ("ILIM", "17", "passive"),
                     ("COMP", "18", "passive"), ("CDC", "16", "passive"), ("FB/INT", "14", "passive"), ("VCC", "19", "power_out"),
                     ("AGND", "10", "power_in")],
                    [("DR1H", "2", "output"), ("DR1L", "1", "output"), ("BOOT1", "22", "passive"), ("SW1", "23", "passive"),
                     ("BOOT2", "20", "passive"), ("SW2", "21", "passive"), ("SW2", "25", "passive"), ("VOUT", "11", "passive"),
                     ("VOUT", "26", "passive"), ("ISP", "12", "input"), ("ISN", "13", "input"), ("PGND", "9", "power_in"),
                     ("PGND", "24", "passive")]),
    # single N-MOSFET in TO-252 (DPAK): pad 1 gate, pad 2 (tab) drain, pad 3 source
    "Q_NMOS_TO252": ("Q", "NMOS", FP["TO252"], "",
                     [("G", "1", "input")], [("D", "2", "passive"), ("S", "3", "passive")]),
}


# ----------------------------------------------------------------------------- project footprints (dc.pretty)
# TPS55288 RPM0026A (VQFN-HR-26, 4.0 x 3.5 mm), from the "EXAMPLE BOARD LAYOUT" (4224618/A) on datasheet p.53,
# top view, pin 1 top-left, y down. Pads as (number, x, y, w, h); the four L-shaped corner pads (1, 7, 13, 19)
# are two overlapping rectangles with the same number.
RPM_PADS = (
    # pin 1: vertical leg 0.4 wide at x -1.625 (top row, y 1.275..1.95), horizontal leg 0.225 high at y 1.4875
    ("1", -1.625, -1.6125, 0.40, 0.675), ("1", -1.8375, -1.4875, 0.725, 0.225),
    # left column, pitch 0.5: y = -1, -0.5, 0, 0.5, 1 (drawing y up); ends at x -2.2; short 0.6 / long 0.725
    ("2", -1.9, -1.0, 0.60, 0.25), ("3", -1.8375, -0.5, 0.725, 0.25), ("4", -1.8375, 0.0, 0.725, 0.25),
    ("5", -1.8375, 0.5, 0.725, 0.25), ("6", -1.9, 1.0, 0.60, 0.25),
    # pin 7: vertical leg 0.35 wide at x -1.675 (bottom row y -1.325..-1.95), horizontal leg at y -1.4875
    ("7", -1.675, 1.6375, 0.35, 0.625), ("7", -1.85, 1.4875, 0.70, 0.225),
    # bottom row 0.25 x 0.625 at y -1.6375
    ("8", -1.125, 1.6375, 0.25, 0.625), ("9", -0.625, 1.6375, 0.25, 0.625), ("10", -0.125, 1.6375, 0.25, 0.625),
    ("11", 0.625, 1.6375, 0.25, 0.625), ("12", 1.125, 1.6375, 0.25, 0.625),
    ("13", 1.675, 1.6375, 0.35, 0.625), ("13", 1.85, 1.4875, 0.70, 0.225),
    # right column (bottom to top)
    ("14", 1.9, 1.0, 0.60, 0.25), ("15", 1.8375, 0.5, 0.725, 0.25), ("16", 1.8375, 0.0, 0.725, 0.25),
    ("17", 1.8375, -0.5, 0.725, 0.25), ("18", 1.9, -1.0, 0.60, 0.25),
    ("19", 1.625, -1.6125, 0.40, 0.675), ("19", 1.8375, -1.4875, 0.725, 0.225),
    # top row 0.25 x 0.675 at y +1.6125, right to left
    ("20", 1.05, -1.6125, 0.25, 0.675), ("21", 0.25, -1.6125, 0.25, 0.675), ("22", -0.25, -1.6125, 0.25, 0.675),
    ("23", -1.05, -1.6125, 0.25, 0.675),
    # centre power bars 0.375 x 1.425: 24 PGND, 25 SW2, 26 VOUT
    ("24", -0.625, 0.0, 0.375, 1.425), ("25", 0.0, 0.0, 0.375, 1.425), ("26", 0.625, 0.0, 0.375, 1.425),
)


def write_footprints(folder):
    folder.mkdir(exist_ok=True)
    name = "Texas_RPM0026A_VQFN-HR-26_4x3.5mm"
    L = [f'(footprint "{name}" (version 20241229) (generator "dc_design") (generator_version "9.0") (layer "F.Cu")',
         '  (descr "TI RPM0026A VQFN-HR-26 4.0x3.5mm (TPS55288), land pattern from TI drawing 4224618/A")',
         '  (tags "VQFN-HR RPM0026A TPS55288") (attr smd)',
         '  (property "Reference" "REF**" (at 0 -3.2 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
         f'  (property "Value" "{name}" (at 0 3.2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    for (x0, y0, x1, y1) in ((-2.0, -1.75, 2.0, -1.75), (2.0, -1.75, 2.0, 1.75), (2.0, 1.75, -2.0, 1.75), (-2.0, 1.75, -2.0, -1.75)):
        L.append(f'  (fp_line (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0.1) (type solid)) (layer "F.Fab"))')
    for (x0, y0, x1, y1) in ((-2.45, -2.2, 2.45, -2.2), (2.45, -2.2, 2.45, 2.2), (2.45, 2.2, -2.45, 2.2), (-2.45, 2.2, -2.45, -2.2)):
        L.append(f'  (fp_line (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0.05) (type solid)) (layer "F.CrtYd"))')
    L.append('  (fp_circle (center -2.6 -2.1) (end -2.5 -2.1) (stroke (width 0.2) (type solid)) (fill yes) (layer "F.SilkS"))')
    for (n, x, y, w, h) in RPM_PADS:
        L.append(f'  (pad "{n}" smd roundrect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") '
                 f'(roundrect_rratio 0.2))')
    L.append(')')
    (folder / f"{name}.kicad_mod").write_text("\n".join(L) + "\n")


def write_symbols(path):
    f = lambda: '(effects (font (size 1.27 1.27)))'
    out = ['(kicad_symbol_lib (version 20241209) (generator "dc_design") (generator_version "9.0")']
    for name, (ref, val, fp, ds, left, right) in SYMS.items():
        n = max(len(left), len(right))
        w = 7.62 + 1.27 * max(len(p[0]) for p in left + right) * 0.9
        w = round(w / 2.54) * 2.54
        top = 1.27 * (n - 1) + 2.54
        top = round(top / 1.27) * 1.27
        out.append(f'  (symbol "{name}" (exclude_from_sim no) (in_bom yes) (on_board yes)')
        out.append(f'    (property "Reference" "{ref}" (at 0 {top + 2.54:.2f} 0) {f()})')
        out.append(f'    (property "Value" "{val}" (at 0 {-top - 2.54:.2f} 0) {f()})')
        out.append(f'    (property "Footprint" "{fp}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        out.append(f'    (property "Datasheet" "{ds}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        out.append(f'    (symbol "{name}_0_1" (rectangle (start {-w:.2f} {top:.2f}) (end {w:.2f} {-top:.2f}) '
                   f'(stroke (width 0.254) (type default)) (fill (type background))))')
        out.append(f'    (symbol "{name}_1_1"')
        for side, pins in ((-1, left), (1, right)):
            for i, (pn, num, typ) in enumerate(pins):
                y = top - 2.54 - 2.54 * i
                x = side * (w + 2.54)
                ang = 0 if side < 0 else 180
                out.append(f'      (pin {typ} line (at {x:.2f} {y:.2f} {ang}) (length 2.54) '
                           f'(name "{pn}" {f()}) (number "{num}" {f()}))')
        out.append('    )')
        out.append('  )')
    out.append(')')
    path.write_text("\n".join(out) + "\n")


def build():
    d = Design("dc", "DC barrel-jack output board (DC) - 19in 2U", rev="0.1", paper="A1", lib_dirs=[HERE])
    R, C = d.R, d.C

    # ------------------------------------------------------------------ input
    d.block("INPUT", "24V always-on bus (H5, <=6A): 10A fuse, SMBJ33A, TPS16630 eFuse (OVP 29.3V, UV 15.9V, 6.0A, "
                     "auto-retry) -> +24V_P; SMBJ28A clamps the protected node below the 36-38V parts")
    d.part("Connector_Generic:Conn_02x02_Top_Bottom", "J", "PWR IN (H5) Micro-Fit 2x2", FP["MF4"], lcsc="C277721",
           block="INPUT").conn({"1": "+24V_IN", "2": "+24V_IN", "3": "GND", "4": "GND"})
    d.part("Device:Fuse", "F", "10A fast 63V (0458010.DR)", FP["F1206"], lcsc="C187564", block="INPUT").conn(
        {"1": "+24V_IN", "2": "+24V_F"})
    d.part("Device:D_Zener", "D", "SMBJ33A (TVS)", FP["SMB"], lcsc="C19077586", block="INPUT").conn(A="GND", K="+24V_F")
    C("1uF/50V", "+24V_F", "GND", size="0805", block="INPUT")
    C("100nF/50V", "+24V_F", "GND", size="0402", block="INPUT")
    u = d.part("dc:TPS16630PWP", "U", "TPS16630PWPR", FP["EFUSE"], lcsc="C1849461", block="INPUT",
               Datasheet=DS["TPS1663"])
    u.conn({"IN": "+24V_F", "P_IN": "+24V_F", "OUT": "+24V_P", "UVLO": "UV_IN", "OVP": "OV_IN", "dVdT": "DVDT_IN",
            "ILIM": "ILIM_IN", "IMON": "IMON_IN", "FLT": "FLT_IN", "MODE": "GND", "GND": "GND", "EP": "GND"})
    u.NC("SHDN", "PGOOD", "4", "5", "17")             # SHDN open = on (internal 2.7V pull-up)
    R("226k", "+24V_F", "UV_IN", size="0603", block="INPUT")     # R1  (Eq 11/12: OVP 29.3V, UV 15.9V)
    R("8.45k", "UV_IN", "OV_IN", block="INPUT")                  # R2
    R("10k", "OV_IN", "GND", block="INPUT")                      # R3
    C("47nF", "DVDT_IN", "GND", block="INPUT")                   # t = 20.8e3 * 24V * 47nF = 23ms
    R("3k", "ILIM_IN", "GND", block="INPUT")                     # I_OL = 18/3.0k = 6.0A
    R("15k", "IMON_IN", "GND", block="INPUT")                    # 27.9uA/A * 15k: 6A -> 2.51V
    C("1nF", "IMON_IN", "GND", block="INPUT")
    d.part("Device:D_Zener", "D", "SMBJ28A (TVS)", FP["SMB"], lcsc="C353370", block="INPUT").conn(A="GND", K="+24V_P")
    d.part("Device:C_Polarized", "C", "100uF/50V", FP["CP8"], lcsc="C116241", block="INPUT").conn({"1": "+24V_P", "2": "GND"})
    for _ in range(2):
        C("10uF/50V", "+24V_P", "GND", size="1210", lcsc="C337485", block="INPUT")
    C("100nF/50V", "+24V_P", "GND", block="INPUT")

    # ------------------------------------------------------------------ logic supply + CTRL harness
    d.block("LOGIC", "J2 = CTRL J4 (H8). +24V_DC -> LMR16006X -> 3.3V (logic only). 100R on every line that leaves; "
                     "DC_NRST pulled DOWN here = everything off until CTRL releases it")
    d.part("Connector_Generic_MountingPin:Conn_01x08_MountingPin", "J", "CTRL (H8) GH8", FP["GH8"], lcsc="C225124",
           block="LOGIC").conn({"1": "+24V_DC", "2": "GND", "3": "GND", "4": "SDA_H", "5": "SCL_H", "6": "DC_INT_H",
                                "7": "DC_NRST_H", "8": "GND", "MP": "GND"})
    for a_, b_ in (("SDA_H", "SDA"), ("SCL_H", "SCL"), ("DC_INT_H", "DC_INT"), ("DC_NRST_H", "NRST")):
        R("100R", a_, b_, block="LOGIC")
    R("10k", "NRST", "GND", block="LOGIC")
    C("1nF", "NRST", "GND", block="LOGIC")
    for n in ("SDA", "SCL"):                                     # optional local pull-ups (CTRL has 2.2k per segment)
        R("2.2k", "+3V3", n, block="LOGIC", dnp=True)
    d.part("Device:D_Zener", "D", "SMAJ33A (TVS)", FP["SMA"], lcsc="C353454", block="LOGIC").conn(A="GND", K="+24V_DC")
    C("2.2uF/50V", "+24V_DC", "GND", size="1206", lcsc="C50254", block="LOGIC")
    C("100nF/50V", "+24V_DC", "GND", block="LOGIC")
    # LMR16006X (0.7MHz): Vout = 0.765 (1 + 33.2k/10k) = 3.30V; ~SHDN divider starts it at 15.1V
    u = d.part("Regulator_Switching:LMR16006YQ", "U", "LMR16006XDDCR", FP["SOT23-6"], lcsc="C87080", block="LOGIC")
    u.conn({"VIN": "+24V_DC", "GND": "GND", "4": "EN_3V3", "FB": "FB_3V3", "SW": "SW_3V3", "CB": "CB_3V3"})
    R("100k", "+24V_DC", "EN_3V3", block="LOGIC")
    R("8.87k", "EN_3V3", "GND", block="LOGIC")
    C("100nF/50V", "CB_3V3", "SW_3V3", block="LOGIC")
    d.part("Device:D_Schottky", "D", "SS16 (catch)", FP["SMA"], lcsc="C64982", block="LOGIC").conn(A="GND", K="SW_3V3")
    d.part("Device:L", "L", "22uH 1.3A (SWPA4030S220MT)", FP["L_3V3"], lcsc="C83472", block="LOGIC").conn(
        {"1": "SW_3V3", "2": "+3V3"})
    R("33.2k", "+3V3", "FB_3V3", block="LOGIC")
    R("10k", "FB_3V3", "GND", block="LOGIC")
    C("22uF/10V", "+3V3", "GND", size="0805", lcsc="C45783", block="LOGIC")
    C("22uF/10V", "+3V3", "GND", size="0805", lcsc="C45783", block="LOGIC")

    # ------------------------------------------------------------------ control: expander + ADCs
    d.block("CONTROL", "TCA9535 0x20 (enables out, faults in, INT -> DC_INT); ADC128D818 0x1D = IMONs + NTC_BOOST, "
                       "0x1F = rail voltages + NTC_AUX (internal 2.56V ref, mode 1)")
    x = d.part("Interface_Expansion:TCA9535PWR", "U", "TCA9535PWR", FP["TSSOP24"], lcsc="C130204", block="CONTROL")
    x.conn({"VCC": "+3V3", "GND": "GND", "SDA": "SDA", "SCL": "SCL", "~{INT}": "DC_INT", "A0": "GND", "A1": "GND", "A2": "GND",
            "P00": "EN_12V", "P01": "EN_53V", "P02": "SHDN_DC1", "P03": "SHDN_DC2", "P04": "SHDN_DC3", "P05": "SHDN_DC4",
            "P06": "SHDN_AUX1", "P07": "SHDN_AUX2",
            "P10": "FLT_DC1", "P11": "FLT_DC2", "P12": "FLT_DC3", "P13": "FLT_DC4", "P14": "FLT_AUX1", "P15": "FLT_AUX2",
            "P16": "FLT_IN", "P17": "PG_53V"})
    C("100nF", "+3V3", "GND", block="CONTROL")
    for n in ("EN_12V", "SHDN_DC1", "SHDN_DC2", "SHDN_DC3", "SHDN_DC4", "SHDN_AUX1", "SHDN_AUX2"):
        R("10k", n, "GND", block="CONTROL")                     # outputs default OFF (TCA9535 pins are inputs at reset)
    R("100k", "EN_53V", "GND", block="CONTROL")
    for n in ("FLT_DC1", "FLT_DC2", "FLT_DC3", "FLT_DC4", "FLT_AUX1", "FLT_AUX2", "FLT_IN", "PG_53V"):
        R("10k", "+3V3", n, block="CONTROL")
    adc_map = {
        "ADC_I": ("GND", ["IMON_DC1", "IMON_DC2", "IMON_DC3", "IMON_DC4", "IMON_AUX1", "IMON_AUX2", "IMON_IN", "NTC_BOOST"]),
        "ADC_V": ("+3V3", ["VS_IN", "VS_12V", "VS_53V", "VS_AUX1", "VS_AUX2", "VS_AUXP1", "VS_AUXP2", "NTC_AUX"]),
    }
    for nm, (a0, chans) in adc_map.items():
        a = d.part("Analog_ADC:ADC128D818", "U", f"ADC128D818CIMT ({nm})", FP["TSSOP16"], lcsc="C139062", block="CONTROL")
        a.conn({"V+": "+3V3", "GND": "GND", "SDA": "SDA", "SCL": "SCL", "A1": "GND", "A0": a0,
                **{f"IN{i}": ch for i, ch in enumerate(chans)}})
        a.NC("VREF", "~{INT}")         # VREF open = internal 2.56V ref; INT unused (firmware polls; KiCad types it push-pull)
        C("1uF", "+3V3", "GND", size="0603", block="CONTROL")
        C("100nF", "+3V3", "GND", block="CONTROL")
    # rail sense dividers (FS 2.56V): VIN 31V, 12V 17V, 53V 64V, AUX 28V
    for (rail, net, top) in (("+24V_P", "VS_IN", "110k"), ("+12V", "VS_12V", "56k"), ("+53V", "VS_53V", "240k"),
                             ("VAUX1", "VS_AUX1", "100k"), ("VAUX2", "VS_AUX2", "100k"),
                             ("PORT_AUX1", "VS_AUXP1", "100k"), ("PORT_AUX2", "VS_AUXP2", "100k")):
        R(top, rail, net, size="0603", block="CONTROL")
        R("10k", net, "GND", block="CONTROL")
        C("100nF", net, "GND", block="CONTROL")
    # NTCs (10k B3950, 0603) on the two hottest converters: boost FET/diode and the AUX pair
    for n in ("NTC_BOOST", "NTC_AUX"):
        R("10k", "+3V3", n, block="CONTROL")
        d.part("Device:Thermistor_NTC", "TH", "10k B3950 1%", FP["NTC"], lcsc="C279936", block="CONTROL").conn(
            {"1": n, "2": "GND"})
        C("100nF", n, "GND", block="CONTROL")

    # ------------------------------------------------------------------ 12 V buck
    d.block("12V", "LMR33630ADDA 400kHz, TI Table 9-2 row 12V: 15uH, 4x22uF, RFBT 100k / RFBB 9.09k; EN from TCA9535 P00")
    u = d.part("Regulator_Switching:LMR33630ADDA", "U", "LMR33630ADDAR", FP["LMR33630"], lcsc="C841384", block="12V",
               Datasheet=DS["LMR33630"])
    u.conn({"VIN": "+24V_P", "EN": "EN_12V", "GND": "GND", "BOOT": "BOOT_12V", "SW": "SW_12V", "FB": "FB_12V",
            "VCC": "VCC_12V"})
    u.NC("PG")
    for _ in range(2):
        C("10uF/50V", "+24V_P", "GND", size="1210", lcsc="C337485", block="12V")
    C("220nF/50V", "+24V_P", "GND", size="0603", block="12V")
    C("100nF/16V", "BOOT_12V", "SW_12V", block="12V")
    C("1uF/16V", "VCC_12V", "GND", block="12V")
    d.part("Device:L", "L", "15uH 6A (SRP7050TA-150M)", FP["L_12V"], lcsc="C2045384", block="12V").conn(
        {"1": "SW_12V", "2": "+12V"})
    R("100k", "+12V", "FB_12V", block="12V")
    R("9.09k", "FB_12V", "GND", block="12V")
    for _ in range(4):
        C("22uF/25V", "+12V", "GND", size="1210", lcsc="C52306", block="12V")

    # ------------------------------------------------------------------ 53.5 V boost
    d.block("53V5", "LM5155 boost 300kHz, 22uH, Rs 12mR + RSL 680R (slope), AOD66923 100V FET, SS10100 diode; "
                    "53.5V (JP1 open) / 48V (JP1 closed); OVP = 110% of set point; EN from TCA9535 P01")
    u = d.part("dc:LM5155DSS", "U", "LM5155DSSR", FP["LM5155"], lcsc="C545416", block="53V5", Datasheet=DS["LM5155"])
    u.conn({"BIAS": "+24V_P", "VCC": "VCC_B", "GATE": "GATE_B", "PGND": "GND", "CS": "CS_B", "COMP": "COMP_B",
            "AGND": "GND", "FB": "FB_B", "SS": "SS_B", "RT": "RT_B", "PGOOD": "PG_53V", "UVLO/EN/SYNC": "UVLO_B", "EP": "GND"})
    C("100nF/50V", "+24V_P", "GND", block="53V5")                # CBIAS
    C("1uF/16V", "VCC_B", "GND", size="0603", block="53V5")      # CVCC
    R("10k", "EN_53V", "UVLO_B", block="53V5")                   # 3.3V * 100k/110k = 3.0V > 1.5V UVLO
    R("100k", "UVLO_B", "GND", block="53V5")
    R("73.2k", "RT_B", "GND", block="53V5")                      # Eq 5: 2.21e10/300k - 955 = 72.7k
    C("100nF", "SS_B", "GND", block="53V5")                      # Eq 3: tSS = 5.5ms at 24V in
    R("11.3k", "COMP_B", "CC_B", block="53V5")                   # RCOMP (SNVA824 Eq 24, fc = 6kHz)
    C("15nF", "CC_B", "GND", block="53V5")                       # CCOMP (zero at 0.94kHz)
    C("100pF", "COMP_B", "GND", block="53V5")                    # CHF (pole at fsw/2)
    q = d.part("dc:Q_NMOS_TO252", "Q", "AOD66923 100V 11mR", FP["TO252"], lcsc="C485687", block="53V5")
    q.conn(G="GATE_B", D="SW_B", S="RS_B")
    d.part("Device:R", "R", "12mR 1% 1W (PA2512FKF070R012E)", FP["R2512"], lcsc="C914838", block="53V5").conn(
        {"1": "RS_B", "2": "GND"})
    R("100R", "RS_B", "CSF_B", block="53V5")                     # RF
    C("220pF/50V", "CSF_B", "GND", block="53V5")                 # CF < (1-D)/(3 RF fsw) = 4.1nF
    R("680R", "CSF_B", "CS_B", block="53V5")                     # RSL (slope comp, 30uA ISLOPE)
    d.part("Device:L", "L", "22uH 9A (SRP1265A-220M)", FP["L_BOOST"], lcsc="C2041465", block="53V5").conn(
        {"1": "+24V_P", "2": "SW_B"})
    d.part("Device:D_Schottky", "D", "SS10100-SMC 100V 10A", FP["SMC"], lcsc="C908692", block="53V5").conn(
        A="SW_B", K="+53V")
    for _ in range(2):
        C("10uF/50V", "+24V_P", "GND", size="1210", lcsc="C337485", block="53V5")
    for _ in range(6):
        C("2.2uF/100V", "+53V", "GND", size="1210", lcsc="C153036", block="53V5")
    C("100nF/100V", "+53V", "GND", size="0603", block="53V5")
    d.part("Device:C_Polarized", "C", "47uF/100V", FP["CP10"], lcsc="C87862", block="53V5").conn({"1": "+53V", "2": "GND"})
    # FB: 1 + (470k + 54.9k)/10k = 53.49V; JP1 closed shorts 54.9k -> 1 + 470k/10k = 48.0V
    R("54.9k", "+53V", "FB_B_TAP", size="0603", block="53V5")
    R("470k", "FB_B_TAP", "FB_B", size="0603", block="53V5")
    R("10k", "FB_B", "GND", block="53V5")
    d.part("Jumper:SolderJumper_2_Open", "JP", "48V (close) / 53.5V (open)", FP["JP"], block="53V5").conn(
        {"1": "+53V", "2": "FB_B_TAP"})

    # ------------------------------------------------------------------ AUX buck-boosts
    d.block("AUX", "TPS55288 x2 (I2C 0x74 PFM / 0x75 PFM), 400kHz, 6.8uH, ILIM 8.0A avg, 10mR output shunt (I limit "
                   "<= 6.35A by register); EN = NRST; OE bit defaults 0 -> output off until firmware enables it")
    for i, (mode_r, addr) in ((1, ("6.19k", "0x74")), (2, ("24.9k", "0x75"))):
        s = f"AUX{i}"
        u = d.part("dc:TPS55288RPM", "U", f"TPS55288RPMR ({addr})", FP["TPS55288"], lcsc="C9900282637", block="AUX",
                   Datasheet=DS["TPS55288"])
        u.conn({"VIN": "+24V_P", "EN/UVLO": "NRST", "SCL": "SCL", "SDA": "SDA", "DITH/SYNC": "GND", "FSW": f"FSW_{s}",
                "MODE": f"MODE_{s}", "ILIM": f"ILIM_{s}", "COMP": f"COMP_{s}", "CDC": f"CDC_{s}", "VCC": f"VCC_{s}",
                "AGND": "GND", "PGND": "GND", "DR1H": f"HG_{s}", "DR1L": f"LG_{s}", "BOOT1": f"BT1_{s}", "SW1": f"SW1_{s}",
                "BOOT2": f"BT2_{s}", "SW2": f"SW2_{s}", "VOUT": f"VO_{s}", "ISP": f"VO_{s}", "ISN": f"VAUX{i}"})
        u.NC("FB/INT")                                           # internal feedback: fault flag, read STATUS over I2C
        R("49.9k", f"FSW_{s}", "GND", block="AUX")               # Eq 3: 1000/(0.05*400kHz) = 50k
        R(mode_r, f"MODE_{s}", "GND", block="AUX")               # Table 7-2: internal VCC, address, PFM
        R("41.2k", f"ILIM_{s}", "GND", block="AUX")              # Eq 5: 330000/41.2k = 8.0A average
        R("100k", f"CDC_{s}", "GND", block="AUX")                # as Figure 8-1 (internal CDC, 0V droop comp)
        R("14.3k", f"COMP_{s}", f"CC_{s}", block="AUX")          # Eq 24: RC (fc 10kHz, boost corner)
        C("6.8nF", f"CC_{s}", "GND", block="AUX")                # Eq 25: CC
        C("10pF", f"COMP_{s}", "GND", block="AUX", dnp=True)     # Eq 26: CP < 10pF -> open (footprint kept)
        C("10uF/10V", f"VCC_{s}", "GND", size="0603", block="AUX")   # > 4.7uF required
        C("100nF/16V", f"BT1_{s}", f"SW1_{s}", block="AUX")
        C("100nF/16V", f"BT2_{s}", f"SW2_{s}", block="AUX")
        # buck-leg FETs: two singles (Infineon BSC093N04LS G, 40V, 9.3mR@10V, logic level, TDSON-8 5x6) so the
        # SW1 node is one short copper area between the high-side sources and the low-side drain tab
        d.part("Transistor_FET:BSC028N06LS3", "Q", f"BSC093N04LSG HS ({s})", FP["TDSON8"], lcsc="C148252",
               block="AUX").conn(G=f"HG_{s}", D="+24V_P", S=f"SW1_{s}")
        d.part("Transistor_FET:BSC028N06LS3", "Q", f"BSC093N04LSG LS ({s})", FP["TDSON8"], lcsc="C148252",
               block="AUX").conn(G=f"LG_{s}", D=f"SW1_{s}", S="GND")
        d.part("Device:L", "L", "6.8uH 12A (MWSA1004S-6R8MT)", FP["L_AUX"], lcsc="C408485", block="AUX").conn(
            {"1": f"SW1_{s}", "2": f"SW2_{s}"})
        for _ in range(4):
            C("10uF/50V", "+24V_P", "GND", size="1210", lcsc="C337485", block="AUX")
        C("100nF/50V", "+24V_P", "GND", block="AUX")
        for _ in range(4):
            C("22uF/35V", f"VO_{s}", "GND", size="1210", lcsc="C778721", block="AUX")
        C("100nF/50V", f"VO_{s}", "GND", block="AUX")
        d.part("Device:R", "R", "10mR 1% 1W (25121WF100MT4E)", FP["R2512"], lcsc="C127692", block="AUX").conn(
            {"1": f"VO_{s}", "2": f"VAUX{i}"})
        C("22uF/35V", f"VAUX{i}", "GND", size="1210", lcsc="C778721", block="AUX")

    # ------------------------------------------------------------------ port eFuses + jack connector
    d.block("PORTS", "TPS16630 per jack: SHDN from TCA9535 (10k pull-down = off), UVLO = NRST (all off in reset), "
                     "OVP divider, latch-off on fault (MODE open), IMON -> ADC. J3 = H12 to the panel jacks")
    ports = [  # name, rail, port net, ILIM, IMON R, OVP top (bottom 10k), out-cap
        ("DC1", "+12V", "PORT_DC1", "12k", "45.3k", "105k"), ("DC2", "+12V", "PORT_DC2", "12k", "45.3k", "105k"),
        ("DC3", "+53V", "PORT_DC3", "11.3k", "45.3k", "475k"), ("DC4", "+53V", "PORT_DC4", "11.3k", "45.3k", "475k"),
        ("AUX1", "VAUX1", "PORT_AUX1", "3.6k", "16.5k", "182k"), ("AUX2", "VAUX2", "PORT_AUX2", "3.6k", "16.5k", "182k"),
    ]
    for (p, rail, out, rlim, rimon, rovp) in ports:
        u = d.part("dc:TPS16630PWP", "U", f"TPS16630PWPR ({p})", FP["EFUSE_B"], lcsc="C1849461", block="PORTS",
                   Datasheet=DS["TPS1663"])
        u.conn({"IN": rail, "P_IN": rail, "OUT": out, "UVLO": "NRST", "OVP": f"OV_{p}", "dVdT": f"DVDT_{p}",
                "ILIM": f"EILIM_{p}", "IMON": f"IMON_{p}", "FLT": f"FLT_{p}", "SHDN": f"SHDN_{p}", "GND": "GND", "EP": "GND"})
        u.NC("MODE", "PGOOD", "4", "5", "17")                   # MODE open = latch off after a fault
        C("100nF/100V", rail, "GND", size="0603", block="PORTS")
        R(rovp, rail, f"OV_{p}", size="0603", block="PORTS")
        R("10k", f"OV_{p}", "GND", block="PORTS")
        C("22nF", f"DVDT_{p}", "GND", block="PORTS")
        R(rlim, f"EILIM_{p}", "GND", block="PORTS")
        R(rimon, f"IMON_{p}", "GND", block="PORTS")
        C("1nF", f"IMON_{p}", "GND", block="PORTS")
        d.part("Device:D_Schottky", "D", "SS110 (out clamp)", FP["SMA"], lcsc="C2482", block="PORTS").conn(A="GND", K=out)
        C("1uF/100V", out, "GND", size="1206", lcsc="C13832", block="PORTS")
    d.part("Connector_Generic:Conn_02x06_Top_Bottom", "J", "JACKS (H12) Micro-Fit 2x6", FP["MF12"], lcsc="C485572",
           block="PORTS").conn({"1": "PORT_DC1", "2": "PORT_DC2", "3": "PORT_DC3", "4": "PORT_DC4", "5": "PORT_AUX1",
                                "6": "PORT_AUX2", **{str(n): "GND" for n in range(7, 13)}})

    # ------------------------------------------------------------------ mechanical / flags
    d.block("MECH", "4 x M3 at 4mm from the corners (bonded to CGND, 1M || 1nF to GND)")
    for _ in range(4):
        d.part("Mechanical:MountingHole_Pad", "H", "M3", FP["HOLE"], block="MECH").conn({"1": "CGND"})
    C("1nF/2kV", "GND", "CGND", size="1206", lcsc="C9196", block="MECH")
    R("1M", "GND", "CGND", size="0603", block="MECH")
    for net in ("+24V_F", "+24V_DC", "GND", "+3V3", "+12V", "+53V", "VAUX1", "VAUX2", "CGND"):
        d.part("power:PWR_FLAG", "#FLG", "PWR_FLAG", "", block="MECH").conn({"1": net})

    d.note("DC v0.1 - design notes (details and every calculation in DESIGN.md)\n"
           "- Power-up: TCA9535 pins are inputs -> EN_12V/EN_53V/SHDN_x pulled low; NRST pulled low; TPS55288 OE=0.\n"
           "- Firmware enable order for a port: rail on -> read rail voltage (ADC 0x1F) -> check the port side is not\n"
           "  back-fed (AUX: VS_AUXPx) -> SHDN_x high. AUX: write VREF/INTFB, OE=1, verify VS_AUXx, then SHDN_AUXx.\n"
           "- 100W budget: sum of IMON x rail voltage (ADC 0x1D x 0x1F), AUX shed first; input eFuse = 6.0A hard cap.\n"
           "- 53.5V / 48V: JP1 (solder jumper, open = 53.5V). Port OVP 58.2V either way; boost OVP 110% of set point.")
    return d


if __name__ == "__main__":
    write_symbols(HERE / "dc.kicad_sym")
    write_footprints(HERE / "dc.pretty")
    d = build()
    out = d.write(HERE)
    print("wrote", out)
