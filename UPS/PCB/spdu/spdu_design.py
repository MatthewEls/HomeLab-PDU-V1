"""
SPDU - smart PDU board v2 (10" 2U only). Drop-in replacement for ShrikeLab's 5-port PDU board
(HomeLab-PDU-V1, "Minilab_PDU_V1"). See UPS/INTERCONNECT.md, UPS/README.md section 0B, and DESIGN.md here.

Kept from his board (same designators, same positions - see DESIGN.md section 1):
  J1  power in   Molex Mini-Fit Jr 5569-06A2 (2x3, R/A): 1,2,3 GND; 4,5,6 +24V_IN (-> F1)
  J2  button     Molex Mini-Fit Jr 5569-06A2 (2x3, R/A): 1 +24V (button lamp), 3 GND, 5+6 BTN (switch to GND), 2/4 n.c.
  J3..J7   channel 1..5 module +  (XPM52C VIN+, 1x01 2.54 pads, 17 mm pitch)
  J8..J12  channel 1..5 module -  (GND)
  J17/J18  fan headers Molex KK 22-27-2031 (3-pin): 1 FANn_LS (low-side switched -), 2 +12V, 3 TACH
  J20 sense  JST-PH 2: 1 GND, 2 +24V (as his)
  F1  input fuse Littelfuse 0451020 (Nano2 2410, 20 A); D6 SMCJ26A input TVS; D1..D5 SMBJ26A per channel
New:
  J30 CTRL RS-485 (JST-GH 4) = CTRL J6 pin-out: 1 RS485_A 2 RS485_B 3 GND 4 GND
  J31 FRONT (JST-GH 8): 1 +3V3 2 LED1 3 LED2 4 LED3 5 GND 6 USB_DP 7 USB_DN 8 GND
  J32 UART debug (DNP, 1.27 mm 1x5): 1 +3V3 2 TXD0 3 RXD0 4 EN 5 GND

Run:  /opt/eda/bin/python UPS/PCB/spdu/spdu_design.py   -> spdu.kicad_sch / spdu.kicad_pro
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
    "ESP": "RF_Module:ESP32-S2-MINI-1U",       # S3-MINI-1U shares the S2-MINI-1U land pattern (KiCad lib default for the S3 symbol)
    "EFUSE": "Package_SO:HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm_Mask2.4x3.7mm",
    "SOIC8": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "SOT23-6": "Package_TO_SOT_SMD:SOT-23-6",
    "SOT23": "Package_TO_SOT_SMD:SOT-23", "SMA": "Diode_SMD:D_SMA", "SMB": "Diode_SMD:D_SMB", "SMC": "Diode_SMD:D_SMC",
    "SOD323": "Diode_SMD:D_SOD-323", "LED0603": "LED_SMD:LED_0603_1608Metric",
    "SW": "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", "F1206": "Fuse:Fuse_1206_3216Metric",
    "NANO2": "Fuse:Fuse_Littelfuse-NANO2-451_453", "CP10": "Capacitor_SMD:CP_Elec_10x10",
    "L47": "Inductor_SMD:L_Changjiang_FNR6045S", "L2u2": "Inductor_SMD:L_Changjiang_FNR4030S",
    "NTC0805": "Resistor_SMD:R_0805_2012Metric",
    "MINIFIT": "Connector_Molex:Molex_Mini-Fit_Jr_5569-06A2_2x03_P4.20mm_Horizontal",
    "KK3": "Connector_Molex:Molex_KK-254_AE-6410-03A_1x03_P2.54mm_Vertical",
    "PH2": "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
    "PAD": "Connector_PinHeader_2.54mm:PinHeader_1x01_P2.54mm_Vertical",
    "GH8": "Connector_JST:JST_GH_BM08B-GHS-TBT_1x08-1MP_P1.25mm_Vertical",
    "GH4": "Connector_JST:JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical",
    "DBG": "Connector_PinHeader_1.27mm:PinHeader_1x05_P1.27mm_Vertical",
    "HOLE": "MountingHole:MountingHole_3.2mm_M3_Pad",
}

# eFuse settings (TPS1663 SLVSET9G, see DESIGN.md section 4)
R_ILIM = "5.11k"     # Eq. 6: I_OL = 18 / R_ILIM[kOhm] = 3.52 A
R_IMON = "22.1k"     # Eq. 9: V_IMON = I * 27.9 uA/A * 22.1k = 0.617 V/A (2.17 V at 3.52 A)
C_DVDT = "47nF"      # Eq. 2: t = 20.8e3 * 24 V * 47 nF = 23.5 ms; Eq. 1: I_inrush = 350 uF * 24 / 23.5 ms = 0.36 A

# ESP32-S3 pin map. ADC1 only (ADC2 is unusable while Wi-Fi runs). Straps IO0/IO3/IO45/IO46 kept free.
CH_IMON = ["IO1", "IO2", "IO4", "IO5", "IO6"]
CH_EN = ["IO11", "IO12", "IO13", "IO14", "IO15"]
CH_FLT = ["IO16", "IO17", "IO18", "IO21", "IO33"]


def build():
    d = Design("spdu", "Smart PDU board v2 (SPDU) - drop-in for ShrikeLab 5-port PDU, 10in 2U",
               rev="0.1", paper="A0", lib_dirs=[HERE])
    R, C = d.R, d.C

    # ------------------------------------------------------------------ power input (his J1 / F1 / D6 / bulk)
    d.block("POWER IN", "His J1 + F1 + D6 + bulk, unchanged in function. Q1 and its gate network (R2-R4, C4, D7) removed.")
    d.part("Connector_Generic:Conn_02x03_Counter_Clockwise", "J1", "Power_Input (Mini-Fit Jr 2x3)", FP["MINIFIT"],
           lcsc="C293509", block="POWER IN", MPN="Molex 39-30-0060 (5569-06A2)").conn(
        {"1": "GND", "2": "GND", "3": "GND", "4": "+24V_IN", "5": "+24V_IN", "6": "+24V_IN"})
    d.part("Device:Fuse", "F1", "20A (0451020.MRL)", FP["NANO2"], lcsc="C178980", block="POWER IN").conn(
        {"1": "+24V_IN", "2": "+24V"})
    d.part("Device:D_Zener", "D", "SMCJ26A (TVS)", FP["SMC"], lcsc="C310042", block="POWER IN").conn(K="+24V", A="GND")
    for _ in range(2):
        d.part("Device:C_Polarized", "C", "330uF/50V", FP["CP10"], lcsc="C178596", block="POWER IN").conn(
            {"1": "+24V", "2": "GND"})
    C("1uF/50V", "+24V", "GND", size="1206", block="POWER IN")
    R("4.7k", "+24V", "GND", size="1206", block="POWER IN", Note="his R1 bleeder, 0.12 W")
    d.part("Connector_Generic:Conn_01x02", "J20", "Sens (JST-PH 2)", FP["PH2"], lcsc="C131337", block="POWER IN").conn(
        {"1": "GND", "2": "+24V"})
    # 24 V sense: 100k / 10k -> 2.18 V at 24 V, 2.36 V at 26 V (ESP ADC 12 dB range ~3.1 V)
    R("100k", "+24V_LOGIC", "V24_SENSE", block="POWER IN")   # sensed behind the 1A logic fuse (layout: every +24V pad sits in the pour)
    R("10k", "V24_SENSE", "GND", block="POWER IN")
    C("100nF", "V24_SENSE", "GND", block="POWER IN")
    for net in ("+24V", "GND"):
        d.part("power:PWR_FLAG", "#FLG", "PWR_FLAG", "", block="POWER IN").conn({"1": net})

    # ------------------------------------------------------------------ five eFuse channels
    d.block("CHANNELS", "TPS16630 per USB-C channel where F2-F6 were. ILIM 5.11k = 3.52A, IMON 22.1k = 0.617V/A, "
                        "dVdT 47nF = 23.5ms ramp, MODE open = latch-off, SHDN pulled down = OFF at reset")
    # shared UVLO/OVP divider (Fig. 8-3): R1 232k / R2 6.65k / R3 10k -> UVLO rise 17.9 V, OVP 29.8 V
    R("232k", "+24V_LOGIC", "EF_UVLO", block="CHANNELS")   # behind the logic fuse: <1 mV drop
    R("6.65k", "EF_UVLO", "EF_OVP", block="CHANNELS")
    R("10k", "EF_OVP", "GND", block="CHANNELS")
    for i in range(1, 6):
        n = f"CH{i}"
        u = d.part("spdu:TPS16630PWP", "U", "TPS16630PWPR", FP["EFUSE"], lcsc="C1849461", block="CHANNELS")
        u.conn({"IN": "+24V", "P_IN": "+24V", "OUT": f"{n}_OUT", "GND": "GND", "EP": "GND",
                "UVLO": "EF_UVLO", "OVP": "EF_OVP", "~{SHDN}": f"{n}_EN", "IMON": f"{n}_IMON", "~{FLT}": f"{n}_FLT",
                "dVdT": f"{n}_DVDT", "ILIM": f"{n}_ILIM"})
        u.NC("NC", "MODE", "PGOOD")
        C("1uF/50V", "+24V", "GND", size="0805", block="CHANNELS")
        C("100nF/50V", "+24V", "GND", size="0603", block="CHANNELS")
        R(R_ILIM, f"{n}_ILIM", "GND", block="CHANNELS")
        R(R_IMON, f"{n}_IMON", "GND", block="CHANNELS")
        C(C_DVDT, f"{n}_DVDT", "GND", block="CHANNELS")
        R("10k", f"{n}_EN", "GND", block="CHANNELS")            # OFF until the ESP drives it high (SHDN leak 10 uA max)
        R("1k", f"{n}_EN_MCU", f"{n}_EN", block="CHANNELS")     # GPIO -> 3.0 V on SHDN; limits current when overridden
        d.part("Device:D_Schottky", "D", "BAT54WS", FP["SOD323"], lcsc="C7502694", block="CHANNELS").conn(
            {"1": "EN_KILL", "2": f"{n}_EN"})                   # button override: pulls SHDN to ~0.3 V
        R("10k", "+3V3", f"{n}_FLT", block="CHANNELS")
        # his per-channel parts, unchanged: SMBJ26A + 470 uF (-> 330 uF/50 V) + 1 uF + 100 nF at the module
        d.part("Device:D_Zener", "D", "SMBJ26A (TVS)", FP["SMB"], lcsc="C19077580", block="CHANNELS").conn(K=f"{n}_OUT", A="GND")
        d.part("Device:C_Polarized", "C", "330uF/50V", FP["CP10"], lcsc="C178596", block="CHANNELS").conn(
            {"1": f"{n}_OUT", "2": "GND"})
        C("1uF/50V", f"{n}_OUT", "GND", size="1206", block="CHANNELS")
        C("100nF/50V", f"{n}_OUT", "GND", size="0603", block="CHANNELS")
        d.part("Connector_Generic:Conn_01x01", f"J{i + 2}", f"{i}_Pos (XPM52C VIN+)", FP["PAD"], block="CHANNELS").conn(
            {"1": f"{n}_OUT"})
        d.part("Connector_Generic:Conn_01x01", f"J{i + 7}", f"{i}_Neg (XPM52C GND)", FP["PAD"], block="CHANNELS").conn(
            {"1": "GND"})

    # ------------------------------------------------------------------ logic power
    d.block("LOGIC POWER", "1A fuse; LMR16006X 24->12V (fans + 3V3 buck), TPS563201 12->3.3V. Values as CTRL (same kit)")
    d.part("Device:Fuse", "F2", "1A 63V (0466001.NRHF)", FP["F1206"], lcsc="C151135", block="LOGIC POWER").conn(
        {"1": "+24V", "2": "+24V_LOGIC"})
    C("2.2uF/50V", "+24V_LOGIC", "GND", size="1206", block="LOGIC POWER")
    C("2.2uF/50V", "+24V_LOGIC", "GND", size="1206", block="LOGIC POWER")
    C("100nF/50V", "+24V_LOGIC", "GND", size="0603", block="LOGIC POWER")
    # LMR16006X (0.7 MHz): Vout = 0.765 (1 + 100k/6.8k) = 12.0 V; EN start 1.23 (1 + 100k/8.87k) = 15.1 V
    u = d.part("Regulator_Switching:LMR16006YQ", "U", "LMR16006XDDCR", FP["SOT23-6"], lcsc="C87080", block="LOGIC POWER")
    u.conn({"VIN": "+24V_LOGIC", "GND": "GND", "4": "EN_12V", "FB": "FB_12V", "SW": "SW_12V", "CB": "CB_12V"})
    R("100k", "+24V_LOGIC", "EN_12V", block="LOGIC POWER")
    R("8.87k", "EN_12V", "GND", block="LOGIC POWER")
    C("100nF/50V", "CB_12V", "SW_12V", size="0603", block="LOGIC POWER")
    d.part("Device:D_Schottky", "D", "B340A (catch)", FP["SMA"], lcsc="C64982", block="LOGIC POWER").conn(
        {"1": "SW_12V", "2": "GND"})
    d.part("Device:L", "L", "47uH 1.2A", FP["L47"], lcsc="C36414", block="LOGIC POWER").conn({"1": "SW_12V", "2": "+12V"})
    R("100k", "+12V", "FB_12V", block="LOGIC POWER")
    R("6.8k", "FB_12V", "GND", block="LOGIC POWER")
    C("22uF/25V", "+12V", "GND", size="1206", block="LOGIC POWER")
    C("22uF/25V", "+12V", "GND", size="1206", block="LOGIC POWER")
    # TPS563201: 0.768 (1 + 33.2k/10k) = 3.32 V, L 2.2 uH, Cout 2 x 22 uF (TI table 7-2)
    u = d.part("Regulator_Switching:TPS563201", "U", "TPS563201DDCR", FP["SOT23-6"], lcsc="C116592", block="LOGIC POWER")
    u.conn(VIN="+12V", GND="GND", EN="+12V", VFB="FB_3V3", SW="SW_3V3", VBST="BST_3V3")
    C("10uF/25V", "+12V", "GND", size="0805", block="LOGIC POWER")
    C("100nF/50V", "+12V", "GND", size="0603", block="LOGIC POWER")
    C("100nF", "BST_3V3", "SW_3V3", block="LOGIC POWER")
    d.part("Device:L", "L", "2.2uH 2.95A", FP["L2u2"], lcsc="C279948", block="LOGIC POWER").conn({"1": "SW_3V3", "2": "+3V3"})
    R("33.2k", "+3V3", "FB_3V3", block="LOGIC POWER")
    R("10k", "FB_3V3", "GND", block="LOGIC POWER")
    C("22uF/10V", "+3V3", "GND", size="0805", block="LOGIC POWER")
    C("22uF/10V", "+3V3", "GND", size="0805", block="LOGIC POWER")
    for net in ("+24V_LOGIC", "+12V", "+3V3"):
        d.part("power:PWR_FLAG", "#FLG", "PWR_FLAG", "", block="LOGIC POWER").conn({"1": net})

    # ------------------------------------------------------------------ MCU
    d.block("MCU", "ESP32-S3-MINI-1U-N4R2 (u.FL: the PDU case is steel). ADC1 for IMON x5, 24V, NTC. Straps 0/3/45/46 free")
    m = d.part("RF_Module:ESP32-S3-MINI-1U", "U", "ESP32-S3-MINI-1U-N4R2", FP["ESP"], lcsc="C22356044", block="MCU")
    pmap = {"GND": "GND", "3V3": "+3V3", "EN": "EN", "IO0": "BOOT", "USB_D-": "USB_DN", "USB_D+": "USB_DP",
            "IO7": "V24_SENSE", "IO8": "NTC_BOARD", "IO9": "BTN_MCU",
            "IO38": "RS485_TX", "IO39": "RS485_RX", "IO40": "RS485_DE",
            "IO34": "FAN1_PWM", "IO35": "FAN2_PWM", "IO36": "FAN1_TACH_MCU", "IO37": "FAN2_TACH_MCU",
            "IO41": "LED1_MCU", "IO42": "LED2_MCU", "IO47": "LED3_MCU", "IO48": "STATUS_LED",
            "TXD0": "U0TXD", "RXD0": "U0RXD"}
    for i in range(5):
        pmap[CH_IMON[i]] = f"CH{i + 1}_IMON"
        pmap[CH_EN[i]] = f"CH{i + 1}_EN_MCU"
        pmap[CH_FLT[i]] = f"CH{i + 1}_FLT"
    m.conn(pmap)
    m.NC("IO3", "IO10", "IO26", "IO45", "IO46")   # IO26 = PSRAM CS on the N4R2
    C("22uF/10V", "+3V3", "GND", size="0805", block="MCU")
    C("100nF", "+3V3", "GND", block="MCU")
    C("100nF", "+3V3", "GND", block="MCU")
    R("10k", "+3V3", "EN", block="MCU")
    C("1uF", "EN", "GND", block="MCU")
    R("10k", "+3V3", "BOOT", block="MCU")
    d.part("Switch:SW_Push", "SW", "RESET", FP["SW"], lcsc="C318884", block="MCU").conn({"1": "EN", "2": "GND"})
    d.part("Switch:SW_Push", "SW", "BOOT", FP["SW"], lcsc="C318884", block="MCU").conn({"1": "BOOT", "2": "GND"})
    d.part("Connector_Generic:Conn_01x05", "J32", "DEBUG UART (DNP)", FP["DBG"], block="MCU", dnp=True).conn(
        {"1": "+3V3", "2": "U0TXD", "3": "U0RXD", "4": "EN", "5": "GND"})
    d.part("Device:LED", "D", "STATUS (green)", FP["LED0603"], lcsc="C965804", block="MCU").conn(
        {"1": "STATUS_LED", "2": "STATUS_LED_A"})
    R("1k", "STATUS_LED_A", "+3V3", block="MCU")
    # board NTC (10k B3950, 0805) next to the eFuse row: 10k 1% top -> 1.65 V at 25 C
    R("10k", "+3V3", "NTC_BOARD", block="MCU")
    d.part("Device:Thermistor_NTC", "TH", "10k B3950 (CMFB103F3950FANT)", FP["NTC0805"], lcsc="C51597", block="MCU").conn(
        {"1": "NTC_BOARD", "2": "GND"})
    C("100nF", "NTC_BOARD", "GND", block="MCU")

    # ------------------------------------------------------------------ his button (J2)
    d.block("BUTTON (J2)", "His latching button: pins 5/6 switched to GND (pin 3); pin 1 = +24V lamp. Read by the ESP "
                           "(master on/off) AND forces all 5 eFuses off in hardware (AO3400A + BAT54WS x5); 10k series + pull-up survive a 24V short")
    d.part("Connector_Generic:Conn_02x03_Counter_Clockwise", "J2", "Button_Input (Mini-Fit Jr 2x3)", FP["MINIFIT"],
           lcsc="C293509", block="BUTTON (J2)", MPN="Molex 39-30-0060 (5569-06A2)").conn(
        {"1": "+24V_LOGIC", "3": "GND", "5": "BTN", "6": "BTN"}).NC("2", "4")
    R("10k", "+3V3", "BTN", block="BUTTON (J2)")
    R("10k", "BTN", "BTN_MCU", block="BUTTON (J2)")
    C("100nF", "BTN_MCU", "GND", block="BUTTON (J2)")
    # hardware override (lead, 2026-11-16): button OFF (BTN high) turns the AO3400A on, EN_KILL -> GND, and the five BAT54WS
    # pull every SHDN to ~0.3 V (< 0.8 V V_SHUTF) through the 1k GPIO resistors, whatever the ESP does.
    # To disable the override (e.g. a board run without his button): remove the 0R.
    R("0R", "BTN_MCU", "KILL_G", block="BUTTON (J2)")
    R("1M", "KILL_G", "GND", block="BUTTON (J2)")
    d.part("Transistor_FET:AO3400A", "Q", "AO3400A", FP["SOT23"], lcsc="C20917", block="BUTTON (J2)").conn(
        {"G": "KILL_G", "S": "GND", "D": "EN_KILL"})
    R("100k", "+3V3", "EN_KILL", block="BUTTON (J2)")

    # ------------------------------------------------------------------ fans
    d.block("FANS", "His J17/J18 (3-pin KK, no PWM pin): low-side AO3400A PWM on the fan '-' (pin 1), gate pulled UP = "
                    "fans run at reset. Tach via BAT54WS (fan can only pull low) + 10k to 3.3V")
    for i, ref in ((1, "J17"), (2, "J18")):
        d.part("Connector_Generic:Conn_01x03", ref, f"Fan_{i} (KK 22-27-2031)", FP["KK3"], lcsc="C471416", block="FANS").conn(
            {"1": f"FAN{i}_LS", "2": "+12V", "3": f"FAN{i}_TACH_RAW"})
        d.part("Transistor_FET:AO3400A", "Q", "AO3400A", FP["SOT23"], lcsc="C20917", block="FANS").conn(
            {"G": f"FAN{i}_G", "S": "GND", "D": f"FAN{i}_LS"})
        R("100R", f"FAN{i}_PWM", f"FAN{i}_G", block="FANS")
        R("100k", "+3V3", f"FAN{i}_G", block="FANS")
        d.part("Device:D_Schottky", "D", "B340A (freewheel)", FP["SMA"], lcsc="C64982", block="FANS").conn(
            {"1": "+12V", "2": f"FAN{i}_LS"})
        d.part("Device:D_Schottky", "D", "BAT54WS", FP["SOD323"], lcsc="C7502694", block="FANS").conn(
            {"1": f"FAN{i}_TACH_RAW", "2": f"FAN{i}_TACH"})
        R("10k", "+3V3", f"FAN{i}_TACH", block="FANS")
        C("1nF", f"FAN{i}_TACH", "GND", block="FANS")
        R("100R", f"FAN{i}_TACH", f"FAN{i}_TACH_MCU", block="FANS")

    # ------------------------------------------------------------------ RS-485 to the UPS controller
    d.block("RS485", "SP3485EN to CTRL J6 (GH-4 = same pin-out). Far bus end in the 10in: 120R fitted; bias DNP (CTRL biases)")
    t = d.part("Interface_UART:SP3485EN", "U", "SP3485EN-L/TR", FP["SOIC8"], lcsc="C8963", block="RS485")
    t.conn({"VCC": "+3V3", "GND": "GND", "RO": "RS485_RX", "DI": "RS485_TX", "DE": "RS485_DE", "~{RE}": "RS485_DE",
            "A": "RS485_A", "B": "RS485_B"})
    C("100nF", "+3V3", "GND", block="RS485")
    R("10k", "RS485_DE", "GND", block="RS485")
    R("120R", "RS485_A", "RS485_B", size="0603", block="RS485")
    R("680R", "+3V3", "RS485_A", block="RS485", dnp=True)
    R("680R", "RS485_B", "GND", block="RS485", dnp=True)
    d.part("Device:D_TVS_Dual_AAC", "D", "SM712", FP["SOT23"], lcsc="C7420375", block="RS485").conn(
        {"1": "RS485_A", "2": "RS485_B", "3": "GND"})
    d.part("Connector_Generic_MountingPin:Conn_01x04_MountingPin", "J30", "CTRL (RS-485)", FP["GH4"], lcsc="C225120",
           block="RS485").conn({"1": "RS485_A", "2": "RS485_B", "3": "GND", "4": "GND", "MP": "GND"})

    # ------------------------------------------------------------------ front header
    d.block("FRONT", "3 status LEDs (anodes on +3V3 at the front, cathodes sunk by the ESP through 150R) + USB service "
                     "port (USBLC6 here; CC 5.1k at the receptacle)")
    for i in (1, 2, 3):
        R("150R", f"LED{i}_MCU", f"LED{i}", block="FRONT")
    d.part("Power_Protection:USBLC6-2SC6", "U", "USBLC6-2SC6", FP["SOT23-6"], lcsc="C7519", block="FRONT").conn(
        {"1": "USB_DP", "6": "USB_DP", "3": "USB_DN", "4": "USB_DN", "2": "GND", "5": "+3V3"})
    d.part("Connector_Generic_MountingPin:Conn_01x08_MountingPin", "J31", "FRONT (LEDs, USB)", FP["GH8"], lcsc="C225124",
           block="FRONT").conn({"1": "+3V3", "2": "LED1", "3": "LED2", "4": "LED3", "5": "GND", "6": "USB_DP",
                                "7": "USB_DN", "8": "GND", "MP": "GND"})

    # ------------------------------------------------------------------ mechanical
    d.block("MECHANICAL", "His 4 M3 holes, unconnected as on his board (x 76.88 / 116.73, y -47.38 / -99.38)")
    for i in range(1, 5):
        d.part("Mechanical:MountingHole", f"H{i}", "M3", FP["HOLE"], block="MECHANICAL")

    d.note("SPDU v0.1 - design notes\n"
           "- Board outline, holes, J1/J2/J3-J12/J17/J18/J20 positions: copy from his PCBWay files (DESIGN.md section 1).\n"
           "- All five eFuses are OFF after reset (SHDN 10k pull-downs) and are forced off in hardware while his button is off.\n"
           "- eFuse MODE open = latch-off: firmware reads FLT, then re-arms by toggling SHDN.\n"
           "- IMON: no capacitor (datasheet 8.3.6). Full scale 4A = 2.47V.\n"
           "- Fans run full speed until firmware takes over (gate pull-ups).")
    return d


if __name__ == "__main__":
    d = build()
    out = d.write(HERE)
    print("wrote", out)
