# IO board: USB output board (19" 2U only)

Schematic source: `io_design.py` (and the hand-written symbols in `symbols.py`, which writes `io.kicad_sym` and
`sym-lib-table`). Running it writes `io.kicad_sch` and `io.kicad_pro`. ERC: **0 errors, 0 warnings**
(`erc.rpt`). PDF: `io.pdf`.

The 30 W port uses a small carrier card in the XPM52C outline, in `pd30/` (`pd30_design.py`,
`pd30.kicad_sch`, ERC 0/0, `pd30.pdf`). See section 6.

## 1. Purpose and block diagram

The IO board runs along the rear panel and carries every USB port of the 19" unit:

```
BUS_SW 24 V (H4, 12 AWG, ring lug) ─► M4 terminals J1/J2 (XFCN T44007) ─► 2 × SMCJ33A, 2 × 470 µF ─► +24V_IN
  ├─ 5 mΩ shunt ─► LM5069-2 + CSD18532Q5B ─► +24V_PD140 ─► Micro-Fit 2×2 J2 (H11) ─► PD140 board (USB-C 1, 140 W)
  │                 └─ INA228 (0x40) on the same shunt: port-1 current, power and voltage
  ├─ TPS16630 (3.6 A) ─► pads ─► XPM52C module, USB-C 2 (65 W)
  ├─ TPS16630 (3.6 A) ─► pads ─► XPM52C module, USB-C 3 (65 W)
  ├─ TPS16630 (3.6 A) ─► pads ─► XPM52C module, USB-C 4 (65 W)
  ├─ TPS16630 (2.0 A) ─► pads ─► PD30 card (IP6520T), USB-C 5 (30 W)
  └─ LM5148 buck 5 V / 12 A ─► +5V_USB ─► 5 × (TPS2557 2.65 A switch + TPS2514A DCP) ─► USB-A 1..5

+24V_IO (CTRL harness, always-on) ─► SMBJ33A ─► LMR16006X ─► +3V3 logic
  TCA9535 0x20 (enables) · TCA9535 0x21 (faults / power-good) · ADC128D818 0x1D (IMONs, NTCs, 5 V, 24 V) · INA228 0x40
IO_NRST (CTRL) ─► 2 × 2N7002 ─► LMR16006 SHDN: a low on IO_NRST power-cycles the whole logic side
```

**All ports default OFF.** Every enable (LM5069 UVLO, TPS16630 SHDN, LM5148 EN, TPS2557 EN) has a pull-down to
GND. The TCA9535s power up with every pin as an input, so nothing is driven until the firmware writes the output
registers. While the 3.3 V logic is off (IO_NRST low, or 24V_IO missing), the pull-downs hold every port off.

### Connector pin-outs

| Ref | Connector | Pins |
|---|---|---|
| J1 | CTRL harness H7, JST-GH 8 (CJT A1257WV-S-8P, C225124), mates CTRL J3 | 1 +24V_IO · 2 GND · 3 GND · 4 SDA · 5 SCL · 6 IO_INT · 7 IO_NRST · 8 GND · MP GND |
| J2 | PD140 feed H11, Molex Micro-Fit 3.0 43045-0412 2×2 vertical (C277721) | 1, 2 +24V_PD140 · 3, 4 GND (one row per pole) |
| J1 / J2 | BUS_SW in (H4): XFCN T44007 M4 PCB terminal, 60 A (C481455, same part and footprint as PWR) | J1 +24V_IN · J2 GND |
| TP pairs | 65 W / 30 W module input: two Ø1.0 mm PTH pads, 2.0 mm square, 8.7 mm apart | VIN = +24V_Cx · GND |
| J4..J6 | USB-A dual-stacked right angle, Lian Xin XDUF-0426-081 (C18202150) | upper port (pads 5–8) = USB-A 1/2/3; lower port (pads 1–4) = USB-A 4/5 on stacks 1/2, unused on stack 3; shell → GND |

Every logic line that leaves the board has a 100 Ω series resistor (SDA, SCL, IO_INT, IO_NRST). The I²C pull-ups
sit on CTRL. A 2.2 kΩ pair on the IO side is fitted but marked DNP. IO_INT is open-drain and wired-OR from both TCA9535
`INT` pins and the INA228 `ALERT`. CTRL pulls it up with 10 kΩ.

I²C addresses on the IO segment (CTRL mux channel): TCA9535 **0x20** (enables), TCA9535 **0x21** (A0 high, faults),
ADC128D818 **0x1D** (A1 = A0 = low), INA228 **0x40**. None of them clash.

### Expander map

| U (0x20) outputs | | U (0x21) inputs | |
|---|---|---|---|
| P00 | EN_C1: port-1 feed (LM5069 UVLO) | P00..P03 | FLT_C2..C5 (TPS16630 FLT, active low) |
| P01..P04 | EN_C2..C5 (TPS16630 SHDN) | P04 | PGD_C1 (LM5069 power good) |
| P05 | EN_5V (LM5148 EN) | P05 | PG_5V (LM5148 PG) |
| P10..P14 | EN_A1..A5 (TPS2557 EN) | P10..P14 | FLT_A1..A5 (TPS2557 FAULT, active low) |
| P06, P07, P15..P17 | spare (NC) | P06, P07, P15..P17 | spare (NC) |

### ADC map (ADC128D818, internal 2.56 V reference, mode 1 = 8 single-ended inputs)

