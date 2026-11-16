# PWR: UPS power board, design notes (rev 0.1)

**Files:**
- `pwr_design.py`: the netlist source.
- `pwr_symbols.py`: hand-written symbols and footprint. It writes `pwr.kicad_sym`, `pwr.pretty/` and the lib tables.
- `pwr.kicad_sch` / `pwr.pdf`: generated output.
- `erc.rpt`: **0 errors, 0 warnings**.

**Build:** `/opt/eda/bin/python UPS/PCB/pwr/pwr_design.py`. The build also checks that every symbol pin has a pad in its footprint ("pad check OK: 235 parts").

**Shared by both chassis:**
- **19":** two HRP-450-24.
- **10":** one PSU on channel A. The whole **PSU B** block is left unpopulated; those parts carry the field `Variant = 19in only`. The PSUB_OK pull-down stays fitted.

**Board size:** 54 × 150 mm (the lead raised it from 54 × 130 mm; see §11), 4-layer, 2 oz outer.

> ## ⚠ Read first: two findings that change the plan
>
> 1. **The LTC4370 cannot be used on a 24 V bus.**
>    - Its VIN1/VIN2/OUT1/OUT2 pins are rated **−2 V to 24 V absolute maximum**, and the operating range is **2.9 V to 18 V**.
>    - Sources: the ADI datasheet 4370f via search excerpt, the DC1741B demo manual, the JLC parametric data ("2.9V~18V"), and an ADI EngineerZone answer that there is no way to run it at higher voltage.
>    - The bus is 24 V nominal, and HRP-450-24 trims up to 28.8 V.
>    - analog.com was unreachable from here, so I could not read the full datasheet. Two independent sources agree on the limit.
>    - **Replacement used:** one TI **LM5050-1** ideal-diode controller per PSU (5–75 V, 100 V transient) with a BSC014N06NS.
>    - **Current sharing is passive (droop).** Details in §3.
> 2. **The BQ25822 has a hazardous power-on default.**
>    - After POR, **VSYS_REV = 60 000 mV** and **EN_AUTO_REV = 1** (SLUSG44A REG0x0C and REG0x19, both "reset by REG_RESET").
>    - So a freshly powered BQ25822 with a battery and no mains would boost the 24 V bus to **60 V**.
>    - **Fix in hardware:** reverse mode (and charging) stays blocked until firmware has written VSYS_REV = 24.0 V and sets **BKUP_ARM**. Until then the TS pin is held at REGN, which reads as "cold"; §4.6 has the details.
>    - Consequence: no cold start from battery alone. The first power-up needs mains.
>
> Also: the BQ25822 is a **single half-bridge (2 switch positions)**, not a 4-switch buck-boost. The "4 FETs" are 2 high-side + 2 low-side in parallel.

---

## 1. Block diagram (in words)

```
PSU A+ ─J7─ 1mΩ (INA228 0x40) ─ BSC014N06NS ◄LM5050-1 ─┐
PSU B+ ─J8─ 1mΩ (INA228 0x41) ─ BSC014N06NS ◄LM5050-1 ─┤
   └─ BAV70 diode-OR of both PSU inputs = PSU_OR ─► BQ25822 ACUV/ACOV divider (mains-loss sense)
                                                       │
                                                  BUS (+24 V)  TVS SMCJ33A, 2×470µF + polymer + MLCC
       ┌────────────┬───────────────┬──────────────────┼────────────────┬───────────────┐
  2.5mΩ RAC_SNS   LM5069 2mΩ        2 A fuse         10 A fuse        LMR16006X 10 V   pre-charge
  BQ25822 2+2 FET  IPB120N06S4      +24V_AON → J1    P-FET → J2 (H5)  → TPS563201      SI2309+100Ω+SS16
  4.7µH, 2.5mΩ     → BUS_SW (J10)   (CTRL)           (DC board)       3.3 V            → BAT
  RBAT_SNS → BAT (J9)  INA228 0x44
```

**Normal operation (mains present):**
- The PSUs feed BUS through the ideal diodes.
- The BQ25822 charges the BAT BUS (buck) at 3.0 A by default. The firmware can lower it, or raise it to 5.0 A with CHG_HI.

**Mains fails:**
1. Both PSU outputs collapse, so PSU_OR falls.
2. When ACUV < 1.1 V (PSU_OR ≈ 20.2 V), the BQ25822 enters **auto-reverse in hardware**. No MCU is in the path.
3. It boosts BAT → BUS and regulates **24.0 V** (VSYS_REV, written by firmware).
4. Current is capped at **20.9 A on the bus side (503 W)** and **36 A on the battery side**.
5. The LM5050 FETs see BUS > PSU and turn off, so the PSU side stays isolated. ACUV therefore stays low, and there is no oscillation.

**Mains returns:**
- When PSU_OR rises above about 21.1 V (ACUV hysteresis), the BQ25822 goes back to forward mode.
- The PSUs pick up the bus through the ideal diodes.

**Outputs:**
- **BUS_SW** (USB loads) goes through the LM5069 hot-swap, which is **off at reset**.
- **+24V_AON** (CTRL) is always on.
- The **DC tap** is on by default and is cut only by force-off.

---

## 2. Connectors and pin-outs

