"""
Hand-written symbols for the BANK board (no KiCad library symbol exists for these parts).
Writes bank.kicad_sym next to this file. Pin numbers and names come from the datasheet pin tables:
  BQ76942PFB   - TI SLUSE14B Table 6-1 (TQFP-48, 7 x 7 mm, 0.5 mm pitch)
  TPS16630PWP  - TI SLVSET9G Table 5-1, HTSSOP-20 column (same table the SPDU board used)
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
F = '(effects (font (size 1.27 1.27)))'


def pin(typ, x, y, ang, name, num, hide=False):
    h = " hide" if hide else ""
    return (f'\t\t\t(pin {typ} line (at {x:.2f} {y:.2f} {ang}) (length 2.54){h} '
            f'(name "{name}" {F}) (number "{num}" {F}))')


def symbol(name, value, footprint, datasheet, descr, left, right, bottom=(), top=(), width=12.7):
    """left/right/bottom/top: lists of (number, name, type); None = gap."""
    n = max(len(left), len(right))
    h = (n + 1) * 2.54
    y0 = h / 2
    pins = []
    for i, p in enumerate(left):
        if p:
            pins.append(pin(p[2], -width - 2.54, y0 - (i + 1) * 2.54, 0, p[1], p[0]))
    for i, p in enumerate(right):
        if p:
            pins.append(pin(p[2], width + 2.54, y0 - (i + 1) * 2.54, 180, p[1], p[0]))
    for i, p in enumerate(bottom):
        if p:
            x = (i - (len(bottom) - 1) / 2) * 2.54
            pins.append(pin(p[2], x, -y0 - 2.54, 90, p[1], p[0]))
    for i, p in enumerate(top):
        if p:
            x = (i - (len(top) - 1) / 2) * 2.54
            pins.append(pin(p[2], x, y0 + 2.54, 270, p[1], p[0]))
    # snap the body to the 1.27 grid
    yb = round(y0 / 1.27) * 1.27
    return f"""	(symbol "{name}"
		(pin_names (offset 1.016))
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(property "Reference" "U" (at {-width:.2f} {yb + 1.27:.2f} 0) {F})
		(property "Value" "{value}" (at {-width:.2f} {-yb - 1.27:.2f} 0) {F})
		(property "Footprint" "{footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
		(property "Datasheet" "{datasheet}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
		(property "Description" "{descr}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
		(symbol "{name}_0_1"
			(rectangle (start {-width:.2f} {yb:.2f}) (end {width:.2f} {-yb:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))
		)
		(symbol "{name}_1_1"
{chr(10).join(pins)}
		)
		(embedded_fonts no)
	)
"""


# BQ76942 TQFP-48 (SLUSE14B Table 6-1). Types follow the table's I/O column.
BQ_LEFT = [("48", "VC10", "input"), ("2", "VC9", "input"), ("4", "VC8", "input"), ("6", "VC7", "input"),
           ("8", "VC6", "input"), ("10", "VC5", "input"), ("12", "VC4", "input"), ("13", "VC3", "input"),
           ("14", "VC2", "input"), ("15", "VC1", "input"), ("16", "VC0", "input"), None,
           ("18", "SRP", "input"), ("20", "SRN", "input"), None,
           ("21", "TS1", "bidirectional"), ("22", "TS2", "bidirectional"), ("23", "TS3", "bidirectional"), None,
           ("1", "NC", "no_connect"), ("3", "NC", "no_connect"), ("5", "NC", "no_connect"), ("7", "NC", "no_connect"),
           ("9", "NC", "no_connect"), ("11", "NC", "no_connect"), ("19", "NC", "no_connect"), ("44", "NC", "no_connect")]
BQ_RIGHT = [("47", "BAT", "power_in"), ("46", "CP1", "passive"), ("45", "CHG", "output"), ("43", "DSG", "output"),
            ("42", "PACK", "input"), ("41", "LD", "bidirectional"), ("40", "PCHG", "output"), ("39", "PDSG", "output"),
            ("38", "FUSE", "bidirectional"), None,
            ("37", "BREG", "output"), ("36", "REGIN", "power_in"), ("35", "REG1", "power_out"),
            ("34", "REG2", "power_out"), ("24", "REG18", "power_out"), None,
            ("27", "SDA", "bidirectional"), ("26", "SCL", "bidirectional"), ("25", "ALERT", "bidirectional"),
            ("28", "HDQ", "bidirectional"), ("29", "CFETOFF", "bidirectional"), ("30", "DFETOFF", "bidirectional"),
            ("31", "DCHG", "bidirectional"), ("32", "DDSG", "bidirectional"), ("33", "RST_SHUT", "input")]
BQ_BOTTOM = [("17", "VSS", "power_in")]

# TPS16630 HTSSOP-20 (SLVSET9G Table 5-1, PWP column). EP = PowerPAD -> GND.
TPS_LEFT = [("1", "IN", "power_in"), ("2", "IN", "power_in"), ("3", "IN", "power_in"), ("6", "P_IN", "power_in"), None,
            ("7", "UVLO", "input"), ("8", "OVP", "input"), ("13", "~{SHDN}", "input"), ("12", "MODE", "input"), None,
            ("4", "NC", "no_connect"), ("5", "NC", "no_connect"), ("17", "NC", "no_connect")]
TPS_RIGHT = [("18", "OUT", "passive"), ("19", "OUT", "passive"), ("20", "OUT", "passive"), None,
             ("14", "IMON", "output"), ("15", "~{FLT}", "open_collector"), ("16", "PGOOD", "open_collector"), None,
             ("10", "dVdT", "passive"), ("11", "ILIM", "passive")]
TPS_BOTTOM = [("9", "GND", "power_in"), ("21", "EP", "passive")]


def write():
    out = "(kicad_symbol_lib\n\t(version 20241209)\n\t(generator \"bank_symbols.py\")\n\t(generator_version \"9.0\")\n"
    out += symbol("BQ76942PFB", "BQ76942PFBR", "Package_QFP:TQFP-48_7x7mm_P0.5mm",
                  "https://www.ti.com/lit/ds/symlink/bq76942.pdf",
                  "3-10S Li-ion/LiFePO4 battery monitor and protector, high-side NFET drivers. Pins per SLUSE14B Table 6-1",
                  BQ_LEFT, BQ_RIGHT, BQ_BOTTOM, width=15.24)
    out += symbol("TPS16630PWP", "TPS16630PWPR",
                  "Package_SO:HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm_Mask2.4x3.7mm",
                  "https://www.ti.com/lit/ds/symlink/tps1663.pdf",
                  "60V 6A eFuse, adjustable ILIM/UVLO/OVP, IMON, HTSSOP-20 (PWP). Pins per SLVSET9G Table 5-1",
                  TPS_LEFT, TPS_RIGHT, TPS_BOTTOM, width=10.16)
    out += ")\n"
    (HERE / "bank.kicad_sym").write_text(out)
    (HERE / "sym-lib-table").write_text(
        '(sym_lib_table\n  (version 7)\n  (lib (name "bank")(type "KiCad")(uri "${KIPRJMOD}/bank.kicad_sym")(options "")'
        '(descr "BANK hand-written symbols (BQ76942 PFB, TPS16630 PWP)"))\n)\n')


if __name__ == "__main__":
    write()