| In | Signal | Scale |
|---|---|---|
| IN0..IN3 | IMON_C2..C5 | 27.9 µA/A × 22.1 kΩ = 0.617 V/A, so 2.23 V at 3.61 A and 1.01 mA/LSB |
| IN4 | NTC_BUCK (at the LM5148 FETs and inductor) | 10 kΩ pull-up to 3.3 V, so 1.65 V at 25 °C |
| IN5 | NTC_PORTS (between the XPM52C modules, at the eFuses) | same |
| IN6 | V5_SENSE | 15 k / 10 k → 2.00 V at 5.0 V |
| IN7 | V24_SENSE | 100 k / 10 k → 2.18 V at 24 V, 2.36 V at 26 V |

The ADC128D818 `INT` pin is left open. KiCad's symbol types it as a push-pull output, which would make an ERC
error on the shared open-drain IO_INT line. The firmware polls the ADC, which is fine for 1 Hz thermal and current
read-back. VREF stays open for the internal reference (datasheet pin table).

## 2. Current and thermal budget per port

Input currents at 24 V nominal, with the module efficiencies in brackets:

| Port | Output | Input power | Input current | Protection / limit | Hot parts on IO |
|---|---|---|---|---|---|
| C1 (PD140) | 140 W | 150 W (93 %) | 6.3 A | LM5069: 9.7 A min / 11 A typ / 12.3 A max; PLIM 35 W | Shunt 0.20 W, FET 6.3² × 3.3 mΩ (hot) = 0.13 W |
| C2..C4 (XPM52C) | 3 × 65 W | 3 × 70 W (93 %) | 3 × 2.9 A | TPS16630 3.61 A (3.36–3.86 A) | eFuse 2.9² × 31 mΩ = 0.26 W (0.45 W at 53 mΩ max) each |
| C5 (PD30) | 30 W | 32.6 W (92 %) | 1.36 A | TPS16630 1.98 A (1.84–2.12 A) | eFuse 0.06 W |
| USB-A 1..5 | 5 × 12 W = 60 W | 63 W (95 %) | 2.6 A | TPS2557 2.65 A min per port; buck 16.3 A pk min | Buck ≈ 3.1 W (below); TPS2557 2.4² × 22 mΩ = 0.13 W each |
| Logic | < 0.2 W | | 0.01 A | 0.5 A polyfuse on CTRL | |
| **Total** | **≈ 425 W** | **≈ 455 W** | **≈ 19.1 A** | PWR LM5069 upstream | |

This matches the ≈ 19 A for BUS_SW in INTERCONNECT.md. At the lowest bus voltage on battery (≈ 22 V) each 65 W port
draws 3.2 A, still under the 3.36 A minimum trip.

**Heat in the board area:** IO's own parts ≈ 5 W, plus the modules standing on it: 3 × XPM52C ≈ 3 × 4.9 W and
PD30 ≈ 2.5 W. That is ≈ 22 W in the rear strip, cooled by the two top chassis fans. The firmware derates or sheds
ports on NTC_PORTS and NTC_BUCK (suggested: warn at 70 °C, shed USB-A first then 65 W ports at 85 °C).

**USB-A sum limit:** five ports at the typical 3.0 A limit (15 A) exceed the 12 A design load. The buck's
cycle-by-cycle limit (16.3 A peak minimum) protects it. The firmware watches V5_SENSE and the port faults, and the
2.4 A rating per port is what is advertised (TPS2514A Apple 2.4 A signature).

**Copper:** the 19 A path runs H1 → TVS/bulk → the four eFuses, the LM5069 shunt and the buck. Use 2 oz outer layers,
≥ 8 mm pours on both outer layers plus one inner plane for +24V_IN, and a solid GND inner plane. The rear-to-front
current flows along the board, so put H1/H2 near the middle of the long edge facing PWR, not at an end.

## 3. Calculations

### 3.1 Port 1 feed: LM5069-2 (TI SNVS452G, §9.2.1.2)

- **Sense resistor (eq. 1):** maximum load 150 W / 22 V = 6.8 A. VCL min is 48.5 mV, so RS ≤ 48.5 mV / 8 A = 6 mΩ.
  The 6 mΩ LR2512 has no stock, so RS = **5 mΩ** (LR2512-22R005F4, C108931, 2 W). ILIM = 9.7 / 11.0 / 12.3 A
  (min/typ/max). The Micro-Fit is 2 pins per pole at 5 A per pin by the kit rule = 10 A continuous, and the fault
  current only flows for the fault timer, then at a 0.5 % retry duty cycle.
- **Power limit (eq. 8–10):** PLIM,min = 5 mV × 26 V / 5 mΩ = 26 W. Chosen PLIM = 35 W:
  RPWR = 1.30×10⁵ × RS × (PLIM − 1.18 mV × VDS / RS) = 1.30×10⁵ × 0.005 × (35 − 1.18×10⁻³ × 26 / 0.005) = 18.8 kΩ, so **18.7 kΩ**.
- **Fault timer (eq. 11 + timer formula):** assuming ≤ 1000 µF on the PD140 input,
  tstart = C/2 × (V²/PLIM + PLIM/ILIM²) = 0.5 mF × (676/35 + 35/121) = 9.8 ms. To be sure the timer outlasts the start-up
  at the worst-case 120 µA / 3.76 V: CTIMER ≥ 9.8 ms × 120 µA / 3.76 V = 313 nF, so **470 nF** (typ 22 ms, min 14.7 ms).
- **FET:** CSD18532Q5B (60 V, 2.5 mΩ, TI, 5 × 6 SON). Worst stress is the power limit, 35 W for ≤ 22 ms (start-up
  or start into a short). This is expected to be inside the SOA of a 5 × 6 mm 60 V FET, but **I have not checked it
  against the CSD18532Q5B SOA curve: do that before layout**. Steady state ≈ 0.15 W.
