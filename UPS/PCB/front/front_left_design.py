"""
FRONT-L - front board, left part (shared by the 19" and 10" 2U). See UPS/PCB/front/DESIGN.md.

Sits 3 mm behind the front panel, under the SYSTEM / BATTERY buttons (19": x -218..-188, 10": x -105..-75).
Panel side: 6 addressable status LEDs (WS2812B-2020) under 3 mm light pipes.
Rear side:  harness from CTRL (J1), the two button leads, TPS54360B 24V->5V buck (LEDs + 10" display),
            74AHCT1G125 level shifter, inlet NTC, the display connectors and (10" only) the SP3485EN
            RS-485 <-> UART bridge for the Waveshare 2.8" board. USB D+/D- pass through to FRONT-U.

Run:  /opt/eda/bin/python UPS/PCB/front/front_left_design.py   -> front_left.kicad_sch

Connectors (JST-GH compatible, CJT A1257WV vertical):
  J1  CTRL  (12): 1 +24V_FRONT 2 GND 3 USB_DP 4 USB_DN 5 GND 6 RS485_A 7 RS485_B 8 GND
                  9 BTN_SYS 10 BTN_BAT 11 LED_DATA 12 NTC_INLET          (1:1 with CTRL J2)
  J2  BTN SYS (4): 1 BTN_SYS_SW (switch NO) 2 GND (switch C) 3 RING_SYS_A (ring LED +) 4 RING_SYS_K (ring LED -)
  J3  BTN BAT (4): 1 BTN_BAT_SW 2 GND 3 RING_BAT_A 4 RING_BAT_K
  J4  USB   (4):  1 GND 2 USB_DP 3 USB_DN 4 GND                          (to FRONT-U J1, twisted pair)
  J5  DISP43 (4): 1 +24V_FRONT 2 GND 3 RS485_A 4 RS485_B                 (19" only: Waveshare 4.3B terminals)
  J6  DISP28 (6): 1 +5V 2 GND 3 D28_RXD (to display RXD/GPIO44) 4 D28_TXD (from display TXD/GPIO43)
                  5 D28_DE (from display GPIO18) 6 GND                    (10" only: to the SH1.0 12-pin)
  J7  NTC lead (JST-PH 2, DNP): 1 NTC_INLET 2 GND                         (alternative to the on-board NTC)

Assembly variants (DNP field): see VARIANTS below and DESIGN.md.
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
    "GH12": "Connector_JST:JST_GH_BM12B-GHS-TBT_1x12-1MP_P1.25mm_Vertical",
    "GH6": "Connector_JST:JST_GH_BM06B-GHS-TBT_1x06-1MP_P1.25mm_Vertical",
    "GH4": "Connector_JST:JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical",
    "PH2": "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
    "PPAD8": "Package_SO:TI_SO-PowerPAD-8_ThermalVias", "SOIC8": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "SOT23": "Package_TO_SOT_SMD:SOT-23", "SOT23-3": "Package_TO_SOT_SMD:SOT-23-3",
    "SOT23-5": "Package_TO_SOT_SMD:SOT-23-5", "SMA": "Diode_SMD:D_SMA", "SMB": "Diode_SMD:D_SMB",
    "L6045": "Inductor_SMD:L_Changjiang_FNR6045S", "LED2020": "LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm",
    "NTC0805": "Resistor_SMD:R_0805_2012Metric", "HOLE": "MountingHole:MountingHole_3.2mm_M3_Pad_Via",
}

# Parts that change between the two builds (reference designators are assigned in build order;
# the variant is carried in the "Variant" field and the DNP flag is set for the 19" default build).
ONLY_10 = "10in only"
ONLY_19 = "19in only"
VARIANT = os.environ.get("FRONT_VARIANT", "19")          # "19" or "10": which build the DNP flags show


def fit(tag):
    """True if a part tagged 19in only / 10in only is fitted in the variant being written."""
    return tag is None or (tag == ONLY_19 and VARIANT == "19") or (tag == ONLY_10 and VARIANT == "10")


def build():
    d = Design("front_left", f"FRONT-L front board (buttons, LEDs, display link) - {VARIANT}in build",
               rev="0.1", paper="A2", lib_dirs=[HERE])
    R, C = d.R, d.C

    def opt(p, tag):
        p.fields["Variant"] = tag
        p.dnp = not fit(tag)
        return p

    # ------------------------------------------------------------------ 24 V in + 5 V buck
    d.block("POWER", "24V from CTRL (0.5A polyfuse there) -> SMBJ33A TVS -> TPS54360B 24V->5V 1.5A (600 kHz)")
    d.part("Device:D_Zener", "D", "SMBJ33A (TVS)", FP["SMB"], lcsc="C19077586", block="POWER").conn(
        A="GND", K="+24V_FRONT")
    C("4.7uF/50V", "+24V_FRONT", "GND", size="1206", lcsc="C51205", block="POWER")
    C("4.7uF/50V", "+24V_FRONT", "GND", size="1206", lcsc="C51205", block="POWER")
    C("100nF/50V", "+24V_FRONT", "GND", lcsc="C307331", block="POWER")
    # TPS54360B (SNVSB93 8.2.2): RT 162k = 600 kHz; UVLO 12 V on / 10 V off (eq. 4/5); Vout 0.8 (1 + 53.6/10.2) = 5.00 V
    u = d.part("Regulator_Switching:TPS54360DDA", "U", "TPS54360BDDAR", FP["PPAD8"], lcsc="C524806", block="POWER")
    u.conn({"VIN": "+24V_FRONT", "GND": "GND", "GNDPAD": "GND", "EN": "EN_5V", "RT/CLK": "RT_5V", "FB": "FB_5V",
            "COMP": "COMP_5V", "BOOT": "BST_5V", "SW": "SW_5V"})
    R("590k", "+24V_FRONT", "EN_5V", block="POWER")
    R("61.9k", "EN_5V", "GND", block="POWER")
    R("162k", "RT_5V", "GND", block="POWER")
    C("100nF", "BST_5V", "SW_5V", lcsc="C1525", block="POWER")
    d.part("Device:D_Schottky", "D", "SS36 (catch, 60V 3A)", FP["SMA"], lcsc="C7420367", block="POWER").conn(
        A="GND", K="SW_5V")
    d.part("Device:L", "L", "15uH 2.7A (FNR6045S150MT)", FP["L6045"], lcsc="C168078", block="POWER").conn(
        {"1": "SW_5V", "2": "+5V"})
    R("53.6k", "+5V", "FB_5V", block="POWER")
    R("10.2k", "FB_5V", "GND", block="POWER")
    # type II compensation: R4 4.7k + C5 15nF (zero at the modulator pole), C8 100pF (pole at fsw/2)
    R("4.7k", "COMP_5V", "COMP_RC", block="POWER")
    C("15nF", "COMP_RC", "GND", block="POWER")
    C("100pF", "COMP_5V", "GND", block="POWER")
    C("22uF/10V", "+5V", "GND", size="0805", lcsc="C45783", block="POWER")
    C("22uF/10V", "+5V", "GND", size="0805", lcsc="C45783", block="POWER")
    C("100nF", "+5V", "GND", lcsc="C1525", block="POWER")
    for net in ("+24V_FRONT", "+5V", "GND", "CGND"):
        d.part("power:PWR_FLAG", "#FLG", "PWR_FLAG", "", block="POWER").conn({"1": net})

    # ------------------------------------------------------------------ status LEDs
    d.block("LEDS", "6 x WS2812B-2020 (VDD 3.7-5.3V, VIH 0.7 VDD = 3.5V) -> 74AHCT1G125 at 5V shifts LED_DATA (3.3V, VIH 2.0V)")
    R("100R", "LED_DATA", "LED_DIN_3V3", lcsc="C25076", block="LEDS")
    R("100k", "LED_DIN_3V3", "GND", lcsc="C25741", block="LEDS")       # LEDs stay dark while CTRL boots / is unplugged
    b = d.part("74xGxx:74AHCT1G125", "U", "SN74AHCT1G125DBVR", FP["SOT23-5"], lcsc="C7484", block="LEDS")
    b.conn({"5": "+5V", "3": "GND", "2": "LED_DIN_3V3", "1": "GND", "4": "LED_DIN_5V_R"})  # 1 OE, 2 A, 3 GND, 4 Y, 5 VCC
    C("100nF", "+5V", "GND", lcsc="C1525", block="LEDS")
    R("33R", "LED_DIN_5V_R", "LED_D0", block="LEDS")                   # source termination of the 5 V data line
    C("10uF", "+5V", "GND", size="0805", lcsc="C15850", block="LEDS")
    names = ("SYS_G", "SYS_A", "SYS_R", "BAT_G", "BAT_A", "BAT_R")   # chain order = firmware index 0..5
    for i, nm in enumerate(names):
        d.part("LED:WS2812B-2020", "D", f"WS2812B-2020 {nm}", FP["LED2020"], lcsc="C52917434", block="LEDS",
               Note=f"chain index {i}; panel side, under the {nm} light pipe").conn(
            {"VDD": "+5V", "VSS": "GND", "DIN": f"LED_D{i}", "DOUT": f"LED_D{i + 1}"})
        C("100nF", "+5V", "GND", lcsc="C1525", block="LEDS")

    # ------------------------------------------------------------------ buttons
    d.block("BUTTONS", "16mm panel buttons to GND; CTRL pulls BTN_x up (10k to 3.3V). PESD5V0S2BT ESD, 100R + 100nF (1 ms)")
    d.part("Device:D_TVS_Dual_AAC", "D", "PESD5V0S2BT", FP["SOT23"], lcsc="C49338", block="BUTTONS").conn(
        {"1": "BTN_SYS_SW", "2": "BTN_BAT_SW", "3": "GND"})
    for k in ("SYS", "BAT"):
        R("100R", f"BTN_{k}_SW", f"BTN_{k}", lcsc="C25076", block="BUTTONS")
        C("100nF", f"BTN_{k}", "GND", lcsc="C1525", block="BUTTONS")
    # optional ring LEDs: WS2811 (chain index 6) sinks a constant ~18.5 mA per ring; anode from 5 V via Rring
    d.block("RING (option)", "Button ring LEDs, DNP by default: fit WS2811 (dimmable, chain index 6) OR the 0R (always on)")
    w = d.part("Driver_LED:WS2811", "U", "WS2811 (DNP)", FP["SOIC8"], lcsc="C114581", block="RING (option)", dnp=True)
    w.conn({"VDD": "+5V", "GND": "GND", "DIN": "LED_D6", "OUTR": "RING_SYS_K", "OUTG": "RING_BAT_K"})
    w.NC("DO", "OUTB", "SET")   # SET open = 800 kHz mode (check WS2811 datasheet)
    C("100nF", "+5V", "GND", lcsc="C1525", block="RING (option)").dnp = True
    for k in ("SYS", "BAT"):
        R("0R (5V ring with built-in R) / 150R (bare LED)", "+5V", f"RING_{k}_A", size="0603", lcsc="C21189",
          block="RING (option)").dnp = True
        R("0R always-on (DNP if WS2811)", f"RING_{k}_K", "GND", size="0603", lcsc="C21189",
          block="RING (option)").dnp = True

    # ------------------------------------------------------------------ inlet NTC
    d.block("NTC", "10k B3950 between NTC_INLET and GND; CTRL holds the 10k 1% pull-up + 100nF. Board edge at the fan intake")
    d.part("Device:Thermistor_NTC", "TH", "10k B3950 1% (CMFB103F3950FANT)", FP["NTC0805"], lcsc="C51597",
           block="NTC").conn({"1": "NTC_INLET", "2": "GND"})
    d.part("Connector_Generic:Conn_01x02", "J", "NTC lead (DNP)", FP["PH2"], lcsc="C131337", block="NTC",
           dnp=True).conn({"1": "NTC_INLET", "2": "GND"})

    # ------------------------------------------------------------------ display link
    d.block("DISPLAY", "19in: 24V + RS-485 straight to the Waveshare 4.3B. 10in: SP3485EN bridges RS-485 <-> 2.8in UART, 5V from the buck")
    d.part("Device:D_TVS_Dual_AAC", "D", "SM712", FP["SOT23"], lcsc="C7420375", block="DISPLAY").conn(
        {"1": "RS485_A", "2": "RS485_B", "3": "GND"})
    opt(R("120R", "RS485_A", "RS485_B", size="0603", lcsc="C22787", block="DISPLAY"), ONLY_10)  # far end of the front branch
    t = opt(d.part("Interface_UART:SP3485EN", "U", "SP3485EN-L/TR", FP["SOIC8"], lcsc="C8963", block="DISPLAY"), ONLY_10)
    t.conn({"VCC": "+3V3", "GND": "GND", "RO": "D28_RO", "DI": "D28_DI", "DE": "D28_DEI", "~{RE}": "D28_DEI",
            "A": "RS485_A", "B": "RS485_B"})
    opt(C("100nF", "+3V3", "GND", lcsc="C1525", block="DISPLAY"), ONLY_10)
    opt(R("10k", "D28_DEI", "GND", lcsc="C25744", block="DISPLAY"), ONLY_10)       # driver off while the display boots
    opt(R("10k", "+3V3", "D28_DI", lcsc="C25744", block="DISPLAY"), ONLY_10)       # idle-high UART if the cable is out
    for a_, b_ in (("D28_RO", "D28_RXD"), ("D28_DI", "D28_TXD"), ("D28_DEI", "D28_DE")):
        opt(R("100R", a_, b_, lcsc="C25076", block="DISPLAY"), ONLY_10)
    ldo = opt(d.part("Regulator_Linear:XC6206PxxxMR", "U", "XC6206P332MR-G (3.3V)", FP["SOT23-3"], lcsc="C5446",
                     block="DISPLAY"), ONLY_10)
    ldo.conn({"VI": "+5V", "VO": "+3V3", "GND": "GND"})
    opt(C("1uF", "+5V", "GND", lcsc="C52923", block="DISPLAY"), ONLY_10)
    opt(C("1uF", "+3V3", "GND", lcsc="C52923", block="DISPLAY"), ONLY_10)
    gh = lambda n, val, fpk, lc, tag=None: opt(d.part(
        f"Connector_Generic_MountingPin:Conn_01x{n:02d}_MountingPin", "J", val, FP[fpk], lcsc=lc, block="HARNESS"), tag)
    d.block("HARNESS", "JST-GH-compatible (CJT A1257WV vertical); pin-outs in the file header and DESIGN.md")
    gh(12, "CTRL (FRONT harness)", "GH12", "C272988").conn({
        "1": "+24V_FRONT", "2": "GND", "3": "USB_DP", "4": "USB_DN", "5": "GND", "6": "RS485_A", "7": "RS485_B",
        "8": "GND", "9": "BTN_SYS", "10": "BTN_BAT", "11": "LED_DATA", "12": "NTC_INLET", "MP": "GND"})
    gh(4, "BTN SYSTEM", "GH4", "C225120").conn({"1": "BTN_SYS_SW", "2": "GND", "3": "RING_SYS_A", "4": "RING_SYS_K",
                                                "MP": "GND"})
    gh(4, "BTN BATTERY", "GH4", "C225120").conn({"1": "BTN_BAT_SW", "2": "GND", "3": "RING_BAT_A", "4": "RING_BAT_K",
                                                 "MP": "GND"})
    gh(4, "USB to FRONT-U", "GH4", "C225120").conn({"1": "GND", "2": "USB_DP", "3": "USB_DN", "4": "GND", "MP": "GND"})
    gh(4, "DISP43 (24V + RS-485)", "GH4", "C225120", ONLY_19).conn(
        {"1": "+24V_FRONT", "2": "GND", "3": "RS485_A", "4": "RS485_B", "MP": "GND"})
    gh(6, "DISP28 (5V + UART)", "GH6", "C225122", ONLY_10).conn(
        {"1": "+5V", "2": "GND", "3": "D28_RXD", "4": "D28_TXD", "5": "D28_DE", "6": "GND", "MP": "GND"})
    # chassis: mounting holes on CGND, bonded to GND by 1M || 1nF/2kV as on CTRL
    for _ in range(4):
        d.part("Mechanical:MountingHole_Pad", "H", "M3", FP["HOLE"], block="HARNESS").conn({"1": "CGND"})
    C("1nF/2kV", "GND", "CGND", size="1206", lcsc="C9196", block="HARNESS")
    R("1M", "GND", "CGND", size="0603", lcsc="C22935", block="HARNESS")

    d.note(f"FRONT-L v0.1 - {VARIANT}in build shown (DNP flags). Regenerate with FRONT_VARIANT=10 for the 10in build.\n"
           "- 5V budget: 6 LEDs 0.22A max + rings 0.04A + 2.8in display 0.6A + 3V3 LDO 0.04A = 0.9A (buck sized 1.5A).\n"
           "- 24V budget: 19in ~0.32A (4.3B display ~0.25A at 16V + buck 0.07A); 10in ~0.25A. CTRL fuse 0.5A hold.\n"
           "- LED chain order: SYS_G, SYS_A, SYS_R, BAT_G, BAT_A, BAT_R, (WS2811 rings: R=SYS, G=BAT).\n"
           "- USB D+/D- only pass through (J1 3/4 -> J4 2/3): route as a 90R pair, no stubs.")
    return d


if __name__ == "__main__":
    out = build().write(HERE)
    print("wrote", out)
