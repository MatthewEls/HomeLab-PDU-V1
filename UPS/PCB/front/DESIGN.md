# FRONT board: design notes (v0.1)

There is one design for the 19" and the 10" 2U. It is split into two small PCBs:

- **FRONT-L** (`front_left_design.py`): buttons, status LEDs, 5V, the display link and the inlet NTC.
- **FRONT-U** (`front_usb_design.py`): the USB-C service port.

Each PCB is one schematic sheet. Assembly options (DNP) choose the 19" or 10" build.

| File | What |
|---|---|
| `front_left_design.py` → `front_left.kicad_sch/.pro`, `front_left.pdf` | FRONT-L, 19" build shown (default) |
| `FRONT_VARIANT=10 … front_left_design.py` → `front_left_10in.pdf` | FRONT-L, 10" build (same netlist, other DNP flags) |
| `front_usb_design.py` → `front_usb.kicad_sch/.pro`, `front_usb.pdf` | FRONT-U |
| `erc_left.rpt`, `erc_left_10in.rpt`, `erc_usb.rpt` | ERC: **0 errors, 0 warnings** on all three |

The committed `front_left.kicad_sch` is the **19" build**. The 10" build differs only in the DNP
flags and the `Variant` field on the affected parts.

---

## 1. Why two boards (the split decision)

Panel geometry, taken from `CAD/ups_cad_2u_chassis.py` `front_2u` and `CAD/ups_cad_2u_10in.py` `front`.
Coordinates are in mm, panel frame, with y measured from the inner floor.

| | 19" | 10" |
|---|---|---|
| Buttons (16 mm) | x −205; SYS y 64, BAT y 22 | x −92; same heights |
| LEDs | 3 per button, 14 mm above it, pitch **8 mm** | same, but pitch **7 mm** (see risk R1) |
| USB-C SERVICE | x +205, y 43 | x +92, y 43 |
| Display | Waveshare 4.3B centred, ±53 | Waveshare 2.8 portrait, centred |
| Fans directly behind the panel | 40 mm at \|x\| 90 and 166.9 (front faces 2 mm behind the panel) | \|x\| 52 |
| Inner side wall | ±219.4 | ±105.8 |

The buttons and the USB-C port are **410 mm apart (19") or 184 mm apart (10")**. Everything
between them is fans and the display, and the fan bodies sit 2 mm behind the panel. A single
strip PCB would have to pass through the fans. That rules out one long board.

What fits is a **30 mm wide column at each end of the panel**, between the side wall and the
outer fan:
- 19": x −218…−188 and +188…+218;
- 10": x −105…−75 and +73…+105.

These columns are the same in both chassis, so one outline works for both.

**Decision:**

- **FRONT-L, 30 × 81 mm, 4-layer** (2 layers did not route; see §6). Mounted parallel to the panel, 3 mm behind its inner face
  (this is the 3 mm light-pipe length already in the CAD).
  - Panel side: only the six 2 × 2 mm LEDs.
  - Rear side: everything else.
  - Two Ø 22 mm cut-outs let the button bodies and nuts pass through.
  - It spans panel x −218…−188, y 2…83 on the 19" and x −105…−75 on the 10".
  - M3 holes and the exact positions, in the rear-view layout frame, are in §6.1. Two holes are mid-board, because the top corners are taken by the harness connector and the SYS LED row.
    - Option: if the chosen button's thread is long enough, clamp the PCB under the button nut
      with a 3 mm spacer.
- **FRONT-U, 24 × 20 mm, 2-layer.** Mounted *perpendicular* to the panel (board horizontal), on a
  small L-bracket from the panel.
  - The horizontal HRO TYPE-C-31-M-12 receptacle sits on its front edge, centred on y 43. That puts
    the PCB top at about y 41.4, just under the shelf (y 42–43.5).
  - The shelf stops 22 mm behind the panel, so the board must stay ≤ 20 mm deep.
  - Board x: 193…217 (19"), 80…104 (10").
  - Two M3 holes are at the rear corners.
- The link between the two boards is a **GH-4 cable**: GND, D+, D−, GND, with D+/D− twisted.
  - Length: about 430 mm (19") or 200 mm (10").
  - With the CTRL→FRONT harness (about 300 mm), the full-speed USB path is under 0.8 m. FS (12 Mbit/s) tolerates that easily.