- **OVLO:** 2.5 V × (110 k + 10 k) / 10 k = **30.0 V** off, back on at 30 − 21 µA × 110 k = 27.7 V.
- **UVLO = enable:** EN_C1 (3.3 V) → 4.7 kΩ → UVLO, 100 kΩ to GND. On: 3.3 × 100/104.7 − 21 µA × 4.49 kΩ = 3.06 V,
  above the 2.5 V threshold. Off / unpowered: 0 V.
- GATE has a 10 Ω series resistor. An SS56 Schottky from OUT to GND clamps the inductive kick of the harness when
  the FET opens on a short (SNVS452G §9.1). VIN has a 100 nF bypass.
- **INA228** shares the 5 mΩ shunt: 11 A × 5 mΩ = 55 mV is inside the ±163.84 mV range (ADCRANGE = 0).
  - Vbus reads the 24 V input bus, changed for layout: the INA228 sits under the +24 V pour.
  - Port-1 power = I × Vbus. The FET drop (< 30 mV) is negligible.

### 3.2 USB-C eFuses: TPS16630 (TI SLVSET9G)

- **Current limit (Electrical Characteristics: 30 k → 0.6 A, 9 k → 2 A, 3 k → 6 A, i.e. I = 18 / RILIM[kΩ]):**
  65 W ports **4.99 kΩ → 3.61 A** (±7 % → 3.36–3.86 A); 30 W port **9.09 kΩ → 1.98 A**.
- **UVLO / OVP (§9, eq. 11–12)**, one divider shared by all four eFuses, since UVLO and OVP leak ≤ 150 nA:
  Rt 232 k, Rm 6.65 k, Rb 10 k. UVLO on = 1.2 V × 248.65 / 16.65 = **17.9 V**. OVP = 1.2 V × 248.65 / 10 = **29.8 V**.
  This protects the XPM52C (chip rated 31 V) and the IP6520T (32.5 V OVP) from an overvoltage on the bus.
- **Inrush (eq. 1–2):** dV/dt = GAIN(dVdT) × I(dVdT) / C = 25 × 2 µA / 22 nF = 2.27 V/ms, so 24 V in 10.6 ms.
  Into ≈ 150 µF (module 100 µF + 10 µF here + margin): Iinrush = 150 µF × 2.27 V/ms = 0.34 A.
  PD = 0.5 × 24 V × 0.34 A = 4 W for 10 ms, which is fine.
- **IMON:** GAIN 27.9 µA/A (25.66–30.14). RIMON 22.1 kΩ gives 2.23 V at 3.61 A and ≤ 2.57 V at the maximum gain and
  maximum trip, about the ADC full scale (2.56 V). The 1 nF on IMON filters it.
- **SHDN** is the enable: rising threshold ≤ 2 V, so 3.3 V drives it. The pin sources ≤ 10 µA, so the 20 kΩ
  pull-down holds it at ≤ 0.2 V < 0.8 V (falling threshold).
- **MODE open = latch-off.** The firmware reads FLT on the expander and re-arms the port by cycling SHDN.
  PGOOD is not used.
- Per eFuse: 1 µF + 100 nF on IN, 10 µF/50 V X7R on OUT. The XPM52C carries its own 100 µF/35 V input cap.

### 3.3 5 V / 12 A buck: LM5148 (TI SNVSC01, §8.3 and design 3, §9.2.3)

The starting point is TI's design 3 (5 V / 10 A, 440 kHz, peak current mode), scaled to 12 A:

