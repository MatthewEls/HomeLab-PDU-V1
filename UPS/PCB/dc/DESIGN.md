# DC board: barrel-jack outputs (19" 2U), v0.1

Source: `dc_design.py`. Running it writes `dc.kicad_sch`, `dc.kicad_pro` and the project symbol library
`dc.kicad_sym` and the project footprint library `dc.pretty`. Outputs: `erc.rpt` (0 errors, 0 warnings) and
`dc.pdf`. The layout is in §15.

Requirements: README R11 and §5A, and INTERCONNECT.md (board DC, harnesses H5, H8, H12).

## 1. Purpose and block diagram

There are six identical 5.5 × 2.1 mm panel jacks, centre positive. They're wired to this board through
one Micro-Fit 2×6 (H12). **100 W total** across all six, enforced in firmware.

```
H5 24V always-on ─ F1 10A ─ SMBJ33A ─ TPS16630 eFuse (OVP 29.3V / UV 15.9V / 6.0A, IMON) ─ SMBJ28A ─ +24V_P
   +24V_P ─┬─ LMR33630 buck 12V 3A ─────────┬─ TPS16630 1.5A ─ DC1 (12V)
           │                                └─ TPS16630 1.5A ─ DC2 (12V)
           ├─ LM5155 boost 53.5V/48V ~80W ──┬─ TPS16630 1.6A ─ DC3 (53.5V)
           │                                └─ TPS16630 1.6A ─ DC4 (53.5V)
           ├─ TPS55288 #1 (0x74) 5–22V ────── TPS16630 5.0A ─ AUX1
           └─ TPS55288 #2 (0x75) 5–22V ────── TPS16630 5.0A ─ AUX2
H8 (CTRL J4) +24V_DC ─ LMR16006X ─ +3V3 logic: TCA9535 (0x20), ADC128D818 ×2 (0x1D IMON, 0x1F voltages), NTC ×2
```

**State at power-up and reset: everything off.**
- The TCA9535 pins start as inputs, so EN_12V, EN_53V and SHDN_x are held low by pull-downs.
- DC_NRST is pulled **down** on this board. CTRL must drive it high to release the board.
- While NRST is low:
  - all six port eFuses are held in UVLO (their UVLO pins are on NRST);
  - both TPS55288 are in shutdown (EN = NRST), so their registers reset and OE = 0.

Even after NRST goes high, a TPS55288 doesn't switch until firmware sets OE (register 06h, default 0).

**Firmware enable sequence for a port** (R11 "measured back before the port is enabled"):
1. Turn on the rail:
   - 12V: set EN_12V;
   - 53.5V: set EN_53V;
   - AUX: write REF and INTFB (internal feedback ratio, register 04h), then set OE = 1.
2. Read the rail voltage on ADC 0x1F (VS_12V, VS_53V, VS_AUX1, VS_AUX2). It must be within ±3% of the target.
3. For AUX only: check that VS_AUXPx (the jack side) is about 0V, so nothing is back-feeding the jack.
4. Set SHDN_x high.
5. Watch FLT_x (TCA9535, which raises DC_INT) and IMON_x.

The 100W budget is Σ IMON_x × rail voltage. The AUX ports are shed first. A port's eFuse latches off
after a fault (MODE open), and toggling SHDN_x re-arms it.

## 2. Connectors

| Ref | Harness | Part (LCSC) | Pin-out |
|---|---|---|---|
| J1 | H5 from PWR | Molex Micro-Fit 3.0 2×2 vertical 43045-0412 (C277721) | 1, 2 = +24V always-on; 3, 4 = GND (pins 1–2 top row, 3–4 bottom row). PWR agent informed. |
| J2 | H8 from CTRL J4 | JST-GH 8 vertical (C225124) | 1 +24V_DC, 2 GND, 3 GND, 4 SDA, 5 SCL, 6 DC_INT, 7 DC_NRST, 8 GND, MP GND. Same as CTRL J4. |
| J3 | H12 to the jacks | Micro-Fit 3.0 2×6 vertical 43045-1212 (C485572) | Top row 1–6 = + of DC1, DC2, DC3, DC4, AUX1, AUX2. Bottom row 7–12 = the matching returns, so each jack's pair is one column. 5A per pin (8.5A rated). |

Every logic line that leaves the board has a 100Ω series resistor.

**DC_INT:**
- It's an open-drain wire-OR, pulled up at CTRL.
- It's driven by the TCA9535 INT, which fires on any FLT_x, FLT_IN or PG_53V change.
- The ADC128D818 INT pins are left unused because firmware polls the ADCs (see §9).

**I²C:**
- No pull-ups are fitted here; CTRL fits 2.2k per mux segment.
- There's a DNP 2.2k pair on the board, as the brief asks.
- The TPS55288 I²C high threshold is 1.2V (datasheet "Logic interface"), so it works with the 3.3V bus.

## 3. Input protection and the 36/38V parts (LMR33630, TPS55288)

The two parts in question:
- **LMR33630:** VIN is rated 36V operating, **38V absolute maximum** (datasheet §7.1).
- **TPS55288:** VIN is rated 36V operating, **40V absolute maximum** (§6.1).

The SMBJ33A that CTRL uses on its own 24V input clamps at up to 53V, so a TVS alone can't protect these
two parts. Instead, everything except the logic supply sits behind an **input eFuse with overvoltage
cut-off**, and that eFuse is rated 60V (67V absolute maximum, 75V for 10ms).

**Chain:** F1 → SMBJ33A → TPS16630 (OVP) → SMBJ28A → +24V_P

**TPS16630 UVLO/OVP divider** (TPS1663 §9.2.2.2, Eq. 11/12, V_OVPR = V_UVLOR = 1.2V):
- Resistors: R1 = 226k, R2 = 8.45k, R3 = 10k, so R_total = 244.45k.
- OVP = 1.2 × 244.45 / 10 = **29.3V**. The bus maximum is about 26V.
- UV = 1.2 × 244.45 / 18.45 = **15.9V**.
- The divider draws 98µA from 24V.

