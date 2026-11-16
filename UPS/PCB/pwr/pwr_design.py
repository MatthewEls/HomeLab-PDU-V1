"""
PWR - UPS power board (shared by the 19" 2U and the 10" 2U; the 10" leaves PSU channel B unpopulated).
See UPS/INTERCONNECT.md sections 2-3 and UPS/PCB/pwr/DESIGN.md (every calculation, with datasheet section).

Blocks
  PSU A / PSU B   ideal-diode OR-ing: LM5050-1 + BSC014N06NS per channel, 1 mOhm shunt + INA228 per channel,
                  DC-OK (Mean Well CN100) in on JST-GH 2, PSU case NTC on JST-PH 2.
                  ** The LTC4370 named in the plan is NOT usable: its VIN/OUT pins are rated 24 V absolute maximum
                  and 18 V operating, the bus is 24 V nominal (HRP-450-24 adjustable to 28.8 V). See DESIGN.md. **
  CHARGER         TI BQ25822 buck charger / reverse-boost backup. 2 + 2 BSC028N06NS, 4.7 uH, 2.5 mOhm RAC_SNS and
                  RBAT_SNS, 200 kHz, DRV_SUP from a local 10 V rail. ACUV/ACOV divider is fed from the PSU side of
                  the OR-ing (BAV70 diode-OR of both PSU inputs) so the hardware switches to battery on mains loss.
                  Reverse mode is only armed (TS released) once firmware has written VSYS_REV = 24.0 V:
                  the BQ25822 POR default is VSYS_REV = 60 V with EN_AUTO_REV = 1.
  PRECHARGE       BAT BUS pre-charge: one-shot (~0.5 s per firmware pulse) P-FET + 100 Ohm + diode from the bus.
  BUS_SW          LM5069-2 hot-swap + IPB120N06S4-H1 + 2 mOhm sense (shared with an INA228). Default OFF.
  AON             always-on taps: +24V_AON to CTRL (J1, 2 A fuse); DC board tap (H5, 10 A fuse + P-FET that
                  force-off opens).
  FORCE-OFF       TPS3420D push-button timer (BTN_SYS held 12.5 s) -> SN74LVC1G74 latch -> BUS_SW off,
                  backup disarmed and charging stopped (TS forced cold), DC tap off. Cleared by firmware or by a
                  power cycle of the board's 3.3 V.
  LOGIC           LMR16006X 24 V -> 10 V (gate drive), TPS563201 10 V -> 3.3 V; TCA9535 (0x20), ADS1115 (0x48).

Run:  /opt/eda/bin/python UPS/PCB/pwr/pwr_design.py   -> pwr.kicad_sch, pwr.kicad_pro, pwr.kicad_sym, pwr.pretty

Connectors
  J1  CTRL (JST-GH 12, mates CTRL J1): 1 +24V_AON 2 +24V_AON 3 GND 4 GND 5 GND 6 SDA 7 SCL 8 PWR_INT
      9 FORCE_OFF 10 ON_BATTERY 11 BTN_SYS 12 GND
  J2  DC tap (H5, Molex Micro-Fit 3.0 2x2 vertical 43045-0412): 1,2 +24V (switched always-on) / 3,4 GND
      (same numbering as DC board J1)
  J3/J4  PSU A / PSU B DC-OK (JST-GH 2): 1 DC_OK 2 GND(-V)
  J5/J6  PSU A / PSU B case NTC (JST-PH 2): 1 NTC 2 GND
  J7..J12 M4 terminals (XFCN T44007): PSU A+, PSU B+, BAT+, BUS_SW+, GND, GND
I2C (CTRL mux channel PWR): BQ25822 0x6B, TCA9535 0x20, INA228 0x40 (PSU A) / 0x41 (PSU B) / 0x44 (BUS_SW),
  ADS1115 0x48.
"""
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
sys.path.insert(0, str(HERE))
os.environ["PICK_CACHE"] = str(HERE / "passives.json")
import pick  # noqa: E402
import pwr_symbols  # noqa: E402
from kigen import Design  # noqa: E402

Design.picker = staticmethod(pick.pick)