| Item | Equation / source | Value |
|---|---|---|
| Output voltage | FB through 24.9 kΩ to VDDA = fixed 5 V (pin table) | 5.0 V |
| Frequency | RT = (10⁶ / fSW[kHz] − 53) / 45 = (2273 − 53)/45 = 49.3 kΩ (eq. 4, fits TI's 400 kHz / 54.9 k and 440 kHz / 49.9 k) | **49.9 kΩ → 440 kHz** |
| Config | Table 8-2 | CNFG **41.2 kΩ**: primary, spread spectrum on (EMI) |
| Inductor | ΔI = Vout(1 − Vout/Vin)/(L·f) = 5 × 0.79 / (2.2 µH × 440 kHz) | **2.2 µH**: ΔI = 4.1 A (34 %) at 24 V |
| Peak current | 12 A + 4.1/2 | 14.05 A |
| Shunt | eq. 10: RS = VCS-TH / (IOUT(CL) + ΔI/2), VCS-TH 49 / 60 / 73 mV | **3 mΩ** → limit 16.3 / 20 / 24.3 A peak, above 14.05 A even at the minimum |
| Inductor rating | Isat must exceed the maximum current limit | TMPC1265HP-2R2MG-D: 22 A rms, 37 A sat, 3.8 mΩ (C357271) |
| Output caps | design 3 | 4 × 47 µF/10 V X7R 1210 (+ 150 µF polymer behind each port switch) |
| Input caps | Irms = Iout √(D(1−D)) = 12 × √(0.21 × 0.79) = 4.9 A | 4 × 4.7 µF/50 V X7R 1210 (≈ 2 A each) + the 2 × 470 µF bulk |
| Compensation | design 3, type II | RCOMP 4.22 kΩ, CCOMP 15 nF, CHF 150 pF |
| VCC / VDDA / CBOOT | §8.3 (VCC 2.2–10 µF), BOOT 0.1 µF | 2.2 µF, 100 nF, 100 nF |
| VCCX | > 4.3 V disables the internal VCC LDO (design 3) | tied to +5V_USB |
| PFM/SYNC | to AGND = forced PWM (pin table). Diode emulation (to VDDA) could not be routed out of the pin column. FPWM costs a few hundred mW at no load, but keeps the ripple frequency fixed | GND |
| EN | 1 V rising threshold; 100 kΩ pull-down = default off | EN_5V from the expander |

FETs (60 V, TI): **HS CSD18534Q5A** (9.8 mΩ at 4.5 V, Qg ≈ 17 nC), **LS CSD18532Q5B** (3.3 mΩ at 4.5 V).
Losses at 12 A and 24 V in:

- HS conduction 144 × 12.4 mΩ × 1.3 × 0.21 = 0.49 W
- HS switching ≈ 0.5 × 24 × 12 × 10 ns × 440 kHz ≈ 0.6 W
- LS 144 × 3.3 mΩ × 1.3 × 0.79 = 0.49 W
- Inductor 0.55 W DCR + ≈ 0.3 W core
- Shunt 144 × 3 mΩ = 0.43 W
- Gate and IC ≈ 0.2 W

Total ≈ 3.1 W, so ≈ 95 % efficient (TI quotes 95 % at full load for design 3).

**Loop note:** compared with design 3, RS is 3 mΩ instead of 4 mΩ, which raises the modulator gain by 4/3. The
switched 5 × 150 µF behind the port switches lowers the crossover again. Measure the loop (Bode, or a load step at
6–12 A) on the first boards before changing RCOMP.

### 3.4 USB-A ports: TPS2557 + TPS2514A

- **TPS2553 cannot do 2.4 A.** Its current limit tops out at about 1.5 A (datasheet). The same family's
  **TPS2557** (22 mΩ, up to 5 A, same EN/FAULT/ILIM scheme) replaces it.
  - Current limit (TPS2557 datasheet eq. 1–2): IOS,min = 127981 / RILIM^1.0708, so RILIM ≤ (127981/2600)^(1/1.0708) = 38.0 kΩ.
  - **37.4 kΩ → 2.65 A minimum** (≈ 3.0 A typical from Fig. 19).
  - Recommended range 20–187 kΩ.
- **TPS2514A, one per port** (SOT-23-6, single-port version). The TPS2513 dual would save two parts, but one
  TPS2514A per port keeps the D+/D− lines short to each connector and the BOM uniform.
  - The A version applies Divider 3 (2.7 V / 2.7 V), the Apple 2.4 A signature. It also auto-detects BC1.2 DCP
    (shorted D+/D−) and 1.2 V/1.2 V (datasheet §1).
  - Supplied from +5V_USB.
- VBUS per port: 150 µF polymer + 100 nF, above the USB 2.0 120 µF minimum for a downstream port.
  The TPS2557 soft-starts into it. EN has a 100 kΩ pull-down, and FAULT a 10 kΩ pull-up to 3.3 V.

### 3.5 Logic supply and reset

- **LMR16006X (0.7 MHz) 24 V → 3.3 V** (TI SNVSA24):
  - Vout = 0.765 × (1 + 33.2 k / 10 k) = 3.30 V.
  - L = Vout(Vin − Vout)/(Vin · K · Iout · f) = 3.3 × 22.7 / (26 × 0.4 × 0.6 × 0.7 MHz) = 17 µH, so **22 µH**
    (FNR5040S220MT). Ripple 0.19 A.
  - Duty 0.13, on-time 190 ns, above the 80 ns minimum.
  - SS16 catch diode (60 V), 22 µF out, 2.2 µF/50 V in.
  - The EN divider (100 k / 8.87 k) starts it at ≈ 15 V, as on CTRL.
  - The logic load is about 15 mA.
- **IO_NRST:**
  - IO biases the line to 4.0 V (1 M / 200 k from 24V_IO). The TCA9535 on CTRL has 5.5 V-tolerant I/O. While CTRL
    leaves its pin as an input (CTRL booting or rebooting), the IO board keeps running, so ports don't drop on a
    CTRL OTA reboot.
  - When CTRL drives the line low, Q (2N7002K) turns off and the second 2N7002K's gate rises to 12 V (100 k / 100 k
    from 24 V, under the 20 V Vgs limit). That pulls the LMR16006 SHDN low. The 3.3 V rail collapses, both
    expanders reset, and every enable falls to its pull-down.
- **TVS:** SMBJ33A on +24V_IO (kit part, as on CTRL). 2 × SMCJ33A on BUS_SW (1.5 kW each). Every part on these nets
  is rated ≥ 40 V: TPS16630 60 V, LM5069 80 V, LM5148 80 V, CSD185xx 60 V, INA228 85 V.
- **NTC:** 10 k B3950 0603 (SDNT1608X103F3950FTF), one at the buck (hottest spot) and one at the eFuses / modules.

## 4. How the XPM52C modules attach (from his board)

Reverse-engineered from ShrikeLab's production files (`PCB/PCBWay/HomeLab-PSU-V1_netlist.ipc`, positions, gerbers)
and `ASSEMBLY/README.md`:

- His board has **no module footprint**. Each module has **two plated through-holes: VIN (J3–J7) and GND (J8–J12)**,
  **Ø1.0 mm drill, 1.7 mm pad**, **8.7 mm apart** along the row, at a **17.0 mm pitch** between modules (ours: 17.3 mm).
  - Pad coordinates: VIN at X 63.80 mm, GND at 55.10 mm, the same Y, the next module +17.0 mm.
  - Per module he adds a 470 µF, 1 µF + 100 nF, an SMBJ26A TVS and a 1206 fuse (our TPS16630 replaces fuse + TVS).
- The module's own input terminals are the two half-hole pads ("+" and "−") at the far end from the USB-C.
  - A 90° pin-header pin is soldered to "+".
  - A bent, crimped jumper wire is soldered to "−", using the printed guide.
  - Both legs go into the two holes, so the module stands vertically, held by the PCB tray or a bracket, and is
    soldered from below.
  - Heatsinks: 7 × 7 mm on the XPM chip and 10 × 10 mm on the inductor.
