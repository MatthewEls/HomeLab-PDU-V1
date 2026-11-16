# SPDU: smart PDU board v2 (10" 2U)

**What it is:** a drop-in replacement for ShrikeLab's 5-port PDU board (HomeLab-PDU-V1 / "Minilab_PDU_V1").
- **Same as his board:** outline, holes, connectors and harnesses.
- **What changes:** each USB-C channel gets its own TPS1663 eFuse (on/off, current limit, current read-back).
- **New parts:** an ESP32-S3-MINI-1U and an RS-485 link to the UPS controller (CTRL J6).
- **Without the UPS:** the board runs standalone over Wi-Fi.

**Files in this folder:**
- `spdu_design.py`: the netlist source.
- `spdu.kicad_sch` / `spdu.kicad_pro`: generated from it.
- `spdu.kicad_sym`: hand-written TPS16630 symbol.
- `sym-lib-table`: the project library table.
- `erc.rpt`: **0 errors, 0 warnings**.
- `spdu.pdf`: the schematic.

---

## 1. What I recovered from his files

**Sources:**
- `PCB/PCBWay/HomeLab-PSU-V1_netlist.ipc`: the full IPC-D-356 netlist with every pad position.
- `PCB/PCBWay/HomeLab-PSU-V1_positions.csv` and `HomeLab-PSU-V1_BOM.csv`.
- `PCB/ShrikeLab PDU Schematic - Light.pdf`: an image, rendered and read.
- `PCB/README.md`: the BOM table and notes.
- `UPS/CAD/detail_parts.py` (`his_pdu_board`): the outline.

Coordinates below are in his KiCad frame (mm, y negative down). The board is x 51.8…141.8, y −168.3…−38.3 (90 × 130).
- The top edge (y −38.3) carries J1, J2 and the fans.
- The bottom edge (y −168.3) is the PD-module edge.

### His circuit (from the netlist and schematic)
| Block | His parts | Nets |
|---|---|---|
| Power in | J1 Mini-Fit Jr 5569-06A2 (2×3, R/A) | J1.1–3 = GND, J1.4–6 → F1 → `+24V` |
| | F1 | Nano2 2410. BOM text says "15A", but the MPN is 0451020.MRL, which is **20 A** |
| | D6 | SMCJ26A on +24V |
| | C1, C2 | 470 µF (schematic: C1 1000 µF) |
| | C3, R1 | C3 1 µF; R1 4.7 k bleeder |
| Switch (removed) | Q1 NCEP40PT15D P-FET | S = +24V, D = `+24V_SWITCHED` |
| | Gate network | R4 100 k gate→+24V, D7 12 V zener (gate clamp), R2 47 k + R3 100 R to the button, C4 220 nF button→+24V |
| Button | J2 Mini-Fit 2×3 | J2.1 = +24V (lamp), J2.3 = GND, J2.5+6 = button contact (pulled to GND when on, which turned Q1 on). J2.2/4 not connected |
| Channels ×5 | F2–F6 1206 "3A" (README 1206FA-4A) from +24V_SWITCHED | Each feeds `NET-(Dn-K)` with SMBJ26A, 470 µF, 1 µF and 100 nF → Jn+2 |
| | Module pads | J3–J7 = module VIN+, J8–J12 = module GND (single 1.0 mm-drill pads) |
| Fans | Buck module on pads J13 (IN+ = +24V_SW), J14 (GND), J15 (OUT+), J16 (OUT−) | MP1584EN; J23–J26 are the alternative LM2596 holes |
| | J17/J18 3-pin 2.54 headers | pin 1 = OUT−, pin 2 = OUT+, **pin 3 (tach) not connected** |
| | J19 | Fan-V test point |
| Sense | J20 JST-PH 2 | pin 1 GND, pin 2 +24V |
| Debug | J21 (+24V_SW/GND), J22 (+24V/GND) | 2.54 sockets |
| Holes | H1–H4 | **Not connected** to any net |

