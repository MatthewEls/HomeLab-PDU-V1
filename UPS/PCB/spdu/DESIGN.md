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
| 2 × AO3400A low-side fan switches + tach conditioning | Q2, Q3 |
| Button hardware override: AO3400A + 5 × BAT54WS + 1 k per EN | Q1 |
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
- **Taken from +24V_LOGIC** (behind the 1 A logic fuse F2), like the eFuse UVLO/OVP divider and his button lamp (J2.1). In the layout every pad on the main `+24V` net then sits inside a +24V pour, so the bus is never routed as a track. The fuse drops < 1 mV at these currents.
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
- **Hardware override (added at the lead's request, so a hung ESP can't hold the ports on):**
  - Button OFF means BTN is high. BTN_MCU drives AO3400A Q1 through a 0 R, with 1 M to GND.
  - Q1 pulls EN_KILL to GND, with 100 k to 3.3 V when Q1 is off.
  - One BAT54WS per channel (anode CHn_EN, cathode EN_KILL) then clamps every eFuse SHDN pin.
  - The ESP drives each SHDN through **1 k** with the 10 k pull-down: 3.3 × 10/11 = 3.0 V when on (> 2 V V_SHUTR).
  - When overridden, the GPIO sources (3.3 − 0.3)/1 k = 3 mA into the diode, and SHDN sits at ≈ 0.3–0.35 V (< 0.8 V V_SHUTF), so the channel is off whatever the firmware does.
  - With the button ON, BTN is low, Q1 is off, the diodes are reverse-biased (leakage ≤ 2 µA × 10 k = 20 mV), and the ESP has full control.
  - The gate is taken from BTN_MCU, which the 10 k series resistor and the ESP clamp hold below 3.6 V even with 24 V on the harness, keeping it within Q1's ±12 V V_GS.
  - **To run without his button** (J2 unplugged reads as OFF), remove the 0 R. The 1 M then holds Q1 off.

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
| UVLO / OVP | Shared divider R1 232 k / R2 6.65 k / R3 10 k (Fig. 8-3, V_UVLOR = V_OVPR = 1.2 V, falling 1.12 V) | UV_rise = 1.2 × 248.65 / 16.65; OV = 1.2 × 248.65 / 10 | UVLO **17.9 V** rising / 16.7 V falling. OVP **29.8 V** rising / 27.8 V falling. Protects the XPM52C (8–30 V). Divider current 97 µA. Fed from +24V_LOGIC |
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

## 6. Layout

**Files and run command:**
- `spdu_layout.py`: placement, pours and net classes.
- `pcbgen_local.py`: his outline, the 24 V keep-outs and stitching vias.
- `spdu.kicad_dru`: one DRC rule.
- Outputs: `spdu.kicad_pcb`, `drc.rpt`, `spdu-top.png` / `spdu-iso.png`, and `fab/` (Gerbers, drill, pick-and-place, BOM, STEP).
- Run: `/usr/bin/python3 UPS/PCB/spdu/pcbgen_local.py UPS/PCB/spdu/spdu_layout.py`.

### Outline and fixed positions (his board, exact)
- **Coordinates:** pcbgen frame X = x_his − 51.8, Y = −y_his − 38.3 (his KiCad position file / IPC netlist frame).
- **Outline:** taken from his `Edge_Cuts` Gerber (`PCB/PCBWay/HomeLab-PSU-V1_gerber.zip`).
  - 90 × 130 mm with R2 corners.
  - Two side slots at Y 117.05…120.25: 1 mm straight, R1 entry fillets and an R1.6 end, so each slot is **3.6 mm deep**.
  - `detail_parts.py` models these as R1.6 half-holes on the edge, which is too shallow.
- **Mounting holes H1–H4:** X 64.926 / 25.076, Y 9.076 / 61.080 (pcbgen frame), so his frame (116.73 / 76.88, −47.38 / −99.38).
  - M3 with a 6.4 mm pad, **not connected** (as his).
  - All copper is kept ≥ 4.2 mm from their centres, out from under the screw head and standoff.
  - **For the CAD:** `detail_parts.py`'s holes at (56/137.6, −42.5/−150) are wrong; use these.
- **Fixed parts at his exact positions:**
  - J1 and J2 at Y 15.5, rot 0. J17/J18 at (36.40/48.52, 3.67). J20 at (3.65, 63.2).
  - J3–J7 at X 12/29/46/63/80 and J8–J12 at X 3.3/20.3/37.3/54.3/71.3, all at Y 107.4.
  - F1, D6 and C1/C2.
  - Every channel's TVS / bulk / 1 µF / 100 nF at his D1–D5 / C5–C19 spots.
- **eFuses:** U1–U5 at X 10 + 17·n, Y 73.5, where his F2–F6 were.
  - Rotated so IN/P_IN face the bus above and OUT faces the TVS / bulk / module-pad column below.
  - Each eFuse's OUT pins sit straight above its channel column.
- **Keep-out for components:** Y > 104.6 (the PD modules stand there), as on his board.