- **On IO:** two `TestPoint_THTPad_2.0x2.0mm_Drill1.0mm` pads per port, 8.7 mm apart.
  - The pair is centred on the module plane x (USBC_X0 + n × 17.3), VIN on the +x side, the side his "+" pin
    ends up on.
  - Each pair sits about 41–42 mm in from the rear board edge, under the module's far end (the module is 43.8 mm
    long, from z −147).
  - The module's lower edge is 3.9 mm above the IO top copper (CAD: module centred at TOP_Y = 64, PCB top 50.1),
    so the legs bridge that gap.
  - Under the modules only low parts (≤ 3 mm) can go: eFuses, small passives. No electrolytics.
- A bracket strip (sheet metal or printed) along the module row, screwed to the IO M3 holes, holds the modules
  upright. Without it, the two soldered legs carry the plug insertion force. This is a CAD item.
- **Port 5 (PD30 card)** has the same outline and the same two-pin attachment (section 6), so all four USB-C positions
  on IO are identical mechanically.

Rear port positions used (CAD `ups_cad_2u_chassis.py`), in board coordinates u = x + 105 (board x −105..86):

| Port | X (world) | u on IO | What stands there |
|---|---|---|---|
| USB-C 1 (140 W) | −91.6 | 13.4 | **not on IO**: the PD140 board's USB-C (see risks) |
| USB-C 2 / 3 / 4 | −74.3 / −57.0 / −39.7 | 30.7 / 48.0 / 65.3 | XPM52C |
| USB-C 5 (30 W) | −22.4 | 82.6 | PD30 card |
| USB-A stacks 1 / 2 / 3, upper ports 1 / 2 / 3 | 6.5 / 23.0 / 39.5 (proposed; y ≈ 62.0) | 111.5 / 128 / 144.5 | J4 / J5 / J6 |
| USB-A lower ports 4 / 5 (stacks 1 / 2) | 6.5 / 23.0 (y ≈ 53.6) | 111.5 / 128 | J4 / J5 |

## 5. BOM highlights (JLC/LCSC, offline database 2026-11)

| Function | Part | LCSC | Stock | Note |
|---|---|---|---|---|
| Port-1 hot-swap | LM5069MM-2/NOPB | C111822 | 6421 | auto-retry version |
| Port-1 FET, buck LS FET | CSD18532Q5B | C882766 | 1858 | 60 V 2.5 mΩ (×2) |
| Buck HS FET | CSD18534Q5A | C115943 | 13328 | 60 V |
| Port-1 meter | INA228AIDGSR | C32710522 (Q1) | **0** | kit part, global-sourced |
| eFuse ×4 | TPS16630PWPR | C1849461 | 977 | HTSSOP-20 |
| 5 V controller | LM5148RGYR | C7470701 | 1675 | |
| 5 V inductor | TMPC1265HP-2R2MG-D | C357271 | 504 | 2.2 µH 22 A |
| Shunts | LR2512-22R005F4 / LR2512-22R003F4 | C108931 / C154669 | 26509 / 3831 | 5 mΩ / 3 mΩ 2 W |
| USB-A switch ×5 | TPS2557DRBR | C130056 | 1720 | replaces TPS2553 |
| DCP ×5 | TPS2514AQDBVRQ1 | C2155940 | 781 | (TPS2514ADBVR C157567, 167) |
| Expander ×2 | TCA9535PWR | C130204 | 8437 | kit |
| ADC | ADC128D818CIMTX | C139062 | 2581 | ADS7138 has no JLC stock |
| Logic buck | LMR16006XDDCR | C87080 | 51912 | kit |
| TVS | SMCJ33A ×2 / SMBJ33A | C438109 / C19077586 | 26914 / 78702 | |
| Bulk | RVT1V471M1010 470 µF/35 V ×2 | C3350 | 96529 | |
| Port caps | EEFCX0J151XR 150 µF/6.3 V ×5 | C542158 | 7171 | |
| USB-A ×5 (3 stacks) | Lian Xin XDUF-0426-081 | C18202150 | 4123 | listed 3 A, drawing says 1.5 A/contact (risks) |
| M4 terminals ×2 | XFCN T44007 | C481455 | — | as on PWR |
| PD140 conn. | Molex 43045-0412 | C277721 | 10072 | |
| CTRL conn. | CJT A1257WV-S-8P | C225124 | — | kit |
| NTC ×2 | SDNT1608X103F3950FTF | C279936 | 126235 | |
| PD30 card | IP6520T_30W_PPS | C20606461 | 4498 | + TMPC1265HP-220 C305224, TYPE-C-31-M-12 C165948 |
| XPM52C ×3 | 65 W module (AliExpress, "DC to 65W fast charging USB-C board") | — | — | as in his BOM |

The passives are picked automatically (JLC basic first) and cached in `passives.json`.

**Deviations from the brief, and why:**

- **TPS2553 → TPS2557:** 2.4 A per port is beyond the TPS2553 (1.5 A max).
- **ADS7138 → ADC128D818:** the ADS7138 has no JLC stock. The ADC128D818 is TI, 8 channels, 12 bit, I²C, with an
  internal reference, and is in stock.
- **INA228 added** on the port-1 shunt: the LM5069 has no current-monitor output.
- **Single LMR16006 to 3.3 V** instead of LMR16006 → TPS563201, since IO needs no 12 V.

## 6. Port 5: the 30 W choice (PD30 card)

Picked: **Injoinic IP6520T_30W_PPS** (C20606461, 4498 in stock, ≈ $0.45). It is a single-chip buck + PD source.

**Why this part:**

- **Rating:**
  - 7.3–32 V input; VIN and SW absolute maximum 40 V; on-chip input OVP at 32.5 V.
  - Synchronous buck with internal FETs at 115 kHz; 93.7 % at 24 V → 5 V/3 A.
  - PD 3.0 with PPS: 5 V/3 A, 9 V/3 A, 12 V/2.5 A, PPS 3.3–11 V/3 A. Also QC2/3/3+, FCP, AFC and BC1.2/Apple.
