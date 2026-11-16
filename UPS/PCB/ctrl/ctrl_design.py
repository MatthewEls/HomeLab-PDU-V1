"""
CTRL - UPS controller board (shared by the 19" and 10" 2U). See UPS/INTERCONNECT.md.

ESP32-S3-WROOM-1-N16R8 + W5500 Ethernet (RJ45 magjack at the board edge) + RS-485 (front display,
smart PDU) + CAN (battery bank chain) + I2C mux (one channel per remote board) + I2C expander +
fan PWM/tach + NTC inputs. Runs from the always-on 24V bus: LMR16006 24V->12V (fans, 60V-rated
front end) then TPS563201 12V->3.3V.

Run:  /opt/eda/bin/python UPS/PCB/ctrl/ctrl_design.py      -> ctrl.kicad_sch (+ ERC report)

Harness pin-outs (JST-GH compatible, CJT A1257WV vertical, max 12 pins):
  J1  PWR   (12): 1 +24V_AON 2 +24V_AON 3 GND 4 GND 5 GND 6 SDA_PWR 7 SCL_PWR 8 PWR_INT
                  9 FORCE_OFF 10 ON_BATTERY 11 BTN_SYS 12 GND
  J2  FRONT (12): 1 +24V_FRONT 2 GND 3 USB_DP 4 USB_DN 5 GND 6 RS485_A 7 RS485_B 8 GND
                  9 BTN_SYS 10 BTN_BAT 11 LED_DATA 12 NTC_INLET
  J3  IO    (8):  1 +24V_IO 2 GND 3 GND 4 SDA_IO 5 SCL_IO 6 IO_INT 7 IO_NRST 8 GND
  J4  DC    (8):  1 +24V_DC 2 GND 3 GND 4 SDA_DC 5 SCL_DC 6 DC_INT 7 DC_NRST 8 GND
  J5  BANK  (6):  1 CANH 2 CANL 3 GND 4 CHAIN_OUT 5 CAN_WAKE 6 GND
  J6  SPDU  (4):  1 RS485_A 2 RS485_B 3 GND 4 GND        (10" only: smart PDU board)
  J7/J8 FAN (4-pin PWM): 1 GND 2 +12V 3 TACH 4 PWM
  J9  NTC_EXH (JST-PH 2): 1 NTC_EXH 2 GND
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from kigen import Design  # noqa: E402

LIBDIR = HERE.parent / "lib"
FP = {  # KiCad 9 standard footprints
    "ESP": "RF_Module:ESP32-S3-WROOM-1U", "W5500": "Package_QFP:LQFP-48_7x7mm_P0.5mm",
    "RJ45": "Connector_RJ:RJ45_Hanrun_HR911105A_Horizontal", "TSSOP24": "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm",
    "SOIC8": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "SOT23-6": "Package_TO_SOT_SMD:SOT-23-6",
    "SOT23": "Package_TO_SOT_SMD:SOT-23", "SMB": "Diode_SMD:D_SMB", "SMA": "Diode_SMD:D_SMA",
    "XTAL": "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "SW": "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
    "F1812": "Fuse:Fuse_1812_4532Metric", "FB0603": "Inductor_SMD:L_0603_1608Metric", "LED0603": "LED_SMD:LED_0603_1608Metric",
    "L47": "Inductor_SMD:L_Changjiang_FNR6045S", "L2u2": "Inductor_SMD:L_Changjiang_FNR4030S",
    "GH12": "Connector_JST:JST_GH_BM12B-GHS-TBT_1x12-1MP_P1.25mm_Vertical",
    "GH8": "Connector_JST:JST_GH_BM08B-GHS-TBT_1x08-1MP_P1.25mm_Vertical",
    "GH6": "Connector_JST:JST_GH_BM06B-GHS-TBT_1x06-1MP_P1.25mm_Vertical",
    "GH4": "Connector_JST:JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical",
    "FAN": "Connector:FanPinHeader_1x04_P2.54mm_Vertical", "PH2": "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
    "HOLE": "MountingHole:MountingHole_3.2mm_M3_Pad_Via", "DBG": "Connector_PinHeader_1.27mm:PinHeader_1x05_P1.27mm_Vertical",
}


def build():
    d = Design("ctrl", "UPS controller (CTRL) - shared by 19in and 10in 2U", rev="0.1", paper="A1", lib_dirs=[LIBDIR])
    R, C = d.R, d.C

    # ------------------------------------------------------------------ power
    d.block("POWER", "24V always-on bus in (J1) -> polyfuses per branch; LMR16006 24->12V (fans), TPS563201 12->3.3V")
    for (nin, nout, why) in (("+24V_AON", "+24V_CTRL", "own regulators"), ("+24V_AON", "+24V_FRONT", "front board"),
                             ("+24V_AON", "+24V_IO", "IO board logic"), ("+24V_AON", "+24V_DC", "DC board logic")):
        d.part("Device:Polyfuse", "F", "0.5A hold 60V", FP["F1812"], lcsc="C70113", block="POWER",
               Note=f"branch fuse: {why}").conn({"1": nin, "2": nout})
    d.part("Device:D_Zener", "D", "SMBJ33A (TVS)", FP["SMB"], lcsc="C19077586", block="POWER").conn(A="GND", K="+24V_CTRL")
    C("2.2uF/50V", "+24V_CTRL", "GND", size="1206", block="POWER")
    C("2.2uF/50V", "+24V_CTRL", "GND", size="1206", block="POWER")
    C("100nF/50V", "+24V_CTRL", "GND", block="POWER")
    # LMR16006X (0.7 MHz): Vout = 0.765 (1 + 100k/6.8k) = 12.0 V; EN divider starts it at ~15 V (1.23 V threshold)
    u = d.part("Regulator_Switching:LMR16006YQ", "U", "LMR16006XDDCR", FP["SOT23-6"], lcsc="C87080", block="POWER")
    u.conn({"VIN": "+24V_CTRL", "GND": "GND", "4": "EN_12V", "FB": "FB_12V", "SW": "SW_12V", "CB": "CB_12V"})
    R("100k", "+24V_CTRL", "EN_12V", block="POWER")
    R("8.87k", "EN_12V", "GND", block="POWER")
    C("100nF/50V", "CB_12V", "SW_12V", block="POWER")
    d.part("Device:D_Schottky", "D", "SS16 (catch)", FP["SMA"], lcsc="C2481", block="POWER").conn(A="GND", K="SW_12V")
    d.part("Device:L", "L", "47uH 1.2A", FP["L47"], lcsc="C36414", block="POWER").conn({"1": "SW_12V", "2": "+12V"})
    R("100k", "+12V", "FB_12V", block="POWER")
    R("6.8k", "FB_12V", "GND", block="POWER")
    C("22uF/25V", "+12V", "GND", size="1206", block="POWER")
    C("22uF/25V", "+12V", "GND", size="1206", block="POWER")
    # TPS563201: R1 33.2k / R2 10k = 3.30 V, L 2.2 uH, Cout 2 x 22 uF (TI table 7-2)
    u = d.part("Regulator_Switching:TPS563201", "U", "TPS563201DDCR", FP["SOT23-6"], lcsc="C116592", block="POWER")
    u.conn(VIN="+12V", GND="GND", EN="+12V", VFB="FB_3V3", SW="SW_3V3", VBST="BST_3V3")
    C("10uF/25V", "+12V", "GND", size="0805", block="POWER")
    C("100nF/50V", "+12V", "GND", block="POWER")
    C("100nF", "BST_3V3", "SW_3V3", block="POWER")
    d.part("Device:L", "L", "2.2uH 2.95A", FP["L2u2"], lcsc="C279948", block="POWER").conn({"1": "SW_3V3", "2": "+3V3"})
    R("33.2k", "+3V3", "FB_3V3", block="POWER")
    R("10k", "FB_3V3", "GND", block="POWER")
    C("22uF/10V", "+3V3", "GND", size="0805", block="POWER")
    C("22uF/10V", "+3V3", "GND", size="0805", block="POWER")
    # 24 V monitor: 100k / 10k -> 2.18 V at 24 V
    R("100k", "+24V_CTRL", "V24_SENSE", block="POWER")
    R("10k", "V24_SENSE", "GND", block="POWER")
    C("100nF", "V24_SENSE", "GND", block="POWER")
    for net in ("+24V_AON", "+24V_CTRL", "GND", "+12V", "+3V3", "+3V3A", "CGND"):
        d.part("power:PWR_FLAG", "#FLG", "PWR_FLAG", "", block="POWER").conn({"1": net})

    # ------------------------------------------------------------------ MCU
    d.block("MCU", "ESP32-S3-WROOM-1-N16R8 (octal PSRAM: GPIO35-37 not used). Strapping pins 0/3/45/46 kept safe.")
    m = d.part("RF_Module:ESP32-S3-WROOM-1", "U", "ESP32-S3-WROOM-1U-N16R8", FP["ESP"], mpn="ESP32-S3-WROOM-1U-N16R8", block="MCU",
               Note="u.FL antenna socket: optional rear-panel SMA antenna; PCB antennas are useless inside the steel case")
    m.conn({"GND": "GND", "3V3": "+3V3", "EN": "EN", "IO0": "BOOT",
            "USB_D-": "USB_DN", "USB_D+": "USB_DP",
            "IO12": "ETH_SCLK", "IO11": "ETH_MOSI", "IO13": "ETH_MISO", "IO10": "ETH_CS", "IO14": "ETH_INT", "IO9": "ETH_RST",
            "IO47": "SDA", "IO48": "SCL",
            "IO17": "RS485_TX", "IO18": "RS485_RX", "IO16": "RS485_DE",
            "IO15": "CAN_TX", "IO7": "CAN_RX",
            "IO38": "FAN1_PWM_G", "IO39": "FAN2_PWM_G", "IO40": "FAN1_TACH", "IO41": "FAN2_TACH",
            "IO42": "LED_DATA_MCU", "IO1": "NTC_INLET", "IO2": "NTC_EXH", "IO8": "V24_SENSE",
            "IO4": "ON_BATTERY_MCU", "IO5": "PWR_INT", "IO6": "FORCE_OFF_MCU", "IO21": "BTN_SYS_MCU", "IO3": "EXP_INT",
            "TXD0": "U0TXD", "RXD0": "U0RXD"})
    m.NC("IO35", "IO36", "IO37", "IO45", "IO46")
    C("22uF/10V", "+3V3", "GND", size="0805", block="MCU")
    C("100nF", "+3V3", "GND", block="MCU")
    C("100nF", "+3V3", "GND", block="MCU")
    R("10k", "+3V3", "EN", block="MCU")
    C("1uF", "EN", "GND", block="MCU")
    R("10k", "+3V3", "BOOT", block="MCU")
    d.part("Switch:SW_Push", "SW", "RESET", FP["SW"], lcsc="C318884", block="MCU").conn({"1": "EN", "2": "GND"})
    d.part("Switch:SW_Push", "SW", "BOOT", FP["SW"], lcsc="C318884", block="MCU").conn({"1": "BOOT", "2": "GND"})
    d.part("Connector_Generic:Conn_01x05", "J", "DEBUG (DNP)", FP["DBG"], block="MCU", dnp=True).conn(
        {"1": "+3V3", "2": "U0TXD", "3": "U0RXD", "4": "EN", "5": "GND"})
    R("10k", "+3V3", "EXP_INT", block="MCU")
    R("10k", "+3V3", "PWR_INT", block="MCU")

    # ------------------------------------------------------------------ Ethernet (Wiznet RJ45-with-magnetics reference)
    d.block("ETHERNET", "W5500 per Wiznet 'W5500-Ref-RJ45WithMag': 49.9R terminations, 6.8nF RX coupling, 12.4k EXRES1")
    w = d.part("Interface_Ethernet:W5500", "U", "W5500", FP["W5500"], lcsc="C32843", block="ETHERNET")
    w.conn({"AVDD": "+3V3A", "AGND": "GND", "VDD": "+3V3", "GND": "GND",
            "TXN": "ETH_TXN", "TXP": "ETH_TXP", "RXN": "ETH_RXN", "RXP": "ETH_RXP",
            "EXRES1": "ETH_EXRES", "TOCAP": "ETH_TOCAP", "1V2O": "ETH_1V2", "VBG": "ETH_VBG",
            "LINKLED": "ETH_LINKLED", "ACTLED": "ETH_ACTLED", "XI/CLKIN": "ETH_XI", "XO": "ETH_XO",
            "~{SCS}": "ETH_CS", "SCLK": "ETH_SCLK", "MISO": "ETH_MISO", "MOSI": "ETH_MOSI",
            "~{INT}": "ETH_INT", "~{RST}": "ETH_RST", "RSVD": "GND",
            "PMODE2": "+3V3", "PMODE1": "+3V3", "PMODE0": "+3V3"})
    w.NC("DNC", "NC", "SPDLED", "DUPLED")
    d.part("Device:FerriteBead", "FB", "120R@100MHz", FP["FB0603"], lcsc="C14709", block="ETHERNET").conn({"1": "+3V3", "2": "+3V3A"})
    for _ in range(5):
        C("100nF", "+3V3A", "GND", block="ETHERNET")
    C("10uF", "+3V3A", "GND", size="0805", block="ETHERNET")
    C("100nF", "+3V3", "GND", block="ETHERNET")
    C("10uF", "+3V3", "GND", size="0805", block="ETHERNET")
    R("12.4k 1%", "ETH_EXRES", "GND", block="ETHERNET")
    C("4.7uF", "ETH_TOCAP", "GND", size="0603", block="ETHERNET")
    C("10nF", "ETH_1V2", "GND", block="ETHERNET")
    C("100nF", "ETH_VBG", "GND", block="ETHERNET", Note="VBG: datasheet says leave open; DNP")\
        .dnp = True
    d.part("Device:Crystal_GND24", "Y", "25MHz 12pF", FP["XTAL"], lcsc="C9006", block="ETHERNET").conn(
        {"1": "ETH_XI", "3": "ETH_XO", "2": "GND", "4": "GND"})
    C("18pF", "ETH_XI", "GND", block="ETHERNET")
    C("18pF", "ETH_XO", "GND", block="ETHERNET")
    R("1M", "ETH_XI", "ETH_XO", block="ETHERNET")
    R("49.9R 1%", "ETH_TXP", "+3V3A", block="ETHERNET")
    R("49.9R 1%", "ETH_TXN", "+3V3A", block="ETHERNET")
    R("10R 1%", "+3V3A", "ETH_TCT", block="ETHERNET")
    C("22nF", "ETH_TCT", "GND", block="ETHERNET")
    C("6.8nF", "ETH_RXP", "ETH_RDP", block="ETHERNET")
    C("6.8nF", "ETH_RXN", "ETH_RDN", block="ETHERNET")
    R("49.9R 1%", "ETH_RDP", "ETH_RCT", block="ETHERNET")
    R("49.9R 1%", "ETH_RDN", "ETH_RCT", block="ETHERNET")
    C("10nF", "ETH_RCT", "GND", block="ETHERNET")
    R("330R", "ETH_LINKLED", "ETH_LED_G", block="ETHERNET")
    R("330R", "ETH_ACTLED", "ETH_LED_Y", block="ETHERNET")
    rj = d.part(RJ45_SYM, "J", "HR911105A (RJ45 + magnetics)", FP["RJ45"], lcsc="C12074", block="ETHERNET")
    rj.conn(RJ45_MAP)
    rj.NC("7")
    C("1nF/2kV", "GND", "CGND", size="1206", block="ETHERNET")
    R("1M", "GND", "CGND", size="0603", block="ETHERNET")

    # ------------------------------------------------------------------ I2C
    d.block("I2C", "Main bus: TCA9535 expander (0x20) + TCA9548A mux (0x70). Mux ch0 PWR, ch1 IO, ch2 DC; 2.2k pull-ups per segment")
    R("2.2k", "+3V3", "SDA", block="I2C")
    R("2.2k", "+3V3", "SCL", block="I2C")
    x = d.part("Interface_Expansion:TCA9535PWR", "U", "TCA9535PWR", FP["TSSOP24"], lcsc="C130204", block="I2C")
    x.conn({"VCC": "+3V3", "GND": "GND", "SDA": "SDA", "SCL": "SCL", "~{INT}": "EXP_INT", "A0": "GND", "A1": "GND", "A2": "GND",
            "P00": "BTN_BAT_IN", "P01": "IO_INT_IN", "P02": "DC_INT_IN", "P03": "IO_NRST_OUT", "P04": "DC_NRST_OUT",
            "P05": "MUX_NRST", "P06": "CHAIN_OUT_EXP", "P07": "CAN_WAKE_EXP", "P10": "STATUS_LED"})
    x.NC("P11", "P12", "P13", "P14", "P15", "P16", "P17")
    C("100nF", "+3V3", "GND", block="I2C")
    mx = d.part("Interface_Expansion:TCA9548APWR", "U", "TCA9548APWR", FP["TSSOP24"], lcsc="C130026", block="I2C")
    mx.conn({"VCC": "+3V3", "GND": "GND", "SDA": "SDA", "SCL": "SCL", "~{RESET}": "MUX_NRST", "A0": "GND", "A1": "GND", "A2": "GND",
             "SD0": "SDA_PWR", "SC0": "SCL_PWR", "SD1": "SDA_IO", "SC1": "SCL_IO", "SD2": "SDA_DC", "SC2": "SCL_DC"})
    mx.NC("SD3", "SC3", "SD4", "SC4", "SD5", "SC5", "SD6", "SC6", "SD7", "SC7")
    C("100nF", "+3V3", "GND", block="I2C")
    R("10k", "+3V3", "MUX_NRST", block="I2C")
    for seg in ("PWR", "IO", "DC"):
        R("2.2k", "+3V3", f"SDA_{seg}", lcsc="C25879", block="I2C")
        R("2.2k", "+3V3", f"SCL_{seg}", lcsc="C25879", block="I2C")
    d.part("Device:LED", "D", "STATUS (green)", FP["LED0603"], lcsc="C84267", block="I2C").conn(A="STATUS_LED_A", K="STATUS_LED")
    R("330R", "+3V3", "STATUS_LED_A", block="I2C")

    # ------------------------------------------------------------------ RS-485 (front display / smart PDU)
    d.block("RS485", "SP3485EN half duplex; CTRL is a bus end: 120R termination + 680R fail-safe bias; SM712 TVS")
    t = d.part("Interface_UART:SP3485EN", "U", "SP3485EN-L/TR", FP["SOIC8"], lcsc="C8963", block="RS485")
    t.conn({"VCC": "+3V3", "GND": "GND", "RO": "RS485_RX", "DI": "RS485_TX", "DE": "RS485_DE", "~{RE}": "RS485_DE",
            "A": "RS485_A", "B": "RS485_B"})
    C("100nF", "+3V3", "GND", block="RS485")
    R("10k", "RS485_DE", "GND", block="RS485")
    R("120R", "RS485_A", "RS485_B", size="0603", block="RS485")
    R("680R", "+3V3", "RS485_A", block="RS485")
    R("680R", "RS485_B", "GND", block="RS485")
    d.part("Device:D_TVS_Dual_AAC", "D", "SM712", FP["SOT23"], lcsc="C7420375", block="RS485").conn(
        {"1": "RS485_A", "2": "RS485_B", "3": "GND"})

    # ------------------------------------------------------------------ CAN (battery bank chain start)
    d.block("CAN", "SN65HVD230 (3.3V); chain start: split 2 x 60.4R + 4.7nF termination; PESD2CAN ESD")
    cn = d.part("Interface_CAN_LIN:SN65HVD230", "U", "SN65HVD230DR", FP["SOIC8"], lcsc="C12084", block="CAN")
    cn.conn({"VCC": "+3V3", "GND": "GND", "D": "CAN_TX", "R": "CAN_RX", "Rs": "GND", "CANH": "CANH", "CANL": "CANL"})
    cn.NC("Vref")
    C("100nF", "+3V3", "GND", block="CAN")
    R("60.4R 1%", "CANH", "CAN_SPLIT", size="0603", block="CAN")
    R("60.4R 1%", "CANL", "CAN_SPLIT", size="0603", block="CAN")
    C("4.7nF", "CAN_SPLIT", "GND", block="CAN")
    d.part("Device:D_TVS_Dual_AAC", "D", "PESD2CAN", FP["SOT23"], lcsc="C284078", block="CAN").conn(
        {"1": "CANH", "2": "CANL", "3": "GND"})
    R("100R", "CHAIN_OUT_EXP", "CHAIN_OUT", block="CAN")
    R("100R", "CAN_WAKE_EXP", "CAN_WAKE", block="CAN")

    # ------------------------------------------------------------------ fans + temperature
    d.block("FANS + NTC", "NF-A4x20 PWM: open-drain PWM (2N7002, firmware inverts), tach pulled to 3.3V; 10k B3950 NTCs")
    for i in (1, 2):
        q_ = d.part("Transistor_FET:2N7002", "Q", "2N7002", FP["SOT23"], lcsc="C8545", block="FANS + NTC")
        q_.conn({"1": f"FAN{i}_PWM_G", "2": "GND", "3": f"FAN{i}_PWM"})
        R("100k", f"FAN{i}_PWM_G", "GND", lcsc="C25741", block="FANS + NTC")
        R("10k", "+3V3", f"FAN{i}_TACH", lcsc="C25744", block="FANS + NTC")
        C("1nF", f"FAN{i}_TACH", "GND", lcsc="C1523", block="FANS + NTC")
        d.part("Connector:Conn_01x04_Pin", "J", f"FAN{i}", FP["FAN"], lcsc="C240840", block="FANS + NTC").conn(
            {"1": "GND", "2": "+12V", "3": f"FAN{i}_TACH", "4": f"FAN{i}_PWM"})
    for n in ("NTC_INLET", "NTC_EXH"):
        R("10k 1%", "+3V3", n, lcsc="C25744", block="FANS + NTC")
        C("100nF", n, "GND", lcsc="C1525", block="FANS + NTC")
    d.part("Connector_Generic:Conn_01x02", "J", "NTC_EXH", FP["PH2"], lcsc="C131337", block="FANS + NTC").conn(
        {"1": "NTC_EXH", "2": "GND"})

    # ------------------------------------------------------------------ harness connectors
    d.block("HARNESS", "JST-GH-compatible (CJT A1257WV) - pin-outs in the file header / INTERCONNECT.md")
    # series resistors on every logic line that leaves the board (ESD current limit)
    for a_, b_ in (("ON_BATTERY", "ON_BATTERY_MCU"), ("FORCE_OFF", "FORCE_OFF_MCU"), ("BTN_SYS", "BTN_SYS_MCU"),
                   ("BTN_BAT", "BTN_BAT_IN"), ("IO_INT", "IO_INT_IN"), ("DC_INT", "DC_INT_IN"),
                   ("IO_NRST", "IO_NRST_OUT"), ("DC_NRST", "DC_NRST_OUT"), ("LED_DATA", "LED_DATA_MCU")):
        R("100R", a_, b_, lcsc="C25076", block="HARNESS")
    for n in ("ON_BATTERY_MCU", "FORCE_OFF_MCU"):
        R("100k", n, "GND", lcsc="C25741", block="HARNESS")
    for n in ("BTN_SYS_MCU", "BTN_BAT_IN", "IO_INT_IN", "DC_INT_IN"):
        R("10k", "+3V3", n, lcsc="C25744", block="HARNESS")
    gh = lambda n, val, fpk, lc: d.part(f"Connector_Generic_MountingPin:Conn_01x{n:02d}_MountingPin", "J", val, FP[fpk],
                                        lcsc=lc, block="HARNESS")
    gh(12, "PWR", "GH12", "C272988").conn({"1": "+24V_AON", "2": "+24V_AON", "3": "GND", "4": "GND", "5": "GND",
                                           "6": "SDA_PWR", "7": "SCL_PWR", "8": "PWR_INT", "9": "FORCE_OFF",
                                           "10": "ON_BATTERY", "11": "BTN_SYS", "12": "GND", "MP": "GND"})
    gh(12, "FRONT", "GH12", "C272988").conn({"1": "+24V_FRONT", "2": "GND", "3": "USB_DP", "4": "USB_DN", "5": "GND",
                                             "6": "RS485_A", "7": "RS485_B", "8": "GND", "9": "BTN_SYS", "10": "BTN_BAT",
                                             "11": "LED_DATA", "12": "NTC_INLET", "MP": "GND"})
    gh(8, "IO", "GH8", "C225124").conn({"1": "+24V_IO", "2": "GND", "3": "GND", "4": "SDA_IO", "5": "SCL_IO",
                                        "6": "IO_INT", "7": "IO_NRST", "8": "GND", "MP": "GND"})
    gh(8, "DC", "GH8", "C225124").conn({"1": "+24V_DC", "2": "GND", "3": "GND", "4": "SDA_DC", "5": "SCL_DC",
                                        "6": "DC_INT", "7": "DC_NRST", "8": "GND", "MP": "GND"})
    gh(6, "BANK (CAN)", "GH6", "C225122").conn({"1": "CANH", "2": "CANL", "3": "GND", "4": "CHAIN_OUT", "5": "CAN_WAKE",
                                                "6": "GND", "MP": "GND"})
    gh(4, "SPDU (RS-485)", "GH4", "C225120").conn({"1": "RS485_A", "2": "RS485_B", "3": "GND", "4": "GND", "MP": "GND"})
    for _ in range(2):
        d.part("Mechanical:MountingHole_Pad", "H", "M3 (bracket)", FP["HOLE"], block="HARNESS").conn({"1": "CGND"})

    d.note("CTRL v0.1 - design notes\n"
           "- Power budget: 3.3V ~0.75A peak (ESP32-S3 Wi-Fi TX 0.5A, W5500 0.13A) -> ~0.25A at 12V;\n"
           "  fans 2 x 0.05A; LMR16006 rated 0.6A.\n"
           "- All outputs (IO/DC reset lines, chain, wake) default inactive while the ESP boots.\n"
           "- USB D+/D- go to the FRONT board's USB-C service port (ESD there).\n"
           "- Wi-Fi works poorly inside the steel case: Ethernet is the primary link.")
    return d


# HanRun HR911105A, from its LCSC/EasyEDA symbol (pins checked against the footprint by check_pads.py)
RJ45_SYM = "Connector:RJ45_Hanrun_HR911105A_Horizontal"
RJ45_MAP = {"TD+": "ETH_TXP", "TD-": "ETH_TXN", "TCT": "ETH_TCT", "RD+": "ETH_RDP", "RD-": "ETH_RDN", "RCT": "ETH_RCT",
            "8": "CGND", "SH": "CGND",                          # Bob-Smith 1nF return and shield -> chassis
            "9": "+3V3", "10": "ETH_LED_G",                     # green LED (anode 9) - LINKLED, active low
            "12": "+3V3", "11": "ETH_LED_Y"}                    # yellow LED (anode 12) - ACTLED, active low

if __name__ == "__main__":
    import os
    os.environ["PICK_CACHE"] = str(HERE / "passives.json")
    import pick
    Design.picker = staticmethod(pick.pick)
    d = build()
    out = d.write(HERE)
    print("wrote", out)