**Why not a vertical USB-C receptacle on a parallel board?** The brief requires KiCad standard
footprints, and KiCad 9 has no vertical 16-pin USB-C footprint. LCSC has good vertical parts
(e.g. XUNPU TYPEC-303-ACP16 C720628, 57k in stock), so this is an easy v0.2 change if the bracket
is unwelcome. It would need a custom footprint.

**Why put the 5V buck and RS-485 on FRONT-L and not FRONT-U?**
- The harness lands on FRONT-L.
- The display cable is about the same length from either end.
- Keeping FRONT-U passive (connector + ESD) lets it stay tiny, so it fits under the shelf line.

---

## 2. Block diagram (FRONT-L)

```
CTRL J2 ──GH12──► J1 ─┬─ +24V_FRONT ─ SMBJ33A ─┬─ TPS54360B ─► +5V ─┬─ 74AHCT1G125 ─► WS2812B ×6 ─► (WS2811 rings, DNP)
                      │                        │                    ├─ XC6206 3V3 ─► SP3485EN (10")
                      │                        └─ 0R (19") ──► VDISP ─► J4 DISPLAY pin 1  (10": 0R from +5V)
                      ├─ RS485_A/B ─ SM712 ─┬─ J4 pins 3/4 (19") │ SP3485EN ◄► J4 pins 5-7 UART (10") + 120R (10")
                      ├─ USB_DP/DN ──────────── J3 ──GH4──► FRONT-U: USBLC6 ─ USB-C (Rd 5.1k)
                      ├─ BTN_SYS/BAT ◄─ 100R ◄─ PESD5V0S2BT ◄─ J2 (both panel buttons, GH6)
                      ├─ LED_DATA ─► 100R/100k pd ─► shifter
                      └─ NTC_INLET ─ 10k B3950 (board edge at the fan intake)
```

---

## 3. Connector pin-outs

All harness connectors are JST-GH compatible: CJT A1257WV-S vertical. MP pads go to GND.

| Ref | Board | Pins |
|---|---|---|
| J1 CTRL (GH12, C272988) | L | 1 +24V_FRONT · 2 GND · 3 USB_DP · 4 USB_DN · 5 GND · 6 RS485_A · 7 RS485_B · 8 GND · 9 BTN_SYS · 10 BTN_BAT · 11 LED_DATA · 12 NTC_INLET. 1:1 with CTRL J2 |
| J2 BUTTONS (GH6, C225122) | L | 1 BTN_SYS_SW (SYS switch NO) · 2 BTN_BAT_SW · 3 GND (both switch commons) · 4 RING_A (both ring anodes, +5V via 0R) · 5 RING_SYS_K · 6 RING_BAT_K. A Y-cable to the two buttons |
| J3 USB link (GH4, C225120) | L | 1 GND · 2 USB_DP · 3 USB_DN · 4 GND |
| J4 DISPLAY (GH8, C225124) | L | 1 VDISP · 2 GND · 3 RS485_A · 4 RS485_B · 5 D28_RXD (→ 2.8 RXD, GPIO44) · 6 D28_TXD (← 2.8 TXD, GPIO43) · 7 D28_DE (← 2.8 GPIO18) · 8 GND. VDISP = +24V (19", 0R link) or +5V (10", 0R link). 19" cable uses pins 1–4 → 4.3B screw terminals. 10" cable uses 1, 2, 5–8 → the display's SH1.0 12-pin |
| J2 USB link (GH4) | U | 1 GND · 2 USB_DP · 3 USB_DN · 4 GND |
| J1 USB-C (C165948) | U | USB 2.0, 16-pin. CC1/CC2 Rd 5.1k. SBU NC. Shell to CGND |

**Assembly variants:**

| Part | 19" | 10" |
|---|---|---|
| 0R +24V_FRONT → VDISP | fit | DNP |
| 0R +5V → VDISP, SP3485EN, XC6206P332, its 2 × 1µF + 100nF, 3 × 100R, 2 × 10k | DNP | fit |
| 120R RS-485 termination | DNP (the 4.3B board terminates; see R4) | fit (FRONT is the far end of the front branch) |
| WS2811 + 100nF, ring resistors / 0R links | DNP by default (option) | same |