- **Few parts:**
  - The whole port is 9 parts plus the connector (datasheet fig. 1 and §13 BOM):
    - Cin 100 µF/35 V + 100 nF
    - BST 2.2 µF
    - Snubber 2 Ω + 1 nF
    - L 22 µH (≥ 4.5 A; we use TMPC1265HP-220, 9 A sat, 32.5 mΩ, where the datasheet suggests < 12 mΩ)
    - Cout 100 µF + 100 nF
  - The datasheet's 4 A input fuse F1 is replaced by the TPS16630 (2.0 A) on IO.
- **Against the alternatives:**
  - **TI parts:** a TPS25750/TPS26750 PD controller plus a TPS55288 buck-boost would be ≈ 30 parts and need a
    firmware configuration blob. That is too much for a 30 W phone port.
  - **SW3518 / SW3516 (Ismartware):** not in the JLC database.
  - **IP6538:** a charger IC (battery CC/CV), not a port source.
  - **A bought-in 30 W module:** no documented outline.

**Why a carrier card and not on IO itself:** the CAD puts every USB-C at TOP_Y = 64 mm, which is 13.9 mm above the
IO copper. The 65 W ports reach that height because the XPM52C modules stand vertically. The PD30 card copies the
XPM52C outline: 43.8 × 20 mm, USB-C centred on the 20 mm end, VIN/GND pins at the far end 8.7 mm apart. Port 5 then
uses the same pads, bracket and panel cut-out, and the card can be swapped for a fourth XPM52C if 65 W is wanted
there.

**Thermal:** the IP6520T has θJA 40 °C/W. At 30 W the total loss is ≈ 2.6 W, about 1.3 W of it in the IC, so the
junction is ≈ +50 °C over local air. The EPAD needs a thermal-via array to a GND pour on both sides of the card.

## 7. Board size and placement notes

- **191 × 49 mm** (CAD IO_XZ x −105..86, z −147..−98). The 210 mm in INTERCONNECT.md is superseded: CTRL now stands
  at the right end. 4 layers, 2 oz outer.
- **M3 holes** 4 mm from the corners (`_corner_holes`), tied to GND.
  - The hole at u = 4 sits near the port-1 slot (u 13.4): keep the PD140 USB-C clear.
  - The hole at u = 187 sits next to CTRL.
- **Rear edge (z −147):** module pads and modules (u 30–90), USB-A stacks (u 104–152), right-angle at the edge.
- **USB-C zone (u 20–92):** the four TPS16630s sit under or just in front of each module's far end, next to the pads.
  - IMON traces go to the ADC; keep them away from the buck switch node.
  - NTC_PORTS goes between modules 3 and 4.
- **J1/J2 (M4)** go at the front edge (z −98), towards PWR, roughly u 95–105, between the USB-C and USB-A zones.
  - The SMCJ33As and 470 µF caps sit next to them.
  - J2 (Micro-Fit to PD140) also goes on the front edge, near the LM5069, around u 15–25: the PD140 board is in front
    of the left part of IO.
- **5 V buck (u 150–187):** the HS/LS FETs, the 2.2 µH inductor (13.5 × 12.5 × 6.5 mm) and 4 × 4.7 µF in a tight loop.
  - NTC_BUCK goes between the FETs and the inductor.
  - The 3 mΩ shunt needs Kelvin sense to ISNS+ / VOUT.
  - +5V_USB feeds the five TPS2557s along a 4 mm pour.
- **J1 (GH8 to CTRL)** at the right end (u ≈ 180), nearest CTRL.
- **Logic** (expanders, ADC, INA228, LMR16006) in the middle front, u 95–150, away from the buck.
- Kelvin sense for the LM5069 / INA228 shunt.
  - LM5069 VIN and SENSE: short, directly at the shunt pads.
  - INA228 IN+ and IN−: the same.

## 8. Open questions and risks

1. **USB-A stack heights (CAD change needed).** IO now uses three dual-stacked receptacles (Lian Xin
   XDUF-0426-081) at world x **6.5 / 23.0 / 39.5**. That is a 16.5 mm pitch, because the stacks are 15.2 mm wide;
   the CAD's 8 / 23 / 38 is too tight.
   - Port pitch is 8.40 mm (dimensioned on the drawing).
   - Scaled from the drawing (no dimension given, ±0.3 mm): the lower port is centred **3.5 mm** above the IO top
     copper and the upper port **11.9 mm** above it. In world y (PCB top at 50.1) that is **≈ 53.6** and
     **≈ 62.0**.
   - The front face sits at the board's rear edge (0.3 mm inside it).
   - Panel: three upper cut-outs (USB-A 1–3) and two lower ones (USB-A 4 and 5, at x 6.5 and 23.0). The lower port
     of stack 3 is not wired and gets no cut-out.
   - **The lead needs to move the cut-outs** (`USBA_COLS` and the TOP_Y ± 8 rows in `ups_cad_2u_chassis.py`).
     Confirm the heights on a sample before the panel is cut.
2. **USB-A contact rating:** I could not find a dual-stacked USB-A with a verified ≥ 2.4 A contact rating that is
   both stocked at JLC and has a drawing I could reach.
   - The chosen XDUF-0426-081 is listed as 3 A by LCSC, but its own drawing says 1.5 A per contact. The
     XDUF-0421-10 drawing says 1.0 A.
   - Amphenol 72309-8034BLF (C598968, 1609 in stock) is reported as a 2.1–2.9 A "high current" dual port. I could
     not get its drawing (blocked) to confirm that it is stacked or to draw its footprint. It is the first candidate
     to swap in.
   - USB 2.0 Type-A contacts are commonly rated 1.5 A, so 2.4 A ports run above that rating, as most 2.4 A
     chargers do.
   - The firmware can derate the USB-A ports to 2.0 A if the rating is a concern.
