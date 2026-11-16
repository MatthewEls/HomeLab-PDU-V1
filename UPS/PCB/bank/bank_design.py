"""
BANK - battery bank board (one design: internal battery of both 2U units = bank 0, and every expansion bank).
See UPS/INTERCONNECT.md (H15-H18, H20, H22), UPS/README.md section 0C, and DESIGN.md in this folder.

Pack: 6S LiFePO4 32700 (6S2P on the 10", 6S5P on the 19"), 17.4-21.9 V. Board 54 x 100 mm, 4 layers, 2 oz.

Power path (parallel FET configuration of the BQ76942, SLUSE14B 11.4):
  PACK+ --F1 40A-- BAT_F --+-- Q2,Q3 DSG (BQ) -- DSG_P -- Q5,Q6 ideal diode (U2 LM5050-1) --+-- BUS_P (BUS+)
                           |                                                                 |
                           +-- Q4 CHG (BQ) -- CHG_B -- U5 TPS16630 5 A -- CHG_A -- Q9 (U4 LM5050-1, blocks CHG_A->BUS)
  PACK- (VSS) --R1 1 mOhm shunt-- GND (BUS-)
  - discharge only through the ideal diode: banks can feed the bus, never each other
  - charge only through the 5 A eFuse, enabled by the MCU
  - the DSG FETs may only switch on while BAT BUS is within ~0.6-0.8 V of the pack (U3 comparator -> BQ DFETOFF);
    once on they stay on (the comparator sees max(BUS, DSG_P)); a 100 ohm / 0.2 A path (Q8) can pre-charge a dead bus

Connectors:
  J1 PACK+  J2 PACK-  J3 BUS+  J4 BUS-      M4 PCB terminals (ring lugs, 10/12 AWG)
  J5 CELLS  (JST-XH 7): 1 B- (TAP0) 2 TAP1 ... 6 TAP5 7 B+ (TAP6)
  J6/J7 NTC pack 1/2 (JST-PH 2, BQ TS1/TS3): 1 NTC 2 VSS;  J9 NTC pack 3 / air (JST-PH 2, MCU ADC): 1 NTC 2 GND
  J8 DEBUG (1.27 mm 1x8, DNP): 1 +3V3 2 TXD0 3 RXD0 4 EN 5 BOOT 6 USB_D+ 7 USB_D- 8 GND
  J10 CAN IN (GH 6)  = CTRL J5: 1 CANH 2 CANL 3 GND 4 CHAIN_IN  5 CAN_WAKE 6 GND
  J11 CAN OUT(GH 6)          : 1 CANH 2 CANL 3 GND 4 CHAIN_OUT 5 CAN_WAKE 6 OUT_SENSE (next unit grounds it)
  J12 FRONT  (GH 6)          : 1 LED1 2 LED2 3 LED3 4 GND 5 BTN (to GND = wake/press) 6 GND
  J13-J16 FAN1-4 (4-pin PWM): 1 GND 2 +12V 3 TACH 4 PWM

Run:  /opt/eda/bin/python UPS/PCB/bank/bank_design.py      -> bank.kicad_sch / bank.kicad_pro
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
sys.path.insert(0, str(HERE))
os.environ["PICK_CACHE"] = str(HERE / "passives.json")
import pick  # noqa: E402
from kigen import Design  # noqa: E402
import bank_symbols  # noqa: E402

Design.picker = staticmethod(pick.pick)

FP = {
    "BQ": "Package_QFP:TQFP-48_7x7mm_P0.5mm",
    "EFUSE": "Package_SO:HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm_Mask2.4x3.7mm",
    "PWRFET": "Package_TO_SOT_SMD:TDSON-8-1",
    "ESP": "RF_Module:ESP32-S2-MINI-1U",       # S3-MINI-1U shares the S2-MINI-1U land pattern (as on SPDU)
    "SOIC8": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "SOT23-6": "Package_TO_SOT_SMD:SOT-23-6",
    "SOT23-5": "Package_TO_SOT_SMD:SOT-23-5", "SOT23": "Package_TO_SOT_SMD:SOT-23",
    "SMA": "Diode_SMD:D_SMA", "SMB": "Diode_SMD:D_SMB", "SOD123": "Diode_SMD:D_SOD-123",
    "FUSE40": "Fuse:Fuse_Littelfuse-NANO2-885", "F1812": "Fuse:Fuse_1812_4532Metric",
    "R2512": "Resistor_SMD:R_2512_6332Metric", "NTC0805": "Resistor_SMD:R_0805_2012Metric",
    "NETTIE": "NetTie:NetTie-2_SMD_Pad0.5mm",
    "LED0603": "LED_SMD:LED_0603_1608Metric", "SW": "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
    "L47": "Inductor_SMD:L_Changjiang_FNR6045S", "L2u2": "Inductor_SMD:L_Changjiang_FNR4030S",
    "M4": "pwr:XFCN_T44007_M4",   # drawn by the PWR agent from the XFCN drawing (UPS/PCB/pwr/pwr.pretty, see fp-lib-table)
    "XH7": "Connector_JST:JST_XH_B7B-XH-A_1x07_P2.50mm_Vertical",
    "GH6": "Connector_JST:JST_GH_BM06B-GHS-TBT_1x06-1MP_P1.25mm_Vertical",
    "PH2": "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
    "FAN": "Connector:FanPinHeader_1x04_P2.54mm_Vertical",
    "DBG": "Connector_PinHeader_1.27mm:PinHeader_1x08_P1.27mm_Vertical_SMD_Pin1Left",   # SMD: fits on the back
    "HOLE": "MountingHole:MountingHole_3.2mm_M3_Pad_Via",
}
LC = {  # LCSC codes of the non-passive parts (stock checked in the offline JLC DB, see DESIGN.md BOM)
    "BQ": None,                     # BQ76942PFBR: not on LCSC/JLC -> global sourcing (TI, Mouser, DigiKey)
    "PWRFET": "C501508",            # BSC010N04LS 40 V 1.0 mOhm TDSON-8FL
    "LM5050": "C473393",            # LM5050MKX-1/NOPB
    "TPS1663": "C1849461",          # TPS16630PWPR
    "CMP": "C34731",                # LMV331IDBVR
    "FUSE40": "C1972599",           # Littelfuse 0456040.DRSD 40 A 75 V NANO2
    "SHUNT": "C840615",             # CRE2512-FZ-R001E-3 1 mOhm 3 W 50 ppm
    "TVS24": "C19077578",           # SMBJ24A
    "Z16": "C19077413",             # BZT52C16
    "D100": "C81598",               # 1N4148W 100 V
    "SCHOTTKY": "C64982",           # B340A 40 V 3 A (kit part, SMA)
    "BAT54C": "C22466350",          # BAT54C dual common cathode
    "NPN": "C2145",                 # MMBT5551 160 V (REGIN pre-regulator)
    "NFET": "C8545",                # 2N7002
    "NFETK": "C22379475",           # 2N7002K (0.9 ohm, CAN termination switch)
    "PFET": "C545576",              # SI2319A -40 V 4.4 A (bus pre-charge)
    "NTC": "C51597",                # CMFB103F3950FANT 10k B3950 0805 (kit NTC)
    "PTC": "C19078719",             # 1812L050/60GR 0.5 A 60 V
    "LMR16006": "C87080", "TPS563201": "C116592", "L47": "C36414", "L2u2": "C279948",
    "ESP": "C22356044",             # ESP32-S3-MINI-1U-N4R2 (as SPDU; u.FL, steel case)
    "CAN": "C12084", "PESD2CAN": "C284078",
    "LED_G": "C965804", "SW": "C318884",
    "M4": "C481455",                # XFCN T44007 M4 60 A PCB terminal
    "XH7": "C144398", "GH6": "C225122", "PH2": "C131337", "FAN": "C240840",
}

# ---------------------------------------------------------------- design values (equations in DESIGN.md)
R_ILIM = "3.57k"      # TPS1663 Eq. 6: I_OL = 18 / 3.57 = 5.04 A
R_IMON = "15k"        # TPS1663 Eq. 9: V = I * 27.9 uA/A * 15k = 0.419 V/A -> 2.09 V at 5 A
C_DVDT = "22nF"       # TPS1663: dV/dt = 2 uA * 25 / 22 nF = 2.3 V/ms
R_UV = ("115k", "10k")   # TPS1663 UVLO: 1.2 * (1 + 115/10) = 15.0 V
R_OV = ("178k", "10k")   # TPS1663 OVP:  1.2 * (1 + 178/10) = 22.56 V (bus max 21.9 V)
R_CMP_MAX = ("1.4M", "100k")  # max(BUS,DSG_P) * 1/15 (1.5 MOhm: 14 uA pack drain while the bank sleeps)
R_CMP_REF = ("1.47M", "100k") # BAT * 1/15.7 -> 0.9554 x BAT; with the 10M hysteresis the enable point is 0.964 x BAT (0.62 V window at 17.4 V, 0.77 V at 21.6 V)
R_FB12 = ("100k", "6.8k")     # LMR16006: 0.765 * (1 + 100/6.8) = 12.0 V (as CTRL)
R_FB33 = ("33.2k", "10k")     # TPS563201: 0.768 * (1 + 33.2/10) = 3.32 V (as CTRL)

# ESP32-S3-MINI-1U pin map. ADC1 (IO1-IO10) for analog; straps IO0/3/45/46 kept free; IO26 left free (PSRAM CS
# on the R2 variant); IO19/20 = USB to the debug header.
MCU = {"IO1": "CHG_IMON", "IO2": "NTC_EXT", "IO4": "DSG_ALLOW", "IO5": "PRECHG_EN", "IO6": "STATUS_LED",
       "IO7": "LED3_MCU", "IO8": "SDA", "IO9": "SCL", "IO10": "BQ_ALERT", "IO11": "BQ_RST_MCU",
       "IO12": "CAN_TX", "IO13": "CAN_RX", "IO14": "CHAIN_IN_MCU", "IO15": "CHAIN_OUT_MCU", "IO16": "OUT_SENSE_MCU",
       "IO17": "TERM_EN", "IO18": "DSG_EN", "IO21": "CHG_EN", "IO33": "CHG_FLT",
       "IO35": "FAN1_PWM_G", "IO36": "FAN2_PWM_G", "IO37": "FAN3_PWM_G", "IO38": "FAN4_PWM_G",
       "IO39": "FAN1_TACH", "IO40": "FAN2_TACH", "IO41": "FAN3_TACH", "IO42": "FAN4_TACH",
       "IO47": "LED1_MCU", "IO48": "LED2_MCU",
       "IO0": "BOOT", "EN": "EN", "TXD0": "U0TXD", "RXD0": "U0RXD", "USB_D-": "USB_DN", "USB_D+": "USB_DP",
       "GND": "GND", "3V3": "+3V3"}
MCU_NC = ("IO3", "IO26", "IO34", "IO45", "IO46")


def build():
    bank_symbols.write()
    d = Design("bank", "Battery bank board (BANK) - bank 0 and every expansion bank", rev="0.1", paper="A0",
               lib_dirs=[HERE])
    R, C = d.R, d.C
    fet = lambda val, blk, **kw: d.part("Transistor_FET:BSC028N06LS3", "Q", val, FP["PWRFET"], lcsc=LC["PWRFET"],
                                        block=blk, MPN="Infineon BSC010N04LS", **kw)
    zener16 = lambda k, a, blk: d.part("Device:D_Zener", "D", "BZT52C16", FP["SOD123"], lcsc=LC["Z16"],
                                       block=blk).conn(K=k, A=a)
    tvs = lambda net, blk: d.part("Device:D_Zener", "D", "SMBJ24A (TVS)", FP["SMB"], lcsc=LC["TVS24"],
                                  block=blk).conn(K=net, A="GND")
    nfet = lambda g, s, dr, blk, k=False: d.part("Transistor_FET:2N7002K" if k else "Transistor_FET:2N7002", "Q",
                                                 "2N7002K" if k else "2N7002", FP["SOT23"],
                                                 lcsc=LC["NFETK"] if k else LC["NFET"], block=blk).conn(G=g, S=s, D=dr)

    # ================================================================== power terminals + pack fuse + shunt
    d.block("PACK", "M4 terminals (T44007, ring lugs 10/12 AWG); F1 40A NANO2 at PACK+; 1 mOhm low-side shunt PACK- -> BUS- "
                    "with Kelvin net-ties to the BQ76942 SRP/SRN filter")
    term = lambda name, net: d.part("Connector_Generic:Conn_01x01", "J", name, FP["M4"], lcsc=LC["M4"], block="PACK",
                                    MPN="XFCN T44007 (M4, 60A)").conn({"1": net})
    term("PACK+", "PACK_POS")
    term("PACK-", "VSS")
    term("BUS+", "BUS_P")
    term("BUS-", "GND")
    d.part("Device:Fuse", "F", "40A 0456040.DRSD", FP["FUSE40"], lcsc=LC["FUSE40"], block="PACK",
           MPN="Littelfuse 0456040.DRSD").conn({"1": "PACK_POS", "2": "BAT_F"})
    d.part("Device:R", "R", "1mR 3W 1% (shunt)", FP["R2512"], lcsc=LC["SHUNT"], block="PACK",
           MPN="CRE2512-FZ-R001E-3").conn({"1": "VSS", "2": "GND"})
    d.part("Device:NetTie_2", "NT", "Kelvin SRP", FP["NETTIE"], block="PACK").conn({"1": "VSS", "2": "SRP_K"})
    d.part("Device:NetTie_2", "NT", "Kelvin SRN", FP["NETTIE"], block="PACK").conn({"1": "GND", "2": "SRN_K"})
    tvs("BAT_F", "PACK")
    for _ in range(2):
        C("4.7uF/50V", "BAT_F", "GND", size="1206", block="PACK")
    C("100nF/50V", "BAT_F", "GND", block="PACK")

    # ================================================================== BMS
    d.block("BMS", "BQ76942 (SLUSE14B 16.2 example circuit): 6S on VC0-VC5 + VC10 (VC6-9 shorted to VC5, Table 16-3), "
                   "20R/220nF cell filters, BAT diode+RC, CP1 470nF, MMBT5551 REGIN pre-regulator, parallel FET mode")
    bq = d.part("bank:BQ76942PFB", "U", "BQ76942PFBR", FP["BQ"], lcsc=LC["BQ"], block="BMS", MPN="TI BQ76942PFBR")
    bq.conn({"VC0": "VC0", "VC1": "VC1", "VC2": "VC2", "VC3": "VC3", "VC4": "VC4", "VC5": "VC5",
             "VC6": "VC5", "VC7": "VC5", "VC8": "VC5", "VC9": "VC5", "VC10": "VC10",
             "VSS": "VSS", "SRP": "SRP", "SRN": "SRN",
             "TS1": "NTC_P1", "TS2": "BQ_TS2", "TS3": "NTC_P2", "DCHG": "NTC_FET",
             "BAT": "BQ_BAT", "CP1": "BQ_CP1", "CHG": "BQ_CHG", "DSG": "BQ_DSG", "PACK": "BQ_PACK", "LD": "BQ_LD",
             "BREG": "BQ_BREG", "REGIN": "BQ_REGIN", "REG1": "BQ_REG1", "REG18": "BQ_REG18",
             "SDA": "SDA", "SCL": "SCL", "ALERT": "BQ_ALERT", "CFETOFF": "CHG_EN", "DFETOFF": "DSG_ALLOW",
             "RST_SHUT": "BQ_RST_SHUT"})
    bq.NC("1", "3", "5", "7", "9", "11", "19", "44", "PCHG", "PDSG", "REG2", "FUSE", "HDQ", "DDSG")
    # cell taps: 20 ohm series + 220 nF differential (Table 7.x RC = 20-100 ohm, CC = 0.1-1 uF; Fig. 16-3 values)
    J = d.part("Connector_Generic:Conn_01x07", "J", "CELLS (XH-7)", FP["XH7"], lcsc=LC["XH7"], block="BMS")
    J.conn({str(i + 1): f"TAP{i}" for i in range(7)})
    taps = [("TAP0", "VC0"), ("TAP1", "VC1"), ("TAP2", "VC2"), ("TAP3", "VC3"), ("TAP4", "VC4"), ("TAP5", "VC5"),
            ("TAP6", "VC10")]
    for (t, v) in taps:
        R("20R", t, v, size="0603", block="BMS")
    C("220nF", "VC0", "VSS", block="BMS")
    for (a, b) in (("VC1", "VC0"), ("VC2", "VC1"), ("VC3", "VC2"), ("VC4", "VC3"), ("VC5", "VC4"), ("VC10", "VC5")):
        C("220nF", a, b, block="BMS")
    # BAT supply: diode + 100R + 1uF/100pF (16.2 bullet 3, Fig. 16-3 D1/R1/C1/C2), from the fused stack
    d.part("Diode:1N4148W", "D", "1N4148W", FP["SOD123"], lcsc=LC["D100"], block="BMS").conn(A="BAT_F", K="BQ_BAT_D")
    R("100R", "BQ_BAT_D", "BQ_BAT", size="0603", block="BMS")
    C("1uF/50V", "BQ_BAT", "VSS", size="0603", block="BMS")
    C("100pF/50V", "BQ_BAT", "VSS", block="BMS")
    C("470nF/25V", "BQ_CP1", "BQ_BAT", size="0603", block="BMS")      # charge pump, 16.2: 470 nF recommended
    # REGIN pre-regulator (16.2.2): NPN from the stack via a separate diode + 150R, 1uF; 22nF on REGIN; 10M BREG-VSS
    d.part("Diode:1N4148W", "D", "1N4148W", FP["SOD123"], lcsc=LC["D100"], block="BMS").conn(A="BAT_F", K="BQ_BJT_D")
    R("150R", "BQ_BJT_D", "BQ_BJT_C", size="0603", block="BMS")
    C("1uF/50V", "BQ_BJT_C", "VSS", size="0603", block="BMS")
    d.part("Transistor_BJT:MMBT5551L", "Q", "MMBT5551", FP["SOT23"], lcsc=LC["NPN"], block="BMS").conn(
        B="BQ_BREG", C="BQ_BJT_C", E="BQ_REGIN")
    C("22nF/25V", "BQ_REGIN", "VSS", block="BMS")
    R("10M", "BQ_BREG", "VSS", block="BMS")
    C("1uF", "BQ_REG1", "VSS", block="BMS")            # CEXT REG1 = 1 uF (7.12)
    C("2.2uF", "BQ_REG18", "VSS", size="0603", block="BMS")   # CREG18 1.8-22 uF (7.10)
    # coulomb counter filter: 100R in each line, 100nF + 100pF differential (16.2 bullet 8)
    R("100R", "SRP_K", "SRP", block="BMS")
    R("100R", "SRN_K", "SRN", block="BMS")
    C("100nF", "SRP", "SRN", block="BMS")
    C("100pF", "SRP", "SRN", block="BMS")
    # PACK / LD sense: 2 x 5.1k each (Fig. 16-4 R33-R36). PACK reads the bus, LD the discharge side of the DSG FETs
    R("5.1k", "BUS_P", "BQ_PACK_M", size="0603", block="BMS")
    R("5.1k", "BQ_PACK_M", "BQ_PACK", size="0603", block="BMS")
    R("5.1k", "DSG_P", "BQ_LD_M", size="0603", block="BMS")
    R("5.1k", "BQ_LD_M", "BQ_LD", size="0603", block="BMS")
    # thermistors: TS1/TS3 = pack (JST-PH), DCHG = FET hot spot on board; 18k internal pull-up, C < 4 nF (16.2)
    for n, ref in (("NTC_P1", "NTC PACK1"), ("NTC_P2", "NTC PACK2")):
        d.part("Connector_Generic:Conn_01x02", "J", ref, FP["PH2"], lcsc=LC["PH2"], block="BMS").conn(
            {"1": n, "2": "VSS"})
        C("1nF", n, "VSS", block="BMS")
    d.part("Device:Thermistor_NTC", "TH", "10k B3950 (FET hot spot)", FP["NTC0805"], lcsc=LC["NTC"], block="BMS").conn(
        {"1": "NTC_FET", "2": "VSS"})
    # TS2 = wake from SHUTDOWN (pull low): front button or CAN_WAKE via Q, 10k as Fig. 16-3 R18
    R("10k", "BQ_TS2", "TS2_EXT", block="BMS")
    # host interface: 4.7k pull-ups to 3V3, ALERT open drain, RST_SHUT from MCU (1k + 100k to VSS)
    R("4.7k", "+3V3", "SDA", block="BMS")
    R("4.7k", "+3V3", "SCL", block="BMS")
    R("10k", "+3V3", "BQ_ALERT", block="BMS")
    R("1k", "BQ_RST_MCU", "BQ_RST_SHUT", block="BMS")
    R("100k", "BQ_RST_SHUT", "VSS", block="BMS")

    # ================================================================== protection FETs (BQ drivers)
    d.block("BMS FETS", "Parallel FET config: Q1/Q2 DSG (drain BAT_F, source DSG_P), Q6 CHG (source BAT_F, drain CHG_B). "
                        "Gate: series R, 10M G-S, 16V zener G-S (Fig. 16-4). DSG 1k series (16.5)")
    for _ in range(2):
        fet("BSC010N04LS (DSG)", "BMS FETS").conn(D="BAT_F", S="DSG_P", G="DSG_G")
    R("1k", "BQ_DSG", "DSG_G", size="0603", block="BMS FETS")
    R("10M", "DSG_G", "DSG_P", block="BMS FETS")
    zener16("DSG_G", "DSG_P", "BMS FETS")
    fet("BSC010N04LS (CHG)", "BMS FETS").conn(D="CHG_B", S="BAT_F", G="CHG_G")
    R("5.1k", "BQ_CHG", "CHG_G", size="0603", block="BMS FETS")
    R("10M", "CHG_G", "BAT_F", block="BMS FETS")
    zener16("CHG_G", "BAT_F", "BMS FETS")
    C("4.7uF/50V", "DSG_P", "GND", size="1206", block="BMS FETS")
    R("100k", "DSG_P", "GND", size="0603", block="BMS FETS", Note="bleeds DSG_P when the DSG FETs are off (enable latch)")

    # ================================================================== discharge ideal diode
    d.block("IDEAL DIODE", "LM5050-1 + 2 x BSC010N04LS, DSG_P -> BUS_P (SNVS629F Fig. 24): VS via 100R/100nF, "
                           "B340A clamp on IN, SMBJ24A on OUT. OFF tied low: always an ideal diode")
    u = d.part("Power_Management:LM5050-1", "U", "LM5050MK-1", FP["SOT23-6"], lcsc=LC["LM5050"], block="IDEAL DIODE")
    u.conn(VS="VS_A", GND="GND", OFF="GND", IN="DSG_P", GATE="ID_G", OUT="BUS_P")
    R("100R", "DSG_P", "VS_A", size="0603", block="IDEAL DIODE")
    C("100nF/50V", "VS_A", "GND", block="IDEAL DIODE")
    for _ in range(2):
        fet("BSC010N04LS (ideal diode)", "IDEAL DIODE").conn(D="BUS_P", S="DSG_P", G="ID_G")
    d.part("Device:D_Schottky", "D", "B340A", FP["SMA"], lcsc=LC["SCHOTTKY"], block="IDEAL DIODE").conn(K="DSG_P", A="GND")
    tvs("BUS_P", "IDEAL DIODE")
    for _ in range(2):
        C("4.7uF/50V", "BUS_P", "GND", size="1206", block="IDEAL DIODE")

    # ================================================================== discharge enable window (hardware interlock)
    d.block("DSG ENABLE", "DSG_ALLOW -> BQ DFETOFF (high = allowed). Comparator releases only when max(BUS,DSG_P) > "
                          "0.964 x BAT (0.6-0.8 V window); once DSG is on DSG_P = BAT keeps it released. MCU DSG_EN via 100k/4.7uF "
                          "holds ~0.5 s through an MCU reset. Default off")
    d.part("Device:D_Schottky_Dual_CommonCathode_AAK", "D", "BAT54C (max of BUS, DSG_P)", FP["SOT23"], lcsc=LC["BAT54C"],
           block="DSG ENABLE").conn({"1": "BUS_P", "2": "DSG_P", "3": "CMP_MAXV"})
    d.part("Device:D_Schottky_Dual_CommonCathode_AAK", "D", "BAT54C (matching drop)", FP["SOT23"], lcsc=LC["BAT54C"],
           block="DSG ENABLE").conn({"1": "BAT_F", "2": "BAT_F", "3": "CMP_REFV"})
    R(R_CMP_MAX[0], "CMP_MAXV", "CMP_P", block="DSG ENABLE")
    R(R_CMP_MAX[1], "CMP_P", "GND", block="DSG ENABLE")
    C("10nF", "CMP_P", "GND", block="DSG ENABLE")
    R(R_CMP_REF[0], "CMP_REFV", "CMP_N", block="DSG ENABLE")
    R(R_CMP_REF[1], "CMP_N", "GND", block="DSG ENABLE")
    C("10nF", "CMP_N", "GND", block="DSG ENABLE")
    d.part("Comparator:LMV331", "U", "LMV331IDBVR", FP["SOT23-5"], lcsc=LC["CMP"], block="DSG ENABLE").conn(
        {"+": "CMP_P", "-": "CMP_N", "V+": "+3V3", "V-": "GND", "4": "DSG_ALLOW"})
    C("100nF", "+3V3", "GND", block="DSG ENABLE")
    R("10M", "DSG_ALLOW", "CMP_P", block="DSG ENABLE", Note="hysteresis: enable at 0.964 x BAT, ~0.24 V at the bus")
    R("100k", "DSG_EN", "DSG_ALLOW", block="DSG ENABLE")
    C("4.7uF", "DSG_ALLOW", "GND", size="0603", block="DSG ENABLE")
    R("1M", "DSG_ALLOW", "GND", block="DSG ENABLE")
    R("100k", "DSG_EN", "GND", block="DSG ENABLE")
    # black-start pre-charge of a dead bus: Q8 (P) 100R 0.2 A, MCU-timed (<= 1 s), B340A blocks bus -> pack
    nfet("PRECHG_EN", "GND", "PRE_N", "DSG ENABLE")
    R("100k", "PRECHG_EN", "GND", block="DSG ENABLE")
    R("47k", "PRE_N", "PRE_G", block="DSG ENABLE")
    R("100k", "BAT_F", "PRE_G", block="DSG ENABLE")
    zener16("BAT_F", "PRE_G", "DSG ENABLE")
    d.part("Transistor_FET:AO3401A", "Q", "SI2319A", FP["SOT23"], lcsc=LC["PFET"], block="DSG ENABLE").conn(
        G="PRE_G", S="BAT_F", D="PRE_A")
    for _ in range(2):
        d.part("Device:R", "R", "200R 1W", FP["R2512"], lcsc=pick.pick("R", "200R", "2512"), block="DSG ENABLE").conn(
            {"1": "PRE_A", "2": "PRE_B"})
    d.part("Device:D_Schottky", "D", "B340A", FP["SMA"], lcsc=LC["SCHOTTKY"], block="DSG ENABLE").conn(A="PRE_B", K="BUS_P")

    # ================================================================== charge path
    d.block("CHARGE", "BUS_P -> Q5 (LM5050-1 U4, reverse block) -> CHG_A -> TPS16630 5.0A eFuse -> CHG_B -> Q6 CHG FET -> BAT_F. "
                      "UVLO 15.0V, OVP 22.6V, auto-retry, SHDN + BQ CFETOFF from CHG_EN (default off)")
    u = d.part("Power_Management:LM5050-1", "U", "LM5050MK-1", FP["SOT23-6"], lcsc=LC["LM5050"], block="CHARGE")
    u.conn(VS="VS_B", GND="GND", OFF="GND", IN="BUS_P", GATE="CB_G", OUT="CHG_A")
    R("100R", "BUS_P", "VS_B", size="0603", block="CHARGE")
    C("100nF/50V", "VS_B", "GND", block="CHARGE")
    fet("BSC010N04LS (charge block)", "CHARGE").conn(D="CHG_A", S="BUS_P", G="CB_G")
    e = d.part("bank:TPS16630PWP", "U", "TPS16630PWPR", FP["EFUSE"], lcsc=LC["TPS1663"], block="CHARGE")
    e.conn({"IN": "CHG_A", "P_IN": "CHG_A", "OUT": "CHG_B", "UVLO": "TPS_UV", "OVP": "TPS_OV", "~{SHDN}": "TPS_SHDN",
            "MODE": "GND", "IMON": "CHG_IMON", "~{FLT}": "CHG_FLT", "dVdT": "TPS_DVDT", "ILIM": "TPS_ILIM",
            "GND": "GND", "EP": "GND"})
    e.NC("PGOOD", "4", "5", "17")
    C("1uF/50V", "CHG_A", "GND", size="0805", block="CHARGE")
    C("1uF/50V", "CHG_B", "GND", size="0805", block="CHARGE")
    R(R_UV[0], "CHG_A", "TPS_UV", block="CHARGE")
    R(R_UV[1], "TPS_UV", "GND", block="CHARGE")
    R(R_OV[0], "CHG_A", "TPS_OV", block="CHARGE")
    R(R_OV[1], "TPS_OV", "GND", block="CHARGE")
    R(R_ILIM, "TPS_ILIM", "GND", block="CHARGE")
    R(R_IMON, "CHG_IMON", "GND", block="CHARGE")
    C("1nF", "CHG_IMON", "GND", block="CHARGE")
    C(C_DVDT, "TPS_DVDT", "GND", block="CHARGE")
    R("1k", "CHG_EN", "TPS_SHDN", block="CHARGE")
    R("47k", "TPS_SHDN", "GND", block="CHARGE", Note="holds SHDN < 0.8 V against the 10 uA pin source")
    R("100k", "CHG_EN", "GND", block="CHARGE")
    R("10k", "+3V3", "CHG_FLT", block="CHARGE")

    # ================================================================== own supply
    d.block("POWER", "BAT_F -> 0.5A/60V PTC -> LMR16006X 12V (fans) -> TPS563201 3.3V. EN = BQ REG1 (BQ awake) OR CAN_WAKE "
                     "(first boot of an unprogrammed BQ). The board is off whenever the BQ76942 is in SHUTDOWN")
    d.part("Device:Polyfuse", "F", "0.5A 60V (1812L050/60GR)", FP["F1812"], lcsc=LC["PTC"], block="POWER").conn(
        {"1": "BAT_F", "2": "+VLOGIC"})
    C("2.2uF/50V", "+VLOGIC", "GND", size="1206", lcsc="C50254", block="POWER")
    C("2.2uF/50V", "+VLOGIC", "GND", size="1206", lcsc="C50254", block="POWER")
    C("100nF/50V", "+VLOGIC", "GND", lcsc="C307331", block="POWER")
    u = d.part("Regulator_Switching:LMR16006YQ", "U", "LMR16006XDDCR", FP["SOT23-6"], lcsc=LC["LMR16006"], block="POWER")
    u.conn({"VIN": "+VLOGIC", "GND": "GND", "4": "EN_12V", "FB": "FB_12V", "SW": "SW_12V", "CB": "CB_12V"})
    d.part("Device:D_Schottky_Dual_CommonCathode_AAK", "D", "BAT54C (EN OR)", FP["SOT23"], lcsc=LC["BAT54C"],
           block="POWER").conn({"1": "BQ_REG1", "2": "WAKE_IN", "3": "EN_12V"})
    R("47k", "EN_12V", "GND", block="POWER", Note="EN sources up to 7.2 uA: 0.34 V < 1.05 V min threshold")
    C("100nF/50V", "CB_12V", "SW_12V", lcsc="C307331", block="POWER")
    d.part("Device:D_Schottky", "D", "B340A (catch)", FP["SMA"], lcsc=LC["SCHOTTKY"], block="POWER").conn(A="GND", K="SW_12V")
    d.part("Device:L", "L", "47uH 1.2A", FP["L47"], lcsc=LC["L47"], block="POWER").conn({"1": "SW_12V", "2": "+12V"})
    R(R_FB12[0], "+12V", "FB_12V", lcsc="C25741", block="POWER")
    R(R_FB12[1], "FB_12V", "GND", lcsc="C25917", block="POWER")
    C("22uF/25V", "+12V", "GND", size="1206", lcsc="C12891", block="POWER")
    C("22uF/25V", "+12V", "GND", size="1206", lcsc="C12891", block="POWER")
    u = d.part("Regulator_Switching:TPS563201", "U", "TPS563201DDCR", FP["SOT23-6"], lcsc=LC["TPS563201"], block="POWER")
    u.conn(VIN="+12V", GND="GND", EN="+12V", VFB="FB_3V3", SW="SW_3V3", VBST="BST_3V3")
    C("10uF/25V", "+12V", "GND", size="0805", lcsc="C15850", block="POWER")
    C("100nF/50V", "+12V", "GND", lcsc="C307331", block="POWER")
    C("100nF", "BST_3V3", "SW_3V3", lcsc="C1525", block="POWER")
    d.part("Device:L", "L", "2.2uH 2.95A", FP["L2u2"], lcsc=LC["L2u2"], block="POWER").conn({"1": "SW_3V3", "2": "+3V3"})
    R(R_FB33[0], "+3V3", "FB_3V3", lcsc="C122548", block="POWER")
    R(R_FB33[1], "FB_3V3", "GND", lcsc="C25744", block="POWER")
    C("22uF/10V", "+3V3", "GND", size="0805", lcsc="C45783", block="POWER")
    C("22uF/10V", "+3V3", "GND", size="0805", lcsc="C45783", block="POWER")
    for net in ("GND", "VSS", "BAT_F", "BQ_BAT", "BQ_REGIN", "+VLOGIC", "+12V", "+3V3", "VS_A", "VS_B", "CHG_A", "CGND"):
        d.part("power:PWR_FLAG", "#FLG", "PWR_FLAG", "", block="POWER").conn({"1": net})

    # ================================================================== MCU
    d.block("MCU", "ESP32-S3-MINI-1U-N4R2 (u.FL: steel case). Reads the BQ76942 over I2C, reports over CAN")
    m = d.part("RF_Module:ESP32-S3-MINI-1U", "U", "ESP32-S3-MINI-1U-N4R2", FP["ESP"], lcsc=LC["ESP"], block="MCU")
    m.conn(MCU)
    m.NC(*MCU_NC)
    C("22uF/10V", "+3V3", "GND", size="0805", lcsc="C45783", block="MCU")
    C("100nF", "+3V3", "GND", lcsc="C1525", block="MCU")
    C("100nF", "+3V3", "GND", lcsc="C1525", block="MCU")
    R("10k", "+3V3", "EN", lcsc="C25744", block="MCU")
    C("1uF", "EN", "GND", block="MCU")
    R("10k", "+3V3", "BOOT", lcsc="C25744", block="MCU")
    d.part("Switch:SW_Push", "SW", "RESET", FP["SW"], lcsc=LC["SW"], block="MCU").conn({"1": "EN", "2": "GND"})
    d.part("Switch:SW_Push", "SW", "BOOT", FP["SW"], lcsc=LC["SW"], block="MCU").conn({"1": "BOOT", "2": "GND"})
    d.part("Connector_Generic:Conn_01x08", "J", "DEBUG (DNP)", FP["DBG"], block="MCU", dnp=True).conn(
        {"1": "+3V3", "2": "U0TXD", "3": "U0RXD", "4": "EN", "5": "BOOT", "6": "USB_DP", "7": "USB_DN", "8": "GND"})
    d.part("Device:LED", "D", "STATUS (green)", FP["LED0603"], lcsc=LC["LED_G"], block="MCU").conn(
        A="STATUS_LED_A", K="GND")
    R("1k", "STATUS_LED", "STATUS_LED_A", block="MCU")
    # third pack NTC / compartment air on the MCU ADC: 10k 1% to 3V3, 100nF
    R("10k", "+3V3", "NTC_EXT", block="MCU")
    C("100nF", "NTC_EXT", "GND", block="MCU")
    d.part("Connector_Generic:Conn_01x02", "J", "NTC PACK3/AIR", FP["PH2"], lcsc=LC["PH2"], block="MCU").conn(
        {"1": "NTC_EXT", "2": "GND"})

    # ================================================================== CAN + chain
    d.block("CAN", "SN65HVD230 + PESD2CAN. CAN H/L, GND, CAN_WAKE pass IN->OUT. Split 2 x 60.4R + 4.7nF termination "
                   "switched by two 2N7002K (gates at 12V; off and high-impedance when unpowered). OUT pin 6 = sense")
    cn = d.part("Interface_CAN_LIN:SN65HVD230", "U", "SN65HVD230DR", FP["SOIC8"], lcsc=LC["CAN"], block="CAN")
    cn.conn({"VCC": "+3V3", "GND": "GND", "D": "CAN_TX", "R": "CAN_RX", "Rs": "GND", "CANH": "CANH", "CANL": "CANL"})
    cn.NC("Vref")
    C("100nF", "+3V3", "GND", lcsc="C1525", block="CAN")
    d.part("Device:D_TVS_Dual_AAC", "D", "PESD2CAN", FP["SOT23"], lcsc=LC["PESD2CAN"], block="CAN").conn(
        {"1": "CANH", "2": "CANL", "3": "GND"})
    R("60.4R 1%", "CANH", "TERM_H", size="0603", lcsc="C22946", block="CAN")
    R("60.4R 1%", "CANL", "TERM_L", size="0603", lcsc="C22946", block="CAN")
    nfet("TERM_G", "TERM_MID", "TERM_H", "CAN", k=True)
    nfet("TERM_G", "TERM_MID", "TERM_L", "CAN", k=True)
    C("4.7nF", "TERM_MID", "GND", lcsc="C1538", block="CAN")
    # TERM_EN (MCU, default low) -> Qa -> Qb -> TERM_G at 12V when enabled
    nfet("TERM_EN", "GND", "TERM_N", "CAN")
    R("100k", "TERM_EN", "GND", block="CAN")
    R("100k", "+12V", "TERM_N", block="CAN")
    nfet("TERM_N", "GND", "TERM_G", "CAN")
    R("100k", "+12V", "TERM_G", block="CAN")
    # chain token, out-sense, wake (100R on every line that leaves the board)
    R("100R", "CHAIN_IN", "CHAIN_IN_MCU", block="CAN")
    R("100k", "CHAIN_IN_MCU", "GND", block="CAN")
    R("100R", "CHAIN_OUT_MCU", "CHAIN_OUT", block="CAN")
    R("100R", "OUT_SENSE", "OUT_SENSE_MCU", block="CAN")
    R("10k", "+3V3", "OUT_SENSE_MCU", block="CAN")
    R("100R", "CAN_WAKE", "WAKE_IN", block="CAN")
    R("100k", "WAKE_IN", "GND", block="CAN")
    nfet("WAKE_IN", "GND", "TS2_EXT", "CAN")
    gh = lambda val, conn, blk="CAN": d.part("Connector_Generic_MountingPin:Conn_01x06_MountingPin", "J", val,
                                             FP["GH6"], lcsc=LC["GH6"], block=blk).conn(conn)
    gh("CAN IN", {"1": "CANH", "2": "CANL", "3": "GND", "4": "CHAIN_IN", "5": "CAN_WAKE", "6": "GND", "MP": "GND"})
    gh("CAN OUT", {"1": "CANH", "2": "CANL", "3": "GND", "4": "CHAIN_OUT", "5": "CAN_WAKE", "6": "OUT_SENSE", "MP": "GND"})

    # ================================================================== front (expansion bank) + fans
    d.block("FRONT + FANS", "Front GH-6: 3 LEDs (anode drive, 330R) + button to GND on TS2_EXT (BQ wake + BQ ADCIN read). "
                            "4 x NF-A4x20 PWM: open-drain PWM (2N7002, firmware inverts), tach 10k to 3.3V + 1nF")
    for i in (1, 2, 3):
        R("330R", f"LED{i}_MCU", f"FLED{i}", block="FRONT + FANS")
    gh("FRONT (btn + LEDs)", {"1": "FLED1", "2": "FLED2", "3": "FLED3", "4": "GND", "5": "TS2_EXT", "6": "GND", "MP": "GND"},
       "FRONT + FANS")
    for i in (1, 2, 3, 4):
        nfet(f"FAN{i}_PWM_G", "GND", f"FAN{i}_PWM", "FRONT + FANS")
        R("100k", f"FAN{i}_PWM_G", "GND", block="FRONT + FANS")
        R("10k", "+3V3", f"FAN{i}_TACH", block="FRONT + FANS")
        C("1nF", f"FAN{i}_TACH", "GND", block="FRONT + FANS")
        d.part("Connector:Conn_01x04_Pin", "J", f"FAN{i}", FP["FAN"], lcsc=LC["FAN"], block="FRONT + FANS").conn(
            {"1": "GND", "2": "+12V", "3": f"FAN{i}_TACH", "4": f"FAN{i}_PWM"})

    # ================================================================== mechanics
    d.block("MECH", "4 x M3 at 4 mm from the corners (boards_2u.py _corner_holes) on CGND; 1nF/2kV + 1M to GND (as CTRL)")
    for _ in range(4):
        d.part("Mechanical:MountingHole_Pad", "H", "M3", FP["HOLE"], block="MECH").conn({"1": "CGND"})
    C("1nF/2kV", "GND", "CGND", size="1206", lcsc="C9196", block="MECH")
    R("1M", "GND", "CGND", size="0603", block="MECH")

    d.note("BANK v0.1 - design notes (full text in DESIGN.md)\n"
           "- Board GND = BUS- = shunt low side. VSS = PACK- = cell stack bottom = BQ76942 ground.\n"
           "- 32 A peak path (19in): PACK+ -> F1 -> Q1/Q2 -> Q3/Q4 -> BUS+, return BUS- -> R1 -> PACK-. 2 oz, pour on 4 layers.\n"
           "- Charge path <= 5 A: BUS+ -> Q5 -> U5 -> Q6 -> BAT_F.\n"
           "- All enables default off: DSG_EN, CHG_EN, PRECHG_EN, TERM_EN have pull-downs.\n"
           "- BQ76942 settings (OTP) are listed in DESIGN.md section 5.")
    return d


if __name__ == "__main__":
    d = build()
    out = d.write(HERE)
    print("wrote", out)