### Stack-up
**4 layers: 2 oz outer, 1 oz inner** (his board was 2-layer). Why 4 layers:
- The ESP32-S3, five eFuses, RS-485 and USB need a solid GND reference (In1).
- The 24 V pours take most of F/B in the middle of the board, so the signals cross them on In2.

| Layer | Use |
|---|---|
| F.Cu | Parts, 24 V pours, signals, GND pour |
| In1 | Solid GND plane (no tracks) |
| In2 | Signals |
| B.Cu | 24 V pours, signals, GND pour |

### High-current copper (24 V, 2 oz = 70 µm outer)
All pours are on F.Cu **and** B.Cu, with solid (not thermal) pad connections, stitched with 0.8/0.4 mm vias at a 1.8–2.5 mm pitch (271 vias). Each eFuse pad also gets up to 10 thermal vias, 38 in total, placed only where no routed track passes under the pad.

| Path | Copper | Peak current | Density | ΔT (IPC-2221, outer) |
|---|---|---|---|---|
| J1 → F1 (+24V_IN) | 16.3 mm × 2 layers | 14.7 A | 6.4 A/mm² | < 5 °C |
| F1 → left pour (+24V) | 15.3 mm × 2 (less the C1/C2 pads) | 14.7 A | ≈ 7 A/mm² | < 5 °C |
| Bus across the eFuses (+24V) | 5.4 mm × 2 (2.8 mm × 2 where it passes H2/H4) | 11.8 A (channels 2–5; channel 1 is fed from the left pour) | 15.6 A/mm² (30 A/mm² at the holes, over ≈ 6 mm) | ≈ 10 °C |
| Finger into each eFuse IN / P_IN | 4.25 mm, F.Cu | 3.0 A | 10 A/mm² | < 5 °C |
| CHn_OUT to the module pad | 3.3 mm × 2 | 3.0 A | 6.5 A/mm² | < 5 °C |

IPC-2221 outer: I = 0.048 · ΔT^0.44 · A^0.725 (A in mil²). For the bus, 2 × 5.4 mm × 70 µm = 850 mil², which carries 17.7 A at ΔT = 10 °C.

### How the 24 V copper survives auto-routing
1. **During routing**, every 24 V pour rectangle is a track **and** via keep-out on its layer.
2. The `Power` net class (`+24V`, `+24V_IN`, `CH?_OUT`) is not routed (`NO_ROUTE_CLASSES`).
3. Every pad of those nets lies inside its own pour. This is why the 24 V sense divider, the UVLO divider and his button lamp moved to `+24V_LOGIC`, and why the input decoupling, bleeder and logic fuse straddle the pour edge.
4. **After routing**, the keep-outs are replaced by the real pours.
5. Stitching vias go in, but only where they clear all other copper and every THT hole.
6. Thermal vias go into each eFuse exposed pad, wherever no routed track passes under it.
7. A placement keep-out leaves via room next to each eFuse's control pins (UVLO / OVP / dVdT / GND on top; ILIM / SHDN / IMON / FLT below).

### Net classes
| Class | Track | Clearance | Nets |
|---|---|---|---|
| Power | pours only | 0.2 | +24V, +24V_IN, CH1–5_OUT |
| Logic12 | 0.4 | 0.2 | +24V_LOGIC, +12V, SW_*, FAN?_LS |
| Supply | 0.25 | 0.15 | +3V3 (GND is the plane net, 0.25) |
| default | 0.2 | 0.15 | signals |

### DRC
`kicad-cli pcb drc --severity-error --schematic-parity`: **0 errors, 0 unconnected items, 0 footprint/parity errors** (`drc.rpt`). Freerouting 1.9 routed everything in round 1.

**Warnings, not errors:**
- Silkscreen text height 0.6 mm (pcbgen's reference size).
- Silk overlaps and silk clipped by the mask or the edge.

**`spdu.kicad_dru`** allows a single thermal spoke on the F/B GND pours. Some 0402/0603 GND pads have one spoke blocked by a track, and each is also tied to the In1 plane by its own via.

## 7. Open risks and questions

0. **Layout items:**
   - The board is **4-layer** (2 oz outer, 1 oz inner), not his 2-layer. INTERCONNECT.md lists SPDU as 2-layer and needs updating.
   - His side slots are 3.6 mm deep, not R1.6 half-holes. Update `detail_parts.py`.
   - The eFuse exposed-pad land pattern (risk 1 below) still needs checking before fab.

1. **Exposed-pad land pattern:** I used KiCad `HTSSOP-20-1EP_4.4x6.5mm_P0.65mm_EP3.4x6.5mm_Mask2.4x3.7mm`. The text extract of the datasheet has no PWP0020 drawing. Check it against TI's PWP0020 mechanical/land pattern before layout.
2. **ESP32-S3-MINI-1U footprint:** this uses KiCad's `ESP32-S2-MINI-1U`, because KiCad's own S3-MINI-1 symbol uses the S2-MINI footprints (the modules share a land pattern). Confirm against Espressif's S3-MINI-1U datasheet. Stock is low (142).
3. ~~The button is firmware-only.~~ **Resolved:** a hardware override (Q1 + 5 × BAT54WS) forces all five eFuses off when the button is off (§3, Button). A board without his button needs the 0 R removed, or it stays off.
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