### Positions that must be kept (pad 1 / hole centre, from the IPC netlist)
| Ref | Part | Position (x, y) | Notes |
|---|---|---|---|
| J1 | Mini-Fit 2×3 R/A | pin 1 (56.40, −53.80); pins 1–3 at y −53.80, pins 4–6 at y −59.30, pitch 4.20 | Pegs at (56.40/64.80, −46.50), Ø3.0 |
| J2 | Mini-Fit 2×3 R/A | pin 1 (128.73, −53.80); same pattern | Pegs at (128.73/137.13, −46.50) |
| J17 | 3-pin fan | pin 1 (88.20, −41.97), pins along +x | |
| J18 | 3-pin fan | pin 1 (100.32, −41.97) | |
| J20 | JST-PH 2 | pin 1 (55.45, −101.50), pin 2 (55.45, −99.50) | |
| J3–J7 | module + | (63.80 / 80.80 / 97.80 / 114.80 / 131.80, −145.70) | **17.0 mm pitch** |
| J8–J12 | module − | (55.10 / 72.10 / 89.10 / 106.10 / 123.10, −145.70) | Each 8.70 mm left of its + pad |
| H1–H4 | M3, Ø3.2 drill, ~5.6 mm pad | (116.73, −47.38), (116.73, −99.38), (76.88, −47.38), (76.88, −99.38) | |
| Edge notches | Ø3.2 half-holes | (51.8 / 141.8, −156.95) | From `detail_parts.py` |

**⚠ CAD mismatch:** `UPS/CAD/detail_parts.py` places his mounting holes "approx." at (56/137.6, −42.5/−150). The netlist puts them at the positions above, which form a 39.85 × 52.0 mm rectangle in the middle of the board, not at the corners.
- The shelf/tray hole generation for the 10" PDU should use the netlist values.
- For the same reason, the brief's "M3 holes 4 mm from the corners" rule does **not** apply to this board. His holes win, because the board has to fit his enclosures.

---

## 2. What changed (v2)

| Removed | Why |
|---|---|
| Q1, R2, R3, R4, C4, D7 (P-FET + gate network) | Replaced by per-channel eFuses |
| F2–F6 | The eFuse current limit replaces them (U1–U5 sit where F2–F6 were) |
| MP1584EN / LM2596 module pads J13–J16, J23–J26, J19 | Replaced by an on-board LMR16006 at 12 V (see §5) |
| J21, J22 debug sockets | Not needed (test points in layout instead) |

