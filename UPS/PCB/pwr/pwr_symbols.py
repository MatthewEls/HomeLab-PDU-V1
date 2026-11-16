"""
Hand-written symbols and footprints for the PWR board (parts with no KiCad 9 library symbol/footprint).
Writes pwr.kicad_sym, pwr.pretty/ and the sym/fp-lib-tables next to this file.

Pin numbers come from the datasheet pin tables (checked against the footprint pads by pwr_design.py):
  BQ25822RRV   - TI SLUSG44A (Oct 2025) Table 4-1, VQFN-36 RRV0036A 5 x 6 mm, pad 37 = thermal pad (PGND)
  LM5069MM     - TI SNVS452G Pin Functions, VSSOP-10 (DGS)
  TPS3420DDRY  - TI SBVS211B Pin Functions (TPS3420/21 column), USON-6 (DRY)
Footprint:
  XFCN_T44007  - XFCN drawing T44007 rev A1 (2023-09-20): 4 legs, PCB layout 5.00 x 10.10 mm, hole dia 1.80 mm,
                 body 9.5 x 11.1 mm, M4-6H thread, 60 A, 1.2 Nm.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
F = '(effects (font (size 1.27 1.27)))'


def _pin(typ, x, y, ang, name, num):
    return (f'\t\t\t(pin {typ} line (at {x:.2f} {y:.2f} {ang}) (length 2.54) '
            f'(name "{name}" {F}) (number "{num}" {F}))')


def symbol(name, value, footprint, datasheet, descr, left, right, bottom=(), top=(), width=12.7):
    """left/right/bottom/top: lists of (number, name, electrical type); None leaves a gap."""
    n = max(len(left), len(right))
    y0 = round(((n + 1) * 2.54 / 2) / 2.54) * 2.54
    pins = []
    for i, p in enumerate(left):
        if p:
            pins.append(_pin(p[2], -width - 2.54, y0 - (i + 1) * 2.54, 0, p[1], p[0]))
    for i, p in enumerate(right):
        if p:
            pins.append(_pin(p[2], width + 2.54, y0 - (i + 1) * 2.54, 180, p[1], p[0]))
    for i, p in enumerate(bottom):
        if p:
            pins.append(_pin(p[2], (i - (len(bottom) - 1) / 2) * 2.54, -y0 - 2.54, 90, p[1], p[0]))
    for i, p in enumerate(top):
        if p:
            pins.append(_pin(p[2], (i - (len(top) - 1) / 2) * 2.54, y0 + 2.54, 270, p[1], p[0]))
    return f"""	(symbol "{name}"
		(pin_names (offset 1.016))
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(property "Reference" "U" (at {-width:.2f} {y0 + 1.27:.2f} 0) {F})
		(property "Value" "{value}" (at {-width:.2f} {-y0 - 1.27:.2f} 0) {F})
		(property "Footprint" "{footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
		(property "Datasheet" "{datasheet}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
		(property "Description" "{descr}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
		(symbol "{name}_0_1"
			(rectangle (start {-width:.2f} {y0:.2f}) (end {width:.2f} {-y0:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))
		)
		(symbol "{name}_1_1"
{chr(10).join(pins)}
		)
		(embedded_fonts no)
	)
"""


# ---------------------------------------------------------------- BQ25822 (SLUSG44A Table 4-1)
BQ_LEFT = [("32", "VAC", "power_in"), ("33", "VAC", "power_in"), ("34", "ACUV", "input"), ("35", "ACOV", "input"), None,
           ("30", "ACP", "input"), ("29", "ACN", "input"), None,
           ("14", "SRP", "input"), ("13", "SRN", "input"), ("18", "VLSNS", "input"), None,
           ("12", "FB", "input"), ("11", "FBG", "passive"), None,
           ("9", "ICHG", "passive"), ("10", "ILIM_HIZ", "passive"), ("17", "MODE", "passive"),
           ("36", "FSW_SYNC", "passive"), ("8", "TS", "input")]
BQ_RIGHT = [("23", "DRV_SUP", "power_in"), ("24", "REGN", "power_out"), None,
            ("26", "BTST1", "passive"), ("27", "HIDRV1", "output"), ("28", "SW1", "passive"), ("25", "LODRV1", "output"), None,
            ("1", "SCL", "input"), ("2", "SDA", "bidirectional"), ("3", "~{INT}", "open_collector"), None,
            ("4", "~{STAT1}", "open_collector"), ("5", "~{STAT2}", "open_collector"), ("6", "~{PG}", "open_collector"),
            ("7", "~{CE}", "input"), None,
            ("15", "NC", "no_connect"), ("16", "NC", "no_connect"), ("19", "NC", "no_connect")]
BQ_BOTTOM = [("22", "PGND", "power_in"), ("37", "PGND", "power_in"), ("20", "NC", "no_connect"),
             ("21", "NC", "no_connect"), ("31", "NC", "no_connect")]

# ---------------------------------------------------------------- LM5069 (SNVS452G pin functions, DGS VSSOP-10)
LM_LEFT = [("2", "VIN", "power_in"), ("1", "SENSE", "input"), ("3", "UVLO", "input"), ("4", "OVLO", "input"),
           ("7", "PWR", "passive"), ("6", "TIMER", "passive")]
LM_RIGHT = [("10", "GATE", "output"), ("9", "OUT", "input"), ("8", "PGD", "open_collector"), None, None, ("5", "GND", "power_in")]

# ---------------------------------------------------------------- TPS3420 (SBVS211B pin functions, DRY USON-6)
TP_LEFT = [("4", "VCC", "power_in"), ("3", "~{PB1}", "input"), ("6", "~{PB2}", "input"), ("5", "TS", "input")]
TP_RIGHT = [("1", "~{RST}", "open_collector"), None, None, ("2", "GND", "power_in")]


def write_symbols():
    body = "(kicad_symbol_lib\n\t(version 20241209)\n\t(generator \"pwr_symbols.py\")\n\t(generator_version \"9.0\")\n"
    body += symbol("BQ25822", "BQ25822RRVR", "Package_DFN_QFN:QFN-36-1EP_5x6mm_P0.5mm_EP3.6x4.6mm_ThermalVias",
                   "https://www.ti.com/lit/ds/symlink/bq25822.pdf",
                   "70V bidirectional buck charge controller with reverse (boost) backup, I2C 0x6B, VQFN-36 5x6",
                   BQ_LEFT, BQ_RIGHT, bottom=BQ_BOTTOM, width=15.24)
    body += symbol("LM5069", "LM5069MM-2", "Package_SO:VSSOP-10_3x3mm_P0.5mm", "https://www.ti.com/lit/ds/symlink/lm5069.pdf",
                   "9-80V hot-swap controller with power limiting, auto-retry (-2), VSSOP-10", LM_LEFT, LM_RIGHT, width=10.16)
    body += symbol("TPS3420", "TPS3420DDRYT", "Package_SON:Texas_USON-6_1x1.45mm_P0.5mm_SMD",
                   "https://www.ti.com/lit/ds/symlink/tps3420.pdf",
                   "Dual-input push-button reset timer, 12.5 s (TS=VCC) / 7.5 s (TS=GND), USON-6", TP_LEFT, TP_RIGHT, width=7.62)
    body += ")\n"
    (HERE / "pwr.kicad_sym").write_text(body)


def write_footprints():
    pretty = HERE / "pwr.pretty"
    pretty.mkdir(exist_ok=True)
    pads = ""
    for x in (-2.5, 2.5):
        for y in (-5.05, 5.05):
            pads += (f'\t(pad "1" thru_hole circle (at {x} {y}) (size 3.2 3.2) (drill 1.8) '
                     f'(layers "*.Cu" "*.Mask") (remove_unused_layers no))\n')
    fp = f"""(footprint "XFCN_T44007_M4"
	(version 20241229)
	(generator "pwr_symbols.py")
	(layer "F.Cu")
	(descr "XFCN T44007 M4 PCB solder terminal, 60 A, 4 legs on a 5.00 x 10.10 mm grid, hole 1.80 mm (XFCN drawing T44007 rev A1). LCSC C481455")
	(tags "M4 power terminal ring lug XFCN T44007")
	(property "Reference" "REF**" (at 0 -7.2 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
	(property "Value" "XFCN_T44007_M4" (at 0 7.2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
	(attr through_hole)
	(fp_rect (start -4.75 -5.55) (end 4.75 5.55) (stroke (width 0.1) (type default)) (fill no) (layer "F.Fab"))
	(fp_circle (center 0 0) (end 2 0) (stroke (width 0.1) (type default)) (fill no) (layer "F.Fab"))
	(fp_rect (start -4.85 -6.85) (end 4.85 6.85) (stroke (width 0.12) (type default)) (fill no) (layer "F.SilkS"))
	(fp_rect (start -5.1 -7.1) (end 5.1 7.1) (stroke (width 0.05) (type default)) (fill no) (layer "F.CrtYd"))
	(fp_text user "M4" (at 0 0 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
{pads})
"""
    (pretty / "XFCN_T44007_M4.kicad_mod").write_text(fp)


def write_tables():
    (HERE / "sym-lib-table").write_text(
        '(sym_lib_table\n  (version 7)\n  (lib (name "pwr")(type "KiCad")(uri "${KIPRJMOD}/pwr.kicad_sym")(options "")'
        '(descr "PWR hand-written symbols (BQ25822, LM5069, TPS3420)"))\n)\n')
    (HERE / "fp-lib-table").write_text(
        '(fp_lib_table\n  (version 7)\n  (lib (name "pwr")(type "KiCad")(uri "${KIPRJMOD}/pwr.pretty")(options "")'
        '(descr "PWR custom footprints (XFCN T44007 M4 terminal)"))\n)\n')


def write_all():
    write_symbols()
    write_footprints()
    write_tables()


if __name__ == "__main__":
    write_all()
