"""
FRONT-U - front board, USB-C service part (shared by the 19" and 10" 2U). See UPS/PCB/front/DESIGN.md.

A 24 x 26 mm board standing perpendicular to the front panel behind the SERVICE cut-out
(19": x 205, y 43; 10": x 92, y 43). The horizontal USB-C receptacle sits on its front edge.
It only carries the CTRL ESP32-S3 USB (Serial/JTAG, full speed) to the panel:
  - USB 2.0 16-pin receptacle, 5.1k Rd on CC1/CC2 (UFP / sink: a host or charger supplies 5 V only);
  - USBLC6-2SC6 on D+/D- (VBUS pin used as its reference);
  - VBUS is NOT used to power anything and is not sent to CTRL (the ESP32-S3 USB-Serial/JTAG needs no
    VBUS sense); it only gets a 100k bleeder and 100nF;
  - shell to CGND (mounting holes / panel), bonded to GND by 1M || 1nF/2kV.

Run:  /opt/eda/bin/python UPS/PCB/front/front_usb_design.py   -> front_usb.kicad_sch

  J1  USB link (GH 4): 1 GND 2 USB_DP 3 USB_DN 4 GND     (from FRONT-L J4; twisted pair, 1:1 cable)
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
    "USBC": "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
    "GH4": "Connector_JST:JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical",
    "SOT23-6": "Package_TO_SOT_SMD:SOT-23-6", "HOLE": "MountingHole:MountingHole_3.2mm_M3_Pad_Via",
}


def build():
    d = Design("front_usb", "FRONT-U front USB-C service port (19in + 10in)", rev="0.1", paper="A4", lib_dirs=[HERE])
    R, C = d.R, d.C

    d.block("USB-C", "USB 2.0 device port: Rd 5.1k on CC1/CC2, USBLC6-2SC6 ESD, VBUS unused (bleeder only)")
    j = d.part("Connector:USB_C_Receptacle_USB2.0_16P", "J", "TYPE-C-31-M-12", FP["USBC"], lcsc="C165948", block="USB-C")
    j.conn({"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
            "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN", "S1": "CGND"})
    j.NC("A8", "B8")
    R("5.1k", "CC1", "GND", lcsc="C25905", block="USB-C")
    R("5.1k", "CC2", "GND", lcsc="C25905", block="USB-C")
    e = d.part("Power_Protection:USBLC6-2SC6", "U", "USBLC6-2SC6", FP["SOT23-6"], lcsc="C7519", block="USB-C")
    e.conn({"1": "USB_DP", "6": "USB_DP_C", "3": "USB_DN", "4": "USB_DN_C", "2": "GND", "5": "VBUS"})
    R("100k", "VBUS", "GND", lcsc="C25741", block="USB-C")
    C("100nF/50V", "VBUS", "GND", lcsc="C307331", block="USB-C")

    d.block("LINK", "GH 4 to FRONT-L; D+/D- as a 90R pair, ESD pins in line (no stubs)")
    d.part("Connector_Generic_MountingPin:Conn_01x04_MountingPin", "J", "USB link", FP["GH4"], lcsc="C225120",
           block="LINK").conn({"1": "GND", "2": "USB_DP_C", "3": "USB_DN_C", "4": "GND", "MP": "GND"})
    for _ in range(2):
        d.part("Mechanical:MountingHole_Pad", "H", "M3", FP["HOLE"], block="LINK").conn({"1": "CGND"})
    C("1nF/2kV", "GND", "CGND", size="1206", lcsc="C9196", block="LINK")
    R("1M", "GND", "CGND", size="0603", lcsc="C22935", block="LINK")
    for net in ("GND", "CGND", "VBUS"):
        d.part("power:PWR_FLAG", "#FLG", "PWR_FLAG", "", block="LINK").conn({"1": net})
    d.note("FRONT-U v0.1\n"
           "- USBLC6 is a pass-through part: route D+/D- connector -> USBLC6 pins 1/3 -> 6/4 -> J1, no stubs.\n"
           "- USB_DP/USB_DN and USB_DP_C/USB_DN_C are the same conductors either side of the USBLC6 pads\n"
           "  (the KiCad symbol numbers the in/out pads separately; the part connects 1-6 and 3-4 internally).")
    return d


if __name__ == "__main__":
    out = build().write(HERE)
    print("wrote", out)