---

## 4. Calculations

### 4.1 5V buck: TPS54360B

The design follows the TI datasheet, SNVSB93 §8.2.2.

| Parameter | Value |
|---|---|
| Vin | 24V nominal, 12–26V operating (battery bus); 36V design maximum (SMBJ33A stand-off 33V) |
| Vout | 5.0V |
| Iout design | 1.5A (requirement ≥ 1A) |
| fsw | 600 kHz |

The TPS54360B is 60V rated and in stock at JLC (C524806, 58k). The kit's 5V part, the LMR33630,
is rated only 36V and so breaks the brief's ≥ 40V rule. The LMR16006 (0.6A) is too small for ≥ 1A.

1. **Switching frequency** (§8.2.2.2, Eq. 7).
   - RT = 101756 / 600^1.008 = 161 kΩ → **162k**, giving 600 kHz.
   - Eq. 9 caps fsw at 710 kHz even at 60V input, so 600 kHz has margin.
2. **UVLO** (Eq. 4/5).
   - Inputs: EN threshold 1.2V, Ip 1.2 µA, Ih 3.4 µA.
   - R1 = (Vstart − Vstop) / Ih = (12 − 10) / 3.4 µA = 588k → **590k**.
   - R2 = 1.2 / ((12 − 1.2)/590k + 1.2 µA) = 61.5k → **61.9k**.
   - Check, rising: 1.2 + 590k·(1.2/61.9k − 1.2 µA) = **11.9V on**.
   - Check, falling: 1.2 + 590k·(19.4 µA − 4.6 µA) = **9.9V off**.
3. **Output voltage** (Eq. 3).
   - Bottom resistor R6 = 10.2k (as in the TI example).
   - R5 = 10.2k·(5 − 0.8)/0.8 = 53.55k → **53.6k**, giving Vout = 0.8·(1 + 53.6/10.2) = 5.00V.
4. **Inductor** (Eq. 28–31, K_IND = 0.3).
   - L ≥ (36 − 5)·5 / (1.5·0.3·36·600k) = 15.9 µH → **15 µH** (FNR6045S150MT, C168078: Isat 2.7A, Irms 2.2A).
   - Ripple: 0.45A at 26V, 0.48A at 36V. Both are above the 150 mA minimum.
   - Peak current: 1.5 + 0.24 = **1.74A**, below Isat.
   - In a hard output short the switch limit (4.5–6.8A) is above Isat; see risk R6.
5. **Output capacitor** (Eq. 32–34).
   - Ripple target 25 mV: C ≥ 0.48/(8·600k·0.025) = 4 µF.
   - 0.5A load step within 0.2V: C ≥ 2·0.5/(600k·0.2) = 8.3 µF.
   - Fitted: **2 × 22 µF/10V 0805** (≈ 20 µF effective at 5V) + 100 nF.
6. **Compensation** (Eq. 44–50, gm_ps 12 A/V, gm_ea 350 µS, Cout = 20 µF effective).
   - Modulator pole: fp = 1.5/(2π·5·20µ) = 2.39 kHz.
   - Crossover: fco = √(fp·fsw/2) = 26.8 kHz; use 25 kHz.
   - R4 = (2π·25k·20µ/12)·(5/(0.8·350µ)) = 4.67k → **4.7k**.
   - C5 = 1/(2π·4.7k·2.39k) = 14.2 nF → **15 nF**.
   - C8 = 1/(π·4.7k·600k) = 113 pF → **100 pF**.
7. **Catch diode** (§8.2.2.5): **SS36** (60V 3A, SMA, C7420367, JLC preferred).
   - Conduction loss: (Vin − Vout)/Vin·Iout·Vf = 19/24·1.5·0.5 ≈ 0.6W at 1.5A, 0.4W at 1A.
   - Capacitive loss: ½·Cj·Vin²·fsw ≈ 35 mW.
8. **Input capacitors** (§8.2.2.6: ≥ 3 µF effective).
   - Fitted: **2 × 4.7 µF/50V X7R 1206** (C51205), about 4.6 µF at 24V, plus 100 nF/50V.
   - Ripple current: Iout·√(D(1−D)) = 1.5·√(0.21·0.79) = 0.61A.
   - SMBJ33A TVS on the input, as on CTRL.
