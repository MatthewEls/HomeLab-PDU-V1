# BANK: battery bank board, v0.1 (schematic)

One board design serves the internal battery of both 2U units (bank 0) and every daisy-chained expansion
bank (`UPS/INTERCONNECT.md` H15–H18, H20, H22; `UPS/README.md` §0C).

| | |
|---|---|
| Pack | 6S LiFePO4 32700: 6S2P (10"), 6S5P (19"). 17.4 V (2.9 V/cell) to 21.6–21.9 V (3.60–3.65 V/cell) |
| Peak current | 32 A design value; PWR reports 20.9 A bus-side (503 W), up to about 30 A battery-side at 17.4 V on the 19" (BQ25822 reverse cap 36 A); about 21 A on the 10" |
| Board | 54 × 100 mm, 4 layers, 2 oz outer. M3 holes 4 mm from the corners |
| Source | `bank_design.py` (netlist) + `bank_symbols.py` (writes `bank.kicad_sym`: BQ76942 PFB, TPS16630 PWP) |
| Outputs | `bank.kicad_sch`, `bank.kicad_pro`, `bank.pdf`, `erc.rpt` |
| **ERC** | **0 errors, 0 warnings** (`kicad-cli sch erc --severity-all`) |

Every symbol pin number was checked against its footprint's pads (script in the session log; all 41
symbol/footprint pairs match).

---

## 1. Block diagram

```
PACK+ ─J1─ F1 40 A ─ BAT_F ─┬─ Q2‖Q3 DSG FETs (BQ) ── DSG_P ── Q5‖Q6 ideal diode (U2 LM5050-1) ──┬── BUS_P ─J3─ BUS+
                            │                                                                     │
                            └─ Q4 CHG FET (BQ) ── CHG_B ── U5 TPS16630 (5 A) ── CHG_A ── Q9 (U4 LM5050-1) ┘
PACK− ─J2─ VSS ──── R1 1 mΩ shunt (Kelvin NT1/NT2 → BQ SRP/SRN) ──── GND ─J4─ BUS−

BAT_F ─ F2 0.5 A PTC ─ U6 LMR16006 12 V (fans) ─ U7 TPS563201 3.3 V (MCU, CAN, comparator)
U1 BQ76942 ─I²C─ U8 ESP32-S3-MINI-1U ─ U9 SN65HVD230 ─ CAN IN / CAN OUT (switched 120 Ω split termination)
```

* **BMS (U1 BQ76942):** 6S monitor and protector in the **parallel FET configuration** (SLUSE14B §11.4).
  The discharge FETs Q2/Q3 sit in the discharge path and the charge FET Q4 sits in the separate charge path.
  High-side switching keeps the negative common for every bank, CAN and the PWR board.
* **Discharge to BAT BUS:** DSG FETs, then an ideal diode (U2 + Q5/Q6). A bank can feed the bus but can
  never be fed back through this path, so banks never feed each other directly. The fullest bank supplies first.
* **Charge from BAT BUS:** Q9 (ideal diode U4, blocks reverse current), then the U5 TPS16630 eFuse (5.0 A
  limit, UVLO 15 V, OVP 22.6 V), then the BQ CHG FET Q4. The MCU enables it with CHG_EN, which drives both
  U5 SHDN and the BQ CFETOFF pin. It is off by default.
* **Discharge enable interlock (hardware):** the DSG FETs may only turn on while the bus is close to the
  pack. Comparator U3 drives the BQ **DFETOFF** pin (net DSG_ALLOW, high = allowed). It releases only when
  `max(BUS, DSG_P) > 0.964 × BAT` (0.62–0.77 V window), and only while the MCU asserts DSG_EN.
  * Once the DSG FETs are on, DSG_P equals BAT, so the interlock stays released: it gates only the off→on edge.
  * When the BQ trips (SCD/OCD/UV), a 100 k bleed discharges DSG_P. Re-enabling then needs the window again.
  * §4.4 explains why the interlock must not act continuously.