**Second TVS on the protected node (SMBJ28A):**
- Standoff 28V, breakdown 31.1V minimum.
- It doesn't conduct below the 29.3V OVP point.
- It absorbs what gets through during the eFuse's OVP response (µs) at low current.
- At that current it clamps about 32–34V, which is under the 36V operating rating.

**Margin:**
- The protected node is held at ≤ 29.3V in steady state.
- That gives 8.7V of margin to the LMR33630's 38V absolute maximum, and 10.7V to the TPS55288's 40V.
- **This is why the kit's LMR33630 is kept rather than switching to a 60V buck.** The alternative,
  TPS54360B (60V, C524806, plentiful), only helps the 12V rail; the AUX converters need the
  protection anyway.

**Current limit:**
- R_ILIM = 3.0k gives I_OL = 18 / 3.0 = **6.0A** (Eq. 6). The datasheet table gives 5.58–6.42A at 3k.
- At 100W out the input is about 107W, which is 4.46A at 24V and 4.9A at 22V. That leaves at least 14% margin.
- This is the **hardware back-stop for the 100W firmware budget**. Without it, the converters could
  deliver about 36 + 80 + 2 × 100W.
- MODE = GND, so it auto-retries.

**Other settings:**
- **dVdT:** 47nF. t = 20.8e3 × 24 × 47n = 23.5ms (Eq. 2). That charges about 450µF of downstream
  capacitance at 0.46A.
- **IMON:** 15k gives 6A → 2.51V (Eq. 9, 27.9µA/A), which is 1.5mA per LSB on the ADC.
- **F1:** 0458010.DR, 10A fast, 63V, 1206 (C187564). It only blows if the eFuse fails short.
  10A ≥ 1.25 × 6A continuous.