3. **Port 1 (140 W) slot at x −91.6:** the CAD and INTERCONNECT put the PD140 board in the middle bay (−25..40,
   −22..30), but its USB-C must sit in the rear panel at x −91.6, behind IO's left end.
   - This needs a short USB-C panel extension, or the PD140 board (or a USB-C riser) has to stand at that slot,
     which reaches onto IO's left 20 mm.
   - IO keeps u 0–22 free of tall parts for this.
4. **INA228 has no JLC stock** (kit part): global-source it, or drop it (port-1 power is then only known from PWR's
   total meter).
5. **TPS16630 stock (977) and TPS2514A stock (781):** fine for prototypes, so order early.
6. **XPM52C behaviour** during the backup switch-over dip: test Q1 in README §8 before the PCB.
   - The eFuse UVLO (17.9 V) will drop the 65 W ports if the bus sags below that.
   - The firmware must re-enable them; the FLT latch does not trigger on UVLO.
7. **XPM52C pad position and side** are inferred from his IPC netlist and assembly photos. Confirm with a real module:
   + / − side and leg length for the 3.9 mm stand-off. Then fix the pad x-offsets in layout.
8. **LM5148 loop:** RS = 3 mΩ and the switched port capacitance differ from TI design 3, so measure the loop on the
   first build.
9. **IP6520T** datasheet is Chinese-only (V1.00, 2022). The ESOP-8 EPAD size is not given, so the footprint uses the
   standard 2.41 × 3.1 mm EP. Check it against the package drawing (§14) before the PD30 layout.
10. **Thermal:** ≈ 22 W in the rear strip (modules + buck), cooled by the top fans. Bench-check at full load with the
    lid on, then set the derating thresholds in firmware.
11. **M4 terminals:** now the XFCN T44007 (60 A) PCB terminal, the same part and footprint as PWR (copied into
    `io.pretty`).

## 9. Layout

Sources: `io_layout.py` (placement, pours, net classes) and `pcbgen_local.py` (copied from PWR's, plus one change:
each power-pour spec is one zone, the union of its rectangles). Custom footprints live in `io.pretty`, with a
project `fp-lib-table`:

- `XFCN_T44007_M4`, copied from PWR.
- `USB_A_Stacked_LianXin_XDUF-0426-081`, hand-written from the maker drawing.

Run: `/usr/bin/python3 UPS/PCB/io/pcbgen_local.py UPS/PCB/io/io_layout.py` (or `pd30/pd30_layout.py`).
`pcbgen_local.py` only patches `pcbgen.Builder`, then runs the shared `pcbgen.main`:
- footprints from `io.pretty`;
- `ZONES_AFTER` specs become the union of their rectangles, with stitching vias (`STITCH`) placed first;
- after the final fill, stitching vias that ended up in no copper of their net are removed;
- `PREROUTE` / `PREVIAS` add locked hand-drawn tracks and vias;
- `GND_SOLID` makes the outer GND pours connect pads solid.

`postfix.py` re-applies the last two steps to a routed board without re-routing.

**DRC (errors, with schematic parity), as of the last run:**
- **IO:** 0 violations, 0 unconnected pads.
- **PD30:** 0 violations, 0 unconnected pads.

With `--severity-all`, only the warnings common to the shared flow remain:
- footprint library-name and "/"-net-name parity notes;
- silkscreen overlaps;
- 0.6 mm reference text;
- 9 `via_dangling` on IO: stitching vias that touch their pour on one layer only.

### Board and stack-up

- **IO: 191 × 49 mm, 4 layers.**
  - F.Cu: parts, GND pour, +24V_IN / +5V_USB / port pours.
  - In1: solid GND plane.
  - In2: signal layer during routing; tools/pcbgen keeps every non-GND class off In1. Afterwards In2 gets the
    +24V_IN band (y 23.5–30 along the USB-C zone, plus the J1 and buck-input areas) and the +5V_USB plane
    (x 105–182, y 31–46, plus a strip next to J7).
    - With these planes present during routing, Freerouting stalled at 92 unrouted nets, so they are poured
      afterwards.
    - The router connects every pad with 0.2 mm tracks: the finest pins on these nets are 0.5 mm-pitch
      VQFN/VSSOP. The pours and stitching vias carry the current. VBUS_A1..A5 are routed 0.6 mm wide.
  - B.Cu: second +24V_IN band, +5V_USB band under the TPS2557s, GND pour.
  - Ordered as 2 oz outer and 1 oz inner (JLC 4-layer option).
- Board coordinates: x = world x + 105, y = world z + 147 (y = 0 is the rear edge).
- M3 holes at the four corners, 4 mm in (boards_2u `_corner_holes`).
- Keepout x 0–22 for the 140 W USB-C extension. Nothing is placed there except the two M3 holes.

### Placement

