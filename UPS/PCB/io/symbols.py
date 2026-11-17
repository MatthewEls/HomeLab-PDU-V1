"""
Hand-written KiCad 9 symbols for the IO board (and the PD30 carrier card), from the datasheet pin tables.
Run by io_design.py / pd30_design.py: writes io.kicad_sym next to this file.

  TPS16630PWP  TI SLVSET9G Table 5-1 (HTSSOP-20 PWP column; PowerPAD = pad 21 -> GND)
  TPS55288RPM  TI SLVSF01B Table 5-1 (VQFN-HR-26 RPM; footprint copied from DC: io.pretty/Texas_RPM0026A)
  TPS25751D    TI SLVSH93A Table 5-1 (WQFN-38 REF, 2 EP). The KiCad REF0038A footprint merges the multi-pin
               power pins into one pad each (PPHV 20-22 -> 20, VBUS_IN 23-25 -> 23, VBUS 32-33 -> 32,
               PP5V 34-35 -> 34), so the symbol carries one pin per merged pad; pad 39 = GND EP, 40 = DRAIN EP.
               Footprint: io.pretty copy with pads 20 / 23 1.15 mm tall (0.175 mm gap instead of 0.125)
  TVS2200      TI SLVSE34 pin table (WSON-6 DRV: 1-3 GND, 4-6 IN, 7 EP)
  LM5148       TI SNVSC01 Table 6-1 (VQFN-24 RGY; EP = pad 25)
  TPS2557      TI SLVS931B pin table (SON-8 DRB; PowerPAD = pad 9)
  IP6520T      Injoinic IP6520T V1.00 section 6 (ESOP-8; EPAD = pad 9 = PGND)
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent

# name: (footprint, [(side, number, name, type), ...]); side L/R/B (bottom) / T (top)
SYMS = {
    "TPS16630PWP": ("Package_SO:HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm_Mask2.75x3.43mm_ThermalVias", [
        ("L", "1", "IN", "power_in"), ("L", "2", "IN", "power_in"), ("L", "3", "IN", "power_in"),
        ("L", "6", "P_IN", "power_in"), ("L", "7", "UVLO", "input"), ("L", "8", "OVP", "input"),
        ("L", "13", "SHDN", "input"), ("L", "12", "MODE", "input"), ("L", "10", "dVdT", "passive"),
        ("L", "11", "ILIM", "passive"),
        ("R", "18", "OUT", "passive"), ("R", "19", "OUT", "passive"), ("R", "20", "OUT", "passive"),
        ("R", "14", "IMON", "output"), ("R", "15", "~{FLT}", "open_collector"), ("R", "16", "PGOOD", "open_collector"),
        ("R", "4", "NC", "no_connect"), ("R", "5", "NC", "no_connect"), ("R", "17", "NC", "no_connect"),
        ("B", "9", "GND", "power_in"), ("B", "21", "EP", "passive")]),
    "TPS55288RPM": ("io:Texas_RPM0026A_VQFN-HR-26_4x3.5mm", [
        ("L", "3", "VIN", "power_in"), ("L", "4", "EN/UVLO", "input"), ("L", "5", "SCL", "input"),
        ("L", "6", "SDA", "bidirectional"), ("L", "7", "DITH/SYNC", "passive"), ("L", "8", "FSW", "passive"),
        ("L", "15", "MODE", "passive"), ("L", "17", "ILIM", "passive"), ("L", "18", "COMP", "passive"),
        ("L", "16", "CDC", "passive"), ("L", "14", "FB/INT", "passive"), ("L", "19", "VCC", "power_out"),
        ("R", "2", "DR1H", "output"), ("R", "1", "DR1L", "output"), ("R", "22", "BOOT1", "passive"),
        ("R", "23", "SW1", "passive"), ("R", "20", "BOOT2", "passive"), ("R", "21", "SW2", "passive"),
        ("R", "25", "SW2", "passive"), ("R", "11", "VOUT", "passive"), ("R", "26", "VOUT", "passive"),
        ("R", "12", "ISP", "input"), ("R", "13", "ISN", "input"),
        ("B", "10", "AGND", "power_in"), ("B", "9", "PGND", "power_in"), ("B", "24", "PGND", "passive")]),
    "TPS25751D": ("io:Texas_REF0038A_WQFN-38-2EP_6x4mm_P0.4_IO", [
        ("L", "38", "VIN_3V3", "power_in"), ("L", "34", "PP5V", "power_in"), ("L", "20", "PPHV", "passive"),
        ("L", "2", "ADCIN1", "input"), ("L", "3", "ADCIN2", "input"), ("L", "9", "I2Ct_SCL", "input"),
        ("L", "8", "I2Ct_SDA", "bidirectional"), ("L", "10", "~{I2Ct_IRQ}", "open_collector"),
        ("L", "17", "I2Cc_SCL", "passive"), ("L", "16", "I2Cc_SDA", "passive"), ("L", "18", "~{I2Cc_IRQ}", "input"),
        ("L", "1", "LDO_3V3", "power_out"), ("L", "4", "LDO_1V5", "power_out"),
        ("R", "23", "VBUS_IN", "passive"), ("R", "32", "VBUS", "passive"), ("R", "28", "CC1", "bidirectional"),
        ("R", "29", "CC2", "bidirectional"), ("R", "5", "GPIO0", "bidirectional"), ("R", "6", "GPIO1", "bidirectional"),
        ("R", "7", "GPIO2", "bidirectional"), ("R", "19", "GPIO3", "passive"),
        ("R", "26", "GPIO4/USB_P", "bidirectional"), ("R", "27", "GPIO5/USB_N", "bidirectional"),
        ("R", "37", "GPIO6", "passive"), ("R", "36", "GPIO7", "passive"), ("R", "13", "GPIO11", "passive"),
        ("B", "11", "GND", "power_in"), ("B", "12", "GND", "passive"), ("B", "14", "GND", "passive"),
        ("B", "31", "GND", "passive"), ("B", "39", "GND_PAD", "passive"),
        ("B", "15", "DRAIN", "passive"), ("B", "30", "DRAIN", "passive"), ("B", "40", "DRAIN_PAD", "passive")]),
    "TVS2200": ("Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm", [
        ("L", "4", "IN", "passive"), ("L", "5", "IN", "passive"), ("L", "6", "IN", "passive"),
        ("R", "1", "GND", "passive"), ("R", "2", "GND", "passive"), ("R", "3", "GND", "passive"),
        ("B", "7", "EP", "passive")]),
    "LM5148": ("Package_DFN_QFN:Texas_RGY_R-PVQFN-N24_EP2.05x3.1mm_ThermalVias", [
        ("L", "12", "VIN", "power_in"), ("L", "19", "EN", "input"), ("L", "16", "VCCX", "power_in"),
        ("L", "3", "CNFG", "passive"), ("L", "4", "RT", "passive"), ("L", "5", "EXTCOMP", "passive"),
        ("L", "6", "FB", "input"), ("L", "18", "PFM/SYNC", "input"), ("L", "8", "VDDA", "power_out"),
        ("L", "9", "VCC", "power_out"),
        ("R", "15", "CBOOT", "passive"), ("R", "13", "HO", "output"), ("R", "14", "SW", "passive"),
        ("R", "11", "LO", "output"), ("R", "20", "ISNS+", "input"), ("R", "21", "VOUT", "input"),
        ("R", "17", "PG", "open_collector"),
        ("B", "7", "AGND", "power_in"), ("B", "10", "PGND", "power_in"), ("B", "25", "EP", "passive"),
        ("B", "1", "NC", "passive"), ("B", "2", "NC", "passive"), ("B", "22", "NC", "passive"),
        ("B", "23", "NC", "passive"), ("B", "24", "NC", "passive")]),
    "TPS2557": ("Package_SON:VSON-8-1EP_3x3mm_P0.65mm_EP1.65x2.4mm_ThermalVias", [
        ("L", "2", "IN", "power_in"), ("L", "3", "IN", "power_in"), ("L", "4", "EN", "input"),
        ("L", "5", "ILIM", "passive"),
        ("R", "6", "OUT", "passive"), ("R", "7", "OUT", "passive"), ("R", "8", "~{FAULT}", "open_collector"),
        ("B", "1", "GND", "power_in"), ("B", "9", "EP", "passive")]),
    "IP6520T": ("Package_SO:HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm_ThermalVias", [
        ("L", "2", "VIN", "power_in"), ("L", "4", "BST", "passive"), ("L", "3", "SW", "passive"),
        ("R", "1", "VOUT", "input"), ("R", "5", "DM", "bidirectional"), ("R", "6", "DP", "bidirectional"),
        ("R", "7", "CC1", "bidirectional"), ("R", "8", "CC2", "bidirectional"),
        ("B", "9", "PGND", "power_in")]),
}
P = 2.54


def _pin(typ, x, y, ang, name, num):
    return (f'\t\t\t(pin {typ} line (at {x:.2f} {y:.2f} {ang}) (length 2.54)\n'
            f'\t\t\t\t(name "{name}" (effects (font (size 1.27 1.27))))\n'
            f'\t\t\t\t(number "{num}" (effects (font (size 1.27 1.27)))))\n')


def symbol(name, fp, pins):
    L = [p for p in pins if p[0] == "L"]
    R = [p for p in pins if p[0] == "R"]
    B = [p for p in pins if p[0] == "B"]
    rows = max(len(L), len(R))
    w = max(15.24, (len(B) + 1) * P)
    w = round(w / P / 2) * P * 2
    h = (rows + 1) * P
    top = round(h / 2 / P) * P
    out = [f'\t(symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n',
           f'\t\t(property "Reference" "U" (at {-w/2:.2f} {top + 1.27:.2f} 0) (effects (font (size 1.27 1.27)) (justify left)))\n',
           f'\t\t(property "Value" "{name}" (at {-w/2:.2f} {-top - 3.81:.2f} 0) (effects (font (size 1.27 1.27)) (justify left)))\n',
           f'\t\t(property "Footprint" "{fp}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n',
           f'\t\t(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n',
           f'\t\t(property "Description" "{name} (hand-written from datasheet pin table)" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n',
           f'\t\t(symbol "{name}_0_1"\n\t\t\t(rectangle (start {-w/2:.2f} {top:.2f}) (end {w/2:.2f} {-top:.2f})\n'
           f'\t\t\t\t(stroke (width 0.254) (type default)) (fill (type background)))\n\t\t)\n',
           f'\t\t(symbol "{name}_1_1"\n']
    for i, (_, num, nm, typ) in enumerate(L):
        out.append(_pin(typ, -w / 2 - P, top - P * (i + 1), 0, nm, num))
    for i, (_, num, nm, typ) in enumerate(R):
        out.append(_pin(typ, w / 2 + P, top - P * (i + 1), 180, nm, num))
    x0 = -(len(B) - 1) * P / 2
    for i, (_, num, nm, typ) in enumerate(B):
        out.append(_pin(typ, x0 + i * P, -top - P, 90, nm, num))
    out.append("\t\t)\n\t)\n")
    return "".join(out)


def write(path=HERE / "io.kicad_sym"):
    txt = '(kicad_symbol_lib (version 20241209) (generator "io_symbols") (generator_version "9.0")\n'
    txt += "".join(symbol(n, fp, p) for n, (fp, p) in SYMS.items()) + ")\n"
    Path(path).write_text(txt)
    tbl = Path(path).parent / "sym-lib-table"
    tbl.write_text('(sym_lib_table\n  (version 7)\n  (lib (name "io")(type "KiCad")(uri "${KIPRJMOD}/io.kicad_sym")'
                   '(options "")(descr "IO board hand-written symbols"))\n)\n')
    return path


if __name__ == "__main__":
    print(write())