9. **BOOT capacitor:** 100 nF (§8.2.2.7).

**Load (5V):**

| Load | Current |
|---|---|
| 6 LEDs at full white (6 × 3 × 12 mA) | 0.22A |
| Ring LEDs (2 × 18.5 mA) | 0.04A |
| Waveshare 2.8 (ESP32-S3 Wi-Fi peaks + backlight) | ≤ 0.6A |
| 3V3 LDO | 0.04A |
| **Total** | **≈ 0.9A** |

At about 88% efficiency the loss is about 0.6W. Most of it is in the diode and inductor.

**24V input current:**
- 19": buck ≈ 0.07A + 4.3B display ≈ 0.15A at 24V (≈ 0.25A at 16V) → **≤ 0.32A**.
- 10": **≤ 0.25A**.

Both fit CTRL's 0.5A-hold branch fuse and one GH contact (1A).

### 4.2 Status LEDs

- **Part choice:** WS2812B-2020 (C52917434, 977k in stock). The SK6805-EC20 has no JLC stock.
- **Level shifter:**
  - The LED's VDD range is 3.7–5.3V, so it runs from +5V. Its logic-high threshold is
    VIH = 0.7·VDD = **3.5V**, so CTRL's 3.3V LED_DATA is out of spec.
  - **SN74AHCT1G125** (C7484) at 5V: VIH = 2.0V (TTL), output 5V CMOS. Its OE is tied low.
  - Input: 100R series (off-board line), plus a 100k pull-down so the chain stays dark while CTRL boots or is unplugged.
  - Output: 33R source termination.
- **Decoupling:** 100 nF per LED plus 10 µF bulk.
- **Chain order (firmware index):** 0 SYS_G, 1 SYS_A, 2 SYS_R, 3 BAT_G, 4 BAT_A, 5 BAT_R, 6 (option) WS2811.

### 4.3 Buttons

- Each button pulls its line to GND.
- CTRL already has a 10k pull-up to 3.3V and a 100R series resistor on BTN_SYS / BTN_BAT. BTN_SYS also goes to PWR's force-off controller.
- On FRONT: button lead → PESD5V0S2BT (dual 5V ESD, C49338) → **100R** → BTN_x, with **100 nF** to GND.
- Debounce time constant: τ = 10k·100n = 1 ms. That doesn't affect the 10 s force-off hold.
- **Ring LED (optional, DNP).** J2 carries a common ring anode (RING_A, +5V via one 0R link) and one cathode per ring.
  - Option A, always on: fit the anode 0R and, per ring, a cathode resistor to GND (0R for a 5V ring
    with a built-in resistor, or 150R for a bare 3V LED: (5 − 3)/150 ≈ 13 mA).
  - Option B, dimmable: fit the anode 0R and the **WS2811** (C114581). It is chain index 6, after LED 5,
    and sinks a constant ≈ 18.5 mA (OUTR = SYS ring, OUTG = BAT ring). Leave the cathode resistors DNP.
  - The WS2811 SET pin is left open. Check the WS2811 datasheet for its speed mode (800 kHz needed; see R7).

### 4.4 Inlet NTC

- **10k B3950 1%, 0805** (CMFB103F3950FANT, C51597), between NTC_INLET and GND.
- CTRL has the 10k 1% pull-up to 3.3V and the 100 nF, so the reading is 1.65V at 25°C.
- No 100R series resistor on this line: it is analog, and 100R would add a 1% error.
- **Placement:** the right-hand edge of FRONT-L, on a slotted tongue in the BAT fan's intake path, as far as possible from the buck.
- The JST-PH lead option was dropped in the layout pass to free board space. The on-board NTC sits at the fan-side edge.

### 4.5 Display link

- **19":** J4 (via the 0R VDISP link) passes +24V_FRONT and RS485_A/B straight to the Waveshare ESP32-S3-Touch-LCD-**4.3B**
  (7–36V input, RS-485 on its terminal block).
  - SM712 TVS on A/B at FRONT, since the display cable leaves the board.
  - No termination here (see R4).