| Block | Where (board mm) | Notes |
|---|---|---|
| USB-C 2..5 module pads | x 30.7 / 48.0 / 65.3 / 82.6 ± 4.35, y 42 | VIN on +x, GND on −x, 2.0 mm square, 1.0 mm drill |
| TPS16630 ×4 | x cx + 1.5, y 33.5, rot 270 | IN pins on the top edge (in the +24 V band), OUT pins on the bottom edge into the per-port pour to the VIN pad |
| Module PCB strips | x cx ± 1.3, y 0–31 | keepout: nothing under the module PCB edge (3.9 mm above the board) |
| USB-A stacks J4/J5/J6 | x 111.5 / 128 / 144.5, front face 0.3 mm inside the rear edge | world x 6.5 / 23 / 39.5 |
| 150 µF polymer ×5 (top) + TPS2557 ×5 (bottom) | y 21.5 under each port | the TPS2557 IN pins sit in the B.Cu +5 V band |
| J1 (+24 V M4) · J3 (Micro-Fit PD140) · J2 (GND M4) | front edge x 99 / 108.5 / 123.5 | harness side, towards PWR and PD140 |
| Port-1 feed | shunt (108.5, 30), FET (114.5, 31), LM5069 + INA228 + clamp underneath | Kelvin to the shunt pads |
| 2 × SMCJ33A, 2 × 470 µF | (99, 27), (124.5, 29), (136, 29.8 / 41.5) | |
| 5 V buck | input caps y 4 (x 155–170), HS / LS FETs (156.5 / 163.5, 11), L (163, 24.5), shunt (172.5, 33.5), out caps y 42.5, LM5148 (176.5, 11) | SW pads face the inductor; inductor → shunt is a B_ISNS pour. The LM5148 right pin column fans out through pre-routed VOUT/VCCX/ISNS+ stubs and vias, in a placement keep-out |
| J7 (CTRL harness) | (182.5, 26), rot 90, right end | CTRL stands just beyond the board end |
| Logic (expanders, ADC, LMR16006) | auto-placed under modules 4/5, low parts only | |

### High-current copper (IPC-2152; 2 oz outer = 70 µm, 1 oz inner = 35 µm)

Filled copper per pour (KiCad zone fill after routing; tracks and clearances already removed):

| Net | F.Cu | In2.Cu | B.Cu | Current | Narrowest section (estimate) | Density |
|---|---|---|---|---|---|---|
| +24V_IN | 331 mm² | 628 mm² | 160 mm² | 19 A at J1, ≤ 10 A per band half | ≈ 5 mm F + 5 mm In2 + 3 mm B → 0.35 + 0.18 + 0.21 = 0.74 mm² | ≈ 14 A/mm² (10 A) |
| +5V_USB | 104 mm² | 1144 mm² | 340 mm² | 12 A | In2 ≈ 12 mm + B 4 mm → 0.42 + 0.28 = 0.70 mm² | ≈ 17 A/mm² |
| +24V_PD140 | 138 mm² | — | — | 6.3 A | F ≈ 8 mm → 0.56 mm² | ≈ 11 A/mm² |
| C1_SNS (shunt → FET) | pour 9 × 2.8 mm | — | — | 6.3 A | F 2.8 mm → 0.20 mm² over 5 mm | ≈ 32 A/mm² (short, next to the 2 W shunt) |
| +24V_C2..C5 | ≈ 50 mm² each | — | — | 3.2 A | F ≈ 5 mm → 0.35 mm² | ≈ 9 A/mm² |
| B_SW / B_ISNS | 69 / 56 mm² | — | — | 12 A (+ ripple) | F ≈ 4 mm → 0.28 mm² over ≈ 6 mm | ≈ 43 A/mm² peak over ≈ 6 mm |
| VBUS_Ax | 0.6 mm tracks | | | 2.4 A | 0.6 mm × 70 µm = 0.042 mm² | ≈ 57 A/mm², ≈ 15 °C over ≈ 10 mm |

The bands and planes run at or below ≈ 20 A/mm²: IPC-2152 puts about a 10 °C rise there for wide 2 oz pours.

The short sections are well above that, but each is under 6 mm long and sits next to parts that are heat sinks:
- the buck switch node and inductor → shunt;
- the shunt → FET link.

**Check these on the first board with a thermal camera at 12 A and 6.3 A.**
- If the VBUS tracks run hot, add small per-port B.Cu pours in a second layout pass.

**Stitching vias** (0.8/0.4 mm, from `STITCH`, kept 0.35 mm from other-net copper) tie the F/In2/B layers of each
pour together. The pipeline then removes those that ended up outside any pour where routed tracks cut it.
- Placed: 72. Removed: 21. Kept: 51.
- With the router's own vias, the boards carry 33 vias on +24V_IN, 27 on +5V_USB and 10 on +24V_PD140.

Power pours connect pads solid, and so do the outer GND pours (`GND_SOLID`, reflow assembly), so no pad can
have starved thermal spokes. Island removal is on for every pour.

**Layout changes this forced (all in the schematic and DESIGN.md):**
- **LM5148 PFM/SYNC to GND (forced PWM):** the diode-emulation strap to VDDA could not be routed out of the pin
  column.
- **INA228 Vbus on the input bus** (§3.1).
- **USB-A as three dual stacks** (§8 item 1).
- **M4 terminals:** XFCN T44007, as on PWR.

### PD30 card layout (`pd30/pd30_layout.py`)

- **43.8 × 20 mm, 4 layers.**
- Along the card: USB-C at x 0 (flush with the edge, centred on the 20 mm height), 100 µF output polymer, 22 µH
  inductor, 100 µF input electrolytic.
- VIN and GND pads at the far corners: (41.3, 2.5) and (41.3, 17.5).
- The IP6520T sits on the back, under the inductor. Its EPAD thermal vias go to the In1 GND plane. Only low parts go
  on the back, since 6.8 mm is free behind the card.
- In2 after routing: VIN pour (x 24–43) and VBUS pour (x 0.5–22).
- Locked pre-routes (`PREROUTE`) tie the USB-C pads that Freerouting could not join across the 0.5 mm pitch:
  - D+ (A6–B6) around the left pad ends;
  - D− (B7–A7) around the right pad ends;
  - VBUS A9/B4 to the output cap.
- **DRC: 0 violations, 0 unconnected pads.**
- Renders: `pd30/pd30-top.png`, `pd30/pd30-iso.png`.