The logic feed +24V_DC (H8, already behind CTRL's 0.5A polyfuse and TVS) gets its own SMAJ33A. Its only
load is the 60V LMR16006.

## 4. 12V rail: LMR33630ADDA (C841384), 400kHz

Values from TI Table 9-2, row "400 kHz, 12V", checked with the design procedure in §9.2.2:

**Feedback** (Eq. 3, VREF = 1.0V):
- RFBT = 100k, RFBB = 9.09k.
- Vout = 1.0 × (1 + 100 / 9.09) = **12.00V**.

**Inductor** (Eq. 4, K = 0.3, I = 3A, VIN max 29.3V):
- L_min = 19.7µH. Table 9-2 gives 15µH; **15µH** was chosen (SRP7050TA-150M, Isat 6A, 81mΩ, C2045384).
- Ripple: 0.80A at 20V, 1.00A at 24V, 1.18A at 29.3V.
- Peak at 3A load is 3.6A.
- Isat 6A > the high-side current limit maximum (ISC_max = 5.05A), so a short won't saturate the core.

**Capacitors:**
- **Cout:** 4 × 22µF/25V 1210 (table value; about 50µF effective at 12V).
- **Cin:** 2 × 10µF/50V 1210 + 220nF (table: 10µF + 220nF; doubled for the 3A input ripple of
  IOUT/2 = 1.5A rms).
- CBOOT 100nF, CVCC 1µF, CFF open (table).

**Enable:** EN_12V comes from TCA9535 P00, with a 100k pull-down (EN threshold about 1.2V). PG isn't used;
the rail is measured on the ADC instead.

**Load:**
- Two ports at 1.5A = 3A, which is the converter's rating.
- Loss at 3A is about 2.2W (η ≈ 94%, datasheet efficiency curve for 12V out at 400kHz).
- At 1A it's about 0.9W.

## 5. 53.5V rail: LM5155 boost (C545416) + AOD66923 (100V, 11mΩ, TO-252)

The design follows the LM5155 datasheet §9/§10 and TI's "How to Design a Boost Converter Using LM5155"
(SNVA824).

**Specification:**
- VIN 20–29.3V (24V nominal).
- VOUT 53.5V (48V option).
- IOUT 1.5A, which is 80W.
- fsw 300kHz.
- Vf of the diode ≈ 0.6V.

**Operating points:**

| VIN | D = 1 − VIN/(VOUT+Vf) | I_in (η 94%) | ΔI_L (22µH) | I_peak |
|---|---|---|---|---|
| 20V | 0.630 | 4.27A | 1.91A | 5.22A |
| 24V | 0.556 | 3.56A | 2.02A | 4.57A |
| 29.3V | 0.458 | 2.91A | 2.04A | 3.93A |

**RT** (Eq. 5): 2.21e10 / 300k − 955 = 72.7k → **73.2k**. D_max at this RT is about 92%, and the worst
case is D = 0.63.

**Inductor:**
- **22µH** gives a ripple of 45–57% of I_in, inside TI's recommended 30–70%.
- Part: SRP1265A-220M, Isat 12A, Irms 9A, 32.5mΩ (C2041465).
- The RHP zero is f_RHP = R·D'² / (2πL) = 35.7Ω × 0.137 / (2π × 22µ) = **35.3kHz** (at VIN 20V).

**Current sense and slope** (SNVA824 Eq. 5–10; V_CLTH = 100mV, I_SLOPE = 30µA):
- Rs_max with no external slope = 1.66 × 40mV × L × fsw / (VOUT − VIN_min) = 13.1mΩ.
- **Rs = 12mΩ** (PA2512FKF070R012E, 1W, C914838).
- That alone would give I_lim = 8.3A. Adding **RSL = 680Ω plus RF = 100Ω (780Ω total)** lowers it
  (Eq. 10): I_lim = (0.1 − 30µA × 780 × D) / 0.012 = **7.10A at 20V, 7.25A at 24V, 7.44A at 29.3V**.
- That is 36% above the 80W peak at 20V. It's below Isat (12A) and the FET and diode ratings.
- **Slope check** (Eq. 8):
  - Ramp = (40mV + 30µA × 780) × fsw = 19.0kV/s.
  - Required = 0.5 × 1.2 × Rs × (VOUT + Vf − VIN) / L = 11.2kV/s at 20V.
  - The ramp exceeds the requirement, so there's no subharmonic oscillation.
- **CS filter:** RF = 100Ω, CF = 220pF. That is below the Eq. 11 maximum of (1−D) / (3·RF·fsw) = 4.1nF.

**Output voltage** (Eq. 14, VREF = 1.0V):
- The string is 54.9k + 470k on top and 10k on the bottom.
- JP1 open: 1 + 524.9 / 10 = **53.49V**.
- JP1 closed (shorts the 54.9k): 1 + 470 / 10 = **48.0V**.
- The top resistors are 0603 (75V rating).
- Internal OVP is 110% of the set point (107–113%): **58.8V** at 53.5V and 52.8V at 48V.

**Soft start** (Eq. 3): CSS = 100nF gives tSS = 100n / 10µ × (1 − 24 / 53.5) × 1V = **5.5ms**.

**Compensation** (SNVA824 Eq. 22–27; gm 2mA/V, G_COMP 0.142):
- fc = f_RHP / 5 = 7.1kHz; **6kHz** was chosen.
- COUT is about 50µF effective: 6 × 2.2µF/100V X7R at 53V (about 6µF), plus the 47µF/100V
  electrolytic, whose ESR also damps.
- RCOMP = 2π·COUT·Rs·VOUT²·fc / (G_COMP·gm·VIN_min) = 11.4k → **11.3k**.
- fz = √(fc · 2 / (2π·COUT·R_LOAD)) = 1.03kHz, so CCOMP = 13.6nF → **15nF**.
- CHF puts a pole at fsw/2: 94pF → **100pF**.

**Output capacitors:**
- RMS ripple current = IOUT × √(D/D') = 1.96A at 20V. It's shared by 6 × 2.2µF/100V 1210 (C153036),
  plus 100nF/100V and the 47µF/100V 10 × 10 electrolytic (RVT2A470M1010, C87862).
- Ripple ≈ IOUT·D / (fsw·C) = 0.46V p-p with ceramics only, and less with the electrolytic. That's
  under 1% of 53.5V.

**Diode:**
- SS10100-SMC, 100V 10A (C908692).
- Average current = IOUT = 1.5A, so P ≈ 0.6V × 1.5A = 0.9W.
- 100V gives margin over 58.8V OVP plus ringing.

**FET:**
- AOD66923: 100V, 11mΩ, Qg 35nC.
- Gate charge × fsw = 10.5mA, against the 35mA VCC limit (VCC = 6.85V gate drive).

**Enable:** EN_53V (TCA9535 P01) → 10k → UVLO pin, with 100k to GND. That gives 3.0V when on, against
the 1.5V UVLO threshold. PGOOD goes to TCA9535 P17.

**Losses at 80W, 24V** (Eq. 19–33):

| Loss | Value |
|---|---|
| FET conduction | 0.11W |
| FET switching (tr + tf ≈ 35ns) | 1.0W |
| Diode | 0.9W |
| Inductor DCR | 0.41W |
| Rs | 0.08W |
| Gate | 0.07W |
| **Total** | **≈ 2.6W, η ≈ 96–97%** |

Expect η ≈ 95% and **about 4W** on real hardware, from core loss and a slower FET edge. The FET + diode
+ inductor cluster is the board's hottest spot, so **NTC_BOOST** sits there.

A boost passes VIN through when it's off: the 53.5V rail sits at about 23.4V. That's why the firmware
checks VS_53V before enabling DC3 and DC4.

## 6. AUX: one TPS55288 per port

**Why not one shared converter:** the two jacks need independent voltages. A shared converter would
force both AUX jacks to one voltage, and the second jack would then be just another fixed output.

**Datasheet:** TI's datasheet calls the TPS55288 RPM a 16A buck-boost with the boost-leg MOSFETs
integrated. The **buck leg needs two external N-FETs** (DR1H/DR1L, Figure 8-1). Here those are two
single **BSC093N04LS G** per converter (Infineon, 40V, 9.3mΩ at 10V, logic level, TDSON-8 5 × 6,
C148252). v0.1 of the schematic used one dual SO-8 (NCE40ND0812S). I changed it during layout: in a
dual SO-8 the high-side source and the low-side drain sit on opposite sides of the package, which forces
the switch node around the part. With two singles the switch node (SW1) is one short copper area.

**Fixed settings:**
- **FSW** (Eq. 3): 1000 / (0.05 × 400kHz) = 50k → **49.9k** (400kHz). TI recommends ≤ 500kHz at high current.
- **MODE** (Table 7-2): AUX1 6.19k = internal VCC, 0x74, PFM. AUX2 24.9k = internal VCC, 0x75, PFM.
- **EN/UVLO** = NRST (3.3V when released; logic-high threshold 1.15V, enable/UVLO 1.23V). Input
  undervoltage is handled by the input eFuse (15.9V).
- **DITH/SYNC** = GND (no dithering). CDC is 100k to GND as in Figure 8-1; the internal CDC (cable-droop
  compensation) is set to 0V by default. VCC has 10µF (more than 4.7µF is required). BOOT1 and BOOT2
  have 100nF each.
- **Output voltage:** set by I²C with internal feedback. INTFB = 11b (ratio 0.0564) gives 0.8–22V in
  20mV steps (Table 7-8). The default after reset is 5.0V with **OE = 0**.

**Inductor** (Eq. 9/10/12):
- At 400kHz, L must be > 1.2 / fsw = 3µH.
- **6.8µH** was chosen (MWSA1004S-6R8MT, Isat 12A, 8.5A heat, 25mΩ, C408485).
- Buck worst-case ripple (VIN 29.3V, VOUT 14.65V): (29.3 − 14.65) × 14.65 / (6.8µ × 400k × 29.3) =
  **2.69A**. At 5V out it's 1.52A.
- Boost (VIN 20V → 22V, 5A): IL_dc = 22 × 5 / (20 × 0.95) = 5.79A, ripple 0.67A.
- 4.7µH would give 3.9A of buck ripple at 24–29V in. TI's example uses 4.7µH because its input stops at 20V.

**Current limits:**
- **ILIM** (Eq. 5): 330000 / 41.2k = **8.0A** average inductor current. That's above the 5.8A worst
  boost-mode IL and below Isat.
- **Output current limit** (Eq. 18): Rsns = 10mΩ (25121WF100MT4E, C127692). The IOUT_LIMIT register
  reaches up to 63.5mV, which is 6.35A. Firmware sets it per port, and the port eFuse (5.0A) is the
  hard ceiling.

**Compensation** (Eq. 19–26; R_SENSE 0.055Ω, G_EA 190µA/V, ratio 0.0564):
- Worst corner is boost mode at 20 → 22V, 5A: D = 0.09, R_LOAD 4.4Ω.
- f_RHPZ = 4.4 × 0.83 / (2π × 6.8µ) = 85kHz. fc = 10kHz, under both fsw/10 and f_RHPZ/5.
- COUT effective is about 40µF (4 × 22µF/35V X5R at 22V).
- RC = 2π · R_SENSE · COUT · fc / ((1 − D) · ratio · G_EA) = 14.2k → **14.3k**.
- CC = R_LOAD · COUT / (2 · RC) = 6.2nF → **6.8nF**.
- CP = R_ESR · COUT / RC < 10pF, so it's left open (a DNP 10pF footprint is kept).

**Capacitors:**
- **Cin:** 4 × 10µF/50V 1210 + 100nF per converter. That's about 20µF effective, TI's starting point.
  RMS = IOUT/2 = 2.5A worst case.
- **Cout:** 4 × 22µF/35V before the shunt, plus 1 × 22µF/35V after it.
- Output ripple in boost mode (Eq. 17): 5 × (1 − 20/22) / (40µ × 400k) = 28mV.
- VOUT is rated 25V absolute maximum, so the caps are 35V parts.

**Losses** (estimate: FETs at 1.3 × Rds hot, switching 20ns edges, inductor DCR, internal boost leg, shunt):

| Operating point | Loss | Efficiency |
|---|---|---|
| 19V / 3.2A | ≈ 1.4W | ≈ 98% |
| 12V / 5A | ≈ 2.8W | ≈ 95% |
| 5V / 5A | ≈ 2.8W | ≈ 90% |

The 5V / 5A case is the AUX hot case. **NTC_AUX** sits between the two AUX power stages.

## 7. Port eFuses: 6 × TPS16630PWPR (C1849461)

Common settings:
- UVLO = NRST, so all ports are off in reset.
- SHDN from the TCA9535 with a 10k pull-down. SHDN's open-circuit voltage is 2.7V and it leaks −10µA,
  so 10k holds it at 0.1V, under V_SHUTF = 0.8V. The TCA's 3.3V output is above V_SHUTR = 2V.
- MODE open, so a fault latches the port off.
- FLT has a 10k pull-up to 3.3V and goes to the TCA9535.
- dVdT = 22nF: 24.5ms ramp at 53.5V, 5.5ms at 12V. At 53.5V that's 0.22A of inrush into 100µF.
- **Output:** SS110 (100V 1A) clamps negative swings from unplugging an inductive cable, plus
  1µF/100V. Input: 100nF/100V.
- **IMON:** IMON pin → resistor to GND (with 1nF) → ADC 0x1D.

| Port | Rail | R_ILIM → I_OL (Eq. 6: 18/R) | OVP (10k bottom, Eq. 11) | R_IMON → ADC full scale |
|---|---|---|---|---|
| DC1, DC2 | +12V | 12k → **1.50A** (README limit 1.5A) | 105k → **13.8V** | 45.3k → 2.03A (0.5mA/LSB) |
| DC3, DC4 | +53V | 11.3k → **1.59A** (SG108PE needs 1.31A; README 1.4A) | 475k → **58.2V** | 45.3k → 2.03A |
| AUX1, AUX2 | VAUX1/2 | 3.6k → **5.0A** | 182k → **23.0V** (AUX max 22V) | 16.5k → 5.56A (1.4mA/LSB) |

- The IMON gain is only specified from 0.6A upwards (±8%). Below that, firmware should treat the reading
  as approximate.
- The 53.5V port OVP (58.2V ±2%) sits just under the boost's own OVP (57.2–60.5V), so the port cuts
  off first.
- The TPS1663 OUT pin is rated 67V absolute maximum.

**Not covered in hardware: reverse feed.** The eFuse FET's body diode conducts from OUT to IN. A
foreign supply plugged into a jack therefore back-feeds the rail. Firmware checks VS_AUXPx on the AUX
ports before enabling; see the risks in §10.

## 8. Logic, ADCs and sensing

**3.3V supply:** LMR16006XDDCR from +24V_DC, the same part as CTRL.
- Vout = 0.765 × (1 + 33.2k / 10k) = 3.30V.
- ~SHDN divider 100k / 8.87k starts it at 15.1V.
- L: by the datasheet's equation, K = 0.4 gives 17.4µH; **22µH** was used (SWPA4030S220MT, C83472),
  giving 0.19A ripple.
- SS16 catch diode; Cout 2 × 22µF.
- The load is about 30mA (TCA9535, 2 × ADC, NTCs, pull-ups).

**TCA9535 (0x20):**
- **Outputs:** P00 EN_12V, P01 EN_53V, P02–P07 SHDN_DC1…DC4, SHDN_AUX1, SHDN_AUX2.
- **Inputs:** P10–P15 FLT_DC1…AUX2, P16 FLT_IN, P17 PG_53V.

**ADC128D818 (C139062):** use mode 1 (8 single-ended inputs) and the internal 2.56V reference.

| Ch | 0x1D (A1 = L, A0 = L) | 0x1F (A1 = L, A0 = H) | Divider / full scale |
|---|---|---|---|
| IN0 | IMON_DC1 | VS_IN (+24V_P) | 110k/10k → 31V (7.5mV/LSB) |
| IN1 | IMON_DC2 | VS_12V | 56k/10k → 17V |
| IN2 | IMON_DC3 | VS_53V | 240k/10k → 64V (15.6mV/LSB) |
| IN3 | IMON_DC4 | VS_AUX1 (converter output) | 100k/10k → 28V (6.9mV/LSB) |
| IN4 | IMON_AUX1 | VS_AUX2 | 100k/10k |
| IN5 | IMON_AUX2 | VS_AUXP1 (jack side) | 100k/10k |
| IN6 | IMON_IN | VS_AUXP2 (jack side) | 100k/10k |
| IN7 | NTC_BOOST | NTC_AUX | 10k pull-up to 3.3V: 1.65V at 25°C, 0.28V at 100°C |

- The dividers use 1% resistors. Calibrate them once in firmware at 24V, 12V and 53.5V.
- Each input has 100nF (τ ≈ 1ms).
- NTCs: 10k B3950 1%, 0603 (SDNT1608X103F3950FTF, C279936).

## 9. ERC and footprints

`erc.rpt`: **0 errors, 0 warnings.**

**TPS55288 footprint:** `dc:Texas_RPM0026A_VQFN-HR-26_4x3.5mm` in `dc.pretty`. `dc_design.py`
(`RPM_PADS` / `write_footprints`) generates it from TI's land-pattern drawing 4224618/A (datasheet p.53):
- 23 perimeter pads, 0.25mm wide, 0.5mm pitch. Side pads are 0.6 or 0.725 long; the bottom row is 0.625
  and the top row 0.675.
- The four L-shaped corner pads (1, 7, 13, 19) are each drawn as two overlapping rectangles with the same
  number.
- Three centre bars, 0.375 × 1.425 (24 PGND, 25 SW2, 26 VOUT).
- The pad numbers 1–26 match the symbol (checked by loading the footprint). Body 4.0 × 3.5mm; courtyard
  ±2.45 × ±2.2mm.

**LM5155 footprint:** the KiCad `WSON-12-1EP_3x2mm_P0.5mm_EP1x2.65` matches TI DSS0012B's example board
layout exactly: 12 × (0.5 × 0.25) pads at ±0.95mm, 0.5mm pitch, and a 1 × 2.65mm EP as pad 13.

**Pad check:** every part was checked symbol pin → footprint pad, with no missing pads.

The project has `sym-lib-table` (`dc` → `dc.kicad_sym`) and `fp-lib-table` (`dc` → `dc.pretty`).

**ADC128D818 INT pins:** left unconnected. The KiCad symbol types them as push-pull outputs, which ERC
won't allow on the wire-OR DC_INT. Firmware polls the ADCs for the power budget anyway. If interrupts
are wanted later, add a 0Ω link to DC_INT; the part's INT is open-drain.

## 10. BOM highlights

| Part | Qty | LCSC | Stock (JLC DB) | Note |
|---|---|---|---|---|
| TPS16630PWPR eFuse | 7 | C1849461 | 977 | extended |
| TPS55288RPMR | 2 | C9900282637 | **0 at JLC** | global-sourced (TI / Mouser / DigiKey) |
| LM5155DSSR | 1 | C545416 | 6093 | |
| LMR33630ADDAR | 1 | C841384 | 34k | |
| LMR16006XDDCR | 1 | C87080 | 52k | kit part |
| TCA9535PWR | 1 | C130204 | 8.4k | kit part |
| ADC128D818CIMTX | 2 | C139062 | 2.6k | |
| AOD66923 100V FET | 1 | C485687 | 23k | |
| BSC093N04LS G (AUX buck leg) | 4 | C148252 | 4.9k | |
| SS10100-SMC | 1 | C908692 | 24k | |
| SRP1265A-220M 22µH | 1 | C2041465 | 6.3k | |
| MWSA1004S-6R8MT 6.8µH | 2 | C408485 | 2.5k | |
| SRP7050TA-150M 15µH | 1 | C2045384 | 1.7k | |
| 0458010.DR 10A fuse | 1 | C187564 | 4.0k | |
| Micro-Fit 2×2 / 2×6 vertical | 1 + 1 | C277721 / C485572 | 10k / 5.6k | |
| JST-GH 8 | 1 | C225124 | | kit part |

Passives were picked automatically into `passives.json`.

## 11. Size and placement (70 × 74mm target, 4-layer, 2oz)

**Edges:**
- J1 (H5 power in) and J3 (H12 to the jacks) on the edge facing the right-hand rear panel.
- J3 is 21.65mm long. Keep J1 and J3 on the same edge so the high-current loop is short.
- J2 (GH8 to CTRL) on the edge towards CTRL.

**Power flow:** J1 → F1/TVS/input eFuse → a +24V_P plane on an inner layer → the three converter
groups → six eFuses in a row next to J3.

**Placement:**
- **53.5V boost** (hottest): place it at the edge with the most airflow from the top fans. Put
  NTC_BOOST (TH1) between Q1 and D5.
- **Keep the switching loops tight:**
  - Boost: Q1 → Rs → PGND, and D5 → output caps → PGND.
  - TPS55288: the HS/LS FETs → Cin, and SW2 → VOUT caps. Follow TPS55288 §10 (layout guidance).
- **Two AUX stages:** place them side by side, with NTC_AUX (TH2) between them.

**Copper and vias:**
- Use thermal vias under every eFuse PowerPAD, U7's EP, LMR33630's EP and both TPS55288.
- 2oz outer copper. Size +24V_P and GND for 6A.
- Size J3 traces for 5A (AUX) and 1.6A (others).

**Mounting:** 4 × M3 at 4mm from the corners, on CGND (1M ‖ 1nF to GND, same as CTRL).

**Component area:** the board is dense. About 36 power ICs, inductors and big caps, plus 7 HTSSOP-20
eFuses. The 22µH inductor alone is 13.5 × 12.5mm. If 70 × 74 doesn't fit, put the eFuse row and the
ADCs on the bottom side.

## 12. Jack stickers (`stickers/dc_port_stickers.svg` already has these labels)

| Jack | Sticker |
|---|---|
| DC1, DC2 | **12V** (1.5A max) |
| DC3, DC4 | **53.5V** (1.6A max). Use the **48V** sticker instead if JP1 is closed. |
| AUX1, AUX2 | **AUX** (5–22V, set in the web UI / OLED). An optional second sticker can show the configured voltage (5 / 9 / 12 / 15 / 19 / 20 / 24 exist on the sheet; 24V is NOT reachable: AUX max 22V). |

All jacks are centre positive, 5.5 × 2.1mm.

## 13. Efficiency and thermal at 100W

Typical full-budget mix: ER605 12V 12W, SG108PE with PoE load 53.5V 70W, AUX 12V 1.5A 18W.

| Block | Out | η (est.) | Loss |
|---|---|---|---|
| 12V buck | 12W | 92% | 1.0W |
| 53.5V boost | 70W | 95% | 3.7W |
| AUX | 18W | 94% | 1.1W |
| Port eFuses (31mΩ each) | | | 0.1W |
| Input eFuse at 4.5A | | | 0.6W |
| Fuse, shunts, logic | | | 0.5W |
| **Total** | **100W** | **≈ 93.5%** | **≈ 7W** |

**Input:** ≈ 107W, which is 4.46A at 24V.

**Worst concentrated case:** the 53.5V rail at 80W (≈ 4W) plus 5V/5A AUX (≈ 2.8W) is about 8W.

**Thermal:**
- **Still air is not acceptable.** Dissipating about 7–8W from a 70 × 74mm board gives roughly 60–80°C rise.
- With the chassis fans' airflow (h ≈ 30–50 W/m²K) the board rise is about 15–25°C, plus about 30–40°C
  local rise at the boost FET and diode.
- Firmware should derate:
  - at NTC > 85°C, shed AUX, then cap the 53.5V ports;
  - at NTC > 100°C, turn everything off.
- The top fans must run whenever the DC load is above about 40W.

## 14. Open questions and risks

1. **TPS55288 sourcing and footprint.**
   - There's no JLC stock (global-sourced).
   - The footprint is drawn here from TI's drawing (§9). It needs a second check against TI's
     RPM0026A drawing before fab.
   - Fallback: TPS552892 (8A, 36V, C19272254 has 4 in stock) has a different pin-out, so it would need a re-spin.
2. **The TPS55288 shuts down with NRST,** and its I²C pins may load the bus while its VCC is off.
   - This only happens on the DC mux segment, and only while NRST is low.
   - Confirm on the bench. If it's a problem, tie EN to +3V3 and rely on OE = 0 plus the eFuses.
3. **Reverse feed through the eFuse body diode** (a foreign supply plugged into a jack) is not blocked
   in hardware.
   - The AUX converter VOUT is rated 25V absolute maximum, and the LMR33630's output faces any external
     voltage up to 38V.
   - For v0.2, consider an ideal-diode / back-to-back FET per port, e.g. the TPS2663 family, or
     TPS1663 + an LM74700 FET.
4. **AUX FET drive.** The TPS55288 drives the external FETs from its 5.2V VCC. BSC093N04LS G is
   specified at 4.5V (logic level). The 5V/5A loss estimate assumed about 20mΩ, which is pessimistic for
   this part.
5. **Inductor footprints are near-equivalents.**
   - SRP1265A on `L_Bourns_SRP1245A`, and SRP7050TA on `L_Bourns_SRP7028A`. Same body size, but check
     the land pattern against the Bourns datasheets.
   - LM5155: checked against TI DSS0012B, matches (§9).
6. **Compensation values are first-pass calculations.**
   - LM5155: fc 6kHz. TPS55288: fc 10kHz at the boost corner.
   - Verify with TI's quick-start calculators and a bench Bode or load-step test, especially TPS55288
     at 5V out, where buck-mode gain is highest.
7. **Bus voltage on battery.** This design assumes the BQ25822 reverse mode holds the bus at about
   22–24V.
   - **PWR has confirmed:**
     - The H5 pin-out matches J1 here.
     - PWR's end has a 10A NANO2 fuse and an NCE60P50K P-FET soft switch (0.5ms turn-on).
     - The always-on bus briefly sags to about 20.5V at each mains failure, before the BQ25822 boost
       takes over.
   - At 20.5V and 100W the input draws 5.2A. That's under the eFuse's 5.58A minimum limit and well
     above its 15.9V UV point, so the ports ride through the sag.
   - If the bus ever sits at 17–19V instead:
     - 100W would need ≥ 5.8A, which hits the eFuse limit;
     - the boost peak would rise to 6.4A.
8. **100W budget in firmware.** Σ IMON × V has the ±8% IMON error. The input IMON (IMON_IN) is the
   better total-power figure; use it as the primary measure.
9. **The 53.5V port eFuses get only 1.6A** while the boost can make about 7A peak inductor current.
   A short on DC3 latches DC3 off (MODE open), and the boost keeps the other port up. Good, but verify
   that the boost's own current limit doesn't trip on the DC3 short transient.
10. **Size.** 70 × 74mm with this BOM is tight (§11). The lead should check against the CAD envelope.
11. **No per-port LED.** Status comes from the OLED / web UI, as in README §5A.

## 15. Layout (v0.1)

**Files:**
- `dc_layout.py`: placements, net classes, keep-outs, pours, locked power copper.
- `pcbgen_local.py`: a wrapper around the shared `tools/pcbgen.py`, copied from BANK's. It loads `dc.pretty`,
  and before routing draws the locked `POWER_TRACKS` and `POWER_VIAS`.
- `dc.kicad_dru`: the HV exceptions.

Run: `/usr/bin/python3 UPS/PCB/dc/pcbgen_local.py UPS/PCB/dc/dc_layout.py [--no-route]`

**Board and layers:**
- **70 × 74mm, 4 layers, 2oz outer.**
- **F.Cu:** components and power copper.
- **In1:** solid GND plane, with no tracks.
- **In2:** signals plus the locked power runs.
- **B.Cu:** port eFuses, ADCs, TCA9535, the 3.3V logic buck, and passives.
- M3 holes at (4,4), (66,4), (4,70), (66,70).

**It fits:** 254 footprints, 104 of them on the back, with no courtyard overlaps.

### Placement

Origin top-left; the bottom edge is the harness edge.

| Area | Parts | Notes |
|---|---|---|
| Bottom edge | J3 (H12, 2×6, pin 1 at 12, 63.5), J1 (H5, 2×2, pin 1 at 52, 63.5) | THT, vertical |
| Left edge | J2 (H8 GH8 to CTRL) at (3.6, 40) | |
| Top-left: 53.5V boost | Q1 (TO-252, leads left, drain tab right), L3 to its right (pad 2 = SW on the tab), D5 (SMC) straight below the tab (A up, K down), R55 below Q1's source lead, C46–C51 + C53 under D5's cathode, U7 above Q1's gate | Hot loop Q1 tab → D5 → C46–C51 → GND → R55 → Q1 source fits in about 12 × 15mm. NTC TH1 between Q1 and D5 |
| Middle-left: 12V buck | U6 (HSOP-8), L2, Cin C29/C30 under U6, Cout C34–C37 right of L2 (GND pads via-in-pad to In1) | |
| Top-right: AUX1, then AUX2 below | Cin column (4 × 10µF) at x = 33 → HS FET over LS FET (both rot 90: drain tab up, sources down) → L4/L5 → U8/U9 → VOUT caps → 10mΩ shunt | NTC TH2 between the two stages |
| Right column: input | J1 → F1 → D1 → U1 (input eFuse, rot 90: IN pins face F1, OUT pins face C5) → C5 / D2 / C6, C7 | |
| Lower middle (front) | TCA9535 at (47.5, 53), the +53V OVP resistors and HF caps of the 53.5V eFuses (R81/C94, R85/C98), C101 | |
| Back | Port eFuses rot 180 (IN pins right, OUT pins left with the SS110 clamp beside them), in columns at x = 10.0 / 24.25 / 38.5 (14.25mm pitch, which leaves a routing channel beside every IN side). Row A (y 44.5): DC2, DC3, DC4. Row B (y 54, next to J3): DC1, AUX1, AUX2. Each eFuse's OVP/ILIM/IMON/dVdT parts sit next to it. The two ADC128D818 are at x = 50.6, the 53.5V feedback divider + JP1 + the VS_53V divider top are next to the +53V vias at (20.4 / 21.8, 24.6), and the 3.3V logic buck is under the 12V buck | No through-hole via array in the port eFuse footprint, so no vias land under front parts |

### Net classes and creepage

| Class | Nets | Width / clearance |
|---|---|---|
| **HV** | +53V, SW_B, PORT_DC3/4, FB_B_TAP | 0.4mm / **0.6mm**. IPC-2221B B2 (external, uncoated, 51–100V) is 0.6mm. |
| Power | +24V_IN, +24V_F, +12V, PORT_DC1/2, PORT_AUX*, SW_12V, RS_B | 0.5mm / 0.2mm |
| Supply | +24V_P, +24V_DC, +3V3, GND, VO_*, VAUX*, SW1_*, SW2_* | 0.25mm / 0.13mm, via 0.5/0.25mm. These nets reach 0.25mm pins (TPS55288 VIN/ISN/SW, LM5155 BIAS), so they route narrow. The locked copper and pours carry the current. |
| Default (signals) | everything else | **0.15mm / 0.13mm, via 0.5/0.25mm** (set by `DEFAULT_CLASS` in the layout, applied by `pcbgen_local.py`). pcbgen's 0.2/0.15/0.6 defaults left 20–40 connections unrouted on this board; JLC 4-layer allows 0.1mm track/space and 0.45/0.2mm vias. |

**HV exceptions (`dc.kicad_dru`):**
- HV pads use 0.15mm, set by the TPS16630 HTSSOP pitch (a TI 60V part).
- HV copper inside or next to the 53.5V eFuses' courtyards (U12, U13) uses 0.2mm, set by the same pin pitch.
- Everywhere else, HV tracks, vias and pours keep 0.6mm from other copper.

### High-current copper

Outer layers are 2oz (70µm); In2 is assumed 1oz (35µm). All of the following is locked before routing,
plus the pours that are added after routing.

| Path | Current | Copper | Density |
|---|---|---|---|
| J1 → F1 (+24V_IN) | 6A | 2.0mm on F.Cu **and** B.Cu, plus F.Cu pour | 21A/mm² |
| F1 → U1 IN (+24V_F) | 6A | 1.5mm inside a 9 × 4.8mm F.Cu pour | ≤ 29A/mm² |
| U1 OUT → C5 / C6 (+24V_P) | 6A | 1.5mm inside a 3.9 × 6.3mm pour, then 2 vias | ≤ 29A/mm² |
| +24V_P trunk to the converters | ≤ 6A (≈ 4.5A at the 100W budget) | **In2 2.0mm** from U1 up x = 57.85 to y 21, then 2.5mm west to the spine at x = 31.05 (In2 2.5mm, y 4–30). F.Cu 0.8mm spine on top, with vias every 5mm. 1.5mm stubs to the HS drains, 2.0mm to L3 | 64A/mm² on 1oz at 4.5A. The trunk was narrowed from 2.5mm to clear a TPS55288 GND via. |
| Boost SW node (L3 → Q1 tab) | 4A rms | 4.0mm | 14A/mm² |
| Q1 source → R55 | 3A rms | 1.5mm | 29A/mm² |
| Boost output (+53V) | 1.5A | F.Cu pour 20 × 8mm | negligible |
| +53V → DC3/DC4 eFuses | 3A (2 × 1.5A) | In2 1.5mm, 2 vias at the pour, 1 via per eFuse | 57A/mm² (1oz) |
| +12V → DC1/DC2 eFuses | 3A | F.Cu 1.5mm L2 → via, then In2 1.5mm | 57A/mm² (1oz) |
| AUX SW1 (HS sources → LS tab → inductor) | ≤ 6.4A | 2.5mm F.Cu | 37A/mm² |
| AUX high-side gate (DR1H → HS gate) | gate pulses | 0.25mm, locked, run above the inductor pads under the inductor body | |
| AUX SW2 (inductor → TPS55288 pad 25) | ≤ 6.4A | 3 vias in the inductor pad, B.Cu 1.5mm, then 0.45mm into two 0.45/0.2mm vias in pad 25 (plus pin 21) | **neck**: see open item 4 |
| VO_AUX1/2 (TPS55288 VOUT → caps → shunt) | ≤ 5A | Two 0.45/0.2mm vias in pad 26, plus F.Cu pours over pins 11/12, the output caps and the shunt | pours ≥ 3mm |
| VAUX1 → AUX1 eFuse | 5A | F.Cu 2.0mm → 2 vias, then **In2 2.5mm** down the right edge and along y = 58.6, then 1 via | 57A/mm² (1oz) |
| VAUX2 → AUX2 eFuse | 5A | 2 vias in C85's pad, then **In2 2.0mm** | 71A/mm² (1oz) |
| AUX1/AUX2 eFuse → J3 | 5A | B.Cu 1.0mm stub over the OUT pins to two vias, then **F.Cu 1.5mm** to J3 pins 5/6 (the eFuses' signal pins on that side keep B.Cu to themselves) | 48A/mm² |
| DC1 eFuse → J3 | 1.5A | same pattern, F.Cu 1.0mm | 21A/mm² |
| DC3/DC4 eFuse → J3 (53.5V) | 1.5A | B.Cu 1.4mm from the OUT pins to the SS110 cathode, a via in that pad, then **In2 1.0mm** to J3 pins 3/4 | 43A/mm² (1oz) |
| DC2 eFuse → J3 | 1.5A | routed, 0.5mm (Power) | 43A/mm² |

**How the densities compare with IPC-2152:**
- 2.5mm on 2oz outer carries about 7A at a 20°C rise.
- 2.5mm on 1oz inner carries about 4.5A at a 20°C rise.
- So the 5A In2 runs and the 6A trunk will run about 20–30°C warm at full load. The 100W budget means
  they're never all at full load together.
- **Before fab, consider 2oz inner layers** (JLC offers them), which halves those densities.

### Schematic fixes found during layout

- **Net-name collision:** the AUX eFuses' ILIM net (`ILIM_AUX1/2`) had the same name as the TPS55288 ILIM
  net. That put the 41.2k converter ILIM resistor in parallel with the 3.6k eFuse ILIM resistor. The eFuse
  ILIM nets are now `EILIM_<port>`.
- **AUX buck leg:** the dual SO-8 FET was replaced with two TDSON-8 singles (§6).
- **Port eFuse footprint:** changed to the variant without the via array.

### Routing and DRC

**Result: DRC 0 violations, 0 unconnected items.** pcbgen's own report (`drc.rpt`) runs with
`--severity-error --schematic-parity`.

A full `--severity-all` run additionally lists these warnings:
- **Silkscreen:** overlap, over-copper and edge items.
- **13 dangling stubs:**
  - The two VOUT vias in each TPS55288 centre bar (they only connect on F.Cu; they're there for heat).
  - Locked-track tips past their last via (the In2 spine end, the +24V_IN B.Cu twin).
  - Sub-0.01mm leftovers where the router met locked stubs.
- **Schematic-parity warnings:** the same as CTRL, because pcbgen footprints are not linked to symbol UUIDs.

**How it got there:**
- The router (Freerouting 1.9, `ROUTE_THREADS = 0`, `ROUTE_ROUNDS = 2`) left 1–40 connections
  unrouted until the following were in place.
- **Board-level changes:**
  - Finer default rules (`DEFAULT_CLASS`).
  - eFuse columns at a 14.25mm pitch.
  - The TCA9535 moved to the front, next to the eFuses.
  - Each eFuse's support parts anchored next to it (`NEAR`).
- **Locked copper for the paths the router can't make through the 0.6mm HV clearance:**
  - the 53.5V eFuse fan-outs (IN/P_IN/OUT/UVLO stubs, via in the clamp cathode, In2 runs to J3);
  - the OVP dividers and HF caps of the 53.5V eFuses, placed on the +53V vias;
  - the 53.5V feedback divider and JP1.
- **Locked fan-outs for a few tight pins:**
  - TPS55288 PGND/AGND/DITH, BOOT1, and both high-side gates;
  - the UVLO escape of every port eFuse;
  - the ILIM resistors of DC3/DC4 directly under pin 11.
- **`ROUTE_PASSES = 140`** gives 0/0 in round 1. 60 and 80 passes each left one connection open.
  Routing takes about 20 minutes.
- **`pcbgen_local.py` also connects the power pours solidly** (no thermal spokes), which removed the
  starved-thermal errors.

**Outputs:**
- `fab/`: Gerbers + drill (zip), pick-and-place, BOM, STEP.
- `dc-top.png`, `dc-iso.png`
- `drc.rpt`

### Open items

1. **Inner copper weight:** with 1oz inner layers, the In2 power runs (5A VAUX, the 6A +24V_P trunk)
   run at 57–71A/mm². Order **2oz inner** to halve that. Otherwise expect about 20–30°C rise at full
   AUX load.
2. **RPM0026A footprint:** drawn here from TI's drawing 4224618/A; needs a second check before fab.
3. **SW2 neck:** SW2 reaches the TPS55288 centre bar (pad 25) through two 0.45/0.2mm vias plus pin 21.
   That's up to about 3A per via at full AUX load. Compare with the TI TPS55288EVM layout, and consider
   filled 0.5/0.25mm vias.
4. **Stitching vias:** GND stitching around the hot loops is only what the router placed. Add a STITCH
   field around the boost and AUX loops if the first boards show EMI.
5. **Placement anchors are pinned to schematic references.** A part-order change in `dc_design.py`
   needs `dc_layout.py` re-checked: the FIXED/NEAR entries keyed by C/R numbers.