* **Black-start pre-charge:** Q8 (P-FET), 2 × 200 Ω and D11 (B340A) can raise a dead bus at 0.2 A
  when there is no mains (PWR's pre-charge needs the 24 V bus). The MCU times it to ≤ 1 s.
* **MCU (U8):** ESP32-S3-MINI-1U-N4R2, the same as SPDU (u.FL antenna, steel case).
  * Reads the BQ76942 over I²C (ALERT interrupt, RST_SHUT line).
  * Reports over CAN (SN65HVD230) and drives 4 fans, 3 front LEDs, the chain token and the termination.
* **Own supply:** BAT_F → PTC → LMR16006 (12 V) → TPS563201 (3.3 V). The LMR16006 EN is the OR of
  BQ REG1 (3.3 V while the BQ76942 is awake) and CAN_WAKE.
  * When the BQ76942 enters SHUTDOWN (deep-discharge cell voltage, or commanded), the whole board turns
    off, so a sleeping bank does not drain its cells.
  * CAN_WAKE also powers the board for the very first boot, before the BQ76942 OTP is programmed.

## 2. Connector pin-outs

| Ref | Function | Part | Pins |
|---|---|---|---|
| J1 / J2 / J3 / J4 | PACK+ / PACK− / BUS+ / BUS− | M4 PCB terminal XFCN T44007, 60 A (C481455) | ring lugs, 10 AWG (19") / 12 AWG (10") |
| J5 | Cell taps | JST-XH 7 B7B-XH-A (C144398) | 1 B− (TAP0), 2 TAP1, 3 TAP2, 4 TAP3, 5 TAP4, 6 TAP5, 7 B+ (TAP6) |
| J6 / J7 | Pack NTC 1 / 2 (BQ TS1 / TS3) | JST-PH 2 (C131337) | 1 NTC, 2 VSS |
| J9 | Pack NTC 3 / compartment air (MCU ADC IO2) | JST-PH 2 | 1 NTC, 2 GND |
| J10 | CAN IN, mates CTRL J5 or the previous bank's OUT | GH 6 (C225122) | 1 CANH, 2 CANL, 3 GND, 4 CHAIN_IN, 5 CAN_WAKE, 6 GND |
| J11 | CAN OUT, to the GX12 BUS OUT via H18 | GH 6 | 1 CANH, 2 CANL, 3 GND, 4 CHAIN_OUT, 5 CAN_WAKE, 6 **OUT_SENSE** |
| J12 | Front panel (expansion bank only) | GH 6 | 1 LED1, 2 LED2, 3 LED3 (anode drive, 330 Ω on board), 4 GND, 5 BTN (switch to GND), 6 GND |
| J13–J16 | Fans 1–4, NF-A4x20 PWM | 4-pin fan header (C240840) | 1 GND, 2 +12 V, 3 TACH, 4 PWM |
| J8 | Debug (DNP, 1.27 mm 1×8) | — | 1 +3V3, 2 TXD0, 3 RXD0, 4 EN, 5 BOOT, 6 USB D+, 7 USB D−, 8 GND |

**OUT_SENSE (termination auto-detect).** The pin-out matches CTRL J5, where pin 6 is GND.
* On J11 (OUT), pin 6 is not grounded. It is pulled up to 3.3 V (10 k, 100 Ω series) and read by IO16.
* The next unit's IN connector grounds pin 6. H18 must carry pin 6 through the GX12 to the next bank.
* So, if OUT_SENSE reads high, nothing is connected: this bank is last in the chain and the firmware sets TERM_EN.

**CAN termination.** 2 × 60.4 Ω + 4.7 nF split termination (as CTRL), switched by two 2N7002K (Q10/Q11)
between each resistor and the split node.
* Gates: TERM_EN → Q12 → Q13 → TERM_G, pulled to +12 V, so Vgs ≈ 9.5 V with the split node at about 2.5 V.
  R_DS(on) ≈ 0.9 Ω adds about 2 Ω: about 123 Ω in total.
* The body diodes both point *out* of the split node, so there is no DC path CANH↔CANL when off.
* An unpowered (sleeping) bank leaves its termination off and high-impedance. An analog switch would
  clamp the bus through its ESD diodes into a dead 3.3 V rail.

**Chain and wake.**
* CHAIN_IN (J10-4) → 100 Ω → IO14 (100 k pull-down). IO15 → 100 Ω → CHAIN_OUT (J11-4).
* CAN_WAKE is a shared line, passed IN → OUT. Each bank taps it through 100 Ω (WAKE_IN, 100 k pull-down).
  WAKE_IN does two things:
  * drives Q14, which pulls BQ TS2 low through 10 k (wake from SHUTDOWN, SLUSE14B §13.5);
  * through D12 (BAT54C), enables the 12 V regulator directly.

## 3. Calculations

### 3.1 Protection FETs, ideal diode, thermal at 32 A

FET: **Infineon BSC010N04LS** (40 V, R_DS(on) ≤ 1.0 mΩ at V_GS = 10 V, TDSON-8, C501508). One part for all six
power FETs. The BQ drives 11 V of overdrive (charge-pump setting) and the LM5050 drives 12 V (gate clamp).
Hot R_DS(on) at T_J ≈ 100 °C ≈ 1.45 mΩ (Infineon normalised curve, about ×1.45).

| Element | Configuration | Loss at 32 A (19") | Loss at 21 A (10") |
|---|---|---|---|
| DSG FETs Q2‖Q3 | 16 A each × 1.45 mΩ | 2 × 0.37 W = **0.74 W** | 0.32 W |
| Ideal diode Q5‖Q6 | LM5050 regulates V_SD to ≥ 22 mV (SNVS629F §7.3.1); 16 A × 1.45 mΩ = 23 mV, so the FETs are fully on | **0.74 W** | 0.46 W (22 mV × 21 A) |
| Shunt R1 1 mΩ 3 W | I²R | **1.02 W** (34 % of rating) | 0.44 W |
| Fuse F1 0456040 | cold resistance ≈ 1.1 mΩ *(est.; check the Littelfuse 456 table)* | ≈ 1.1 W | 0.5 W |
| Copper, 2 oz | ≈ 0.3 mΩ for the 100 mm path *(est.)* | ≈ 0.3 W | 0.13 W |
| **Total** | | **≈ 3.9 W** | ≈ 1.9 W |

* **Thermal.** BSC010N04LS R_thJA ≈ 50 K/W on 6 cm² of copper (Infineon datasheet condition; verify).
  * At 0.37 W per FET: ΔT ≈ 19 K alone. Paired FETs share copper, so allow about 30 K.
  * With the bottom fans running and a 45 °C compartment, T_J stays below 80 °C.
  * One FET per stage would be 32² × 1.45 mΩ = 1.5 W per FET (ΔT ≈ 75 K). That is too hot, so both
    stages use two FETs on both sizes (one board).
* **Ideal-diode MOSFET guideline** (SNVS629F §8.1.1: 22 mV ≤ I·R_DS(on) ≤ 100 mV at the nominal current):
  * At 16 A per FET: 23 mV, inside the range.
  * At light load the LM5050 lowers the gate so the drop stays at 22 mV, which is also what keeps
    reverse current near zero between banks.
* **Gate charge.** Two BSC010N04LS have C_iss ≈ 2 × 9.5 nF.
  * BQ: with CP1 = 470 nF (§16.2), CP1 dips by about 11 V × 19 nF / 489 nF ≈ 0.4 V at turn-on. Acceptable.
  * LM5050: turn-on at 32 µA takes Q_g/I = 2 × 95 nC / 32 µA ≈ 6 ms (body diode carries the current meanwhile).
* **Turn-off.** DSG gate: 1 kΩ in series (SLUSE14B §16.5 "moderate speed" example), 10 MΩ gate-source,
  16 V zener gate-source (Fig. 16-4 D5/R23). The 1 kΩ limits the inductive spike when the DSG FETs open
  under a short. D1, an SMBJ24A on BAT_F, absorbs the top-of-stack spike.
* **Charge path at 5 A:**
  * TPS16630: R_ON 30.4 mΩ typical, 53 mΩ maximum → 0.76–1.3 W.
    R_θJA = 32.2 °C/W (SLVSET9G §6.4) → ΔT = 25–43 K. Fine.
  * Q4 and Q9: 25 W·mΩ each, negligible.
  * U4 holds 22 mV × 5 A = 0.11 W.

### 3.2 BQ76942 support circuit (SLUSE14B §16.2, Fig. 16-3/16-4)

| Item | Value | Source |
|---|---|---|
| Cell inputs | 20 Ω series + 220 nF differential (VC0: 220 nF to VSS) | §7 R_C 20–100 Ω, C_C 0.1–1 µF; Fig. 16-3 values |
| 6S mapping | Cells on VC1–VC0 … VC5–VC4 and VC10–VC5. VC6–VC9 shorted to VC5 | Table 16-3: cells 1, 2 and 10 must be real cells; unused pins shorted to an adjacent VC pin |
| J5 pin 1 (B−) | goes only to VC0 through 20 Ω, not to VSS on the board | Kelvin sense; otherwise up to ~0.8 A of pack return would flow in the 26 AWG balance lead |
| BAT | 1N4148W + 100 Ω + 1 µF + 100 pF, from the fused stack BAT_F | §16.2 bullet 3 (keeps BAT up during a pack short) |
| CP1 | 470 nF, CP1 to BAT | §16.2 ("recommended 470 nF") |
| REGIN pre-regulator | MMBT5551 (160 V), collector from BAT_F via its own 1N4148W + 150 Ω + 1 µF; 22 nF on REGIN; 10 MΩ BREG–VSS | §16.2.2; §7.11 C_EXT 15–27 nF; separate diode from BAT (§16.2 bullet 4) |
| REG1 | 1 µF, 3.3 V, used only as the "BQ awake" enable for U6 (load < 100 µA) | §7.12 C_EXT = 1 µF |
| REG18 | 2.2 µF | §7.10, 1.8–22 µF |
| SRP/SRN | 100 Ω each + 100 nF + 100 pF differential, from net-ties NT1/NT2 at the shunt pads | §16.2 bullet 8 |
| PACK / LD | 2 × 5.1 kΩ each. PACK → BUS_P (the BQ also reports the bus voltage); LD → DSG_P (the DSG FETs' source, which the DSG driver needs as its reference, §16.5) | Fig. 16-4 R33–R36 |
| Thermistors | TS1 = pack NTC 1, TS3 = pack NTC 2 (1 nF each; τ = 18 k × 1 nF = 18 µs < 5 % of 3 ms), DCHG = board NTC TH1 at the FETs | §16.2 bullet 9 |
| TS2 | 10 kΩ to TS2_EXT: front button to GND, or Q14 (CAN_WAKE) | §13.5 (TS2 pulled low wakes from SHUTDOWN); Fig. 16-3 R18 |
| Unused | PCHG, PDSG, FUSE, HDQ, DDSG, REG2 and the NC pins left open | Table 16-3 |
| I²C | 4.7 kΩ pull-ups to the MCU's 3.3 V (SDA/SCL abs. max VSS + 6 V) | §6.1 |

**Shunt R1 = 1 mΩ** (CRE2512-FZ-R001E-3, 3 W, 50 ppm).
* SCD at 80 mV = 80 A, well inside the SRP–SRN range (§16.2.2 asks ≤ 500 mV at short-circuit current).
* 32 A gives 32 mV for the coulomb counter.
* Polarity: SRP sits on the cell side (VSS), so charge current reads positive (Table 6-1, SRP description).

### 3.3 Discharge-enable comparator (U3 LMV331)

* CMP_P = (max(BUS, DSG_P) − V_F) × 100 k / 1.5 M (D8, BAT54C).
* CMP_N = (BAT − V_F) × 100 k / 1.57 M (D9, both diodes in parallel so V_F tracks; mismatch ≈ 26 mV·ln2 = 18 mV).
* Ratio: 1.5 / 1.57 = **0.9554**.
* Hysteresis: 10 MΩ from DSG_ALLOW to CMP_P, against a source of 1.4 M ∥ 100 k = 93.3 k.
  * While the output is low, CMP_P is scaled by 10 M / (10 M + 93 k) = 0.9908. Release point = 0.9554 / 0.9908 = **0.964 × BAT**:
    0.62 V below the pack at 17.4 V, 0.77 V at 21.6 V (the brief asks for about 1 V).
  * Once released, the output adds (3.0 − 1.3) V × 0.0092 ≈ 16 mV at CMP_P, which is 0.24 V at the bus.
* Errors:
  * LMV331 offset 7 mV max → ×15 = 0.1 V.
  * Bias currents mostly cancel (equal 93 k sources). Offset current ≤ 50 nA × 93 k → 70 mV at the bus.
* Filter: 10 nF on each input, τ ≈ 0.9 ms.
* The 1.5 MΩ dividers draw 14 µA from the pack while the bank sleeps (§3.6).

**DSG_ALLOW timing.** DSG_EN (IO18) charges DSG_ALLOW through 100 kΩ into 4.7 µF (1 MΩ to GND).
* Release: Thevenin source 3.0 V / 91 k → reaches about 1.5 V after ≈ 0.3 s.
* During an MCU reset the GPIO goes high-Z and the node decays through 1 M ∥ 10 M: about 2 s to 1.5 V.
  The DSG FETs therefore stay on through an ESP32 reboot (about 0.3–0.5 s). Exceptions:
  * The GPIO's reset-state pull-down shortens this to about 0.5 s (risk R7).
  * When the window fails, the comparator pulls the node low at once.

**Inrush when the DSG FETs turn on** (bus within 0.77 V):
* Bus loop: L ≈ 0.6 µH (2 × 0.4 m of 10 AWG) and C ≈ 160 µF effective on the PWR battery side (196 µF nominal, figure from PWR).
* Z₀ = √(L/C) = 61 mΩ, so I_peak ≈ 0.77 V / (61 + 6 mΩ) ≈ 11.5 A, lasting about π/2·√(LC) = 15 µs.
* That is below the 80 A SCD threshold and far shorter than the 10 ms OCD1 delay.

### 3.4 Charge path (TPS16630, SLVSET9G)

| Item | Value | Equation |
|---|---|---|
| Current limit | R_ILIM = 3.57 kΩ → **5.04 A** | Eq. 6: I_OL = 18 / R_ILIM[kΩ] |
| UVLO (IN) | 115 k / 10 k → 1.2 × 12.5 = **15.0 V** | V_UVLOR = 1.2 V |
| OVP (IN) | 178 k / 10 k → 1.2 × 18.8 = **22.56 V** (charger CV is at most 21.9 V) | V_OVPR = 1.2 V |
| IMON | 15 kΩ: 27.9 µA/A × 15 k = 0.419 V/A, **2.09 V at 5 A** (ADC1 IO1) | Eq. 9 |
| dV/dt | 22 nF: 2 µA × 25 / 22 nF = 2.3 V/ms | §6.5 I_dVdT, GAIN_dVdT |
| MODE | GND = auto-retry after a fault | Table 8-1 |
| SHDN | CHG_EN → 1 kΩ; 47 kΩ to GND holds 0.47 V < 0.8 V against the ≤ 10 µA pin source | §6.5 V_SHUTF, I_SHDN |

**Important:** the TPS1663 current-limits for at most t_CL_PLIM(dly) (about 160 ms), then retries.
* It is a 5 A breaker, not a continuous 5 A regulator. In linear limiting it would dissipate
  (V_BUS − V_BAT) × 5 A ≈ 15–20 W.
* So the CTRL firmware must split the BQ25822 charge current so that each bank gets ≤ 5 A (each bank
  reports IMON), and the banks turn CHG_EN off whenever the UPS is on battery. See risk R5.

### 3.5 Own supply

| Item | Value | Source |
|---|---|---|
| LMR16006X 12 V | 100 k / 6.8 k: 0.765 × (1 + 100/6.8) = 12.02 V. L = 47 µH. Ripple at 21.9 V in: (21.9 − 12) × 0.55 / (47 µH × 700 kHz) = 0.17 A p-p; at 17.4 V: 0.11 A | as CTRL; LMR16006 §7.5 |
| EN | BAT54C OR of BQ REG1 and WAKE_IN, 47 kΩ pull-down (EN sources ≤ 4.2 + 3 µA → 0.34 V < 1.05 V min) | LMR16006 §7.5 SHDN |
| TPS563201 3.3 V | 33.2 k / 10 k → 3.32 V, 2.2 µH, 2 × 22 µF | as CTRL (TI Table 7-2) |
| 12 V load | 4 × NF-A4x20 (0.6 W max each) = 2.4 W; 3.3 V ≈ 0.15 A average, 0.4 A peak (ESP32-S3 without Wi-Fi, CAN, LEDs) → ≈ 1.6 W | — |
| Input | ≈ 4 W / 0.85 / 17.4 V ≈ 0.27 A from the pack; F2 1812L050/60GR (0.5 A hold, 60 V) | — |

The CTRL board uses C20799 (SMD1206P050TF) on its 24 V branches, but that polyfuse is rated **6 V**.
That is why BANK uses a 60 V part. It was flagged to the lead.

### 3.6 Sleep current (BQ76942 in SHUTDOWN, board off)

| Source | Drain |
|---|---|
| Comparator reference divider (1.57 MΩ) | 14 µA |
| LMR16006 shutdown | 1–3 µA |
| BQ76942 SHUTDOWN | low-µA (datasheet I_SHUTDOWN) |
| SMBJ24A leakage at 21.6 V | ≤ 1 µA typical |
| **Total** | **≈ 20 µA ≈ 0.18 Ah/year**: 1.5 % of a 6S2P (12 Ah) pack per year |

### 3.7 Black-start pre-charge (Q8)

* R = 2 × 200 Ω ∥ = 100 Ω → 0.22 A at 21.6 V into a dead bus. τ = 100 Ω × 160 µF = 16 ms, so the bus is
  within the window after about 0.1 s.
* Into a shorted bus: 4.7 W, or 2.3 W per 2512 (1 W) resistor. That is 2.3 × rated, inside the usual
  2.5 × / 5 s short-time overload rating. **Firmware limits each attempt to 1 s, then waits ≥ 30 s.**
* Q8 gate: 100 k / 47 k divider → V_GS = −BAT × 100/147 = −11.8 to −14.9 V (SI2319 ±20 V), plus a 16 V zener.
* D11 (B340A) stops the bus back-feeding the pack through Q8's body diode.

### 3.8 Fans and front

* PWM: 2N7002 open-drain on pin 4, gate pulled down (CTRL style, the firmware inverts).
  At reset the FET is off, so pin 4 floats high and the NF-A4x20 runs at **full speed** (thermal fail-safe).
* Tach: 10 kΩ to 3.3 V + 1 nF.
* Front LEDs: GPIO → 330 Ω → LED anode (≈ 4 mA). The 330 Ω also serves as the series resistor on lines
  that leave the board.
* Button: switch to GND on TS2_EXT.
  * Wakes the BQ76942 from SHUTDOWN.
  * While awake, the BQ reads TS2 as ADCIN with its 18 k pull-up: 1.8 V open, 0.64 V pressed.
    The MCU polls it over I²C.
  * A direct GPIO read is impossible: with the MCU unpowered, its input clamp would pull TS2 low and keep
    the BQ awake.

## 4. Behaviour

1. **Asleep:** BQ76942 in SHUTDOWN, board unpowered, FETs off, about 20 µA drain.
2. **Wake:** CTRL raises CAN_WAKE, or someone presses the front button.
   * TS2 is pulled low and the BQ wakes. REG1 (3.3 V) enables U6, and the MCU boots.
   * CAN_WAKE also enables U6 directly, so even an unprogrammed BQ boots the board.
3. **Enumerate:**
   * CHAIN_IN high = "my turn". The bank takes the next CAN ID, then raises CHAIN_OUT.
   * If OUT_SENSE is high, the bank is last and switches its termination on (TERM_EN).
4. **Arm discharge:** the MCU sets DSG_EN.
   * The BQ DSG FETs turn on only once the bus is within the window (PWR pre-charges the bus, or Q8 does on
     a black start). After that they stay on.
   * The ideal diode decides which bank supplies.
5. **Charging (mains present):** CTRL tells each bank to set CHG_EN and splits the charger current.
   The TPS16630 trips if a bank sees more than 5 A.
6. **On battery:** the banks clear CHG_EN, so a full bank cannot feed an empty one through the charge path.
7. **Deep discharge:** the BQ goes CUV (FETs off), then reaches the shutdown cell voltage. SHUTDOWN turns the
   board off with it.

### 4.4 Why the window gates only the turn-on edge

Suppose bank A (21 V) and bank B (18 V) are both armed while mains is present, and mains fails.
* B's ideal diode holds the bus near 18 V.
* If the window acted continuously, A's DSG FETs could never be on: the bus is 3 V below A.
* B would drain alone, shut down, and the bus would collapse: an outage with a full bank sitting idle.

Gating only the turn-on edge (and keeping the DSG FETs on through max(BUS, DSG_P)) avoids this.
* While mains is present, both banks arm with the bus at charger voltage. Then A's ideal diode conducts first.
* A full bank feeding an empty one through the bus while on mains is limited by B's 5 A eFuse.
  On battery, CHG_EN is cleared.

## 5. BQ76942 settings (data memory; program to OTP after bench validation)

Names follow the BQ76942 Technical Reference Manual. The raw codes still have to be confirmed with
BQSTUDIO against the TRM unit tables; the physical values are the design intent.

| Group | Setting | Value | Physical meaning |
|---|---|---|---|
| Calibration | CC Gain | 7.4768 | 7.4768 / R_sense[mΩ], R = 1 mΩ |
| | Capacity Gain | 2 230 042 | CC Gain × 298 261.6178 |
| Configuration | Vcell Mode | 0x021F | cells on VC1–VC5 + VC10 (6S) |
| | Power Config | defaults, FASTADC = 0 | 3 ms ADC slots |
| | REG0 Config | REG0_EN = 1 | pre-regulator on |
| | REG12 Config | REG1_EN = 1, REG1 = 3.3 V; REG2 off | REG1 = "BQ awake" enable for U6 |
| | DA Configuration | USER_AMPS = 1 mA, USER_VOLTS = 1 mV | |
| FET | FET Options | SFET = 0 (**parallel**), HOST_FET_EN = 1, FET_CTRL_EN = 1, PDSG_EN = 0, FET_INIT_OFF = 0 | separate charge and discharge paths; body-diode protection is disabled in parallel mode (§11.4) |
| | Chg Pump Control | CPEN = 1, LVEN = 0 | 11 V gate overdrive (FET V_GS ±20 V, 16 V zener) |
| Pins | DFETOFF Pin Config | DFETOFF function, active **low** (low = DSG off) | hardware interlock from U3 / DSG_EN |
| | CFETOFF Pin Config | CFETOFF function, active low | CHG FET follows CHG_EN |
| | ALERT Pin Config | ALERT, active low, open drain | IO10 interrupt |
| | TS1 / TS3 Config | thermistor, 18 k pull-up, cell temperature | pack NTC 1/2 |
| | DCHG Pin Config | thermistor, 18 k pull-up, FET temperature | TH1 at Q2–Q6 |
| | TS2 Config | ADCIN, 18 k pull-up | front button read (wake works in SHUTDOWN regardless) |
| | 18K Temperature Model | coefficients refit for **B3950** (default is the Semitec 103AT, B3435) | every NTC in the kit is 10 k B3950 |
| | HDQ, DDSG, FUSE | unused | |
| Protections | Enabled Protections A | SCD, OCD1, OCD2, OCC, COV, CUV | |
| | Enabled Protections B | OTF, OTINT, OTD, OTC, UTD, UTC | |
| | Enabled Protections C | OCD3, SCDL (latch after repeated SCD) | host watchdog **off** (the RC on DSG_ALLOW covers an MCU reset) |
| Cell voltage | COV | **3.64 V** (72 × 50.6 mV), delay ≈ 300 ms, recovery 3.54 V | LiFePO4 3.65 V maximum |
| | CUV | **2.53 V** (50 × 50.6 mV), delay ≈ 300 ms, recovery 2.73 V | in the 2.5–2.8 V band. Firmware (PWR/CTRL) stops discharge at 2.9 V/cell, so CUV is the backstop |
| | Shutdown Cell Voltage | 2300 mV | SHUTDOWN = board off |
| | Shutdown Stack Voltage | 13 800 mV | |
| Current (1 mΩ) | SCD | **80 mV = 80 A**, delay ≈ 60 µs | 2 × the 40 A fuse: the BMS clears a short before F1 |
| | OCD1 | **50 mV = 50 A**, 10 ms | |
| | OCD2 | **40 mV = 40 A**, 320 ms | at the fuse rating |
| | OCD3 | **−34 A**, 4 s | sustained overload above the 32 A design peak |
| | OCC | **8 mV = 8 A**, ≈ 80 ms | backstop behind the 5 A eFuse |
| | Recovery | SCD/OCD auto-recover after 5 s with the load removed (LD); SCDL latches after 3 SCDs | |
| Temperature | OTC / UTC | 45 °C / 0 °C (recover 40 / 5 °C) | LFP charge window (INTERCONNECT §6) |
| | OTD / UTD | 60 °C / −20 °C | |
| | OTF (FET, DCHG) | 85 °C (recover 70 °C) | |
| | OTINT | 85 °C | |
| Balancing | Balancing Configuration | CB_CHG = 1, CB_RLX = 1, automatic; Min Cell V (charge) 3400 mV; start delta 40 mV, stop delta 20 mV; 1 cell at a time | top balancing for LFP. Internal balancing through 2 × 20 Ω ≈ 80 mA, a slow trim for 12–30 Ah cells |
| Power modes | Sleep Current | 20 mA, SLEEP enabled | |
| | Manufacturing Status Init | FET_EN = 1 | autonomous FET control |

**Coordination with the fuse.**
* F1 (0456040, 40 A) holds well beyond OCD2 (40 A, 320 ms) and OCD3 (34 A, 4 s).
* At 80 A it needs seconds to clear, while SCD opens the FETs in 60 µs.
* So F1 only acts when a FET has failed short, or when the fault is upstream of the FETs (cell to PACK+).

## 6. BOM highlights

| Function | Part | LCSC | JLC stock | Note |
|---|---|---|---|---|
| BMS | TI **BQ76942PFBR** (TQFP-48) | — | **not on LCSC/JLC** | global source (TI store, Mouser, DigiKey); consign or hand-place |
| Power FETs ×6 | Infineon BSC010N04LS 40 V 1.0 mΩ | C501508 | 9 917 | one part for DSG, ideal diode, CHG and charge-block |
| Ideal-diode controller ×2 | TI LM5050MK-1 | C473393 | 19 791 | LM74700 has poor JLC stock |
| Charge eFuse | TI TPS16630PWPR | C1849461 | 977 | kit TPS1663 (same symbol as SPDU) |
| Pack fuse | Littelfuse 0456040.DRSD 40 A 75 V | C1972599 | 933 | NANO2 456, SMD |
| Shunt | CRE2512-FZ-R001E-3 1 mΩ 3 W 50 ppm | C840615 | 2 349 | |
| M4 terminals ×4 | XFCN T44007 (60 A, 4 legs) | C481455 | 39 022 | footprint `pwr:XFCN_T44007_M4` (drawn by PWR from the XFCN drawing, shared via `fp-lib-table`) |
| Comparator | LMV331IDBVR | C34731 | 133 751 | |
| MCU | ESP32-S3-MINI-1U-N4R2 | C22356044 | 142 | as SPDU |
| 12 V / 3.3 V | LMR16006XDDCR / TPS563201DDCR | C87080 / C116592 | 51 912 / 121 185 | kit |
| CAN | SN65HVD230DR + PESD2CAN | C12084 / C284078 | 200 046 / 118 374 | kit |
| Pre-charge P-FET | SI2319A −40 V | C545576 | 65 531 | |
| TVS ×2 | SMBJ24A | C19077578 | 13 583 | 24 V standoff ≥ 21.9 V, 38.9 V clamp < 40 V FET rating |
| REGIN NPN | MMBT5551 160 V | C2145 | 1.78 M (basic) | |
| NTC (board) | CMFB103F3950FANT | C51597 | 17 911 | kit NTC |
| Connectors | XH-7 C144398, GH-6 ×3 C225122, PH-2 ×3 C131337, fan ×4 C240840 | | all in stock | |

There are 214 parts in total (passives auto-picked, cached in `passives.json`). The green status LED uses
C965804 (the FRONT kit part), because CTRL's C72043 shows 0 stock.

## 7. Layout notes (54 × 100 mm, 4 layers, 2 oz)

**High-current path:**
* Put all four M4 terminals (J1–J4) on the short edge facing the pack/busbars (CAD y 92–100).
  * The CAD currently shows **three** metal terminals there. BANK needs **four**: the low-side shunt requires
    a separate BUS− (see R3).
* Order the edge so the loop stays short: PACK+ next to F1 and Q2/Q3, BUS+ next to Q5/Q6; PACK− and BUS−
  side by side with R1 between them.
* Pour PACK+ → F1 → BAT_F → Q2/Q3 → DSG_P → Q5/Q6 → BUS+ on top and bottom (2 oz), stitched by via arrays.
  The inner layers carry GND (BUS−) and VSS (PACK−) pours on the return side.

**FETs and sensing:**
* Mount the FETs in mirrored pairs on a shared drain pad. TH1 (DCHG NTC) goes between Q2/Q3 and Q5/Q6.
* Route each gate as a separate trace from the series resistor, with its zener/10 M close to the FET.
* R1 Kelvin: NT1/NT2 sit **on** the shunt pads. Route SRP/SRN as a tight symmetric pair to the 100 Ω/100 nF
  filter, all on the BQ76942 side of the board (§16.2 bullet 8, §18.1).

**BQ76942 area:**
* Place U1 beside J5 (cell taps). The 20 Ω/220 nF filters go right at the VC pins.
* Keep the BQ76942 VSS island tied to VSS at one point (the shunt's VSS pad), apart from the switching
  regulators' GND.

**Supply, MCU and edges:**
* U6/U7 sit away from the BQ76942 analog area. Keep the LMR16006 loop (D13, L1, input caps) small.
* ESP32-S3-MINI-1U: the u.FL antenna faces the rear panel. Keep copper out of the module keep-out.
* Connectors on the long edges: GH J10/J11/J12, PH J6/J7/J9, fan headers J13–J16.
* The front GH J12 is only fitted on expansion banks (it may stay fitted on bank 0).

**Hot parts:** Q2, Q3, Q5, Q6 (0.37 W each), R1 (1 W), F1 (≈ 1 W), U5 (≤ 1.3 W while charging), D11/R
pre-charge (pulse only). Put the fan airflow across the FET row.

## 8. Open questions and risks

| # | Risk / question | Proposal |
|---|---|---|
| R1 | BQ76942 is not stocked at LCSC/JLC. The BQ76952 (pin-compatible 16S) is not stocked either | Buy from TI/Mouser and consign to JLC, or hand-place. Order early |
| R2 | The T44007 M4 terminal has no KiCad standard footprint | Resolved: BANK uses PWR's `XFCN_T44007_M4` (UPS/PCB/pwr/pwr.pretty) through `bank/fp-lib-table`. Lead may move it to a shared library |
| R3 | **Four** power terminals (PACK+, PACK−, BUS+, BUS−), not three: with a low-side shunt, BUS− must return through the board | Update `boards_2u.py` BANK comps (layout §9: the four terminals sit in one row at y = 15 on one short edge, centres x = 7.5 / 20.5 / 33.5 / 46.5; the CAD shows three terminals on the opposite short edge) and harness H16 (a BUS− wire to the BAT BUS node) |
| R4 | 456-series fuse on the `Fuse_Littelfuse-NANO2-885` land pattern (similar 12 × 4.5 mm body). Cold resistance ≈ 1.1 mΩ estimated | Check the land pattern and resistance against the Littelfuse 456 datasheet at layout |
| R5 | The TPS1663 is a 5 A breaker (≈ 160 ms limit, then auto-retry), not a continuous regulator | CTRL firmware splits charge current so each bank gets ≤ 5 A, and clears CHG_EN on battery. Bench-test bank-to-bank equalisation |
| R6 | Pre-charge: PWR pre-charges BAT BUS from the 24 V bus (SI2309 + 100 Ω + SS16, 0.24 A, 0.3–0.7 s pulses toward 24 V, so it crosses the 0.964 × pack threshold). A cold start on battery (no 24 V) uses the BANK black-start path (Q8, 0.2 A, MCU-timed), which bypasses the BQ DSG FETs | Firmware precharges only with no BQ fault active, ≤ 1 s per try. PWR bus capacitance confirmed at about 160 µF effective |
| R7 | DSG hold-through-reset relies on the ESP32-S3 IO18 reset state (no strong pull-down) and on early firmware init | Bench-check. If short, move DSG_EN to a pin without a reset pull, or enlarge the 4.7 µF |
| R8 | OTP programming conditions (stack voltage, temperature) and the first-boot flow | The MCU writes RAM settings at every boot; OTP is written once in production. Verify the TRM OTP requirements |
| R9 | NTC model: the kit NTC is B3950, but the BQ default polynomial is for the 103AT (B3435) | Refit the 18K Temperature Model coefficients, or accept about 2 °C error near 45 °C |
| R10 | LM5050 reverse leakage between near-equal banks (SNVS629F §8.1.1 note 2) | Bench-test two banks within 20 mV of each other |
| R11 | Board density: 6 TDSON FETs, fuse, shunt, 4 × M4, XH-7, 3 × GH, 3 × PH, 4 fan headers and the ESP module on 54 × 100 | Resolved in layout (§9): fits on 54 × 100 with two-sided assembly. Fan headers J15/J16 can be DNP on the 10" |
| R12 | INTERCONNECT §2 lists BANK as ≈ 88 × 90; the brief and CAD say 54 × 100 | Designed for 54 × 100. Fix the table |
| R13 | TS2 doubles as wake input and button ADC (ADCIN + 18 k pull-up) | Confirm on the bench that the ADCIN configuration doesn't block SHUTDOWN or the wake |
| R14 | Found on CTRL (not this board): C20799 polyfuse is rated 6 V but sits on 24 V; status LED C72043 has 0 stock | Lead to fix in `ctrl_design.py` |
| R15 | The 10" original-depth fit problem (INTERCONNECT §8) also affects where this board goes | Open at the system level |

## 9. Layout (v0.1, `bank_layout.py` + `pcbgen_local.py`)

**Fit:** everything fits on **54 × 100 mm** (4 layers) with the M3 holes at the `boards_2u.py` corners.
That includes four M4 terminals, F1, the six TDSON FETs, R1 and all connectors. Of the 214 parts,
84 are on the top and 130 on the bottom.
* Small passives and small actives (SOT-23 class) go on the back. The board sits on 5 mm standoffs and
  every back-side part is ≤ 2.5 mm tall.
* This needs two-sided assembly at JLC.

**Run:**
```
/usr/bin/python3 UPS/PCB/bank/pcbgen_local.py UPS/PCB/bank/bank_layout.py [--no-route]
```
`pcbgen_local.py` wraps the shared `tools/pcbgen.py` without editing it. It adds three things:
1. Project footprints from `fp-lib-table` (`pwr:XFCN_T44007_M4`).
2. The 32 A copper, drawn before routing:
   * wide locked tracks (`POWER_TRACKS`) on F.Cu and B.Cu;
   * via fields (`STITCH`, 0.8/0.4 mm vias): 191 vias in total — BUS_P 122, BAT_F 28, DSG_P 16,
     GND 12, VSS 12, PACK_POS 1.
3. A configurable "small parts may go on the back" rule (`SMALL_REFS`, `SMALL_AREA`) in a copy of
   `auto_place`.

**Floor plan (origin top-left, x across 54 mm):**

| y (mm) | Contents |
|---|---|
| 0–8 | pre-charge path between the top M3 holes: Q8, 2 × 200 Ω 2512, D11 |
| 8–23 | **PACK+ · PACK− · BUS− · BUS+**: four T44007 terminals in one row, centres x = 7.5 / 20.5 / 33.5 / 46.5, y = 15 |
| 23–51 | 32 A stage, a U-shaped loop: PACK+ → F1 (vertical) → BAT_F → Q2/Q3 (DSG) → DSG_P → Q5/Q6 (ideal diode) → BUS_P → up the right edge to BUS+. Return loop: R1 shunt directly under PACK−/BUS−. Pack NTC headers J6/J7 sit between BUS− and the BUS_P riser |
| 51–63 | 5 A charge row: Q4 (CHG) — U5 TPS16630 — Q9 (charge block); D1/D7 TVS at the pour ends; FAN3 on the right edge |
| 63–100 | Logic. Left edge: XH-7 cell taps, with the BQ76942 and its cell filters right beside them (out of the power area). Middle: 12 V / 3.3 V supply. Right: ESP32-S3-MINI-1U. Also CAN IN/OUT GH at y 67.5, FAN4 on the right edge, FAN1/FAN2 + FRONT GH on the far edge. Debug header (SMD, DNP), RESET and BOOT on the back |

**High-current copper.** Each section has a wide locked track plus a priority-2/3 pour on **F.Cu and B.Cu**,
both 2 oz (70 µm). In1 is a solid GND plane, which also carries BUS− back to R1. In2 is left for signals.

| Section | Track | Pour width (each layer) | Cross-section F+B | Current density at 32 A |
|---|---|---|---|---|
| PACK+ → F1 | 6.0 mm | 9.8 mm | 1.37 mm² | 23 A/mm² |
| BAT_F (F1 → DSG drains) | 6.0 + 2 × 4.4 mm | 15 mm | 2.1 mm² | 15 A/mm² |
| DSG_P (DSG sources → ideal-diode sources) | 2 × 2.6 mm | 15 mm tall, 7 mm long | 2.1 mm² | 15 A/mm² |
| BUS_P (drains → riser → BUS+) | 2 × 4.4 + 7.0 mm | 11.4 mm riser | 1.6 mm² | 20 A/mm² |
| VSS / GND return at R1 | 5.0 mm each | 10 mm each + In1 plane | ≥ 1.4 mm² | ≤ 23 A/mm² |

* By IPC-2152, a 10 mm wide 2 oz outer conductor carries roughly 20 A at a 10 °C rise, so the F+B pair
  carries about 40 A. The narrowest section (PACK+ neck, 9.8 mm) therefore runs at about 0.8 of its 10 °C rating.
* Copper resistance of the whole loop ≈ 1.2 mΩ (0.245 mΩ/□ per layer, about 10 □ in series per layer, two
  layers): ≈ 1.2 W at 32 A, already inside the §3.1 budget.
* The FET pads and F1 are on F.Cu only. The via fields hand the current to B.Cu right next to each pad.
* Each 0.8/0.4 mm via carries about 2–3 A. There are ≥ 16 per section on the BAT_F/DSG_P/BUS_P
  transitions, ≥ 40 A per transition.

**Sense routing:** the cell taps (J5 → 20 Ω/220 nF → VC pins) and the BQ76942 sit at y > 63, entirely
outside the power copper.
* SRP/SRN start at the net-ties on the R1 pads. They leave the return area as a pair and run down to the
  filter beside U1, on In2 under the In1 GND plane.
* Gate nets escape between the two FET rows through the 5 mm channel between the DSG_P tracks
  (In2 + vias).

**Routing and DRC (2026-11-16, clean full rebuild):** **DRC 0 errors, 0 unconnected, 0 footprint errors**,
with schematic parity checked (`drc.rpt`).
* Router: Freerouting 1.9 through the shared `pcbgen.py`. Settings: `ROUTE_PASSES = 60`, `ROUTE_THREADS = 0`
  (optimiser off: on 2 threads it ran out of heap, on 1 it overran the timeout), 4 rounds.
* Freerouting left 1 connection open (FAN3_TACH). `bank_finish.py` closed it with 7 In2 segments.
  * `bank_finish.py` is a small grid router (0.1 mm grid) for the connections Freerouting leaves open. It
    tries In2 first, then F/In2/B with vias, at 0.2/0.2 mm, falling back to 0.15/0.15 mm with 0.45/0.2 mm vias.
  * It also deletes Freerouting's occasional overlapping stubs before reconnecting.
* Copper: tracks F.Cu ≈ 1.65 m, In2 ≈ 2.29 m, B.Cu ≈ 1.86 m; 571 vias, including the 191 power stitching vias.
* `bank.kicad_dru` allows a single thermal spoke for small pads and connector pins in the pours.
* Placement changes made while routing:
  * U5 (TPS16630) turned 270° so its control pins face the logic area. At 0°/180° one of them was boxed in
    by the 5 A copper every time.
  * R66 pulled next to Q12/Q13.
  * The BAT_F bulk capacitors moved off the back of U5.
  * `EDGE_KEEPOUT = 0.8`.
* Outputs:
  * `fab/`: Gerbers + drill (zip), pick-and-place, BOM, STEP;
  * `bank-top.png` and `bank-iso.png` (renders);
  * `bank.kicad_pcb`.
* Freerouting 1.9 does not give identical results from run to run. A rebuild may leave a different net open
  for `bank_finish.py` to close, so re-check `drc.rpt` after every rebuild.