- **10":** the Waveshare ESP32-S3-Touch-LCD-2.8 has a UART and a 5V input. FRONT-L gives it:
  - +5V from the buck;
  - an **SP3485EN** (kit part, C8963). It runs from an XC6206P332 LDO (5V → 3.3V; dissipation (5 − 3.3)·0.04 = 68 mW).
  - Wiring: RO → display RXD (GPIO44); display TXD (GPIO43) → DI; display GPIO18 → DE + /RE.
  - 100R in each line. A 10k pull-down on DE keeps the driver off while the display boots, because GPIO43 is U0TXD and prints the boot log. A 10k pull-up on DI.
  - 120R termination fitted: FRONT is the far end of CTRL's front branch. CTRL's 680R fail-safe bias covers the idle state.

### 4.6 USB-C service port (FRONT-U)

- **Receptacle:** HRO TYPE-C-31-M-12 (C165948, 368k in stock).
- **CC:** CC1/CC2 → 5.1k Rd each. The port is a sink/UFP, so any host or charger supplies only 5V.
- **ESD:** USBLC6-2SC6 (C7519) in line with D+/D−. Its VBUS pin references the connector VBUS.
- **VBUS:** not used.
  - Not connected to any rail, and not sent to CTRL (the J2 harness has no pin for it). The ESP32-S3 USB-Serial/JTAG doesn't need VBUS sensing.
  - It only gets a 100k bleeder and 100 nF/50V.
  - So a laptop can never back-feed the UPS, and the UPS never sources VBUS.
- **Shell:** to CGND (the mounting holes), bonded to GND by 1M ‖ 1nF/2kV, as on CTRL.
- **Routing:** the netlist splits D+/D− at the USBLC6 (USB_DP ↔ USB_DP_C) so the router has to pass through its pads with no stubs. Route a 90 Ω pair.

---

## 5. BOM highlights

Stock figures are from the offline JLC database, 2026-11.