FP = {
    "TDSON8": "Package_TO_SOT_SMD:TDSON-8-1", "D2PAK": "Package_TO_SOT_SMD:TO-263-2", "DPAK": "Package_TO_SOT_SMD:TO-252-2",
    "SOT23": "Package_TO_SOT_SMD:SOT-23", "SOT23-6": "Package_TO_SOT_SMD:SOT-23-6", "TSOT6": "Package_TO_SOT_SMD:TSOT-23-6",
    "VSSOP10": "Package_SO:VSSOP-10_3x3mm_P0.5mm", "TSSOP10": "Package_SO:TSSOP-10_3x3mm_P0.5mm",
    "TSSOP24": "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm", "VSSOP8": "Package_SO:VSSOP-8_2.3x2mm_P0.5mm",
    "SMC": "Diode_SMD:D_SMC", "SMB": "Diode_SMD:D_SMB", "SMA": "Diode_SMD:D_SMA", "SOD123": "Diode_SMD:D_SOD-123",
    "R2512": "Resistor_SMD:R_2512_6332Metric", "L_MAIN": "Inductor_SMD:L_Pulse_PA4344",
    "L47": "Inductor_SMD:L_Changjiang_FNR6045S", "L2u2": "Inductor_SMD:L_Changjiang_FNR4030S",
    "CPOLY": "Capacitor_SMD:CP_Elec_8x10", "CBULK": "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
    "F1206": "Fuse:Fuse_1206_3216Metric", "NANO2": "Fuse:Fuse_Littelfuse-NANO2-451_453",
    "NTC0805": "Resistor_SMD:R_0805_2012Metric",
    "GH12": "Connector_JST:JST_GH_BM12B-GHS-TBT_1x12-1MP_P1.25mm_Vertical",
    "GH2": "Connector_JST:JST_GH_BM02B-GHS-TBT_1x02-1MP_P1.25mm_Vertical",
    "PH2": "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
    "MF4": "Connector_Molex:Molex_Micro-Fit_3.0_43045-0412_2x02_P3.00mm_Vertical",
    "M4": "pwr:XFCN_T44007_M4", "HOLE": "MountingHole:MountingHole_3.2mm_M3_Pad_Via",
}
LC = {  # LCSC numbers of the non-generic parts (stock checked 2026-11-16 in the offline JLC database)
    "BQ25822": "C52164977", "LM5069": "C111822", "LM5050": "C473393", "INA228": None, "TCA9535": "C130204",
    "ADS1115": "C37593", "TPS3420": "C2066263", "LVC1G74": "C70285", "LMR16006X": "C87080", "TPS563201": "C116592",
    "BSC028": "C148250", "BSC014": "C113391", "IPB120": "C536548", "NCE60P50K": "C130104", "SI2309": "C431496",
    "2N7002": "C8545", "L_MAIN": "C357285", "L47": "C36414", "L2u2": "C279948",
    "R2m5": "C469429", "R1m": "C7420016", "R2m": "C7420017", "R200_2512": "C25474",
    "SMCJ33A": "C438109", "SMCJ26A": "C438106", "SMBJ33A": "C19077586", "SS16": "C2481", "SS56": "C18199169",
    "BAV70": "C2501", "BZT52C12": "C173429", "CPOLY": "C44606724", "CBULK": "C106666",
    "F2A": "C3105", "F10A": "C44479", "M4": "C481455", "GH12": "C272988", "GH2": "C225118", "PH2": "C131337",
    "MF4": "C277721", "NTC": "C51597",
}