| Ref | Function | Part | Pin-out |
|---|---|---|---|
| J1 | CTRL harness (H6), mates CTRL J1 | JST-GH 12 vertical, CJT A1257WV-S-12P **C272988** | 1 +24V_AON, 2 +24V_AON, 3 GND, 4 GND, 5 GND, 6 SDA, 7 SCL, 8 PWR_INT, 9 FORCE_OFF, 10 ON_BATTERY, 11 BTN_SYS, 12 GND, MP GND |
| J2 | DC board tap (H5) | Molex Micro-Fit 3.0 2×2 vertical 43045-0412 **C277721** | 1, 2 = +24 V (switched always-on); 3, 4 = GND. **Same numbering as DC J1** |
| J3 / J4 | PSU A / B DC-OK (H3a/b) | JST-GH 2, A1257WV-S-2P **C225118** | 1 DC_OK (TTL, OK = 3.3–5.6 V), 2 GND (PSU −V) |
| J5 / J6 | PSU A / B case NTC (H21) | JST-PH 2 B2B-PH-K **C131337** | 1 NTC, 2 GND |
| J7 | PSU A + | XFCN T44007 M4 terminal, 60 A **C481455** | ring lug, 12 AWG |
| J8 | PSU B + (19" only) | T44007 | 12 AWG |
| J9 | BAT + (to breaker, H13) | T44007 | 10 AWG (19") / 12 AWG (10") |
| J10 | BUS_SW + (H4) | T44007 | 12 AWG (19") / 14 AWG (10") |
| J11, J12 | GND (PSU −V return, BAT BUS − return) | T44007 | |

**Signals on J1:**
- All logic lines get 100 Ω series resistors: SDA, SCL, PWR_INT, FORCE_OFF, ON_BATTERY and BTN_SYS.
- **PWR_INT** is the open-drain wired-OR of the BQ25822 INT and the TCA9535 INT. The pull-up is on CTRL.
- **ON_BATTERY** is the BQ25822 PG pin: high = no valid mains input. It is pulled up here (10 k to 3.3 V), and CTRL has 100 k down.
- **FORCE_OFF** is the force-off latch output, active high.
- **BTN_SYS** comes in from the front button through CTRL. It is active low, with 100 k pull-up here.

**T44007 footprint** (`pwr.pretty/XFCN_T44007_M4`):
- Taken from the XFCN drawing: 4 legs on a 5.00 × 10.10 mm grid, Ø1.80 mm holes, 3.2 mm pads.
- The BANK board also uses this footprint, as `pwr:XFCN_T44007_M4` via `bank/fp-lib-table` → `../pwr/pwr.pretty`. **Do not rename or move it.**

**I²C** (CTRL mux channel "PWR"; no pull-ups here except an optional DNP 2.2 k pair):

| Device | Address |
|---|---|
| BQ25822 | **0x6B** (fixed) |
| TCA9535 | **0x20** (A2..A0 = 0) |
| INA228 PSU A | **0x40** (A1 = GND, A0 = GND) |
| INA228 PSU B | **0x41** (A1 = GND, A0 = VS) |
| INA228 BUS_SW | **0x44** (A1 = VS, A0 = GND) |
| ADS1115 | **0x48** (ADDR = GND) |

All addresses are unique on this segment (INA228 datasheet Table 7-2).

**TCA9535 map.** Every output defaults to an input after reset, and the external pull-downs keep everything OFF.

| Pin | Signal | Dir | Pin | Signal | Dir |
|---|---|---|---|---|---|
| P00 | PSUA_OK (DC-OK A) | in | P10 | BUS_SW_EN (1 = LM5069 on) | out |
| P01 | PSUB_OK | in | P11 | BKUP_ARM (1 = release TS, allow backup + charge) | out |
| P02 | BQ_PGN (1 = on battery) | in | P12 | PRECHG (rising edge = ~0.5 s pre-charge pulse) | out |
| P03 | BQ_STAT1 | in | P13 | FO_CLRN (drive 0 to clear force-off) | out |
| P04 | BQ_STAT2 | in | P14 | CHG_HI (1 = 5 A hardware charge cap) | out |
| P05 | HS_PGD (LM5069 power good) | in | P15 | PSUA_OFF (1 = LM5050 A gate off) | out |
| P06 | FORCE_OFF state | in | P16 | PSUB_OFF | out |
| P07 | INA_ALERT (3 × INA228, open drain) | in | P17 | BQ_CEN (1 = inhibit charging) | out |

---

## 3. PSU OR-ing (LM5050-1, replaces LTC4370)

**Ideal diodes.**
- Each channel: LM5050-1 (C473393) + BSC014N06NS (60 V, 1.45 mΩ max at 10 V; LM5050 drives 12 V).
- **RDS(on) window** (LM5050 SNVS629F §8.1.1): 22 mV/I_D ≤ RDS(on) ≤ 100 mV/I_D. At 18.8 A that is 1.17–5.3 mΩ. 1.45 mΩ (2.3 mΩ hot) fits.
- **Reverse turn-off** at V_SD = −28 mV typ, 50 ns, 2 A gate sink.
- **VS** is fed from IN through 100 Ω / 100 nF (Fig. 24).
- **Protection:**
  - SS16 clamps IN to GND for negative spikes (§8.2.1.2.3).
  - SMBJ33A sits on each PSU input.
  - SMCJ33A sits on the bus.
- **OFF pin** goes to the TCA9535 (default 0 = on). The body diode still conducts when OFF, so OFF doesn't disconnect a PSU; it is a diagnostic aid only.

**Current sharing: passive droop, firmware-assisted.**
- Each PSU sees about 7 mΩ in series: 1 mΩ shunt + 2.3 mΩ FET (hot) + about 4 mΩ of 12 AWG round trip.
- With the two PSUs trimmed (SVR pot) to within ±20 mV, the imbalance is ΔI = ΔV / R ≈ 20 mV / 7 mΩ ≈ 2.9 A.
- Per-PSU current comes from its INA228, so the firmware can show the imbalance and tell the user which way to trim.
- **Margin:** 2 × 450 W against a 585 W worst-case load leaves 315 W, so neither PSU overloads until the imbalance exceeds about 6.5 A. That corresponds to about 45 mV of setpoint mismatch.
- *Not verified:* whether the HRP-450 has a built-in share or parallel function; I could not reach the Mean Well datasheet. An active solution (sense-line injection) is an open item.

**PSU current meters.**
- INA228: 1 mΩ shunt (FPM253WFR001, 3 W), 18.8 A → 18.8 mV. Use ADCRANGE = 1 (±40.96 mV).
- VBUS reads the PSU-side voltage.
- **INA228 has no JLC stock**, so it must be global-sourced. INA226AIDGSR (C49851) is pin- and footprint-compatible but rated only 36 V, and its register map differs.

---

## 4. Charger / backup: BQ25822 (SLUSG44A, Oct 2025)

### 4.1 Topology
- **Sense resistors:**
  - **RAC_SNS** (2.5 mΩ) sits between BUS and the high-side drains. It measures **only the converter current**: charger input in forward mode, backup output in reverse.
  - **RBAT_SNS** (2.5 mΩ) sits between the inductor and BAT.
- **VAC** (pins 32 + 33) goes to the bus through 10 Ω, with 2 × 1 µF.
- **ACUV/ACOV** divider is fed from **PSU_OR**, the BAV70 OR of the two PSU inputs, *not* from VAC.
  - This is what makes the backup trigger on the PSU side of the OR-ing.
  - It is legal because ACUV/ACOV are comparator inputs rated to 85 V.
- **DRV_SUP** comes from a local 10 V rail (§6). This is allowed up to 12 V (§6.3.3.3); DRV_OVP is 13.2 V. Gate drive is 10 V instead of REGN's 5 V, for switching speed and lower R_DS(on).

### 4.2 Programming resistors

| Function | Equation (datasheet) | Parts | Result |
|---|---|---|---|
| Charge voltage | eq. 10: VBAT = VFB·(RTOP+RBOT+RFBG)/(RBOT+RFBG), VFB = 1.536 V, RFBG = 33 Ω | RTOP 249 k, RBOT 19.1 k (both 0.1 %) | **21.53 V** (3.588 V/cell). Firmware sets VFB_REG = 1.541 V (code 0x12) for **21.60 V**. The hardware default is deliberately a little low |
| Charge current cap | eq. 4: I = 100 A·kΩ / RICHG | 33.2 k | **3.01 A** (≈ 65 W). 10 % = 0.30 A termination, 20 % = 0.6 A pre-charge |
| CHG_HI (TCA P14) | 33.2 k ∥ 49.9 k = 19.94 k | 2N7002 | **5.02 A** (≈ 108 W). Equals the BANK charge-path limit (5 A each) |
| Reverse discharge cap | ICHG pin also limits battery discharge in reverse (§6.3.7) | 3.01 k switched in by the **PG** pin (2N7002) | 33.2 ∥ 3.01 k = 2.76 k → **36.2 A** (38.2 A with CHG_HI); ≤ 40 A range |
| Bus-side current (forward and reverse) | KILIM = 40 A·kΩ (2.5 mΩ) | 1.91 k | **20.94 A → 503 W at 24.0 V** (±4 %: 20.1–21.8 A) |
| Switching frequency | Table 6-2 | 200 k | **200 kHz** |
| MODE | Table 6-1 | 6.04 k | buck-only, 4.7 µH (RDCR 3.7–60 mΩ) |
| ACUV / ACOV (from PSU_OR) | eq. 1, 2 / 8, 9 | 1.00 M / 16.5 k / 41.2 k (0.1 %) | see below |

**ACUV / ACOV thresholds (at PSU_OR):**
- **ACUV falling** (go to battery): **20.16 V**.
- **ACUV rising** (back to forward): **21.08 V**.
- **Hardware VAC_DPM** (VACUV_DPM = 1.21 V): **22.18 V**.
- **ACOV** (stop charging): **30.8 V**.

At the PSU terminal, add about 0.45 V of BAV70 drop at 22 µA. That gives trip 20.6 V, DPM 22.6 V and OV 31.3 V.

**ACUV trade-off:**
- The DPM threshold must stay below the normal PSU_OR voltage (24.0 V − cable − diode ≈ 23.3 V), or the charger throttles itself.
- That forces the ACUV trip down to ≈ 20 V. So **the bus dips to ≈ 20.5 V at every mains failure** before the boost takes over.
- A 4.7 nF capacitor on ACUV filters it (τ ≈ 0.26 ms), plus the 100 µs internal deglitch.

**Why the ICHG pin needs switching.**
- The ICHG pin limits charge current **and** battery discharge current in reverse.
- A plain 3 A charge cap would therefore cap backup at about 50 W.
- PG goes high whenever VAC is outside the window. That includes reverse mode, and that is when the 3.01 k is switched in.
- The ON_BATTERY output is the same PG node.

### 4.3 Register defaults that matter

These defaults come from SLUSG44A §6.5.

| Register | POR value | Reset by watchdog? | Firmware action |
|---|---|---|---|
| VSYS_REV | **60.0 V** | no (REG_RESET only) | write **24.00 V** (0x04B0 << 2) **before** setting BKUP_ARM |
| EN_AUTO_REV | 1 | no | write 1 again *after* BKUP_ARM. A TS fault clears EN_AUTO_REV/EN_REV (§6.3.4.6.2) |
| IAC_REV | 40 A | no | may lower (load shedding); the 20.9 A pin limit wins anyway |
| SYSREV_UV | 1 (3.3 V) | no | set 0 → UVP at 80 % of VSYS_REV = 19.2 V |
| ICHG_REG | 40 A | **yes** | 3.0 A default, firmware-adjustable. The ICHG pin is the hard cap |
| VFB_REG | 1.536 V | no | 1.541 V for 21.60 V |
| WATCHDOG | 40 s | | keep it running. On expiry, ICHG_REG / EN_HIZ / EN_CHG revert to safe hardware-capped values |
| EN_TS | 1 | | **must stay 1**: the arming scheme uses TS |
| DIS_PG_PIN | 0 | | **must stay 0**: PG drives ON_BATTERY and the reverse current cap |

### 4.4 Inductor: TAI-TECH TMPC1707HP-4R7MG-D (C357285)
- **Ratings:** 4.7 µH ±20 %, Isat 41 A (−20 %) / 50 A (−30 %), Irms 25 A (ΔT 40 °C), DCR 4.8 typ / 5.5 max mΩ.
- **Footprint:** KiCad `L_Pulse_PA4344`. The same land is given in the TMPC1707 datasheet (pad 12.5 × 3.15 mm, 12.2 mm gap).
- **Alternative:** Pulse PA4344.472NLT (C2453762).
- **DCR minimum:** must be ≥ 3.7 mΩ for MODE = 4.7 µH. That rules out the lower-DCR parts.

**Ripple** (eq. 12/13, f = 200 kHz, L = 4.7 µH):

| Mode | Condition | D | ΔI p-p | with L −20 % |
|---|---|---|---|---|
| Reverse (boost) | VBAT 17.4 V → 24 V | 0.275 | **5.09 A** | 6.36 A |
| Reverse | VBAT 20.8 V (nominal) | 0.133 | 2.95 A | 3.69 A |
| Reverse | VBAT 21.6 V | 0.100 | 2.30 A | 2.87 A |
| Forward (buck) | 24 V → 21.6 V (CV) | 0.900 | 2.30 A | 2.87 A |
| Forward | 28.8 V → 17.4 V (worst) | 0.604 | **7.33 A** (at 3 A: forced-PWM, current goes negative; fine) | 9.2 A |

**Peak and saturation:** worst peak 30.4 + 3.2 = 33.6 A (L −20 %), below Isat1 41 A.

**RHP zero** (eq. 36), worst case: 17.4 V / (30.4 A × 2π × 4.7 µH) = **19.4 kHz**. The UGBW target is ≤ 6.5 kHz.

**Loop estimate** (eq. 37, 16–32 V row: Adiv 1/20, gm 0.67 µS, R1 2.8 MΩ):
- With about 1.2 mF on the bus, the crossover lands near **0.4 kHz**. That is far below RHPz/3, so the loop is stable.
- The large bus capacitance carries the load steps.
- Keep EN_CONV_FAST_TRANSIENT = 0.

### 4.5 Switching FETs: 4 × Infineon BSC028N06NS (C148250)

Two in parallel per position. Datasheet values used:
- 60 V, RDS(on) 2.8 mΩ max at 10 V.
- Qsw 12 nC typ / 17 max, Qg 37 nC, Qoss 43 nC, Qrr 29 nC, Vplateau 4.6 V, RG 1.3 Ω.

**Why this part:**
- Switch-node capacitance: 4 × Qoss-equivalent is about 3.3 nF, under the 160/V_IN = 5.5 nF limit (§7.2.1.2.8).
- Gate-drive current: 4 × 37 nC × 200 kHz = 30 mA from the 10 V rail. DRV_SUP needs ≥ 50 mA capability, and the LMR16006 gives 600 mA.

**Loss method** (eq. 19–35) and assumptions:
- Hot R_DS(on) = 2.8 mΩ × 1.6.
- Qsw × 1.4 margin.
- Driver 3.4 Ω on / 1.0 Ω off.
- 45 ns dead time.
- η assumed 95 %; the computed efficiency is 97–98 %.

### 4.6 Arming and force-off via TS

**TS network:** REGN – 5.23 k – TS – (30.1 k ∥ 10 k) – Q_ARM – PGND.

- The 10 k is a fixed "25 °C" substitute. Battery temperature is the BANK BQ76942's job.
- **Q_ARM on:** TS = 58.9 % of REGN. That is inside the charge window (68.25 % … 44.75 %) and the reverse window (77–80 % … 37.7 %).
- **Q_ARM off:** TS = REGN, 100 % = "cold", so charging **and** reverse mode are suspended.

**Q_ARM gate** = BKUP_ARM (TCA P11, default low), AND NOT FORCE_OFF (a second 2N7002 shorts the gate).

**Firmware arming sequence** after every PWR 3.3 V power-up:
1. Write VSYS_REV = 24.00 V, IAC_REV, SYSREV_UV, VFB_REG and ICHG_REG.
2. Set BKUP_ARM.
3. Wait at least 50 ms (TS deglitch is 25 ms).
4. Write EN_AUTO_REV = 1 (and EN_CHG = 1).

---

## 5. Switched bus: LM5069-2 + IPB120N06S4-H1 + INA228 (SNVS452G §9.2)

| Item | Equation | Value |
|---|---|---|
| RS | 2 mΩ (FPM253WFR002, 3 W) | ILIM = 48.5/55/61.5 mV ÷ 2 mΩ = **24.3 / 27.5 / 30.8 A**; circuit breaker 40–52 A. 20 A load → 40 mV, 0.8 W |
| Power limit | PLIM,min = VIN,max · 5 mV / RS = 72 W (eq. 9); RPWR = 1.3e5·RS·(PLIM − 1.18 mV·VDS/RS) (eq. 10) | RPWR **16.5 k → PLIM 80.5 W** |
| Start time (C_load ≤ 1000 µF, 28.8 V) | eq. 12 | 5.2 ms |
| Timer | eq. 13: C = t_start·85 µA/4 V·1.5 = 166 nF | **220 nF → t_FLT 10.4 ms** |
| UVLO (option B) | R1 = ΔV/21 µA, R2 = 2.5·R1/(VUVL − 2.5) | 95.3 k / 15.4 k → **ON 20.0 V, OFF 18.0 V** |
| OVLO | R3 = ΔV/21 µA, R4 = 2.5·R3/(VOVH − 2.5) | 47.5 k / 4.12 k → **OFF 31.3 V, ON 30.3 V** |
| FET | IPB120N06S4-H1, 60 V, 2.1 mΩ, D²PAK (C536548) | steady state: 20² × 2.1 mΩ × 1.6 = **1.34 W** |

**FET SOA check:**
- Hot-short case: 28.8 V × 2.8 A for 10.4 ms.
- The datasheet gives 1 ms SOA at 30 V ≈ 15 A. Extrapolating with m = 0.346 (TI eq. 15–18) gives 6.7 A at 10 ms; derated to T_C = 75 °C, about 4.5 A.
- Required with 1.3× margin: 3.6 A. **OK.**
- Z_thJC is 0.3 K/W at 10 ms, so the 80 W pulse is only about +24 °C at the junction.

**Enable:**
- UVLO is held low by a 2N7002 whose gate is biased from the bus: 220 k / 100 k gives 7.5 V at 24 V and 9.0 V at 28.8 V.
- BUS_SW_EN pulls that gate down to enable, unless FORCE_OFF is set.
- So the output is **OFF at reset**, and also OFF if the 3.3 V logic dies.

**Other parts:**
- SS56 freewheel diode on the output (inductive cable, Fig. 44).
- 1 µF/100 V at the RS input.
- INA228 (0x44) shares RS. Use ADCRANGE = 0 (±163.84 mV). VBUS reads the main bus, which is the only meter of the bus itself.

---

## 6. Always-on taps, logic power, pre-charge, force-off

**Always-on taps:**
- **+24V_AON → J1 (CTRL):**
  - 0466002.NRHF, 2 A / 63 V fuse (C3105). CTRL draws < 0.5 A and has its own polyfuses.
  - The GH pins are rated 1 A each, × 2.
- **DC tap → J2 (H5):**
  - 0451010.MRL fuse, 10 A / 125 V NANO2 (C44479). It is above the DC board's 6.0 A input eFuse, so it never opens first.
  - Then an NCE60P50K P-FET (−60 V, 28 mΩ) switch, normally on.
  - **Gate network:** 10 k + 10 k divider, BZT52C12 G-S clamp, 47 nF G-S for about 0.5 ms soft turn-on.
  - **Turn-off:** opened by force-off. The gate FET is driven by the latch output ~Q; with no 3.3 V the tap is off.
  - **Loss:** 6² × 42 mΩ (hot) = **1.5 W** worst case in the DPAK.

**Logic power:**
- **LMR16006X (C87080), 24 → 10.0 V:**
  - FB: 0.765 × (1 + 121 k/10 k) = 10.02 V.
  - EN divider 100 k / 8.87 k → starts at 15.1 V (EN threshold 1.23 V).
  - 47 µH, 0.7 MHz: ripple 0.20 A p-p at 28.8 V.
  - Duty 0.35–0.42. Minimum on-time 80 ns is no issue.
  - **Load:** gate drive 30 mA + 3.3 V rail (≈ 40 mA × 3.3/10/0.9 ≈ 15 mA). About 50 mA of the 600 mA rating.
- **TPS563201 (C116592), 10 → 3.3 V:** 33.2 k / 10 k = 3.318 V, 2.2 µH, 2 × 22 µF. Same as CTRL.

**BAT BUS pre-charge** (INTERCONNECT "Inrush when the breaker closes"):
- **Circuit:** BUS → SI2309 P-FET (−60 V) → 2 × 200 Ω 2512 in parallel (100 Ω) → SS16 → BAT.
- **Gate drive:** an AC-coupled one-shot. 1 µF / 1 MΩ on the 2N7002 gate gives about 0.3–0.7 s of conduction per rising edge of PRECHG.
  - So a stuck-high firmware output cannot leave it on.
- **Peak current:** 0.24 A.
- **Time constants:** τ = 100 Ω × C. That is 16 ms for PWR's own BAT-side capacitance and 0.1 s for 1 mF.
- **Worst case (BAT shorted):** 5.8 W for ≤ 0.72 s, about 4 J per pulse, split over two 2512 resistors.
- **BANK side:** BANK closes its DSG FETs once BAT BUS > 0.964 × pack. The pre-charge (toward 24 V) and the charger (CV 21.6 V) both pass that point.
- **PWR BAT-side capacitance:** 2 × 68 µF polymer + 6 × 10 µF/50 V (≈ 4 µF each at 21 V). That is **≈ 160 µF effective (196 µF nominal)**. BANK assumed 1 mF, which is conservative.

**Force-off:**
- **Timer:** TPS3420D (C2066263). PB1 = PB2 = BTN_SYS, TS = VCC → **12.5 s** hold (7.5 s with TS = GND).
  - Its RST pulls the PRE of an SN74LVC1G74 (C70285).
  - Q = FORCE_OFF.
- **What FORCE_OFF does** (independent of the MCU):
  1. LM5069 off.
  2. TS forced cold, so backup and charging stop. On battery this collapses the bus, which is "everything off".
  3. DC tap P-FET opened.
- **Clearing:** firmware pulls FO_CLRN low (TCA P13), or the latch's own 3.3 V power-up clears it (10 k / 1 µF on CLR).
- **CTRL stays alive on mains** (+24V_AON is not switched). CTRL sees FORCE_OFF on J1-9.
- **Why 12.5 s and not 10 s:** TI only offers 7.5 s / 12.5 s for the TPS3420D. 12.5 s leaves the firmware's own 10 s action first.

**NTCs:**
- ADS1115 (0x48): AIN0 PSU A, AIN1 PSU B, AIN2 board hot-spot NTC, AIN3 = 3.3 V / 2.
- AIN3 lets the NTC dividers (10 k 1 % from 3.3 V) be read ratiometrically.
- **Hot-spot NTC:** CMFB103F3950FANT 0805 (C51597), the kit part. Place it between the BQ FETs and the inductor.
- **No series 100 Ω on the NTC leads.** They are analog lines, not logic, and 100 Ω would add about 0.25 °C of error. They have 100 nF filters, and 1 k to the ADC.

---

## 7. Power-loss and thermal table

Ambient inside the 2U electronics bay is assumed to be **50 °C**. Rθ(J-A) on 2 oz, 4-layer copper with thermal vias is an estimate: TDSON-8 ≈ 35 K/W (datasheet 50 K/W on 6 cm² single-sided), D²PAK ≈ 30 K/W, DPAK ≈ 40 K/W.

| Part | Worst case | Loss | Tj est. | At nominal | Notes |
|---|---|---|---|---|---|
| BQ LS FET (each of 2), BSC028N06NS | reverse 17.4 V → 24 V, 503 W (I_bat 30.4 A) | **1.71 W** (cond 0.29 + switching 1.32 + Qoss 0.09) | ≈ 110 °C | 0.79 W at 20.8 V / 300 W | hard-switched boost switch; the hottest FET |
| BQ HS FET (each of 2) | same | **1.14 W** (cond 0.75 + dead-time diode 0.25 + Qrr 0.14) | ≈ 90 °C | 0.49 W | synchronous rectifier |
| BQ FETs, forward | 24 → 21.6 V, 3 A (5 A) | 0.13 (0.23) W HS, 0.03 W LS | — | | charging is light |
| Inductor TMPC1707HP-4R7 | I_rms 30.4 A | **4.5 W typ / 5.1 W max DCR** + core | ΔT ≈ 59 °C → ≈ 110 °C (limit 125 °C) | 1.1 W at 300 W | **hottest part; see risks** |
| RBAT_SNS 2.5 mΩ (4 W, 2512) | 30.4 A | **2.3 W** | hot | 0.58 W | needs a large copper pour |
| RAC_SNS 2.5 mΩ (4 W) | 20.9 A | 1.10 W | | 0.39 W | |
| OR FET BSC014N06NS (each) | 18.8 A | 0.82 W | ≈ 80 °C | | continuous on mains |
| PSU shunt 1 mΩ (each) | 18.8 A | 0.35 W | | | |
| LM5069 FET IPB120N06S4-H1 | 20 A | 1.34 W | ≈ 90 °C | | hot-short pulse +24 °C |
| LM5069 shunt 2 mΩ | 20 A | 0.80 W | | | |
| DC tap P-FET NCE60P50K | 6 A | 1.5 W | ≈ 110 °C | | DC board is usually < 6 A |
| BQ25822 IC | gate drive from external 10 V | < 0.2 W | | | |
| **Board total, reverse 503 W at empty pack** | | **≈ 14 W** (η ≈ 97 %) | | ≈ 5 W at 300 W | |

**Steady-state on mains (19", 585 W):** ≈ 2 × 1.2 W (OR + shunt) + 2.1 W (BUS_SW) + 1.5 W (DC) + charger ≈ 6–7 W.

---

## 8. BOM highlights (JLC/LCSC, stock from the offline DB on 2026-11-16)

| Function | Part | LCSC | Stock | Note |
|---|---|---|---|---|
| Charger | BQ25822RRVR | C52164977 | **1** | likely needs global sourcing (TI/Mouser) |
| Charger FETs ×4 | BSC028N06NS | C148250 | 19 288 | |
| Inductor | TMPC1707HP-4R7MG-D | C357285 | 3 675 | alt PA4344.472NLT C2453762 |
| RAC/RBAT shunts | ASR-K-3-2.5F 2.5 mΩ 4 W | C469429 | 39 438 | |
| OR controller ×2 | LM5050MKX-1 | C473393 | 19 791 | replaces LTC4370 |
| OR FETs ×2 | BSC014N06NS | C113391 | 29 800 | |
| PSU shunts ×2 | FPM253WFR001TML 1 mΩ 3 W | C7420016 | 99 614 | |
| Hot-swap | LM5069MM-2/NOPB | C111822 | 6 421 | |
| Hot-swap FET | IPB120N06S4-H1 | C536548 | 4 911 | |
| Hot-swap shunt | FPM253WFR002TML 2 mΩ 3 W | C7420017 | 144 633 | |
| Power meters ×3 | INA228AIDGSR | — | 0 at JLC | global source; INA226 C49851 fallback (36 V) |
| Expander | TCA9535PWR | C130204 | 8 437 | |
| ADC | ADS1115IDGSR | C37593 | 23 467 | ADS7138 has no JLC stock |
| Push-button timer | TPS3420DDRYT | C2066263 | 56 | DDRYR C1848416; TPS3422EG (7.5 s) C70288 has 8 052 |
| Latch | SN74LVC1G74DCUR | C70285 | 10 342 | |
| 10 V buck | LMR16006XDDCR | C87080 | 51 912 | kit |
| 3.3 V buck | TPS563201DDCR | C116592 | 121 185 | kit |
| DC tap P-FET | NCE60P50K | C130104 | 8 104 | |
| Pre-charge P-FET | SI2309 | C431496 | 71 483 | |
| Mains-sense OR | BAV70,215 | C2501 | 1.5 M | |
| TVS | SMCJ33A (bus), SMCJ26A (BAT), SMBJ33A (PSU inputs) | C438109 / C438106 / C19077586 | | |
| Bulk | ERS1HM471G20OT 470 µF/50 V ×2 | C106666 | 281 934 | THT 10 × 20 mm |
| Polymer | SM686M063F0800 68 µF/63 V 4.1 A ×5 | C44606724 | 6 048 | |
| MLCC | UMK325AB7106KM-P 10 µF/50 V X7R 1210 | C337485 | 216 080 | |
| M4 terminals ×6 | XFCN T44007 | C481455 | 39 022 | custom footprint `pwr:XFCN_T44007_M4` |
| Fuses | 0466002.NRHF 2 A; 0451010.MRL 10 A | C3105 / C44479 | | |
| Connectors | GH12 C272988, GH2 C225118 ×2, PH2 C131337 ×2, Micro-Fit 2×2 C277721 | | | |

---

## 9. Placement notes for layout (superseded by §11, Layout)

**M4 terminals:** put all six on one long edge, facing the PSUs and busbars. Order: PSU A+, GND, PSU B+, BUS_SW+, GND, BAT+, so each power pair is adjacent.
- The T44007 is 9.5 × 11.1 mm, so six of them take about 75 mm of edge.

**High-current paths:** use 2 oz outer layers plus both inner layers as power planes.
1. PSU A/B → shunt → OR FET → BUS.
2. BUS → RAC → BQ stage → L → RBAT → BAT.
3. BUS → RS → LM5069 FET → BUS_SW.
- Make each path 30 A capable: ≥ 8 mm wide on two layers, or polygons. Stitch with via arrays (1–2 A per 0.3 mm via).

**BQ25822 power stage:** follow SLUSG44A §7.4.
- **Buck input loop:** HS drains, LS sources and the BQ_IN ceramics on one side, with minimum loop area.
- **Gate drive:** HIDRV/SW and LODRV/PGND routed as pairs, ≥ 0.5 mm wide.
- **Sense lines:** Kelvin traces for ACP/ACN and SRP/SRN to the shunt pad centres, routed as differential pairs.
- **Paralleled FETs:** keep the two FETs of a pair symmetric. The 0 Ω gate resistors are tuning placeholders.

**Other placement:**
- The LM5069's VIN bypass goes at RS, not at the pin (SNVS452G §11.1). Use the Kelvin sense pattern of Fig. 46.
- Bulk 470 µF cans are THT, 10 mm diameter × 20 mm high. Check height against the shelf/lid in the 2U CAD. If they don't fit, move the bulk onto the IO board, or use 4–6 more SMD polymers.
- **Hottest parts:** L, the BQ LS FETs, RBAT_SNS, the LM5069 FET and the DC P-FET. Spread them along the airflow, and put the hot-spot NTC TH1 between the BQ FETs and the inductor.
- **Logic** (TCA, ADS, INA228s, latch, timer) and the J1/J3–J6 connectors go on the opposite end or edge, away from SW.
- **Mounting:** M3 holes at 4 mm from the corners go to CHASSIS, with 1 nF / 1 MΩ to GND (as on CTRL).

---

## 10. Open questions, risks and what I could not verify

1. **LTC4370 → LM5050:** this is a change to the accepted plan (INTERCONNECT §1 rule 5, README §0) and needs the lead's/Matthew's OK.
   - The sharing is now passive (setpoint trim + droop).
   - If active sharing is wanted, the options are: (a) a sense-line (+S) injection loop per PSU, which needs CN100 +S/−S wired and HRP internals I can't verify; or (b) a discrete LTC4370-style servo on the LM5050 gates. Either is a rev-0.2 item.
2. **BQ25822 VAC pin split:** I tied both VAC pins (32, 33) to the bus and fed ACUV/ACOV from PSU_OR.
   - The datasheet shows the ACUV divider "from VAC", but ACUV/ACOV are plain comparator inputs (85 V).
   - **Confirm with TI E2E or the BQ25822EVM** that an ACUV source different from VAC is supported. It is the mechanism that keeps reverse mode from oscillating.
3. **Switch-over dip:**
   - The bus falls to ≈ 20.5 V before ACUV trips, then needs the reverse-mode start-up time. That time is **not specified**; Fig. 7-9 shows a "quick transfer" but no number.
   - With ≈ 1.2 mF on the bus and a 20 A load, the bus sags 17 V/ms.
   - **Must be measured.** If it is too slow, add bulk capacitance or raise the ACUV trip (that needs the PSUs set to ≥ 24.5 V because of DPM).
4. **Inductor thermal at the 500 W / 17.4 V corner:** 4.5–5.1 W, ≈ 59 °C rise, close to its 125 °C limit.
   - Recommended firmware rule: lower IAC_REV to about 15 A (≈ 360 W) when VBAT < 19 V.
   - Alternatively use a larger inductor with DCR ≥ 3.7 mΩ.
5. **LS FET switching loss** depends on Qsw (12 nC typ, 17 max) and the real gate-driver currents. 1.7 W per FET at the worst corner is an estimate; check by thermal test.
6. **BQ25822 maximum buck duty cycle is not stated.**
   - Charging 24.0 → 21.6 V needs D = 0.90, and with cable drop on the PSU side it could be 0.92.
   - Set the PSUs to 24.0–24.5 V.
7. **BQ25822 availability:** JLC shows stock 1. Plan global sourcing.
8. **INA228:** no JLC stock (global). The INA226 fallback is limited to 36 V.
9. **TS-based arming:** relies on documented behaviour (TS > VBCOLD suspends reverse, TS > VT1 suspends charge). Whether a TS-cold event while armed *but not in reverse* also clears EN_AUTO_REV is not clear from §6.3.4.6.2. Firmware re-writes EN_AUTO_REV after arming either way.
10. **TPS3420D stock is low (56).** The TPS3422EG is a drop-in alternative with 7.5 s (TS = GND) or 0 s; different part, same footprint.
11. **HRP-450 CN100 pin-out and mating housing** were not verified; the Mean Well site was unreachable. J3/J4 expect DC-OK on pin 1 and −V on pin 2, adapted in the harness.
12. **Inductor footprint:** `L_Pulse_PA4344` matches the land data in both the TMPC1707 and PA4344 datasheets.
13. **M4 terminal footprint:** drawn from the XFCN drawing; check the first article.
14. **Pre-charge resistors:** a 4 J pulse into a shorted BAT bus is assumed acceptable for two 2512 1 W resistors. The pulse rating was not verified; firmware must not repeat the pulse if BAT does not rise.
15. **Board area:** 54 × 130 mm did not fit (§11). The board is now 54 × 150 mm with logic on the bottom side.
16. **No PSU-side current share for the 10"** (single PSU), which is fine. The 10" uses the same 500 W backup cap, but INTERCONNECT says the 10" should be held to its PSU rating. Firmware lowers IAC_REV to 12.5 A (HRP-300) or 18.8 A (HRP-450).

---

## 11. Layout (rev 0.1)

**Files:**
- `pwr_layout.py`: placement, keep-outs, power pours, stitching.
- `pcbgen_local.py`: local wrapper around `tools/pcbgen.py`. The shared tool is not edited.

**Run:** `/usr/bin/python3 UPS/PCB/pwr/pcbgen_local.py UPS/PCB/pwr/pwr_layout.py`.
- `--no-route`: placement and pours only.
- `--reuse-ses`: re-import the last `pwr.ses` when only pours or stitching changed.

**Outputs:** `pwr.kicad_pcb`, `drc.rpt`, `pwr-top.png`, `pwr-iso.png`, `fab/` (Gerbers, drill, pick-and-place, BOM, STEP).

**What the local wrapper adds:**
1. It loads the project footprint `pwr:XFCN_T44007_M4`.
2. Per-side keep-outs (`KEEPOUT_F`, `KEEPOUT_B`), so bottom-side parts stay out of the B.Cu power copper.
3. Power pours from merged rectangles (`PWR_RECTS`). They are applied on F.Cu, In2.Cu and B.Cu after routing, at priority 2. Pads connect **solid**, not through thermal spokes.
4. Stitching-via grids on a 1.6 mm pitch per power net, and 4 mm for GND outside the power areas. Every via keeps 0.35 mm from other-net copper and is never placed in a pad.
5. GND pours connect SMD pads solidly (the BQ25822 exposed pad, the FET sources) and THT pads with thermal reliefs.

### 11.1 Board size
**54 × 130 mm did not fit.**
- The 228 footprints need about **6300 mm² of courtyard** (0.35 mm spacing) on a 7020 mm² board. That is 90 % fill before any copper or routing.
- The biggest consumers are the 6 M4 terminals (990 mm²), 5 polymer caps (540), 19 × 1210 MLCC (410), the inductor (370), 6 TDSON FETs (310), 7 × 2512 shunts (275), the 2 THT cans (255), the 4 M3 pads (240) and the D²PAK (210).

**The lead set 54 × 150 mm** (the hard limit of the 10" column). Both sides are used:
- **Top:** the power stage, every FET, the inductor, the terminals, the tall capacitors and all connectors.
- **Bottom** (5 mm standoffs, so parts ≤ 4 mm tall are allowed): the TCA9535, ADS1115, TPS3420, 74LVC1G74, TPS563201 + 2.2 µH, two BQ_IN MLCCs under the HS FET drains, and most 0402/0603 passives.

The 470 µF THT cans stay on PWR.

**Mounting:** 4 × M3 (`MountingHole_3.2mm_M3_Pad_Via`, net CHASSIS) at **(4, 4), (50, 4), (4, 146), (50, 146)** mm, origin top-left, x across the 54 mm width.
- No extra edge holes. The long edges carry the BQ_IN, BAT and BUS pours.
- If the lead wants a mid-board support for the inductor's mass, the least harmful spot is **(50, 66)**, beside the DC tap (DC_OUT pour). That needs a 3 mm cut-out in that pour.

### 11.2 Floor plan (y = 0 at the PSU end)

| y (mm) | Left | Middle | Right |
|---|---|---|---|
| 0–15 | M4 **PSU A+** (13, 7.6) | M4 **GND** (27, 7.6) | M4 **PSU B+** (41, 7.6) |
| 15–33 | 1 mΩ shunt, BSC014N06NS, LM5050, INA228 0x40, SMBJ33A | SMCJ33A bus TVS, BAV70 | mirror for PSU B (INA228 0x41) |
| 33–50 | DC-OK A / NTC A on the edge | 2 × 470 µF, polymer: **bus bulk** | DC-OK B / NTC B on the edge |
| 50–92 | RAC_SNS → 2 BQ_IN polymers → MLCC row → **2 HS + 2 LS BSC028N06NS** (SW between the columns) | BQ25822 (24, 78) with its passives top + bottom; **BUS spine** x 28.5–35 | 10 A fuse + NCE60P50K + Micro-Fit **J12 (DC tap)**; LMR16006 + 47 µH; **J7 (CTRL GH12)** on the right edge (49.4, 84); bottom: TPS563201, ADS1115, TPS3420, latch, TCA9535 |
| 88–115 | 17 mm inductor (11, 97) → RBAT_SNS (11, 112) | BQ_L / BAT polymers | 2 mΩ RS (37, 108) → LM5069 + INA228 0x44 |
| 115–135 | BAT MLCCs, SMCJ26A, pre-charge diode | SS56 | IPB120N06S4-H1 D²PAK (38, 124) |
| 135–150 | M4 **BAT+** (13, 142.4) | M4 **BUS_SW+** (27, 142.4) | M4 **GND** (41, 142.4) |

**BQ25822 power stage loop:** the HS drains sit on the left-edge BQ_IN copper. The input MLCC row (4 × 10 µF/50 V) is 3 mm above the FETs, with two more directly under the HS drains on the bottom. The LS sources go to GND on the right. The SW copper (F.Cu only, about 9 × 20 mm) joins the HS sources, the LS drains and the inductor pad 1. The hot loop is about 10 × 12 mm.

### 11.3 High-current copper (IPC-2152, 2 oz outer = 70 µm, 1 oz inner = 35 µm assumed)

| Net | Current (max) | Narrowest pour width | Layers | Copper cross-section | Current density |
|---|---|---|---|---|---|
| PSU A+ / PSU B+ → shunt | 18.8 A | 11.4 mm | F + In2 + B | 2.0 mm² | 9.4 A/mm² |
| PSUx_IN (shunt → OR FET) | 18.8 A | 12.5 mm (5 mm long) | F + In2 + B | 2.2 mm² | 8.6 A/mm² |
| BUS, top area (OR FETs → bulk → RAC) | 37.6 A (2 PSUs) | 53 mm | F + In2 + B | 9 mm² | 4 A/mm² |
| **BUS spine** (→ LM5069 RS) | 20.9 A | **6.5 mm** | F + In2 + B | 1.14 mm² (≈ 0.95 after cut-outs) | **≈ 22 A/mm²**: IPC-2152 ≈ 15–20 °C rise; the hottest pour |
| BQ_IN (RAC → HS drains) | 20.9 A | 7.1 mm (edge strip) | F + In2 + B | 1.24 mm² | 17 A/mm² |
| SW | 30 A pk | 9 mm | F only | 0.63 mm² | short (≤ 20 mm), FET/inductor pads |
| BQ_L (inductor → RBAT) | 30.4 A | 9.5 mm | F + In2 + B | 1.66 mm² | 18 A/mm² (4 mm long) |
| **BAT** (RBAT → M4) | 30.4 A (32 A) | 19.8 mm | F + In2 + B | 3.5 mm² | 9 A/mm² |
| HS_D (RS → D²PAK tab) | 20.9 A | 13 mm | F + In2 + B | 2.3 mm² | 9 A/mm² |
| BUS_SW (D²PAK source → M4) | 20.9 A | 13.4 mm | F + In2 + B | 2.3 mm² | 9 A/mm² |
| AON_DCF / DC_OUT (DC tap) | 6 A | 5.8 / 8 mm | F + In2 + B | ≥ 1 mm² | ≤ 6 A/mm² |
| GND | all returns | In1 solid plane + F/B/In2 pours | 4 layers | — | 4 mm stitching grid |

- **Measured fill** (copper ÷ rectangle, F / In2 / B; the rest is clearance around other nets and signal wiring):

  | Net | F.Cu | In2.Cu | B.Cu |
  |---|---|---|---|
  | PSU_A | 98 % | 95 % | 99 % |
  | PSU_B | 99 % | 95 % | 99 % |
  | PSUA_IN | 70 % | 90 % | 91 % |
  | PSUB_IN | 76 % | 93 % | 88 % |
  | BUS | 76 % | 74 % | 79 % |
  | BQ_IN | 72 % | 71 % | 77 % |
  | SW (F only) | 95 % | — | — |
  | BQ_L | 84 % | 62 % | 33 % |
  | BAT | 80 % | 87 % | 89 % |
  | HS_D | 67 % | 19 % | 51 % |
  | BUS_SW | 94 % | 96 % | 100 % |
  | AON_DCF | 81 % | 94 % | 95 % |
  | DC_OUT | 63 % | 31 % | 35 % |

- **BUS spine:** during routing there is a no-track/no-via keep-out on F.Cu and B.Cu over x 29–34.5, y 53–103 (`ROUTE_KEEPOUT`), so signals cross the spine only on In2. The spine is solid copper on both outer layers. Without the keep-out, the first routed board had signal tracks cutting the spine on all three layers.
- **Low B/In2 fill is acceptable on these nets:**
  - **HS_D and BQ_L:** the main current path is short and on F.Cu (RS pad 2 → D²PAK tab is 6 mm; inductor pad 2 → RBAT is 4 mm), so the lower B/In2 fill doesn't matter.
  - **DC_OUT** carries ≤ 6 A.
- Each power net's layers are tied by stitching vias, 0.8/0.4 mm on a 1.6 mm grid. About 470 vias at 2–3 A each.
- **Kelvin sensing:** the INA228 / BQ25822 / LM5069 sense pins connect to the shunt pads through the same net copper. The pours therefore merge the sense and power paths near the shunts. Hand-route net-ties at the shunt pad centres in a later revision for full accuracy.

### 11.4 Routing / DRC status
**Router settings:** Freerouting 1.9 through the current `tools/pcbgen.py`.
- `ROUTE_THREADS = 0` (optimiser off), `ROUTE_PASSES = 100`.
- `ROUTE_ROUNDS = 2`: a third round hung twice ("normalization of net failed"). `pcbgen_local.route()` keeps the earlier wiring if a later round produces no `.ses`.
- `EDGE_KEEPOUT = 0.8`.
- In1 is a GND plane, kept off the router through the `PLANE_GND` class.
- In2 is a signal layer during routing and gets power pours afterwards.

**Result (`drc.rpt`, errors): 0 violations, 0 unconnected items.**
- With `--severity-all` there are only warnings: 32 silk_overlap, 9 silk_edge_clearance and 1 silk_over_copper. These are reference designators, cosmetic.
- The schematic-parity warnings that `--severity-all --schematic-parity` prints come from pcbgen's footprint-library naming and its `/` net prefix. All boards show them; they are not connection errors.

**Board statistics:**
- 228 footprints: 155 top, 73 bottom.
- 2465 track segments: F 1070, In2 512, B 883.
- 755 vias, including about 370 stitching vias.

**Layer use:**
- **F.Cu:** parts, signals and power pours.
- **In1.Cu:** solid GND plane.
- **In2.Cu:** signals plus power and GND pours after routing.
- **B.Cu:** bottom-side logic, signals, power pours, and GND elsewhere.

**Router behaviour:** results vary from run to run, so a rebuild can leave 1–4 connections. Rerun the command until `drc.rpt` is clean. `pwr-routed.kicad_pcb` is the routed board before the pours, kept for inspection.

**Renders:** `pwr-top.png`, `pwr-iso.png`. Fabrication files: `fab/` (Gerbers + zip, drill, `pwr-pos.csv`, `pwr-bom.csv`, `pwr.step`).

### 11.5 Open layout items
1. **Kelvin sense lines:** the shunt sense lines run through the pours (see 11.3). Add net-ties at the shunt pads in a hand pass for accurate INA228 / BQ25822 / LM5069 sensing.
2. **0 Ω gate resistors and BTST/snubber positions:** these come from the auto-placer. Review the gate-drive loop lengths in KiCad. The BQ25822 is at (24, 78), next to the FET quad.
3. **Bus bulk:** the 2 × 470 µF THT cans (20 mm tall) stay on PWR. Check their height against the lid in the 2U CAD.
4. **Hole positions** are final as listed in 11.1, for the lead's CAD update (`PWR10_DZ`, standoff holes).