| Part | LCSC | Type | Stock |
|---|---|---|---|
| TPS54360BDDAR (5V buck, 60V) | C524806 | ext | 58.9k |
| FNR6045S150MT 15 µH | C168078 | ext | 169k |
| SS36 60V 3A | C7420367 | preferred | 598k |
| SMBJ33A TVS | C19077586 | preferred | 78.7k |
| 4.7 µF/50V 1206 X7R | C51205 | ext | 97.6k |
| WS2812B-2020 ×6 | C52917434 | ext | 977k |
| SN74AHCT1G125DBVR | C7484 | ext | 49k |
| PESD5V0S2BT | C49338 | ext | 27.7k |
| SM712 | C7420375 | — | (as CTRL) |
| SP3485EN-L/TR (10") | C8963 | basic | 302k |
| XC6206P332MR-G (10") | C5446 | basic | 406k |
| WS2811 (option) | C114581 | ext | 101k |
| NTC 10k B3950 0805 | C51597 | ext | 17.9k |
| TYPE-C-31-M-12 | C165948 | ext | 368k |
| USBLC6-2SC6 | C7519 | ext | 32.3k |
| GH12 / GH8 / GH6 / GH4 | C272988 / C225124 / C225122 / C225120 | ext | |

The other passives are picked automatically into `passives.json`.

---

## 6. Layout

Run with the system Python. `pcbgen_local.py` wraps `tools/pcbgen.py` (unchanged) and adds two things:
- the round button cut-outs in Edge.Cuts (layout `CUTOUTS`);
- per-board outputs, because both boards share this folder: `drc_<name>.rpt` and `fab_<name>/`.

```
/usr/bin/python3 UPS/PCB/front/pcbgen_local.py UPS/PCB/front/front_left_layout.py [--no-route]
/usr/bin/python3 UPS/PCB/front/pcbgen_local.py UPS/PCB/front/front_usb_layout.py
```

### 6.1 FRONT-L: 30 × 81 mm, 4-layer

- **Why 4 layers:** on 2 layers Freerouting was still leaving 17–22 nets unrouted after 150 passes. On 4 layers it gets down to 3–5.
- **Layer use:**
  - F.Cu: the rear side, facing into the chassis.
  - In1: solid GND.
  - In2: signal.
  - B.Cu: the panel side.

**Coordinates.** The layout is drawn as seen from the **rear**, with the origin at the top-left. Board to panel:

| Chassis | x | y |
|---|---|---|
| 19" | px = −188 − bx | py = 83 − by |
| 10" | px = −75 − bx | py = 83 − by |

**Panel alignment, read back from the generated `.kicad_pcb`:**

| Item | Board (bx, by) | 19" panel (px, py) | 10" panel |
|---|---|---|---|
| SYS button cut-out Ø22 | (17, 19) | (−205, 64) ✓ | (−92, 64) ✓ |
| BAT button cut-out Ø22 | (17, 61) | (−205, 22) ✓ | (−92, 22) ✓ |
| SYS LEDs G / A / R (B.Cu) | (25 / 17 / 9, 5) | (−213 / −205 / −197, 78) ✓, 14 mm above, 8 mm pitch | (−100 / −92 / −84, 78). Needs the 10" CAD at 8 mm pitch (R1) |
| BAT LEDs G / A / R (B.Cu) | (25 / 17 / 9, 47) | (−213 / −205 / −197, 36) ✓ | as above |
| M3 holes | (3.6, 40), (26.4, 40), (3.6, 77.4), (26.4, 77.4) | | |

The upper hole pair isn't at the corners: the top corners are taken by the J1 harness connector and the SYS LED row.

**Placement:**
- **J1 CTRL (GH12):** top edge, F.
- **SMBJ33A:** top-left corner.
- **J2 BUTTONS (GH6) and J3 USB link (GH4):** rotated 90°, in the fan-side strip between the cut-outs.
- **J4 DISPLAY (GH8):** bottom edge, between the lower holes.
- **Buck:** in the middle strip, F, as one tight cluster.
  - TPS54360 at (11.5, 34).
  - FNR6045 at (19.6, 35.4); its SW pad faces the IC's SW pin.
  - SS36 at (16, 41.3), with K under L1 pad 1 and A next to Cin.
  - Cin 4.7 µF on F, plus a second one on B directly behind VIN.
  - 2 × 22 µF next to L1 pad 2.
- **B.Cu, the panel side (3 mm gap):**
  - only the six LEDs;
  - the two SOIC-8s (SP3485EN, WS2811; 1.75 mm tall) behind the buck in the middle strip, clear of the PowerPAD thermal vias;
  - 0402/0603 passives.
- **NTC:** pulled to the fan-side edge at (1.5, 61), beside the BAT cut-out. Rear-view bx = 0 is panel x −188, next to the BAT fan intake.

**Copper widths:**

| Class | Nets | Width | Current | Density (1 oz, 35 µm) |
|---|---|---|---|---|
| Power | +24V_FRONT, SW_5V, VDISP | 0.5 mm | ≤ 0.35 A (24V); SW ≤ 1.7 A peak, a short trace | 20 A/mm² at 24V; inside the IPC-2152 10 °C limit (≈ 1.5 A for 0.5 mm external) |
| Rail5 | +5V | 0.4 mm | ≤ 1 A (10") | 71 A/mm²; IPC-2152 external 0.4 mm ≈ 1.2 A at 10 °C rise |
| Supply | GND, +3V3 | 0.25 mm | — | GND is carried by the In1 plane and the F/B pours |

There is no current above 1 A on this board, so no pour copper is needed.

**DRC, routed (Freerouting 1.9, one round):**
- **0 errors, 0 unconnected.**
- 10 starved-thermal items on the F/B GND pours. These are single-spoke reliefs on small pads; the In1 plane connects every one of them by vias.
- Copper use: F.Cu 276 track segments, B.Cu 343, In2 151, 95 vias. No tracks on In1, which stays a solid GND plane.

**What `pcbgen_local.py` adds for this board:**
- The Ø22 cut-outs in Edge.Cuts.
- Track/via keep-out rule areas: a ring 0.5 mm outside each cut-out, and a 0.45 mm band along the outer edge. Without them, Freerouting ran copper 0.15–0.27 mm from the board edge.
- Island removal on the pours.
- Per-board output names.

### 6.2 FRONT-U: 24 × 20 mm, 2-layer

- **Orientation:** horizontal, component side up. y = 0 is the panel edge.
- **USB-C (HRO TYPE-C-31-M-12):**
  - Placed at (12, 3.4), rotated 180°. The mouth overhangs y = 0 by 0.25 mm; the pads are at the rear (y 7.45).
  - The receptacle centre sits about 1.6 mm above the PCB top. So the PCB top goes at panel y ≈ 41.4, which puts the opening's centre at y 43.
- **USBLC6:** at (12, 10.95), in line with D+/D−.
- **GH4:** at (12, 16.5), between the two M3 holes at (3.6, 16.4) and (20.4, 16.4).
- **DRC (routed):** **0 violations, 0 unconnected.**
- **Widths:**
  - USB_D* 0.3 mm. That isn't a controlled 90 Ω pair, but the trace is < 15 mm at full speed, so this is acceptable.
  - GND/VBUS 0.25 mm.

### 6.3 Renders and fab outputs

- Renders: `front_left-top.png`, `front_left-iso.png`, `front_usb-top.png`, `front_usb-iso.png`.
- Fab outputs: `fab_front_left/` and `fab_front_usb/` (Gerbers + drill zip, pick-and-place, BOM, STEP).

### 6.4 Open layout items

- **Placement constraints still to confirm:** the button nut must clear the Ø22 cut-out (R5). The lead is adding the 10" 8 mm LED pitch (R1), the FRONT holes and the FRONT-U L-bracket to the CAD.

## 7. Open risks and questions

- **R1 — LED pitch differs:** the 10" CAD uses 7 mm and the 19" uses 8 mm. One PCB can't do both.
  This design uses **8 mm**. Change `ups_cad_2u_10in.py` `front()` to `(i - 1) * 8`. It fits:
  LEDs at x −100…−84, clear of the −105.8 wall.
- **R2 — Waveshare 2.8 header pin order is not confirmed.** docs.waveshare.com and
  files.waveshare.com are blocked here.
  - Confirmed by search: TXD = GPIO43, RXD = GPIO44 on the 12-pin SH1.0, and spare IO18/IO15.
  - **Not confirmed:**
    - whether the 12-pin carries 5V (otherwise feed 5V by a USB-C pigtail into the display's own port);
    - whether IO18 is on that header;
    - the V2 board (shipping since 2026-06) pin-out.
  - J4 is a GH8, so the pin mapping lives in the cable.
- **R3 — Waveshare 4.3B power and RS-485 terminal pin-out** and its current at 24V are not confirmed (estimated ≈ 3.5W).
- **R4 — 4.3B on-board 120R termination:** assumed present (jumper or resistor). If not, fit FRONT's 120R in the 19" build as well.
- **R5 — Button mechanics:** the nut size of the 16 mm button and its terminal type (solder lug vs.
  quick-connect) set the PCB cut-out (Ø 22 assumed) and the button harness. Ring LED voltage is unknown.
- **R6 — Buck short-circuit:** in a hard 5V short the inductor saturates, because Isat 2.7A is
  below the 4.5–6.8A switch limit. The IC's frequency foldback protects it.
  - The 5V only leaves the board on J4 pin 1 (10"). A 10 µH / 3.5A Isat part (FNR6045S100MT, C168076) is a drop-in if wanted.
  - Ripple would rise to about 0.7A, which is still fine for the compensation.
- **R7 — WS2811 SET pin:** left open. Confirm open = 800 kHz in the WorldSemi datasheet (some clones invert it).
- **R8 — FRONT-U bracket:** an L-bracket from the panel is needed (CAD). The alternative is a vertical USB-C on a parallel board, which needs a custom footprint.
- **R9 — Kit change:** this board brings in the **TPS54360B** as the 24V→5V part, because the kit's LMR33630 is 36V. Suggest using it on DC/IO for 5V as well, or accepting the LMR33630 everywhere.
- **R10 (CTRL, found while checking):** CTRL's branch polyfuse **C20799 is rated 6V**, and it sits on the 24V bus.
  Use a ≥ 30V part, e.g. nSMD050-33V (1206, C70077) or mSMD050-60V (1812, C70113).
- **R11 (docs):** INTERCONNECT.md H9 still says "JST-GH 15" with 24V × 2 / GND × 3. The real CTRL J2 is a **12-pin** with a single 24V pin. This board follows CTRL J2. One 24V pin carries ≤ 0.32A, within the GH 1A rating.
- **R12:** confirm the GH12 cable is 1:1 (pin 1 ↔ pin 1). Both ends here use the same vertical header.