| Kept, same function | Notes |
|---|---|
| J1, F1, D6, input bulk, R1 bleeder, J20 | F1 = 0451020.MRL (20 A), LCSC C178980 |
| D1–D5 SMBJ26A + bulk + 1 µF + 100 nF per channel | Bulk is now **330 µF/50 V** Panasonic EEE-FT1H331AP (10 × 10.2, same CP_Elec_10x10 footprint) instead of 470 µF/35 V, because the brief requires ≥ 40 V on the 24 V bus |
| J2 button | Now read by the ESP, not wired to a FET |
| J17, J18 | Now Molex KK 22-27-2031 (his README's part, LCSC C471416), pin-compatible with his 2.54 header. Pin 3 (tach) is now wired |

| Added | Ref |
|---|---|
| 5 × TPS16630PWPR eFuse | U1–U5 |
| ESP32-S3-MINI-1U-N4R2 | U8 |
| LMR16006X 24→12 V, TPS563201 12→3.3 V | U6, U7 |
| SP3485EN RS-485 + SM712 + 120 R | U9 |
| 2 × AO3400A low-side fan switches + tach conditioning | Q1, Q2 |
| USBLC6-2SC6 for the front USB service port | U10 |
| J30 CTRL (GH-4), J31 FRONT (GH-8), J32 UART debug (DNP) | |
| 10 k B3950 board NTC, 24 V divider, status LED, BOOT/RESET | |

### Block diagram
```
J1 ─F1─┬─ D6 TVS, 2×330µF ──────────────── +24V ──┬─ U1..U5 TPS16630 ─ CHn_OUT ─ SMBJ26A/330µF ─ J3..J7 (XPM52C)
       │                                           ├─ J20 sense, J2.1 lamp, 100k/10k → ADC
       │                                           └─ F2 1A ─ LMR16006 → +12V ─┬─ J17/J18 fans (AO3400A low side)
       │                                                                       └─ TPS563201 → +3V3 → ESP32-S3, SP3485, LEDs
ESP32-S3: IMON×5, V24, NTC (ADC1) · EN×5 · FLT×5 · RS-485 (J30) · fan PWM×2/tach×2 · BTN (J2) · LEDs + USB (J31)
```

### New connector pin-outs
| Ref | Connector | Pins |
|---|---|---|
| J30 CTRL | JST-GH 4 (CJT A1257WV-S-4P, C225120) | 1 RS485_A, 2 RS485_B, 3 GND, 4 GND (= CTRL J6, so the cable is 1:1) |
| J31 FRONT | JST-GH 8 (C225124) | 1 +3V3, 2 LED1, 3 LED2, 4 LED3, 5 GND, 6 USB_DP, 7 USB_DN, 8 GND |
| J32 DEBUG (DNP) | 1.27 mm 1×5 | 1 +3V3, 2 TXD0, 3 RXD0, 4 EN, 5 GND |

### ESP32-S3 pin map
- **ADC1 inputs** (ADC2 is unusable while Wi-Fi runs):
  - IMON1–5 on IO1, IO2, IO4, IO5, IO6;
  - V24_SENSE on IO7;
  - NTC_BOARD on IO8.
- **eFuse control:**
  - EN1–5 on IO11–IO15;
  - FLT1–5 on IO16, IO17, IO18, IO21, IO33.
- **RS-485:** TX IO38, RX IO39, DE IO40.
- **Fans:**
  - PWM on IO34 and IO35;
  - tach on IO36 and IO37.
- **LEDs:**
  - front LED1–3 on IO41, IO42, IO47;
  - status LED on IO48.
- **Inputs and USB:**
  - BTN on IO9;
  - USB D−/D+ on IO19/20 (to J31).
- **Left free:**
  - IO0 is BOOT;
  - IO3, IO45 and IO46 are strapping pins, left unconnected;
  - IO26 is the PSRAM chip-select on N4R2;
  - IO10 is spare.

---

## 3. Calculations (logic and fans)

### Power input and F1
- **Worst-case load:** 5 × 65 W at an assumed 92 % module efficiency is 5 × 2.94 A = 14.7 A, plus about 0.2 A for logic.
- **In practice:** the 10" PSU (HRP-300, 12.5 A) and the UPS output limit cap it lower.
- **F1 rating:** 0451020 (20 A Nano2). With Littelfuse's 75 % derating, 15 A continuous: enough.
- **Bleeder R1:** 4.7 k in 1206 dissipates 24²/4.7 k = 0.12 W (rated 0.25 W).

### 24 V sense
- 100 k / 10 k gives 2.18 V at 24 V and 2.36 V at 26 V.
- The ESP32-S3 ADC at 12 dB attenuation reads up to ≈ 3.1 V. 100 nF filter.

### Board NTC
- 10 k B3950 0805 (CMFB103F3950FANT, C51597) under a 10 k pull-up to 3.3 V gives 1.65 V at 25 °C.
- **Placement:** in the eFuse row (the hottest spot).

### LMR16006X (24 → 12 V) (LMR16006 datasheet §8.2.2)
- **Output voltage:** V_OUT = 0.765 × (1 + 100 k / 6.8 k) = 12.0 V.
- **Enable:** V_EN(start) = 1.23 × (1 + 100 k / 8.87 k) = 15.1 V.
- **Inductor:** L ≥ (V_IN,max − V_OUT) / (I_OUT · K_IND) × V_OUT / (V_IN,max · f_SW) = (26 − 12) / (0.6 · 0.3) × 12 / (26 · 0.7 MHz) = 51 µH.
  - Chosen 47 µH (SWPA6045S470, 1.2 A sat): ripple ≈ 0.19 A, peak 0.57 A.
- **Load budget:**
  - 3.3 V side: ESP32-S3 Wi-Fi ≈ 0.35 A average / 0.5 A peak, plus SP3485, LEDs and status ≈ 0.55 A peak. At 12 V that is 3.3 × 0.55 / 0.88 / 12 = 0.17 A.
  - Fans: 2 × NF-A4x20 FLX ≈ 0.05 A each, or about 0.2 A if a replacement PSU fan sits on J18.
  - **Total ≤ 0.47 A**, against the 0.6 A rating.
- **Same values as CTRL** (one kit).

### TPS563201 (12 → 3.3 V) (TPS563201 datasheet Table 7-2)
- V_OUT = 0.768 × (1 + 33.2 k / 10 k) = 3.32 V.
- L = 2.2 µH, C_OUT = 2 × 22 µF.

### Fans: why an on-board LMR16006 instead of his MP1584EN module
- **Input rating:** the MP1584EN module is rated to only 28 V at its input. The 24 V bus can reach 26 V, and the SMBJ/SMCJ26A clamp at up to 42 V. LMR16006 is rated 60 V.
- **No hand-tuning:** the module needs setting with a trim pot before the fans are plugged in (his README warns about this).
- **One kit:** LMR16006 is a kit part. It also supplies the 3.3 V buck, so one converter replaces the module and a separate logic supply.
- **Fixed rail:** fan speed is now set by PWM, not by the rail voltage, so the rail is a fixed 12 V.

### Fan PWM and tach (his headers are 3-pin, so there is no PWM pin)
- **Switching:** AO3400A (30 V, 48 mΩ at V_GS = 2.5 V) switches the fan's `−` (pin 1) low-side, with a B340A freewheel diode from FANn_LS to +12V.
- **Gate:** 100 R from the GPIO, plus a 100 k **pull-up** to 3.3 V. The fans therefore run at full speed from power-on until firmware takes over (thermal fail-safe). This is a deliberate exception to "outputs default off".
- **PWM frequency:** with low-side switching of a 3-pin fan, use a low frequency (≈ 20–30 Hz) or on/off plus duty cycle. At 25 kHz the fan's own electronics brown out.
- **Tach:**
  - The fan's open-collector tach goes through a BAT54WS (cathode at the fan), then a 10 k pull-up to 3.3 V, 1 nF, and 100 R to the GPIO.
  - While the low-side FET is off, the fan's ground floats up towards 12 V. The diode stops that from pushing current into the 3.3 V pin.
  - Low level ≈ V_CE(sat) + 0.3 V < 0.8 V.
  - Firmware counts tach pulses only during the on-time.

### Button (his J2)
- **Wiring:** BTN (J2.5/6) has a 10 k pull-up to 3.3 V, then 10 k in series to the GPIO, with 100 nF (τ = 1 ms debounce).
- **Logic:** the button is latching, so low = ON. It is the master on/off; firmware switches all channels off when it is released.
- **24 V fault:** if the harness shorts 24 V onto BTN (J2.1 is adjacent), about 2 mA flows into the 3.3 V rail and about 2 mA into the GPIO clamp. Both are survivable.

### RS-485
- **Transceiver:** SP3485EN, with DE/RE tied together and pulled down by 10 k (receive by default).
- **Termination:** in the 10" this board is a far end of the bus (CTRL in the middle, FRONT on the other branch), so the 120 R termination is fitted.
- **Bias:** 680 R fail-safe bias resistors are DNP because CTRL biases the bus. Fit them only if the SPDU runs on a bus without CTRL.
- **Protection:** SM712.

### Front header
- **LED drive:** LEDs are sunk by the ESP through 150 R, with their anodes on J31.1 (+3V3).
  - Red, green or yellow (V_F ≈ 2.0–2.2 V) gives ≈ 7 mA.
  - **Blue and white LEDs will not light properly at 3.3 V.**
- **USB:** D+/D− are protected by the USBLC6-2SC6, which is on this board. The receptacle on the panel needs its own 5.1 k CC pull-downs. VBUS is not used, because the board is self-powered.

---

## 4. eFuse settings (TPS16630, datasheet SLVSET9G)

| Setting | Component | Equation / section | Result |
|---|---|---|---|
| Current limit | R_ILIM = 5.11 k | Eq. 6: I_OL = 18 / R_ILIM[kΩ] | **3.52 A** (±7 % → 3.28–3.77 A). Nominal 65 W load at 24 V = 2.94 A. R_ILIM ≥ 3 k keeps the UL 2367 condition |
| Current monitor | R_IMON = 22.1 k | Eq. 9: V = I × 27.9 µA/A × R | **0.617 V/A**: 2.17 V at the limit, 2.47 V at 4 A (< 4 V max). Gain ±6 % at 2–6 A. **No capacitor** on IMON (§8.3.6) |
| Soft start | C_dVdT = 47 nF | Eq. 2: t = 20.8×10³ × V_IN × C | t = 23.5 ms. Eq. 1: I_inrush = C_OUT × V_IN / t = 350 µF × 24 / 23.5 ms = **0.36 A**. Eq. 3: P_D = 0.5 × 24 × 0.36 = 4.3 W for 23 ms. Thermal regulation (§8.3.1.1) backs this up |
| UVLO / OVP | Shared divider R1 232 k / R2 6.65 k / R3 10 k (Fig. 8-3, V_UVLOR = V_OVPR = 1.2 V, falling 1.12 V) | UV_rise = 1.2 × 248.65 / 16.65; OV = 1.2 × 248.65 / 10 | UVLO **17.9 V** rising / 16.7 V falling. OVP **29.8 V** rising / 27.8 V falling. Protects the XPM52C (8–30 V). Divider current 97 µA |
| Fault response | MODE open | Table 8-1 | **Latch-off.** FLT goes to the ESP (10 k pull-up to 3.3 V). Firmware re-arms by toggling SHDN |
| On/off | SHDN: 10 k pull-down + GPIO | §6.5: rising 2 V, falling 0.8 V, leakage ≤ 10 µA | 10 k × 10 µA = 0.1 V, so **OFF at reset**. A 3.3 V GPIO turns it on |
| PGOOD | Not connected (allowed by Table 5-1) | | |

**Thermal:**
- Each device dissipates I²·R_ON = 2.94² × 31 mΩ × 1.3 (hot) ≈ **0.35 W** at full load.
- θJA = 32.2 °C/W (PWP) gives ΔT ≈ 11 °C. At the limit (3.77 A) it is 0.57 W, ΔT ≈ 18 °C.
- **Layout:** the exposed pad goes to GND with thermal vias.

---

## 5. BOM highlights

Stock is from the offline JLC database (2026-11).

| Part | MPN | LCSC | Stock | Qty |
|---|---|---|---|---|
| eFuse | TPS16630PWPR (HTSSOP-20) | C1849461 | 977 | 5 |
| MCU | ESP32-S3-MINI-1U-N4R2 (u.FL) | C22356044 | 142 | 1 |
| 24→12 V | LMR16006XDDCR | C87080 | 51.9k | 1 |
| 12→3.3 V | TPS563201DDCR | C116592 | 121k | 1 |
| RS-485 | SP3485EN-L/TR | C8963 (basic) | 302k | 1 |
| Input fuse | Littelfuse 0451020.MRL (20 A, 2410) | C178980 | 26k | 1 |
| Logic fuse | Littelfuse 0466001.NRHF (1 A, 63 V, 1206) | C151135 | 56k | 1 |
| Input TVS | SMCJ26A | C310042 | 24.9k | 1 |
| Channel TVS | SMBJ26A | C19077580 | 33.7k | 5 |
| Bulk caps | Panasonic EEE-FT1H331AP 330 µF/50 V 10 × 10.2 | C178596 | 29.8k | 7 |
| Fan FET | AO3400A | C20917 (basic) | 758k | 2 |
| Freewheel / catch | B340A | C64982 | 641k | 3 |
| Tach diode | BAT54WS | C7502694 | 412k | 2 |
| RS-485 TVS | SM712 | C7420375 | 539k | 1 |
| USB ESD | USBLC6-2SC6 | C7519 | 32k | 1 |
| NTC | CMFB103F3950FANT 0805 | C51597 | 17.9k | 1 |
| J1, J2 | Molex 39-30-0060 (= 5569-06A2) | C293509 | 1.2k | 2 |
| J17, J18 | Molex 22-27-2031 | C471416 | 5.3k | 2 |
| J20 | JST B2B-PH-K-S | C131337 | 340k | 1 |
| J30 / J31 | CJT A1257WV-S-4P / -8P | C225120 / C225124 | 142k / 10k | 1 + 1 |

Passives are picked automatically (`passives.json`). J3–J12 are bare pads: the XPM52C modules solder onto them with pin headers, as on his board.

---

## 6. Layout notes (board 90 × 130, 2-layer, 2 oz, as his)

**High-current path:** J1 (top left) → F1 → +24V bus → U1–U5 → module pads at the bottom edge, about 15 A in total. Use wide pours on both layers, as he does.
- Each eFuse sits where its old F2–F6 fuse was (x ≈ 67.6 / 81.4 / 98.4 / 115.4 / 132.4, y ≈ −114). The +24V pour runs above it and CHn_OUT runs down to its 330 µF and module pad.
- The 330 µF caps stay at his C5–C9 positions (y −130) and the TVS diodes at D1–D5 (y −119.9).
- The input bulk caps stay at C1/C2.

**Placement:**
- **ESP32-S3-MINI-1U:** in the old buck-module area (x ≈ 88–105, y ≈ −50…−90). The u.FL cable goes to an antenna on the case.
  - **The PDU case is steel, so a PCB antenna would not work.** That is why the 1U variant is used.
- **J30 CTRL** and **J31 FRONT:** along the top edge between J17/J18 and J2 (x ≈ 108–125), facing the front panel. The GX12 CTRL panel connector is wired to J30.
- **Board NTC:** between U2 and U4, close to the eFuse pads.
- **LMR16006 and its inductor:** near J17/J18, which are fed by +12V. Keep the SW node small.
- **IMON traces:** run them to the ESP away from the SW nodes. The 22.1 k resistors go at the eFuse, so the trace carries a current, not a voltage.
- **Keep-outs:** the mounting holes, the J1/J2 Mini-Fit pegs and the 3.2 mm edge notches.

---

## 7. Open risks and questions

1. **Exposed-pad land pattern:** I used KiCad `HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm_Mask2.4x3.7mm`. The text extract of the datasheet has no PWP0020 drawing. Check it against TI's PWP0020 mechanical/land pattern before layout.
2. **ESP32-S3-MINI-1U footprint:** this uses KiCad's `ESP32-S2-MINI-1U`, because KiCad's own S3-MINI-1 symbol uses the S2-MINI footprints (the modules share a land pattern). Confirm against Espressif's S3-MINI-1U datasheet. Stock is low (142).
3. **The button is now firmware-only:** there is no hardware path from J2 to the outputs. If the ESP hangs, the button can't switch the ports off; the UPS's LM5069 / the PSU switch remain the hard off. If wanted, add a hardware kill: BTN pulls all five SHDN lines low through diodes. Decision needed.
4. **J2 contact assumption:** I assume the contact on pins 5/6 closes to GND (pin 3). That follows from his gate network (100 k pull-up to +24V, button pulling the gate down). Check his button pin-out on a real harness; his README warns that pin-outs vary.
5. **3-pin fans and PWM:** low-side PWM of a 3-pin fan gives tach readings only during the on-time and some motor tick at low frequency. An option for v0.2 is a voltage-controlled fan rail (a PWM-DAC into a second LMR16006's FB).
6. **J20 "Sens" pin-out:** it carries +24V/GND to the PSU remote-sense terminals. With the UPS in the path (J1 fed by BUS_SW), J20 must stay **unplugged**. The PSU must not sense through the UPS.
7. **Bulk capacitor value:** 330 µF/50 V replaces his 470 µF/35 V (≥ 40 V rule). The XPM52C has its own input caps; check for ripple and hold-up on the bench.
8. **RS-485 termination:** the 120 R is fitted on the assumption that the SPDU is a bus end, with three terminations in total (CTRL, FRONT, SPDU). CTRL's own termination should then be removed, or the topology made a daisy chain. Settle this with the CTRL/FRONT agents.
9. **Kit notes for the lead (found while checking CTRL's parts):**
   - CTRL's branch polyfuse **C20799 (SMD1206P050TF) is rated 6 V**, which is wrong on a 24 V bus. I used a 63 V 1 A chip fuse instead.
   - CTRL's "SS16" LCSC **C64982 is actually a B340A** (40 V, 3 A): fine electrically, but the label is wrong.
   - The CTRL status LED C72043 shows 0 stock. SPDU uses C965804.
10. **Connector type for the CTRL link:** INTERCONNECT.md (H7') says "JST-PH 4". Per the task, it is **JST-GH 4 with the CTRL J6 pin-out**. Update INTERCONNECT.md.
