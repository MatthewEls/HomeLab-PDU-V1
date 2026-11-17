"""
IO - USB output board (19" 2U only). See UPS/INTERCONNECT.md and UPS/PCB/io/DESIGN.md.

Rear-panel board, 191 x 49 mm (CAD IO_XZ: x -105..86, z -147..-98), 4-layer 2 oz.
  BUS_SW 24 V (~19 A) in on two M4 ring-lug pads (+ / GND), SMCJ33A TVS, 2 x 470 uF bulk.
  USB-C 1 (100 W)  : TPS16630 eFuse (6.0 A, 5.58 A min) -> TPS55288 buck-boost (DC board AUX circuit) -> TPS25751D PD source
                     (20 V / 5 A PPHV path, 5 V / 3 A from +5V_USB) -> USB-C receptacle at the left end (x 13.4);
                     INA228 on the 10 mR output shunt (port-1 current + voltage).
  USB-C 2..4 (65 W): TPS16630 eFuse (3.6 A) -> two pads for a vertically mounted XPM52C module (his pads).
  USB-C 5 (30 W)   : TPS16630 eFuse (2.0 A) -> two pads for the PD30 carrier card (IP6520T, ./pd30/).
  USB-A 1..5       : LM5148 24 V -> 5 V / 12 A buck; per port TPS2557 switch (2.65 A min) + TPS2514A DCP.
  Control          : 2 x TCA9535 (enables / faults), ADC128D818 (4 x IMON, 2 x NTC, 5 V, 24 V), INA228,
                     TPS25751 (0x22) and TPS55288 (0x74) on the same I2C segment.
  Logic            : LMR16006X 24V_IO -> 3.3 V; IO_NRST from CTRL power-cycles the logic rail.
All ports default OFF (pull-downs on every enable, expanders reset to inputs).

Run:  /opt/eda/bin/python UPS/PCB/io/io_design.py      -> io.kicad_sch / io.kicad_pro

Connectors:
  J1  CTRL (JST-GH 8, = CTRL J3): 1 +24V_IO 2 GND 3 GND 4 SDA 5 SCL 6 IO_INT 7 IO_NRST 8 GND
  J   USB-C 100W (HRO TYPE-C-31-M-12, same as the PD30 card): rear edge at board x 13.4 (world -91.6)
  J8 / J9  BUS_SW +24 V / GND: M4 PCB terminal XFCN T44007 (60 A, same part as PWR) for the H4 ring lugs
  TP pairs per 65 W / 30 W port: VIN, GND (8.7 mm apart, 1.0 mm drill, as on his board)
  J3..J5  USB-A dual-stacked (Lian Xin XDUF-0426-081): stack k upper port = USB-A k (k = 1..3),
          stack 1/2 lower port = USB-A 4/5, stack 3 lower port not used (no panel cut-out)
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
sys.path.insert(0, str(HERE))
os.environ["PICK_CACHE"] = str(HERE / "passives.json")
import pick  # noqa: E402
import symbols  # noqa: E402
from kigen import Design  # noqa: E402

Design.picker = staticmethod(pick.pick)

FP = {
    "GH8": "Connector_JST:JST_GH_BM08B-GHS-TBT_1x08-1MP_P1.25mm_Vertical",
    "M4": "io:XFCN_T44007_M4", "M3": "MountingHole:MountingHole_3.2mm_M3_Pad_Via",
    "PAD": "TestPoint:TestPoint_THTPad_2.0x2.0mm_Drill1.0mm",
    "USBA2": "io:USB_A_Stacked_LianXin_XDUF-0426-081",
    "SMC": "Diode_SMD:D_SMC", "SMB": "Diode_SMD:D_SMB", "SMA": "Diode_SMD:D_SMA",
    "SOT23": "Package_TO_SOT_SMD:SOT-23", "SOT23-6": "Package_TO_SOT_SMD:SOT-23-6",
    "TSSOP24": "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm", "TSSOP16": "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
    "VSSOP10": "Package_SO:VSSOP-10_3x3mm_P0.5mm", "Q5": "Package_TO_SOT_SMD:TDSON-8-1",
    "R2512": "Resistor_SMD:R_2512_6332Metric", "CP10": "Capacitor_SMD:CP_Elec_10x10",
    "C7343": "Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D",
    "L1265": "Inductor_SMD:L_TaiTech_TMPC1265_13.5x12.5mm", "L1004": "Inductor_SMD:L_Sunlord_MWSA1004S", "L5040": "Inductor_SMD:L_Changjiang_FNR5040S",
    "NTC0603": "Resistor_SMD:R_0603_1608Metric",
}

USBC_X0, USBC_PITCH = -91.6, 17.3          # ups_cad_2u_chassis.py
USBA_COLS = (6.5, 23.0, 39.5)            # proposed: 16.5 mm pitch for the 15.2 mm wide stacks (CAD had 8/23/38)


def build():
    symbols.write()
    d = Design("io", "USB output board (IO) - 19in 2U", rev="0.1", paper="A1", lib_dirs=[HERE])
    R, C = d.R, d.C
    pd = []                                              # (net, ...) for PWR_FLAG

    # ------------------------------------------------------------------ 24 V input
    d.block("INPUT", "BUS_SW 24V ~19A on two M4 ring-lug pads (H4 from PWR). SMCJ33A x2, 2 x 470uF bulk")
    for nm, net in (("BUS_SW +24V (M4)", "+24V_IN"), ("BUS_SW GND (M4)", "GND")):
        d.part("Connector_Generic:Conn_01x01", "J", nm, FP["M4"], lcsc="C481455", block="INPUT", MPN="XFCN T44007").conn(
            {"1": net})
    for _ in range(2):
        d.part("Device:D_Zener", "D", "SMCJ33A (TVS)", FP["SMC"], lcsc="C438109", block="INPUT").conn(K="+24V_IN", A="GND")
        d.part("Device:C_Polarized", "C", "470uF/35V", FP["CP10"], lcsc="C3350", block="INPUT").conn({"1": "+24V_IN", "2": "GND"})
    C("100nF/50V", "+24V_IN", "GND", size="0603", block="INPUT")
    # 24 V monitor for the ADC: 100k / 10k -> 2.18 V at 24 V, 2.36 V at 26 V (ADC full scale 2.56 V)
    R("100k", "+24V_IN", "V24_SENSE", block="INPUT")
    R("10k", "V24_SENSE", "GND", block="INPUT")
    C("100nF", "V24_SENSE", "GND", block="INPUT")

    # ------------------------------------------------------------------ ports 2..5: TPS16630 eFuses
    d.block("USB-C eFUSES", "TPS16630 per port. ILIM = 18/R(k): 4.99k -> 3.61A (65W), 9.09k -> 1.98A (30W). "
            "IMON 22.1k: 2.23V at 3.6A. dVdT 22nF: 2.3V/ms. Shared UVLO/OVP divider: on 17.9V, OVP 29.8V. MODE open = latch")
    # shared UVLO/OVP divider (UVLO/OVP pins are high impedance, +-150 nA): Rt 232k, Rm 6.65k, Rb 10k
    R("232k", "+24V_IN", "EF_UVLO", block="USB-C eFUSES")
    R("6.65k", "EF_UVLO", "EF_OVP", block="USB-C eFUSES")
    R("10k", "EF_OVP", "GND", block="USB-C eFUSES")
    ports = [("C2", "65W XPM52C", "4.99k"), ("C3", "65W XPM52C", "4.99k"), ("C4", "65W XPM52C", "4.99k"),
             ("C5", "30W PD30 card (IP6520T)", "9.09k")]
    for i, (p, what, rilim) in enumerate(ports):
        x = USBC_X0 + (i + 1) * USBC_PITCH
        e = d.part("io:TPS16630PWP", "U", "TPS16630PWPR", symbols.SYMS["TPS16630PWP"][0], lcsc="C1849461",
                   block="USB-C eFUSES", Note=f"port {p} {what}, x={x:.1f}")
        e.conn({"IN": "+24V_IN", "P_IN": "+24V_IN", "UVLO": "EF_UVLO", "OVP": "EF_OVP", "SHDN": f"EN_{p}",
                "dVdT": f"{p}_DVDT", "ILIM": f"{p}_ILIM", "OUT": f"+24V_{p}", "IMON": f"IMON_{p}",
                "~{FLT}": f"FLT_{p}", "GND": "GND", "EP": "GND"})
        e.NC("MODE", "PGOOD", "NC")
        C("1uF/50V", "+24V_IN", "GND", size="0805", block="USB-C eFUSES")
        C("100nF/50V", "+24V_IN", "GND", size="0603", block="USB-C eFUSES")
        R("20k", f"EN_{p}", "GND", block="USB-C eFUSES")               # SHDN pull-down: 10 uA x 20k = 0.2 V < 0.8 V
        C("22nF/50V", f"{p}_DVDT", "GND", block="USB-C eFUSES")
        R(rilim, f"{p}_ILIM", "GND", block="USB-C eFUSES")
        R("22.1k", f"IMON_{p}", "GND", block="USB-C eFUSES")
        C("1nF", f"IMON_{p}", "GND", block="USB-C eFUSES")
        R("10k", "+3V3", f"FLT_{p}", block="USB-C eFUSES")
        C("10uF/50V", f"+24V_{p}", "GND", size="1210", lcsc="C337485", block="USB-C eFUSES")
        tp = lambda net, nm: d.part("Connector:TestPoint", "TP", nm, FP["PAD"], block="USB-C eFUSES",
                                    Note="module pin pad, 8.7 mm VIN-GND, as his board").conn({"1": net})
        tp(f"+24V_{p}", f"{p} VIN")
        tp("GND", f"{p} GND")

    # ------------------------------------------------------------------ 5 V / 12 A buck (LM5148)
    d.block("5V BUCK", "LM5148 per TI SNVSC01 design 3 (5V, 440kHz): RT 49.9k, FB 24.9k->VDDA (5V), CNFG 41.2k "
            "(spread spectrum), comp 4.22k/15nF/150pF. RS 3mR -> ILIM 16.3A pk min. L 2.2uH 22A. VCCX = 5V out")
    b = d.part("io:LM5148", "U", "LM5148RGYR", symbols.SYMS["LM5148"][0], lcsc="C7470701", block="5V BUCK")
    b.conn({"VIN": "+24V_IN", "EN": "EN_5V", "VCCX": "+5V_USB", "CNFG": "B_CNFG", "RT": "B_RT",
            "EXTCOMP": "B_COMP", "FB": "B_FB", "PFM/SYNC": "GND", "VDDA": "B_VDDA", "VCC": "B_VCC",
            "CBOOT": "B_CBOOT", "HO": "B_HO", "SW": "B_SW", "LO": "B_LO", "ISNS+": "B_ISNS", "VOUT": "+5V_USB",
            "PG": "PG_5V", "AGND": "GND", "PGND": "GND", "EP": "GND", "NC": "GND"})
    for _ in range(4):
        C("4.7uF/50V", "+24V_IN", "GND", size="1210", lcsc="C170099", block="5V BUCK")
    C("100nF/50V", "+24V_IN", "GND", size="0603", block="5V BUCK")
    R("100k", "EN_5V", "GND", block="5V BUCK")
    R("41.2k", "B_CNFG", "GND", block="5V BUCK")
    R("49.9k", "B_RT", "GND", block="5V BUCK")                     # (1e6/440 - 53)/45 = 49.3k -> 49.9k
    R("24.9k", "B_FB", "B_VDDA", block="5V BUCK")                  # FB 24.9k to VDDA = fixed 5.0 V
    R("4.22k", "B_COMP", "B_COMP_RC", block="5V BUCK")
    C("15nF", "B_COMP_RC", "GND", block="5V BUCK")
    C("150pF", "B_COMP", "GND", block="5V BUCK")
    C("100nF", "B_VDDA", "GND", block="5V BUCK")
    C("2.2uF/16V", "B_VCC", "GND", size="0603", block="5V BUCK")
    C("100nF/25V", "B_CBOOT", "B_SW", block="5V BUCK")
    qh = d.part("Transistor_FET:CSD18534Q5A", "Q", "CSD18534Q5A (HS)", FP["Q5"], lcsc="C115943", block="5V BUCK")
    qh.conn({"1": "B_SW", "2": "B_SW", "3": "B_SW", "4": "B_HO", "5": "+24V_IN"})
    ql = d.part("Transistor_FET:CSD18532Q5B", "Q", "CSD18532Q5B (LS)", FP["Q5"], lcsc="C882766", block="5V BUCK")
    ql.conn({"1": "GND", "2": "GND", "3": "GND", "4": "B_LO", "5": "B_SW"})
    d.part("Device:L", "L", "2.2uH 22A TMPC1265HP-2R2", FP["L1265"], lcsc="C357271", block="5V BUCK").conn(
        {"1": "B_SW", "2": "B_ISNS"})
    d.part("Device:R", "R", "3mR 2W LR2512", FP["R2512"], lcsc="C154669", block="5V BUCK").conn(
        {"1": "B_ISNS", "2": "+5V_USB"})
    for _ in range(4):
        C("47uF/10V", "+5V_USB", "GND", size="1210", lcsc="C84494", block="5V BUCK")
    C("100nF", "+5V_USB", "GND", block="5V BUCK")
    R("10k", "+3V3", "PG_5V", block="5V BUCK")
    # 5 V monitor: 15k / 10k -> 2.0 V at 5.0 V
    R("15k", "+5V_USB", "V5_SENSE", block="5V BUCK")
    R("10k", "V5_SENSE", "GND", block="5V BUCK")
    C("100nF", "V5_SENSE", "GND", block="5V BUCK")

    # ------------------------------------------------------------------ USB-A ports
    d.block("USB-A", "Per port: TPS2557 (RILIM 37.4k -> 2.65A min) + TPS2514A DCP (BC1.2 / Apple 2.4A) + 150uF")
    for i in range(1, 6):
        a = f"A{i}"
        s = d.part("io:TPS2557", "U", "TPS2557DRBR", symbols.SYMS["TPS2557"][0], lcsc="C130056", block="USB-A",
                   Note=f"USB-A {i}")
        s.conn({"IN": "+5V_USB", "EN": f"EN_{a}", "ILIM": f"{a}_ILIM", "OUT": f"VBUS_{a}", "~{FAULT}": f"FLT_{a}",
                "GND": "GND", "EP": "GND"})
        C("1uF", "+5V_USB", "GND", block="USB-A")
        R("37.4k", f"{a}_ILIM", "GND", block="USB-A")
        R("100k", f"EN_{a}", "GND", block="USB-A")
        R("10k", "+3V3", f"FLT_{a}", block="USB-A")
        d.part("Device:C_Polarized", "C", "150uF/6.3V polymer", FP["C7343"], lcsc="C542158", block="USB-A").conn(
            {"1": f"VBUS_{a}", "2": "GND"})
        C("100nF", f"VBUS_{a}", "GND", block="USB-A")
        dcp = d.part("Interface_USB:TPS2514A", "U", "TPS2514AQDBVRQ1", FP["SOT23-6"], lcsc="C2155940", block="USB-A")
        dcp.conn({"IN": "+5V_USB", "GND": "GND", "DP1": f"{a}_DP", "DM1": f"{a}_DM"})
        dcp.NC("3", "4")
        C("100nF", "+5V_USB", "GND", block="USB-A")
    # dual-stacked receptacles: pads 1-4 = lower port (front pin row), 5-8 = upper port (rear row), 9 = shell
    for k in range(3):
        lower = {1: "A4", 2: "A5"}.get(k + 1)
        up = f"A{k + 1}"
        m = {"5": f"VBUS_{up}", "6": f"{up}_DM", "7": f"{up}_DP", "8": "GND", "9": "GND"}
        j = d.part("Connector:USB_A_Stacked", "J", f"USB-A stack {k + 1}", FP["USBA2"], lcsc="C18202150", block="USB-A",
                   MPN="XDUF-0426-081", Note=f"rear panel x={USBA_COLS[k]:.1f}; upper = USB-A {k + 1}"
                   + (f", lower = USB-A {k + 4}" if lower else ", lower port unused"))
        if lower:
            m.update({"1": f"VBUS_{lower}", "2": f"{lower}_DM", "3": f"{lower}_DP", "4": "GND"})
            j.conn(m)
        else:
            m.update({"4": "GND"})
            j.conn(m)
            j.NC("1", "2", "3")

    # ------------------------------------------------------------------ control: expanders, ADC
    d.block("CONTROL", "TCA9535 U(0x20) enables, U(0x21) faults/power-good; ADC128D818 (0x1D, int. 2.56V ref, mode 1); "
            "INA228 0x40. All INT/ALERT open-drain -> IO_INT (pulled up at CTRL)")
    x1 = d.part("Interface_Expansion:TCA9535PWR", "U", "TCA9535PWR (0x20 enables)", FP["TSSOP24"], lcsc="C130204", block="CONTROL")
    x1.conn({"VCC": "+3V3", "GND": "GND", "SDA": "SDA", "SCL": "SCL", "~{INT}": "IO_INT_L", "A0": "GND", "A1": "GND",
             "A2": "GND", "P00": "EN_C1", "P01": "EN_C2", "P02": "EN_C3", "P03": "EN_C4", "P04": "EN_C5", "P05": "EN_5V",
             "P10": "EN_A1", "P11": "EN_A2", "P12": "EN_A3", "P13": "EN_A4", "P14": "EN_A5"})
    x1.NC("P06", "P07", "P15", "P16", "P17")
    C("100nF", "+3V3", "GND", block="CONTROL")
    x2 = d.part("Interface_Expansion:TCA9535PWR", "U", "TCA9535PWR (0x21 faults)", FP["TSSOP24"], lcsc="C130204", block="CONTROL")
    x2.conn({"VCC": "+3V3", "GND": "GND", "SDA": "SDA", "SCL": "SCL", "~{INT}": "IO_INT_L", "A0": "+3V3", "A1": "GND",
             "A2": "GND", "P00": "FLT_C2", "P01": "FLT_C3", "P02": "FLT_C4", "P03": "FLT_C5", "P04": "FLT_C1",
             "P05": "PG_5V", "P10": "FLT_A1", "P11": "FLT_A2", "P12": "FLT_A3", "P13": "FLT_A4", "P14": "FLT_A5"})
    x2.NC("P06", "P07", "P15", "P16", "P17")
    C("100nF", "+3V3", "GND", block="CONTROL")
    R("10k", "+3V3", "FLT_C1", block="CONTROL")       # port-1 eFuse FLT (0x21 P04)
    adc = d.part("Analog_ADC:ADC128D818", "U", "ADC128D818CIMTX", FP["TSSOP16"], lcsc="C139062", block="CONTROL")
    adc.conn({"V+": "+3V3", "GND": "GND", "SDA": "SDA", "SCL": "SCL", "A0": "GND", "A1": "GND",
              "IN0": "IMON_C2", "IN1": "IMON_C3", "IN2": "IMON_C4", "IN3": "IMON_C5", "IN4": "NTC_BUCK",
              "IN5": "NTC_PORTS", "IN6": "V5_SENSE", "IN7": "V24_SENSE"})
    adc.NC("VREF", "~{INT}")        # internal 2.56 V ref: VREF open. INT is push-pull in the KiCad symbol: polled instead
    C("1uF", "+3V3", "GND", block="CONTROL")
    C("100nF", "+3V3", "GND", block="CONTROL")
    for n, where in (("NTC_BUCK", "at the LM5148 FETs / inductor"), ("NTC_PORTS", "between the XPM52C modules, at U eFuses")):
        R("10k", "+3V3", n, block="CONTROL")
        d.part("Device:Thermistor_NTC", "TH", "10k B3950", FP["NTC0603"], lcsc="C279936", block="CONTROL",
               Note=where).conn({"1": n, "2": "GND"})
        C("100nF", n, "GND", block="CONTROL")

    # ------------------------------------------------------------------ logic supply + reset
    d.block("LOGIC 3V3", "LMR16006X 24V_IO -> 3.3V (33.2k/10k, 22uH). IO_NRST low -> Q -> Q -> SHDN low: logic power-cycle")
    d.part("Device:D_Zener", "D", "SMBJ33A (TVS)", FP["SMB"], lcsc="C19077586", block="LOGIC 3V3").conn(K="+24V_IO", A="GND")
    C("2.2uF/50V", "+24V_IO", "GND", size="1206", lcsc="C50254", block="LOGIC 3V3")
    C("100nF/50V", "+24V_IO", "GND", size="0603", block="LOGIC 3V3")
    u = d.part("Regulator_Switching:LMR16006YQ", "U", "LMR16006XDDCR", FP["SOT23-6"], lcsc="C87080", block="LOGIC 3V3")
    u.conn({"VIN": "+24V_IO", "GND": "GND", "4": "EN_3V3", "FB": "FB_3V3", "SW": "SW_3V3", "CB": "CB_3V3"})
    R("100k", "+24V_IO", "EN_3V3", block="LOGIC 3V3")              # CTRL style: starts at ~15 V
    R("8.87k", "EN_3V3", "GND", block="LOGIC 3V3")
    C("100nF/16V", "CB_3V3", "SW_3V3", block="LOGIC 3V3")
    d.part("Device:D_Schottky", "D", "SS16 (catch)", FP["SMA"], lcsc="C2481", block="LOGIC 3V3").conn(K="SW_3V3", A="GND")
    d.part("Device:L", "L", "22uH FNR5040S", FP["L5040"], lcsc="C167971", block="LOGIC 3V3").conn({"1": "SW_3V3", "2": "+3V3"})
    R("33.2k", "+3V3", "FB_3V3", block="LOGIC 3V3")                # 0.765 x (1 + 33.2/10) = 3.30 V
    R("10k", "FB_3V3", "GND", block="LOGIC 3V3")
    C("22uF/10V", "+3V3", "GND", size="0805", block="LOGIC 3V3")
    C("100nF", "+3V3", "GND", block="LOGIC 3V3")
    # reset: IO_NRST biased high on this side (1M/200k from 24V_IO -> 4.0 V, TCA9535 pins are 5.5 V tolerant)
    R("1M", "+24V_IO", "NRST_L", block="LOGIC 3V3")
    R("200k", "NRST_L", "GND", block="LOGIC 3V3")
    d.part("Transistor_FET:2N7002", "Q", "2N7002K", FP["SOT23"], lcsc="C22379475", block="LOGIC 3V3").conn(
        {"G": "NRST_L", "S": "GND", "D": "RST_G"})
    R("100k", "+24V_IO", "RST_G", block="LOGIC 3V3")
    R("100k", "RST_G", "GND", block="LOGIC 3V3")                   # 12 V gate drive, < 20 V Vgs max
    d.part("Transistor_FET:2N7002", "Q", "2N7002K", FP["SOT23"], lcsc="C22379475", block="LOGIC 3V3").conn(
        {"G": "RST_G", "S": "GND", "D": "EN_3V3"})

    # ------------------------------------------------------------------ harness to CTRL
    d.block("CTRL HARNESS", "J1 = CTRL J3 (JST-GH 8). 100R series on every logic line; DNP I2C pull-up pair")
    for a_, b_ in (("SDA_J", "SDA"), ("SCL_J", "SCL"), ("IO_INT", "IO_INT_L"), ("IO_NRST", "NRST_L")):
        R("100R", a_, b_, block="CTRL HARNESS")
    R("2.2k", "+3V3", "SDA", block="CTRL HARNESS", dnp=True)
    R("2.2k", "+3V3", "SCL", block="CTRL HARNESS", dnp=True)
    d.part("Connector_Generic_MountingPin:Conn_01x08_MountingPin", "J", "CTRL (J3 there)", FP["GH8"], lcsc="C225124",
           block="CTRL HARNESS").conn({"1": "+24V_IO", "2": "GND", "3": "GND", "4": "SDA_J", "5": "SCL_J",
                                       "6": "IO_INT", "7": "IO_NRST", "8": "GND", "MP": "GND"})
    for _ in range(4):
        d.part("Mechanical:MountingHole_Pad", "H", "M3", FP["M3"], block="CTRL HARNESS").conn({"1": "GND"})


    # ------------------------------------------------------------------ port 1: 100 W USB-C on IO (x 0..22)
    # Kit parts only where the kit has them: TPS16630 eFuse (as every USB-C port), the DC board's TPS55288 AUX
    # converter circuit unchanged (same values, same FETs / inductor / shunt), INA228 meter. New: the TPS25751D PD
    # source controller (integrated 5 V / 3 A and 20 V / 5 A power paths) and its TVS2200. Calculations: DESIGN.md 3.1.
    blk = "C1 100W"
    d.block(blk, "TPS16630 3k (6.0A) -> TPS55288 buck-boost 400kHz 6.8uH, external FB: 100k / 29.4k = 5V, "
                 "+28k 9V, +11.3k 15V, +7.5k 20V (2N7002K from TPS25751 GPIO0..2) -> 10mR (INA228 0x40, I limit) "
                 "-> TPS25751D PPHV (20V/5A) + PP5V (+5V_USB, 5V/3A) -> TYPE-C-31-M-12. TPS25751 I2C 0x22, TPS55288 0x74")
    e = d.part("io:TPS16630PWP", "U", "TPS16630PWPR", symbols.SYMS["TPS16630PWP"][0], lcsc="C1849461", block=blk,
               Note=f"port C1 100W, x={USBC_X0:.1f}")
    e.conn({"IN": "+24V_IN", "P_IN": "+24V_IN", "UVLO": "EF_UVLO", "OVP": "EF_OVP", "SHDN": "EN_C1",
            "dVdT": "C1_DVDT", "ILIM": "C1_ILIM", "OUT": "+24V_C1", "~{FLT}": "FLT_C1", "GND": "GND", "EP": "GND"})
    e.NC("MODE", "PGOOD", "NC", "IMON")                  # MODE open = latch-off; IMON unused (INA228 meters the port)
    C("1uF/50V", "+24V_IN", "GND", size="0805", block=blk)
    C("100nF/50V", "+24V_IN", "GND", size="0603", block=blk)
    R("20k", "EN_C1", "GND", block=blk)                          # SHDN pull-down: default OFF
    C("22nF/50V", "C1_DVDT", "GND", block=blk)
    R("3k", "C1_ILIM", "GND", block=blk)                         # EC table point: 3k -> 5.58 / 6.0 / 6.42 A
    # TPS55288: DC board AUX circuit (dc_design.py "AUX"), external feedback instead of internal
    u = d.part("io:TPS55288RPM", "U", "TPS55288RPMR (0x74)", symbols.SYMS["TPS55288RPM"][0], lcsc="C9900282637",
               block=blk, Note="kit part (DC AUX), global-sourced")
    u.conn({"VIN": "+24V_C1", "EN/UVLO": "C1_EN", "SCL": "SCL", "SDA": "SDA", "DITH/SYNC": "GND", "FSW": "C1_FSW",
            "MODE": "C1_MODE", "ILIM": "C1_ILIMB", "COMP": "C1_COMP", "CDC": "C1_CDC", "FB/INT": "C1_FB",
            "VCC": "C1_VCC", "AGND": "GND", "PGND": "GND", "DR1H": "C1_HG", "DR1L": "C1_LG", "BOOT1": "C1_BT1",
            "SW1": "C1_SW1", "BOOT2": "C1_BT2", "SW2": "C1_SW2", "VOUT": "C1_VO", "ISP": "C1_VO", "ISN": "PPHV_C1"})
    R("100k", "+24V_C1", "C1_EN", block=blk)                     # EN/UVLO 1.23 V x 110/10 = 13.5 V on
    R("10k", "C1_EN", "GND", block=blk)
    R("49.9k", "C1_FSW", "GND", block=blk)                       # Eq 3: 400 kHz
    R("6.19k", "C1_MODE", "GND", block=blk)                      # Table 7-2: internal VCC, 0x74, PFM
    R("41.2k", "C1_ILIMB", "GND", block=blk)                     # Eq 5: 8.0 A average inductor limit
    R("100k", "C1_CDC", "GND", block=blk)                        # ext. FB: +0.15 V at 5 A (drop of shunt + PPHV)
    R("14.3k", "C1_COMP", "C1_CC", block=blk)                    # Eq 24 (17.9 V -> 20 V, 5 A corner)
    C("6.8nF", "C1_CC", "GND", block=blk)
    C("10pF", "C1_COMP", "GND", block=blk, dnp=True)
    C("10uF/10V", "C1_VCC", "GND", size="0603", block=blk)
    C("100nF/16V", "C1_BT1", "C1_SW1", block=blk)
    C("100nF/16V", "C1_BT2", "C1_SW2", block=blk)
    d.part("Transistor_FET:BSC028N06LS3", "Q", "BSC093N04LSG HS (C1)", FP["Q5"], lcsc="C148252", block=blk).conn(
        G="C1_HG", D="+24V_C1", S="C1_SW1")
    d.part("Transistor_FET:BSC028N06LS3", "Q", "BSC093N04LSG LS (C1)", FP["Q5"], lcsc="C148252", block=blk).conn(
        G="C1_LG", D="C1_SW1", S="GND")
    d.part("Device:L", "L", "6.8uH 12A (MWSA1004S-6R8MT)", FP["L1004"], lcsc="C408485", block=blk).conn(
        {"1": "C1_SW1", "2": "C1_SW2"})
    for _ in range(4):
        C("10uF/50V", "+24V_C1", "GND", size="1210", lcsc="C337485", block=blk)
    C("100nF/50V", "+24V_C1", "GND", block=blk)                 # 0402, as DC (VIN pin cap)
    for _ in range(4):
        C("22uF/35V", "C1_VO", "GND", size="1210", lcsc="C778721", block=blk)
    C("100nF/50V", "C1_VO", "GND", size="0603", block=blk)
    d.part("Device:R", "R", "10mR 1% 1W (25121WF100MT4E)", FP["R2512"], lcsc="C127692", block=blk).conn(
        {"1": "C1_VO", "2": "PPHV_C1"})
    # output-voltage select: VOUT = VREF (1.129 V, REF = 03C0h) x (1 + 100k / Rbt); one FET per source PDO
    R("100k", "PPHV_C1", "C1_FB", block=blk)
    R("29.4k", "C1_FB", "GND", block=blk)                        # 4.97 V (no PDO GPIO: idle / 5 V)
    for rv, g in (("28k", "SRC_9V"), ("11.3k", "SRC_15V"), ("7.5k", "SRC_20V")):
        R(rv, "C1_FB", f"C1_FB_{g[4:]}", block=blk)
        d.part("Transistor_FET:2N7002", "Q", "2N7002K", FP["SOT23"], lcsc="C22379475", block=blk).conn(
            {"G": g, "S": "GND", "D": f"C1_FB_{g[4:]}"})
        R("100k", g, "GND", block=blk)                           # GPIO Hi-Z at reset -> 5 V
    ina = d.part("Sensor_Energy:INA228", "U", "INA228AIDGSR", FP["VSSOP10"], lcsc="C32710522", block=blk,
                 Note="global-sourced (kit part, no JLC stock)")
    ina.conn({"Vin+": "C1_VO", "Vin-": "PPHV_C1", "Vbus": "PPHV_C1", "VS": "+3V3", "GND": "GND",
              "A0": "GND", "A1": "GND", "SDA": "SDA", "SCL": "SCL", "~{Alert}": "IO_INT_L"})
    C("100nF", "+3V3", "GND", block=blk)
    # PD controller (TPS25751D example schematic, SLVSH93A Fig. 9-26)
    pdc = d.part("io:TPS25751D", "U", "TPS25751DREFR", symbols.SYMS["TPS25751D"][0], lcsc="C30169739", block=blk,
                 Note="I2C target 0x22 (ADCIN1 = 6, ADCIN2 = 0: SafeMode, index #3); config loaded by CTRL")
    pdc.conn({"VIN_3V3": "+3V3", "PP5V": "+5V_USB", "PPHV": "PPHV_C1", "ADCIN1": "PD_ADC1", "ADCIN2": "GND",
              "I2Ct_SCL": "SCL", "I2Ct_SDA": "SDA", "~{I2Ct_IRQ}": "IO_INT_L", "I2Cc_SCL": "PD_CSCL",
              "I2Cc_SDA": "PD_CSDA", "~{I2Cc_IRQ}": "PD_CIRQ", "LDO_3V3": "PD_3V3", "LDO_1V5": "PD_1V5",
              "VBUS_IN": "VBUS_C1", "VBUS": "VBUS_C1", "CC1": "C1_CC1", "CC2": "C1_CC2", "GPIO0": "SRC_9V",
              "GPIO1": "SRC_15V", "GPIO2": "SRC_20V", "GPIO3": "GND", "GPIO4/USB_P": "C1_DP", "GPIO5/USB_N": "C1_DM",
              "GPIO6": "GND", "GPIO7": "GND", "GPIO11": "GND", "GND": "GND", "GND_PAD": "GND",
              "DRAIN": "C1_DRAIN", "DRAIN_PAD": "C1_DRAIN"})
    C("10uF/10V", "+3V3", "GND", size="0603", block=blk)         # CVIN_3V3 (5..10 uF)
    C("10uF/10V", "PD_3V3", "GND", size="0603", block=blk)       # CLDO_3V3 (5..25 uF)
    C("10uF/10V", "PD_1V5", "GND", size="0603", block=blk)       # CLDO_1V5 (4.5..12 uF)
    R("10k", "PD_3V3", "PD_ADC1", block=blk)                     # ADCIN1 = 41.2 / 51.2 = 0.805 -> decoded 6
    R("41.2k", "PD_ADC1", "GND", block=blk)
    for n in ("PD_CSCL", "PD_CSDA", "PD_CIRQ"):                  # controller port unused: pulled up (no EEPROM)
        R("10k", "PD_3V3", n, block=blk)
    d.part("Device:C_Polarized", "C", "150uF/6.3V polymer", FP["C7343"], lcsc="C542158", block=blk).conn(
        {"1": "+5V_USB", "2": "GND"})                            # CPP5V >= 120 uF (cSrcBulkShared)
    C("10uF/10V", "+5V_USB", "GND", size="0603", block=blk)      # >= 10 uF directly at PP5V
    for _ in range(2):
        C("22uF/35V", "PPHV_C1", "GND", size="1210", lcsc="C778721", block=blk)
    C("100nF/50V", "PPHV_C1", "GND", size="0603", block=blk)
    C("4.7uF/35V", "VBUS_C1", "GND", size="0805", block=blk)    # CVBUS 1..10 uF
    for _ in range(2):
        C("10nF/50V", "VBUS_C1", "GND", block=blk)
    for n in ("C1_CC1", "C1_CC2"):
        C("330pF/50V", n, "GND", block=blk)                      # CCCy 200..480 pF incl. connector
    d.part("io:TVS2200", "D", "TVS2200DRVR", symbols.SYMS["TVS2200"][0], lcsc="C523793", block=blk).conn(
        {"4": "VBUS_C1", "5": "VBUS_C1", "6": "VBUS_C1", "1": "GND", "2": "GND", "3": "GND", "7": "GND"})
    j = d.part("Connector:USB_C_Receptacle_USB2.0_16P", "J", "USB-C 100W (TYPE-C-31-M-12)",
               "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", lcsc="C165948", block=blk,
               Note=f"rear panel x={USBC_X0:.1f} (port 1), same receptacle as the PD30 card")
    j.conn({"VBUS": "VBUS_C1", "GND": "GND", "SHIELD": "GND", "CC1": "C1_CC1", "CC2": "C1_CC2", "D+": "C1_DP",
            "D-": "C1_DM"})
    j.NC("SBU1", "SBU2")

    # ------------------------------------------------------------------ power flags
    for net in ("+24V_IN", "+24V_IO", "GND", "+3V3", "+5V_USB", "+24V_C1", "C1_VO", "PPHV_C1", "+24V_C2", "+24V_C3", "+24V_C4", "+24V_C5",
                "VBUS_A1", "VBUS_A2", "VBUS_A3", "VBUS_A4", "VBUS_A5"):
        d.part("power:PWR_FLAG", "#FLG", "PWR_FLAG", "", block="CTRL HARNESS").conn({"1": net})

    d.note("IO v0.1 - design notes (details and calculations: DESIGN.md)\n"
           "- Input budget at 24 V: C1 4.5A + 3 x 2.9A + C5 1.4A + USB-A 2.7A + logic = ~17.5 A.\n"
           "- Every port enable has a pull-down; expanders power up as inputs: all ports OFF after reset.\n"
           "- IO_NRST low (driven by CTRL) switches the 3.3 V logic off, which drops every enable.\n"
           "- Port 1 (100 W) is on this board: TPS16630 -> TPS55288 -> TPS25751D -> USB-C at the left end.\n"
           "- Port 1 stays off until CTRL loads the TPS25751 configuration and sets the TPS55288 OE bit.")
    return d


def check_pads(d):
    """Every symbol pin number must exist as a pad in the chosen footprint."""
    import re
    root = Path("/usr/share/kicad/footprints")
    bad = []
    for p in d.parts:
        if not p.footprint:
            continue
        lib, name = p.footprint.split(":")
        f = (HERE / "io.pretty" if lib == "io" else root / f"{lib}.pretty") / f"{name}.kicad_mod"
        if not f.exists():
            bad.append(f"{p.ref}: footprint {p.footprint} missing")
            continue
        pads = set(re.findall(r'\(pad "([^"]*)"', f.read_text()))
        for (num, *_r) in p.pins:
            if num not in pads:
                bad.append(f"{p.ref} {p.value}: pin {num} not a pad of {name}")
    if bad:
        raise SystemExit("pad check failed:\n  " + "\n  ".join(bad))


if __name__ == "__main__":
    d = build()
    check_pads(d)
    print("wrote", d.write(HERE))