def build():
    d = Design("pwr", "UPS power board (PWR) - shared by 19in (2 PSU) and 10in (PSU A only)", rev="0.1", paper="A0",
               lib_dirs=[HERE])
    R, C = d.R, d.C
    Q = lambda val, lc, blk, fp=FP["SOT23"], sym="Transistor_FET:2N7002", **kw: d.part(sym, "Q", val, fp, lcsc=lc, block=blk, **kw)
    n_ = lambda v, blk, **kw: d.part("Transistor_FET:2N7002", "Q", "2N7002", FP["SOT23"], lcsc=LC["2N7002"], block=blk, **kw)

    # ================================================================== terminals + CTRL harness
    blk = d.block("TERMINALS", "M4 PCB terminals XFCN T44007 (60 A, 4 legs) for ring lugs; J1 = CTRL harness (mates CTRL J1)")
    for name, net, note in (("PSU A +", "PSU_A", "12 AWG from PSU A +V"), ("PSU B +", "PSU_B", "12 AWG from PSU B +V (19in only)"),
                            ("BAT +", "BAT", "10 AWG (19in) / 12 AWG (10in) to breaker"), ("BUS_SW +", "BUS_SW", "12 AWG to IO / SPDU J1"),
                            ("GND", "GND", "PSU -V / BUS_SW return"), ("GND", "GND", "BAT BUS - return")):
        d.part("Connector_Generic:Conn_01x01", "J", f"M4 {name}", FP["M4"], lcsc=LC["M4"], block=blk,
               MPN="XFCN T44007", Note=note).conn({"1": net})
    for a_, b_ in (("SDA_J", "SDA"), ("SCL_J", "SCL"), ("PWR_INT", "PWR_INT_L"), ("FORCE_OFF", "FORCE_OFF_Q"),
                   ("ON_BATTERY", "BQ_PGN"), ("BTN_SYS", "BTN_SYS_L")):
        R("100R", a_, b_, lcsc="C25076", block=blk)
    d.part("Connector_Generic_MountingPin:Conn_01x12_MountingPin", "J", "CTRL (GH12)", FP["GH12"], lcsc=LC["GH12"], block=blk).conn(
        {"1": "+24V_AON", "2": "+24V_AON", "3": "GND", "4": "GND", "5": "GND", "6": "SDA_J", "7": "SCL_J", "8": "PWR_INT",
         "9": "FORCE_OFF", "10": "ON_BATTERY", "11": "BTN_SYS", "12": "GND", "MP": "GND"})
    for _ in range(4):
        d.part("Mechanical:MountingHole_Pad", "H", "M3", FP["HOLE"], block=blk).conn({"1": "CHASSIS"})
    C("1nF/2kV", "GND", "CHASSIS", size="1206", lcsc="C9196", block=blk)
    R("1M", "GND", "CHASSIS", size="0603", lcsc="C22935", block=blk)

    # ================================================================== PSU channels
    for ch, i2c_a1, i2c_a0, tca_ok, adc in (("A", "GND", "GND", "PSUA_OK", "NTC_A_ADC"), ("B", "GND", "+3V3", "PSUB_OK", "NTC_B_ADC")):
        blk = d.block(f"PSU {ch}", f"Ideal-diode OR: LM5050-1 + BSC014N06NS; 1 mOhm shunt + INA228 (0x4{0 if ch == 'A' else 1}); "
                      + ("" if ch == "A" else "19in only - DNP the whole block on the 10in"))
        kw = {} if ch == "A" else {"Variant": "19in only"}
        P, IN, G, VS = f"PSU_{ch}", f"PSU{ch}_IN", f"PSU{ch}_G", f"PSU{ch}_VS"
        d.part("Device:D_Zener", "D", "SMBJ33A (TVS)", FP["SMB"], lcsc=LC["SMBJ33A"], block=blk, **kw).conn(A="GND", K=P)
        d.part("Device:R", "R", "1m 3W (FPM253WFR001)", FP["R2512"], lcsc=LC["R1m"], block=blk, **kw).conn({"1": P, "2": IN})
        d.part("Device:D_Schottky", "D", "SS16 (IN clamp)", FP["SMA"], lcsc=LC["SS16"], block=blk, **kw).conn(A="GND", K=IN)
        C("10uF/50V", IN, "GND", size="1210", block=blk, **kw)
        u = d.part("Power_Management:LM5050-1", "U", "LM5050MKX-1", FP["TSOT6"], lcsc=LC["LM5050"], block=blk, **kw)
        u.conn(VS=VS, GND="GND", OFF=f"PSU{ch}_OFF", IN=IN, GATE=G, OUT="BUS")
        R("100R", IN, VS, block=blk, **kw)
        C("100nF/100V", VS, "GND", size="0603", block=blk, **kw)
        R("100k", f"PSU{ch}_OFF", "GND", block=blk, **kw)
        d.part("Transistor_FET:BSC028N06LS3", "Q", "BSC014N06NS", FP["TDSON8"], lcsc=LC["BSC014"], block=blk, **kw).conn(
            {"1": IN, "2": IN, "3": IN, "4": G, "5": "BUS"})
        ina = d.part("Sensor_Energy:INA228", "U", "INA228AIDGSR", FP["VSSOP10"], block=blk,
                     Note="global source (no JLC stock); INA226AIDGSR C49851 is footprint-compatible but 36 V max", **kw)
        ina.conn({"VS": "+3V3", "GND": "GND", "SDA": "SDA", "SCL": "SCL", "A1": i2c_a1, "A0": i2c_a0,
                  "~{Alert}": "INA_ALERT", "Vbus": IN, "Vin+": P, "Vin-": IN})
        C("100nF", "+3V3", "GND", block=blk, **kw)
        # DC-OK from the PSU's CN100 (TTL, 3.3-5.6 V = OK, referenced to -V)
        d.part("Connector_Generic_MountingPin:Conn_01x02_MountingPin", "J", f"DC-OK {ch} (GH2)", FP["GH2"], lcsc=LC["GH2"],
               block=blk, **kw).conn({"1": f"PSU{ch}_DCOK", "2": "GND", "MP": "GND"})
        R("1k", f"PSU{ch}_DCOK", tca_ok, block=blk, **kw)
        R("100k", tca_ok, "GND", block=blk)  # stays fitted on the 10in: TCA input must not float
        C("1nF/50V", tca_ok, "GND", block=blk, **kw)
        # PSU case NTC (10k B3950 on a JST-PH lead), read by the ADS1115
        d.part("Connector_Generic:Conn_01x02", "J", f"NTC PSU {ch} (PH2)", FP["PH2"], lcsc=LC["PH2"], block=blk, **kw).conn(
            {"1": f"NTC_{ch}", "2": "GND"})
        R("10k", "+3V3", f"NTC_{ch}", block=blk)
        C("100nF", f"NTC_{ch}", "GND", block=blk)
        R("1k", f"NTC_{ch}", adc, block=blk)
        d.part("power:PWR_FLAG", "#FLG", "PWR_FLAG", "", block=blk).conn({"1": VS})

    # ================================================================== bus
    blk = d.block("BUS", "+24 V main bus after the OR-ing: TVS, bulk (hold-up during the switch to battery), mains-loss sense")
    d.part("Device:D_Zener", "D", "SMCJ33A (TVS)", FP["SMC"], lcsc=LC["SMCJ33A"], block=blk).conn(A="GND", K="BUS")
    for _ in range(2):
        d.part("Device:C_Polarized", "C", "470uF/50V (ERS1HM471G20OT)", FP["CBULK"], lcsc=LC["CBULK"], block=blk).conn(
            {"1": "BUS", "2": "GND"})
    d.part("Device:C_Polarized", "C", "68uF/63V polymer", FP["CPOLY"], lcsc=LC["CPOLY"], block=blk).conn({"1": "BUS", "2": "GND"})
    for _ in range(2):
        C("10uF/50V", "BUS", "GND", size="1210", block=blk)
    # mains-loss sense: diode-OR of both PSU inputs (PSU side of the OR-ing FETs) -> BQ25822 ACUV/ACOV divider
    d.part("Diode:BAV70", "D", "BAV70 (PSU A/B OR)", FP["SOT23"], lcsc=LC["BAV70"], block=blk).conn(
        {"1": "PSUA_IN", "2": "PSUB_IN", "3": "PSU_OR"})
    C("1nF/50V", "PSU_OR", "GND", block=blk)
    R("1M 0.1%", "PSU_OR", "BQ_ACUV", size="0603", lcsc="C326730", block=blk)
    R("16.5k 0.1%", "BQ_ACUV", "BQ_ACOV", lcsc="C852559", block=blk)
    R("41.2k 0.1%", "BQ_ACOV", "GND", lcsc="C853269", block=blk)
    C("4.7nF/50V", "BQ_ACUV", "GND", block=blk)

    # ================================================================== charger power stage
    blk = d.block("CHARGER", "BQ25822 buck charge / reverse boost; 2+2 BSC028N06NS, 4.7uH 25A, RAC/RBAT 2.5 mOhm, 200 kHz")
    d.part("Device:R", "R", "2.5m 4W (ASR-K-3-2.5F) RAC_SNS", FP["R2512"], lcsc=LC["R2m5"], block=blk).conn({"1": "BUS", "2": "BQ_IN"})
    R("10R", "BUS", "BQ_ACP", block=blk)
    R("10R", "BQ_IN", "BQ_ACN", block=blk)
    C("470nF/16V", "BQ_ACP", "BQ_ACN", block=blk)
    C("100nF/50V", "BQ_ACP", "GND", block=blk)
    C("100nF/50V", "BQ_ACN", "GND", block=blk)
    for _ in range(2):
        d.part("Device:C_Polarized", "C", "68uF/63V polymer", FP["CPOLY"], lcsc=LC["CPOLY"], block=blk).conn({"1": "BQ_IN", "2": "GND"})
    for _ in range(6):
        C("10uF/50V", "BQ_IN", "GND", size="1210", block=blk)
    for i in (1, 2):
        R("0R", "BQ_HIDRV", f"BQ_HG{i}", block=blk, Note="gate resistor placeholder")
        d.part("Transistor_FET:BSC028N06LS3", "Q", "BSC028N06NS (HS)", FP["TDSON8"], lcsc=LC["BSC028"], block=blk).conn(
            {"1": "SW", "2": "SW", "3": "SW", "4": f"BQ_HG{i}", "5": "BQ_IN"})
    for i in (1, 2):
        R("0R", "BQ_LODRV", f"BQ_LG{i}", block=blk, Note="gate resistor placeholder")
        d.part("Transistor_FET:BSC028N06LS3", "Q", "BSC028N06NS (LS)", FP["TDSON8"], lcsc=LC["BSC028"], block=blk).conn(
            {"1": "GND", "2": "GND", "3": "GND", "4": f"BQ_LG{i}", "5": "SW"})
    R("2.2R", "SW", "SW_SNUB", size="0805", block=blk, dnp=True, Note="RC snubber, fit if SW rings")
    C("1nF/100V", "SW_SNUB", "GND", size="0603", block=blk, dnp=True)
    d.part("Device:L", "L", "4.7uH 25A (TMPC1707HP-4R7MG-D)", FP["L_MAIN"], lcsc=LC["L_MAIN"], block=blk,
           Note="alt PA4344.472NLT C2453762").conn({"1": "SW", "2": "BQ_L"})
    d.part("Device:C_Polarized", "C", "68uF/63V polymer", FP["CPOLY"], lcsc=LC["CPOLY"], block=blk).conn({"1": "BQ_L", "2": "GND"})
    for _ in range(3):
        C("10uF/50V", "BQ_L", "GND", size="1210", block=blk)
    d.part("Device:R", "R", "2.5m 4W (ASR-K-3-2.5F) RBAT_SNS", FP["R2512"], lcsc=LC["R2m5"], block=blk).conn({"1": "BQ_L", "2": "BAT"})
    R("10R", "BQ_L", "BQ_SRP", block=blk)
    R("10R", "BAT", "BQ_SRN", block=blk)
    C("470nF/16V", "BQ_SRP", "BQ_SRN", block=blk)
    C("100nF/50V", "BQ_SRP", "GND", block=blk)
    C("100nF/50V", "BQ_SRN", "GND", block=blk)
    d.part("Device:C_Polarized", "C", "68uF/63V polymer", FP["CPOLY"], lcsc=LC["CPOLY"], block=blk).conn({"1": "BAT", "2": "GND"})
    for _ in range(3):
        C("10uF/50V", "BAT", "GND", size="1210", block=blk)
    d.part("Device:D_Zener", "D", "SMCJ26A (TVS)", FP["SMC"], lcsc=LC["SMCJ26A"], block=blk).conn(A="GND", K="BAT")

    # ================================================================== charger control
    blk = d.block("CHARGER CTRL", "BQ25822 programming: 21.53 V CV (FB), 3.0 A charge cap (5.0 A with CHG_HI, 36 A discharge "
                  "cap on battery), 20.9 A bus-side cap (500 W), ACUV 20.2 V / ACOV 30.8 V at PSU_OR")
    bq = d.part("pwr:BQ25822", "U", "BQ25822RRVR", "Package_DFN_QFN:QFN-36-1EP_5x6mm_P0.5mm_EP3.6x4.6mm_ThermalVias",
                lcsc=LC["BQ25822"], block=blk)
    bq.conn({"VAC": "BQ_VAC", "ACUV": "BQ_ACUV", "ACOV": "BQ_ACOV", "ACP": "BQ_ACP", "ACN": "BQ_ACN",
             "SRP": "BQ_SRP", "SRN": "BQ_SRN", "VLSNS": "BQ_L", "FB": "BQ_FB", "FBG": "BQ_FBG",
             "ICHG": "BQ_ICHG", "ILIM_HIZ": "BQ_ILIM", "MODE": "BQ_MODE", "FSW_SYNC": "BQ_FSW", "TS": "BQ_TS",
             "DRV_SUP": "+10V", "REGN": "BQ_REGN", "BTST1": "BQ_BTST", "HIDRV1": "BQ_HIDRV", "SW1": "SW",
             "LODRV1": "BQ_LODRV", "SCL": "SCL", "SDA": "SDA", "~{INT}": "PWR_INT_L", "~{STAT1}": "BQ_STAT1",
             "~{STAT2}": "BQ_STAT2", "~{PG}": "BQ_PGN", "~{CE}": "BQ_CEN", "PGND": "GND"})
    bq.NC("NC")
    R("10R", "BUS", "BQ_VAC", block=blk)
    C("1uF/50V", "BQ_VAC", "GND", size="0603", block=blk)
    C("1uF/50V", "BQ_VAC", "GND", size="0603", block=blk)
    C("4.7uF/25V", "+10V", "GND", size="0805", block=blk)
    C("4.7uF/16V", "BQ_REGN", "GND", size="0603", block=blk)
    R("0R", "BQ_BTST", "BQ_BTST_R", block=blk, Note="BTST series placeholder")
    C("100nF/25V", "BQ_BTST_R", "SW", size="0603", block=blk)
    # charge voltage: 249k / 19.1k (0.1 %) -> 1.536 V x (249k+19.1k+33R)/(19.1k+33R) = 21.53 V
    R("249k 0.1%", "BAT", "BQ_FB", size="0603", lcsc="C705752", block=blk)
    R("19.1k 0.1%", "BQ_FB", "BQ_FBG", lcsc="C850847", block=blk)
    # charge current: 100 A.kOhm / 33.2k = 3.01 A; + 49.9k (CHG_HI) -> 5.02 A; + 3.01k when PG is high (on battery) -> 36 A
    R("33.2k", "BQ_ICHG", "GND", block=blk)
    R("49.9k", "BQ_ICHG", "ICHG_HI_D", block=blk)
    n_("2N7002", blk).conn({"1": "CHG_HI", "2": "GND", "3": "ICHG_HI_D"})
    R("100k", "CHG_HI", "GND", block=blk)
    R("3.01k", "BQ_ICHG", "ICHG_REV_D", block=blk)
    n_("2N7002", blk).conn({"1": "BQ_PGN", "2": "GND", "3": "ICHG_REV_D"})
    R("1.91k", "BQ_ILIM", "GND", block=blk)          # 40 A.kOhm / 1.91k = 20.9 A (forward and reverse, RAC_SNS)
    R("6.04k", "BQ_MODE", "GND", block=blk)          # buck-only, 4.7 uH (Table 6-1)
    R("200k", "BQ_FSW", "GND", block=blk)            # 200 kHz (Table 6-2)
    # TS: fixed 10k "25 C" thermistor substitute; the bottom leg is switched by the ARM FET (open = TS at REGN = cold
    # -> charging and reverse mode both suspended). Battery temperature is the BANK BMS's job.
    R("5.23k", "BQ_REGN", "BQ_TS", block=blk)
    R("30.1k", "BQ_TS", "TS_LO", block=blk)
    R("10k", "BQ_TS", "TS_LO", block=blk)
    n_("2N7002", blk).conn({"1": "ARM_G", "2": "GND", "3": "TS_LO"})
    R("10k", "BKUP_ARM", "ARM_G", block=blk)
    R("100k", "ARM_G", "GND", block=blk)
    n_("2N7002", blk).conn({"1": "FORCE_OFF_Q", "2": "GND", "3": "ARM_G"})
    for n in ("BQ_STAT1", "BQ_STAT2", "BQ_PGN"):
        R("10k", "+3V3", n, block=blk)
    R("10k", "BQ_CEN", "GND", block=blk)
    d.part("power:PWR_FLAG", "#FLG", "PWR_FLAG", "", block=blk).conn({"1": "BQ_VAC"})

    # ================================================================== BAT BUS pre-charge
    blk = d.block("PRECHARGE", "BAT BUS pre-charge from the bus: each PRECHG rising edge gives a ~0.5 s pulse (1uF/1M on the gate), "
                  "100 Ohm, 0.24 A max; BANK closes its DSG FETs at > 0.964 x pack")
    C("1uF/16V", "PRECHG", "PC_G", size="0603", block=blk)
    R("100k", "PRECHG", "GND", block=blk)
    R("1M", "PC_G", "GND", block=blk)
    n_("2N7002", blk).conn({"1": "PC_G", "2": "GND", "3": "PC_D"})
    R("10k", "PC_D", "PCP_G", block=blk)
    R("10k", "PCP_G", "BUS", block=blk)
    d.part("Transistor_FET:Q_PMOS_GSD", "Q", "SI2309 (-60V)", FP["SOT23"], lcsc=LC["SI2309"], block=blk).conn(
        {"1": "PCP_G", "2": "BUS", "3": "PC_OUT"})
    for _ in range(2):
        d.part("Device:R", "R", "200R 1W", FP["R2512"], lcsc=LC["R200_2512"], block=blk).conn({"1": "PC_OUT", "2": "PC_R"})
    d.part("Device:D_Schottky", "D", "SS16", FP["SMA"], lcsc=LC["SS16"], block=blk).conn(A="PC_R", K="BAT")

    # ================================================================== switched bus (LM5069 + INA228)
    blk = d.block("BUS_SW", "LM5069-2 hot-swap: 2 mOhm (ILIM 24-31 A), PLIM 80 W, tFLT 10 ms, UVLO 20.0/18.0 V, OVLO 31.3/30.3 V; "
                  "INA228 0x44 on the same shunt; OFF until BUS_SW_EN, forced off by FORCE_OFF")
    d.part("Device:R", "R", "2m 3W (FPM253WFR002)", FP["R2512"], lcsc=LC["R2m"], block=blk).conn({"1": "BUS", "2": "HS_D"})
    C("1uF/100V", "BUS", "GND", size="1206", block=blk)
    lm = d.part("pwr:LM5069", "U", "LM5069MM-2/NOPB", FP["VSSOP10"], lcsc=LC["LM5069"], block=blk)
    lm.conn({"VIN": "BUS", "SENSE": "HS_D", "UVLO": "HS_UV", "OVLO": "HS_OV", "PWR": "HS_PWR", "TIMER": "HS_TMR",
             "GATE": "HS_GIC", "OUT": "BUS_SW", "PGD": "HS_PGD", "GND": "GND"})
    R("10R", "HS_GIC", "HS_G", block=blk)
    d.part("Transistor_FET:Q_NMOS_GDS", "Q", "IPB120N06S4-H1", FP["D2PAK"], lcsc=LC["IPB120"], block=blk).conn(
        {"1": "HS_G", "2": "HS_D", "3": "BUS_SW"})
    R("95.3k", "BUS", "HS_UV", block=blk)
    R("15.4k", "HS_UV", "GND", block=blk)
    R("47.5k", "BUS", "HS_OV", block=blk)
    R("4.12k", "HS_OV", "GND", block=blk)
    R("16.5k", "HS_PWR", "GND", block=blk)
    C("220nF/16V", "HS_TMR", "GND", size="0603", block=blk)
    R("10k", "+3V3", "HS_PGD", block=blk)
    d.part("Device:D_Schottky", "D", "SS56 (output freewheel)", FP["SMA"], lcsc=LC["SS56"], block=blk).conn(A="GND", K="BUS_SW")
    for _ in range(2):
        C("10uF/50V", "BUS_SW", "GND", size="1210", block=blk)
    ina = d.part("Sensor_Energy:INA228", "U", "INA228AIDGSR", FP["VSSOP10"], block=blk,
                 Note="global source (no JLC stock); INA226AIDGSR C49851 is footprint-compatible but 36 V max")
    ina.conn({"VS": "+3V3", "GND": "GND", "SDA": "SDA", "SCL": "SCL", "A1": "+3V3", "A0": "GND",
              "~{Alert}": "INA_ALERT", "Vbus": "BUS", "Vin+": "BUS", "Vin-": "HS_D"})
    C("100nF", "+3V3", "GND", block=blk)
    # enable: UVLO held low by Q_UV (gate biased from the bus) unless BUS_SW_EN is high and FORCE_OFF is low
    n_("2N7002", blk).conn({"1": "UV_G", "2": "GND", "3": "HS_UV"})
    R("220k", "BUS", "UV_G", block=blk)
    R("100k", "UV_G", "GND", block=blk)
    n_("2N7002", blk).conn({"1": "EN_G", "2": "GND", "3": "UV_G"})
    R("10k", "BUS_SW_EN", "EN_G", block=blk)
    R("100k", "EN_G", "GND", block=blk)
    n_("2N7002", blk).conn({"1": "FORCE_OFF_Q", "2": "GND", "3": "EN_G"})

    # ================================================================== always-on taps
    blk = d.block("AON", "Always-on taps: CTRL via J1 (2 A fuse); DC board via J2/H5 (10 A fuse, P-FET opened by FORCE_OFF)")
    d.part("Device:Fuse", "F", "2A 63V (0466002.NRHF)", FP["F1206"], lcsc=LC["F2A"], block=blk).conn({"1": "BUS", "2": "+24V_AON"})
    C("1uF/50V", "+24V_AON", "GND", size="0805", block=blk)
    d.part("Device:Fuse", "F", "10A 125V (0451010.MRL)", FP["NANO2"], lcsc=LC["F10A"], block=blk).conn({"1": "BUS", "2": "AON_DCF"})
    d.part("Transistor_FET:Q_PMOS_GDS", "Q", "NCE60P50K (-60V)", FP["DPAK"], lcsc=LC["NCE60P50K"], block=blk).conn(
        {"1": "DCP_G", "2": "DC_OUT", "3": "AON_DCF"})
    R("10k", "AON_DCF", "DCP_G", block=blk)
    d.part("Device:D_Zener", "D", "BZT52C12", FP["SOD123"], lcsc=LC["BZT52C12"], block=blk).conn(K="AON_DCF", A="DCP_G")
    C("47nF/50V", "AON_DCF", "DCP_G", size="0603", block=blk)
    R("10k", "DCP_G", "DCP_D", block=blk)
    n_("2N7002", blk).conn({"1": "FORCE_N", "2": "GND", "3": "DCP_D"})
    R("100k", "FORCE_N", "GND", block=blk)
    C("10uF/50V", "DC_OUT", "GND", size="1210", block=blk)
    d.part("Connector_Generic:Conn_02x02_Odd_Even", "J", "DC tap (Micro-Fit 2x2)", FP["MF4"], lcsc=LC["MF4"], block=blk).conn(
        {"1": "DC_OUT", "2": "DC_OUT", "3": "GND", "4": "GND"})

    # ================================================================== logic power
    blk = d.block("LOGIC POWER", "LMR16006X 24 V -> 10.0 V (BQ25822 DRV_SUP, 60 V part), TPS563201 10 V -> 3.3 V")
    u = d.part("Regulator_Switching:LMR16006YQ", "U", "LMR16006XDDCR", FP["SOT23-6"], lcsc=LC["LMR16006X"], block=blk)
    u.conn({"VIN": "BUS", "GND": "GND", "4": "EN_10V", "FB": "FB_10V", "SW": "SW_10V", "CB": "CB_10V"})
    C("2.2uF/50V", "BUS", "GND", size="1206", lcsc="C50254", block=blk)
    C("100nF/50V", "BUS", "GND", block=blk)
    R("100k", "BUS", "EN_10V", block=blk)
    R("8.87k", "EN_10V", "GND", block=blk)
    C("100nF/50V", "CB_10V", "SW_10V", block=blk)
    d.part("Device:D_Schottky", "D", "SS16 (catch)", FP["SMA"], lcsc=LC["SS16"], block=blk).conn(A="GND", K="SW_10V")
    d.part("Device:L", "L", "47uH 1.2A", FP["L47"], lcsc=LC["L47"], block=blk).conn({"1": "SW_10V", "2": "+10V"})
    R("121k", "+10V", "FB_10V", block=blk)
    R("10k", "FB_10V", "GND", block=blk)
    C("22uF/25V", "+10V", "GND", size="1206", lcsc="C12891", block=blk)
    C("22uF/25V", "+10V", "GND", size="1206", lcsc="C12891", block=blk)
    u = d.part("Regulator_Switching:TPS563201", "U", "TPS563201DDCR", FP["SOT23-6"], lcsc=LC["TPS563201"], block=blk)
    u.conn(VIN="+10V", GND="GND", EN="+10V", VFB="FB_3V3", SW="SW_3V3", VBST="BST_3V3")
    C("10uF/25V", "+10V", "GND", size="0805", block=blk)
    C("100nF/50V", "+10V", "GND", block=blk)
    C("100nF", "BST_3V3", "SW_3V3", block=blk)
    d.part("Device:L", "L", "2.2uH 2.95A", FP["L2u2"], lcsc=LC["L2u2"], block=blk).conn({"1": "SW_3V3", "2": "+3V3"})
    R("33.2k", "+3V3", "FB_3V3", block=blk)
    R("10k", "FB_3V3", "GND", block=blk)
    C("22uF/10V", "+3V3", "GND", size="0805", block=blk)
    C("22uF/10V", "+3V3", "GND", size="0805", block=blk)
    for net in ("BUS", "GND", "+10V", "+3V3"):
        d.part("power:PWR_FLAG", "#FLG", "PWR_FLAG", "", block=blk).conn({"1": net})

    # ================================================================== I2C, expander, ADC
    blk = d.block("I2C + IO", "TCA9535 0x20 (status in / control out, all outputs off at reset), ADS1115 0x48 (NTCs); "
                  "PWR_INT = BQ25822 INT + TCA9535 INT (pulled up on CTRL)")
    x = d.part("Interface_Expansion:TCA9535PWR", "U", "TCA9535PWR", FP["TSSOP24"], lcsc=LC["TCA9535"], block=blk)
    x.conn({"VCC": "+3V3", "GND": "GND", "SDA": "SDA", "SCL": "SCL", "~{INT}": "PWR_INT_L", "A0": "GND", "A1": "GND", "A2": "GND",
            "P00": "PSUA_OK", "P01": "PSUB_OK", "P02": "BQ_PGN", "P03": "BQ_STAT1", "P04": "BQ_STAT2", "P05": "HS_PGD",
            "P06": "FORCE_OFF_Q", "P07": "INA_ALERT",
            "P10": "BUS_SW_EN", "P11": "BKUP_ARM", "P12": "PRECHG", "P13": "FO_CLRN", "P14": "CHG_HI",
            "P15": "PSUA_OFF", "P16": "PSUB_OFF", "P17": "BQ_CEN"})
    C("100nF", "+3V3", "GND", block=blk)
    R("10k", "+3V3", "INA_ALERT", block=blk)
    a = d.part("Analog_ADC:ADS1115IDGS", "U", "ADS1115IDGSR", FP["TSSOP10"], lcsc=LC["ADS1115"], block=blk)
    a.conn({"VDD": "+3V3", "GND": "GND", "ADDR": "GND", "SDA": "SDA", "SCL": "SCL",
            "AIN0": "NTC_A_ADC", "AIN1": "NTC_B_ADC", "AIN2": "NTC_PCB_ADC", "AIN3": "V3V3_HALF"})
    a.NC("ALERT/RDY")
    C("100nF", "+3V3", "GND", block=blk)
    R("10k", "+3V3", "V3V3_HALF", block=blk)
    R("10k", "V3V3_HALF", "GND", block=blk)
    d.part("Device:Thermistor_NTC", "TH", "10k B3950 1% (hot spot: FETs/inductor)", FP["NTC0805"], lcsc=LC["NTC"], block=blk).conn(
        {"1": "NTC_PCB", "2": "GND"})
    R("10k", "+3V3", "NTC_PCB", block=blk)
    C("100nF", "NTC_PCB", "GND", block=blk)
    R("1k", "NTC_PCB", "NTC_PCB_ADC", block=blk)
    R("2.2k", "+3V3", "SDA", block=blk, dnp=True, Note="optional; CTRL has the segment pull-ups")
    R("2.2k", "+3V3", "SCL", block=blk, dnp=True, Note="optional; CTRL has the segment pull-ups")

    # ================================================================== force-off
    blk = d.block("FORCE-OFF", "BTN_SYS held 12.5 s (TPS3420D, TS=VCC) sets the latch; firmware clears it (FO_CLRN low) "
                  "or 3.3 V power-up clears it (RC on CLR)")
    t = d.part("pwr:TPS3420", "U", "TPS3420DDRYT", "Package_SON:Texas_USON-6_1x1.45mm_P0.5mm_SMD", lcsc=LC["TPS3420"], block=blk)
    t.conn({"VCC": "+3V3", "GND": "GND", "~{PB1}": "BTN_SYS_L", "~{PB2}": "BTN_SYS_L", "TS": "+3V3", "~{RST}": "FO_SETN"})
    C("100nF", "+3V3", "GND", block=blk)
    R("100k", "+3V3", "BTN_SYS_L", block=blk)
    R("10k", "+3V3", "FO_SETN", block=blk)
    ff = d.part("74xGxx:74AUP1G74", "U", "SN74LVC1G74DCUR", FP["VSSOP8"], lcsc=LC["LVC1G74"], block=blk)
    ff.conn({"VCC": "+3V3", "GND": "GND", "C": "GND", "D": "GND", "~{PRE}": "FO_SETN", "~{CLR}": "FO_CLRN",
             "Q": "FORCE_OFF_Q", "~{Q}": "FORCE_N"})
    C("100nF", "+3V3", "GND", block=blk)
    R("10k", "+3V3", "FO_CLRN", block=blk)
    C("1uF/16V", "FO_CLRN", "GND", size="0603", block=blk)
    R("100k", "FORCE_OFF_Q", "GND", block=blk)

    d.note("PWR v0.1 - design notes (details in DESIGN.md)\n"
           "- LTC4370 replaced by 2 x LM5050-1 ideal diodes: LTC4370 VIN/OUT abs max 24 V, operating 18 V.\n"
           "- BQ25822 POR default VSYS_REV = 60 V with auto-reverse on: reverse mode is held off (TS forced cold)\n"
           "  until firmware has written VSYS_REV = 24.0 V and sets BKUP_ARM.\n"
           "- 10in: leave the whole PSU B block unpopulated; PSUB_OK then reads 0.\n"
           "- Everything that switches power comes up OFF except the always-on taps (CTRL and DC board).")
    return d


def check_pads(d):
    """Every symbol pin number must exist as a pad in the chosen footprint."""
    errs = []
    roots = {"pwr": HERE / "pwr.pretty"}
    for p in d.parts:
        if not p.footprint:
            continue
        lib, name = p.footprint.split(":", 1)
        f = roots.get(lib, Path("/usr/share/kicad/footprints") / f"{lib}.pretty") / f"{name}.kicad_mod"
        if not f.exists():
            errs.append(f"{p.ref}: footprint {p.footprint} missing")
            continue
        pads = set(re.findall(r'\(pad "([^"]*)"', f.read_text()))
        for num in {pp[0] for pp in p.pins}:
            if num not in pads:
                errs.append(f"{p.ref} {p.value}: pin {num} has no pad in {p.footprint}")
    if errs:
        raise SystemExit("pad check failed:\n  " + "\n  ".join(errs))
    print("pad check OK:", len(d.parts), "parts")


if __name__ == "__main__":
    pwr_symbols.write_all()
    d = build()
    check_pads(d)
    print("wrote", d.write(HERE))
