# Interconnect plan (2U chassis, 19" and 10")

This file fixes **which boards exist, what each one does, and every cable between them**. Board
outlines, connector positions and the panel cut-outs follow from it, and so do the schematics.

Status: **accepted** (2026-11-16). Decisions recorded the same day:
- **10" screen:** Waveshare ESP32-S3-Touch-LCD-2.8 (can change later).
- **BMS:** on our BANK board (BQ76942).
- **10" battery breaker:** yes.
- **Fans:** Noctua **NF-A4x20** everywhere, the fan in ShrikeLab's original design.

Board positions are in `CAD/boards_2u.py`, `CAD/ups_cad_2u_chassis.py` and `CAD/ups_cad_2u_10in.py`.

Previous status: draft for review. Items marked **⚠** still need a datasheet check or a measured sample.

---

## 0. One parts kit for every version

**Rule (Matthew, 2026-11-16): every design uses the same components.** The 19" and 10", both
depths, the internal battery and every expansion bank are built from one kit. A version only
differs in how many of each block it fits.

| Block | The one part used everywhere |
|---|---|
| Microcontroller | **ESP32-S3**: WROOM-1 on CTRL, MINI-1 on the small boards (BANK, SPDU), and the ESP32-S3 already on the Waveshare displays. One chip, one toolchain, one shared firmware base |
| Front screen | **Waveshare ESP32-S3 touch-display boards**: 4.3" on the 19", 2.8" on the 10" (⚠ confirm the 2.8" is IPS). Same ESP32-S3 + LVGL firmware on both |
| Front board | **One FRONT board design** (buttons, LEDs, service USB-C, inlet NTC, RS-485, 5V). The 19" and 10" outlines differ only where the screen sits |
| UPS power | **One PWR board** (the 10" leaves PSU channel B unpopulated) |
| Controller | **One CTRL board** |
| Battery | **One BANK board** for the internal battery and every expansion bank, 6S2P or 6S5P; **one cell** (LiFePO4 32700) |
| USB-C port | **One channel circuit:** TPS1663 eFuse + XPM52C module (on his board in the 10", on IO in the 19"). Only the 140W and 30W ports on the 19" differ, by the locked port mix |
| DC and port switching | TPS1663 for every port ≤ 6A; LM5069 + FET for every path above that |
| Converters | One family per job: LMR33630 (12V and 5V logic), TPS55288 (AUX), LM5155 (53.5V) |
| Sensors | 10k NTC (B3950) on JST-PH leads in every zone; INA228 for every power meter |
| Fans | **Noctua NF-A4x20 PWM everywhere** (40 × 40 × 20; the fan in ShrikeLab's original design) |
| Connectors | The table below: ring lug / Micro-Fit / JST-GH / JST-PH / XT90 / GX12-7, nothing else |
| Hardware | M3 and M4 PEM nuts and standoffs, M3 FH studs, one screw length per size where possible |
| PSUs | Mean Well HRP family (HRP-450 in the 19" and 10" deep; HRP-300 only in the 10" original depth, by the locked depth decision) |

---

## 1. Design rules

1. **Two shared boards.** The UPS power board (**PWR**) and the controller (**CTRL**) use the same
   design in the 19" and the 10". The 10" leaves PSU channel B unpopulated. This halves the number
   of boards to design, test and debug.
2. **Ethernet never leaves its board.** CTRL sits right behind the rear RJ45 and carries the W5500,
   magnetics jack and ESP32-S3.
3. **Every screen is a Waveshare ESP32-S3 display board** and talks to CTRL over RS-485.
   - **19":** the 4.3" board has RS-485 and a 7–36V input, so it runs straight off 24V.
   - **10":** the 2.8" board has a UART and a 5V input, so the FRONT board supplies the
     RS-485 transceiver and 5V for it.

   *(This replaces the earlier plan to run the 10" SPI panel from the controller; SPI doesn't
   travel well over a cable ~250mm long.)*
4. **The battery compartment is a standard bank.** The internal battery uses the same **BANK** board
   as the expansion banks: BMS, discharge ideal diode, current-limited charge switch, ESP32-S3-MINI-1,
   CAN. The firmware sees bank 0 plus N expansion banks, all the same.
5. **Hardware does the safety-critical jobs, and the MCU only supervises:**
   - **Mains-loss switchover:** BQ25822 ACUV.
   - **PSU OR-ing:** 2 × LM5050-1 ideal diodes (the LTC4370 is rated for only 24V abs max, too close to the 24V bus; see `PCB/pwr/DESIGN.md`). No active current sharing in rev 0.1.
   - **Output current limits:** eFuses and LM5069.
   - **Forced off (front button held 10s):** a pushbutton controller on PWR.

   All outputs come up **off** after a reset, until CTRL turns them on.
6. **Each I²C harness is its own bus segment.** CTRL has a TCA9548A mux with one channel per board.
   Cable capacitance stays small, a fault on one board can't hang the rest, and address clashes
   between boards don't matter.

### Connector standards

| Use | Connector | Rating used | Why |
|---|---|---|---|
| Power ≥ 10A inside the case | **Ring lug on M4 PCB terminal** (Würth REDCUBE class) or on the PSU screw terminal | per wire gauge | No connector contact to fail at 20–35A |
| Power 1–8A inside the case | **Molex Micro-Fit 3.0** | ≤ 5A per pin, 18 AWG | Latching, polarised, crimped |
| Signals inside the case | **JST-GH** (1.25mm, latching) | ≤ 1A per pin, 26–28 AWG | Small, latching; one family for every logic harness |
| NTC thermistors | **JST-PH 2-pin** | — | Common pre-made leads |
| Fans | Standard **4-pin PWM fan header** | — | Fans come with this plug |
| Cell taps | **JST-XH 7-pin** (6S) | — | Standard balance lead |
| Mains inside the case | 6.3mm faston (inlet, rocker, fuse holders), ring/fork on PSU terminals | 250VAC | |
| External battery (chain) | **XT90** panel | 40A | Earlier rule: XT90 = battery |
| External bank bus (chain) | **GX12-7** panel | signals | Earlier rule: GX12 = data |

---

## 2. Boards

| Code | Board | Used in | Job | Target size (mm) | Build |
|---|---|---|---|---|---|
| **PWR** | UPS power board | 19" + 10" | PSU OR-ing (2 × LM5050-1; 10" fits ch A only), BQ25822 charger / automatic backup, LM5069 switched-bus output + INA228, always-on bus tap, pushbutton controller (force-off), NTC ADC for the PSU sensors | **54 × 150** (routed), fits the 10" electronics column and the 19" middle bay | 4-layer, 2oz outer |
| **CTRL** | Controller | 19" + 10" | ESP32-S3-WROOM-1, W5500 + RJ45 magjack, RS-485 (front display, smart PDU), CAN (bank bus), I²C mux (one channel per board), fan PWM/tach, NTC inputs, USB service, 3V3/5V bucks off the always-on bus | **39 × 110** (routed), standing on two right-angle brackets behind the rear RJ45 | 4-layer, 1oz |
| **IO** | USB output board | 19" only | 3 × XPM52C 65W + 1 × 30W PD module + 140W port feed; one eFuse per USB-C port; 5V/12A buck + 5 × USB-A switches with charge detect; I²C expander + ADC for port control and current read-back | **191 × 49** (routed) along the rear; PD30 daughter board 43.8 × 20 | 4-layer, 2oz |
| **PD140** | 140W PD 3.1 EPR port | 19" only | 24V → 28V/5A buck-boost + EPR PD controller | ⚠ v1: bought-in Coolgear CG-PD140UM PCBA *if its USB-C sits at a board edge*; else our own design | — |
| **DC** | DC barrel board | 19" only | 12V (LMR33630), 53.5V (LM5155), 2 × AUX (TPS55288), 6 × TPS1663 eFuses, I²C expander + ADC; jacks are panel-mount and wired | **70 × 74** (routed) | 4-layer, 2oz outer; **order 2oz inner** (inner power runs) |
| **SPDU** | Smart PDU board v2 | 10" only | His outline and connector positions; 5 × eFuse, ESP32-S3-MINI-1, RS-485 (§0B of the README) | 90 × 130 (his outline, routed) | **4-layer**, 2oz outer (2 layers didn't route) |
| **FRONT** | Front board | 19" + 10" (one design) | 2 buttons, 6 status LEDs (addressable, one data line), USB-C service port, inlet NTC, RS-485 transceiver + 5V buck (TPS54360B, 60V) for the display board. One display header carries 24V + RS-485 (4.3" board) or 5V + UART (2.8" board) | **FRONT-L 30 × 81** (4-layer) + **FRONT-U 24 × 20** (2-layer, on an L-bracket), routed, same in both sizes | see sizes |
| **BANK** | Bank board | Internal battery of both + every expansion bank | BQ76942 BMS (decided), pack fuse, discharge ideal diode, ≈ 5A charge limiter, ESP32-S3-MINI-1, CAN with auto-termination, chain-ID, its own fans and NTCs | **54 × 100** (routed), 4 × M4 terminals (XFCN T44007) in a row | 4-layer, 2oz |
| — | Waveshare ESP32-S3-Touch-LCD-4.3 | 19" | Front display, bought in; 7–36V input, RS-485 (⚠ the 4.3**B** variant has these on screw terminals; confirm the SKU) | 106.1 × 67.8 | — |
| — | Waveshare ESP32-S3-Touch-LCD-2.8 | 10" | Front display, bought in; ST7789 240×320, UART on an SH1.0 12-pin header, 5V (⚠ confirm IPS, and V2 dimensions) | ⚠ | — |

**New boards to design: 7** (PWR, CTRL, IO, DC, FRONT, BANK, SPDU), plus PD140 if the bought-in
board doesn't fit.

---

## 3. Power tree

### 19" 2U

```mermaid
flowchart LR
    AC[C14 inlet<br/>T6.3A] --> RK[2-pole rocker]
    RK --> FA[T4A] --> PA[HRP-450 A]
    RK --> FB[T4A] --> PB[HRP-450 B]
    PA -- "24V 12AWG" --> PWR
    PB -- "24V 12AWG" --> PWR
    subgraph PWR [PWR board]
      OR[2 × LM5050<br/>OR-ing] --> BUS((24V bus))
      BUS <--> CHG[BQ25822<br/>charge / backup]
      BUS --> HS[LM5069 + INA228<br/>switched bus]
      BUS --> AON[always-on tap]
    end
    CHG <-- "BAT BUS 10AWG" --> BRK[40A DC breaker]
    BRK <--> NODE((BAT BUS node))
    NODE <--> BANK0[BANK board<br/>internal 6S5P]
    NODE <--> XT[XT90 BAT OUT<br/>expansion banks]
    HS -- "BUS_SW 12AWG" --> IO[IO board<br/>USB-C x4 + USB-A x5]
    IO -- "6.5A Micro-Fit" --> PD140[PD140<br/>140W port]
    AON -- "5A Micro-Fit" --> DC[DC board<br/>6 barrel jacks]
    AON -- "24V on JST-GH" --> CTRL[CTRL]
    CTRL -- "24V on JST-GH" --> FRONT[FRONT + Waveshare]
```

### 10" 2U

Same as the 19", except:
- one PSU (HRP-300 in the original depth, HRP-450 in the deep version) on PWR channel A;
- `BUS_SW` goes to **his J1** on the smart PDU board (⚠ confirm J1's connector type on his board);
- there is no IO, DC or PD140 board;
- the internal battery is a 6S2P bank.

### Currents and wire sizes *(est.)*

| Path | 19" | 10" | Wire (silicone, ≤ 400mm) | Ends |
|---|---|---|---|---|
| PSU A/B → PWR | ≤ 18.8A each (HRP-450 rating) | ≤ 12.5A (HRP-300) / 18.8A (HRP-450) | 12 AWG | Ring M4 on PSU terminal → ring M4 on PWR |
| BUS_SW → loads | ≈ 19A (USB-C 335W + USB-A 60W + losses) | ≈ 14A (5 × 65W) | 12 AWG (19") / 14 AWG (10") | Ring M4 → ring M4 (IO) / his J1 |
| Always-on → DC board | ≈ 5A (100W) | — | 2 × 18 AWG per pole | Micro-Fit 2 × 2 |
| IO → PD140 | ≈ 6.5A | — | 2 × 18 AWG per pole | Micro-Fit 2 × 2 |
| BAT BUS ↔ PWR | ≤ 32A on backup (see the backup cap below) | ≈ 21A | 10 AWG (19") / 12 AWG (10") | Ring M4 both ends, via the breaker |
| Pack → BANK | same as above | same | 10 / 12 AWG | Ring M4, fuse at the pack |
| Logic 24V (CTRL, FRONT, IO, DC logic) | < 0.5A | < 0.4A | 2 pins on the GH harness | JST-GH |

**Backup power cap (new rule):** on battery the BQ25822's bus-side current limit holds the 19" at
**≈ 500W**. That's ≈ 32A from a near-empty pack, under the 40A rating of the XT90s, breaker and
busbars. Above 500W the firmware sheds outputs by the same priority list it uses when one PSU fails
(charging is already off on battery). The 10" is held to its PSU rating (300/450W).

**Inrush when the breaker closes ⚠:** the PWR battery-side capacitors charge through the breaker.
The BANK board must not close its discharge path into a discharged bus. Plan: PWR pre-charges
BAT BUS through a small resistor and FET, and the BANK boards enable discharge only once the bus
is within 1V of the pack. Settle this in the PWR/BANK schematics.

### Mains (both sizes)

- **Inlet:** fused C14 inlet (T6.3A on the 19", T4A on the 10"), then a 2-pole rocker.
- **PSU feeds:** one fuse holder per PSU, then along the side wall in sleeving to the PSU AC
  terminals at the front.
- **Earth:** the inlet's earth goes to an **M4 earth stud** welded or pressed into the tray next
  to the inlet (masked from the powder coat). From there, to each PSU's FG terminal, the lid (by a
  bonding strap) and the front panel.
- **Wire:** 1.0mm² (18 AWG) 300/500V, double-insulated, or single-insulated in sleeving.

---

## 4. Harness list

### 19" 2U

| ID | From | To | Contents | Connector (both ends unless stated) |
|---|---|---|---|---|
| H1 | Inlet + rocker | Fuse holders → PSU A/B AC | L, N, PE | Faston / PSU screw terminal |
| H2a/b | PSU A/B +V/−V | PWR PSU-A/B | 24V power | Ring M4, 12 AWG |
| H3a/b | PSU A/B CN100 | PWR | DC-OK, GND (remote sense not used) | ⚠ Mean Well CN100 mating housing per the HRP datasheet → JST-GH 2 |
| H4 | PWR BUS_SW | IO | Switched 24V | Ring M4, 12 AWG |
| H5 | PWR always-on | DC | 24V ≈ 5A | Micro-Fit 2 × 2 |
| H6 | PWR | CTRL | 1–2 24V_AON, 3–5 GND, 6 SDA, 7 SCL, 8 PWR_INT, 9 FORCE_OFF, 10 ON_BATTERY, 11 BTN_SYS, 12 GND (PSU OK / enable / PG go over I²C to PWR's expander) | JST-GH 12 |
| H7 | CTRL | IO | 1 24V_AON, 2–3 GND, 4 SDA, 5 SCL, 6 INT, 7 nRESET, 8 GND | JST-GH 8 |
| H8 | CTRL | DC | 1 24V_AON, 2–3 GND, 4 SDA, 5 SCL, 6 INT, 7 nRESET, 8 GND | JST-GH 8 |
| H9 | CTRL | FRONT | 1 24V_FRONT, 2 GND, 3 USB D+, 4 USB D−, 5 GND, 6 RS-485 A, 7 RS-485 B, 8 GND, 9 BTN_SYS, 10 BTN_BAT, 11 LED_DATA, 12 NTC_INLET | JST-GH 12 (D+/D− twisted, GND beside them) |
| H10 | FRONT | Waveshare 4.3" | 24V, GND, RS-485 A/B | ⚠ terminal/header type on the purchased SKU |
| H11 | IO | PD140 | 24V ≈ 6.5A (eFused on IO), GND | Micro-Fit 2 × 2 |
| H12 | DC | 6 barrel jacks | 6 × (+, −) | Micro-Fit 2 × 6 → solder on the jacks |
| H13 | PWR BAT | Breaker → BAT BUS node | Battery ≤ 32A | Ring M4, 10 AWG, through the shelf grommet |
| H14 | BAT BUS node | XT90 BAT OUT (rear) | Battery to the expansion banks | Ring M4 → XT90 solder cups, 10 AWG |
| H15 | Pack | BANK | Pack + (via the 40A fuse), pack −, 6S cell taps | Ring M4 10 AWG; JST-XH 7 |
| H16 | BANK | BAT BUS node | Bank output (discharge diode + charge limiter) | Ring M4 10 AWG |
| H17 | CTRL | BANK (CAN in) | 1 CANH, 2 CANL, 3 GND, 4 CHAIN_ID, 5 WAKE, 6 GND | JST-GH 6 |
| H18 | BANK (CAN out) | GX12-7 BUS OUT (rear) | CAN H/L, GND, CHAIN_ID, WAKE, 2 spare | JST-GH 6 → GX12 solder cups |
| H19 | CTRL | 2 top fans (±90) | PWM, tach, 12V | 4-pin fan |
| H20 | BANK | 4 bottom fans | PWM, tach, 12V | 4-pin fan × 4 (BANK makes 12V from the pack, as every bank does) |
| H21 | PWR | NTC on PSU A, PSU B | NTC | JST-PH 2 × 2 |
| H22 | BANK | NTCs in the pack (3) | NTC | JST-PH 2 × 3 |
| H23 | CTRL | NTC at the exhaust (rear) | NTC | JST-PH 2 |

The 140W PD board, the 5V USB-A buck and the DC converters all hang off the 24V bus, so no other
voltage rail crosses a harness.

### 10" 2U (differences only)

| ID | Change |
|---|---|
| H2b, H3b | not fitted (one PSU) |
| H4 | PWR BUS_SW → **his J1** on SPDU, 14 AWG |
| H5, H7, H8, H11, H12 | not fitted (no DC/IO/PD140) |
| H7' | CTRL → SPDU: RS-485 A/B, GND on a **JST-GH 4** at his CTRL-header position (1 A, 2 B, 3–4 GND) (SPDU powers its logic from its own 24V input) |
| H9 | CTRL → FRONT: the same 12-pin harness |
| H10 | FRONT → Waveshare 2.8": 5V, GND, UART TX/RX (FRONT's RS-485 transceiver bridges it) on its SH1.0 12-pin |
| H13–H16 | 12 AWG, 6S2P bank; **40A breaker** under BAT OUT at x 63 (decided) |
| H19 | CTRL → 1 top chassis fan (the other top grille is the PSU's own fan) |
| H20 | BANK → 2 bottom fans (NF-A4x20) |

---

## 5. Data buses

| Bus | Master | Members | Speed | Notes |
|---|---|---|---|---|
| I²C (via TCA9548A on CTRL) | CTRL | ch0 CTRL local (expander, sensors) · ch1 PWR (BQ25822, INA228, NTC ADC) · ch2 IO · ch3 DC | 100kHz on harness channels | Addresses assigned in the schematics; no clashes across channels |
| RS-485 (one multi-drop pair) | CTRL | 19": Waveshare 4.3". 10": Waveshare 2.8" (via FRONT) + SPDU | 250kbit/s | Termination at CTRL and the far end; simple framed protocol (Modbus-RTU style) |
| CAN (bank chain) | CTRL | BANK 0 (internal), BANK 1…7 (expansion) | 250kbit/s | The last BANK terminates itself; CHAIN_ID gives each bank its position |
| Ethernet | CTRL | LAN (NUT, web UI, MQTT) | 10/100 | W5500 + magjack on CTRL |
| USB 2.0 | CTRL ESP32-S3 | Front USB-C service | FS | Flashing and console without opening the case |

**CTRL pin budget:**
- **Direct GPIO (≈ 24):** W5500 SPI + INT + RST (6), I²C (2), RS-485 (3), CAN (2), USB (2),
  2 fan PWM + 2 tach (4), LED_DATA (1), FORCE_OFF / ON_BATTERY interrupts (2), mux reset (1),
  buttons (2).
- **On a TCA9535 expander:** PSU_A_OK, PSU_B_OK, OUT_EN, OUT_PG, board INT lines, the IO/DC nRESET
  lines.

That fits an ESP32-S3-WROOM-1 **N16R2** (quad PSRAM) with spare pins. The N16R8 (octal PSRAM)
gives up three more GPIO, and the budget still fits.

---

## 6. Temperature and fan map

| Zone | Sensor | Read by | Drives |
|---|---|---|---|
| Inlet air (front) | NTC on FRONT | CTRL (via H9) | Reference for the fan curves |
| PSU A / PSU B case | NTC taped to each PSU case | PWR ADC | Alarm; PSU fans are Mean Well's own |
| Power board hot spot | NTC on PWR (FETs/inductor) | PWR ADC | Top chassis fans; charge-current derating |
| USB/DC boards | NTC on IO and DC | IO / DC ADC | Top chassis fans; per-port derating |
| Exhaust air (rear) | NTC on a lead near the rear panel | CTRL | Top chassis fans |
| Battery pack (3 points) | NTC in the pack | BANK (BQ76942 TS inputs) | Charge inhibit outside 0–45°C, bottom fans |
| Battery compartment air | NTC on BANK | BANK | Bottom fans |
| Every expansion bank | Same as the internal bank | Its own BANK | Its own fans |

| Fans | 19" | 10" |
|---|---|---|
| PSU fans (Mean Well, self-controlled) | 2 | 1 |
| Top chassis fans (CTRL) | 2 × NF-A4x20 at ±90 | 1 × NF-A4x20 |
| Bottom battery fans (BANK) | 4 × NF-A4x20 | 2 × NF-A4x20 |

---

## 7. Rear-panel connector map (panel ↔ board)

| Rear connector | 19" board | 10" board |
|---|---|---|
| C14 inlet (+ fuse) / rocker | mains harness H1 | H1 |
| USB-C × 5 | IO (4) + PD140 (1), standing at the panel | his window, SPDU modules |
| USB-A × 5 | IO | — |
| Barrel × 6 | panel-mount, H12 to DC | — |
| RJ45 LAN | CTRL (board edge) | CTRL |
| XT90 BAT OUT | H14 | H14 |
| GX12-7 BUS OUT | H18 | H18 |
| Battery breaker | H13 | H13, under BAT OUT |

---

## 8. What this changes, and what's next

**Changes from the earlier spec:**
- One parts kit for every version (§0). ESP32-S3 everywhere: the C3s on the bank and smart PDU
  boards become S3-MINI-1.
- The 10" screen becomes a Waveshare ESP32-S3 display board, like the 19", instead of a bare SPI panel.
- The UPS's own battery is a standard BANK board (bank 0). The separate "BMS block" goes away.
- The UPS board is split into **PWR** + **CTRL**, both shared by both sizes.
- New rule: a backup power cap of ≈ 500W on the 19".
- The 10" "CTRL" GX12 on the rear goes away: in the 2U everything between the PDU and the UPS is
  internal.

**Next (as planned 2026-11-16; done 2026-11-17: all 9 boards have schematics (ERC 0) and routed 4-layer layouts (DRC 0/0) in `PCB/`):**
1. Put these board outlines and their standoff positions into the 2U CAD, then regenerate the
   shelf/tray holes (`sheetmetal_case.py`).
2. PWR schematic: BQ25822 design procedure, LTC4370, LM5069, pre-charge, force-off. Then simulate
   the switchover in ngspice.
3. CTRL schematic.
4. BANK, IO, DC, FRONT; SPDU last (it's the least risky).

**Fit check with the routed boards (CAD, 2026-11-17):** board outlines, holes and part envelopes now come
straight from the `.kicad_pcb` files (`CAD/kicad_boards.py` → `boards_kicad.json`). `sheetmetal_case.py`
checks every board hole lands on a plate and every part against every other part and the sheet metal.
- **19" 2U:** 0 clashes, all holes on their plates. CTRL stands upside-down facing +X at x 89.5 on one
  bracket; RJ45 cut-out 14.0 × 16.6 at (96.25, 71.5). BANK turned 180°. Barrel-jack rows moved to y 59.5/77.5.
- **10" deep:** 0 clashes, all holes on their plates. PWR starts at zr+115, CTRL at x 100.
- **10" original (230.5):** 27 clashes. PWR (150) and CTRL (110) overlap by 56 mm in the right-hand
  column, on top of the pack/BANK problem below. **Recommendation: make every 10" 300 mm deep.**

**Earlier fit check (CAD, 2026-11-16):**
- **19" 2U and 10" deep:** the shared boards are placed (PWR, CTRL, BANK, plus IO/DC/PD140 on the
  19"). No board touches another board or any case part. All board standoff and bracket holes are
  generated into the shelf and floor flat patterns.
- **19" CTRL** stands on the shelf facing away from PSU B. That leaves a 10mm channel along the PSU
  for its 24V and mains cables. The RJ45 moves to x = 96.
- **The shelf only has side flanges now.** Its front and rear flanges hit the battery breaker,
  XT90 and pack.
- **10" original depth (230.5mm) does NOT hold the full kit.**
  - The battery compartment is 198.5mm deep between the rear-panel returns and the back of a 20mm
    fan, but the 6S2P pack alone is 200mm.
  - With the pack there, there's no floor space left for the BANK board (54 × 100).
  - The same problem hits the 10" expansion bank in his 230.5mm shell now that the 10mm fans are dropped.
  - **Decision needed.**

**Decisions (2026-11-17):**
- **10" depth:** every 10" is the 300 mm deep chassis (Matthew had no preference, so the recommendation stands).
  The 230.5 mm "original" variant is dropped: it can't hold PWR + CTRL + the pack + BANK.
- **USB-A:** keep the XDUF-0426 stacks and cap each port at 2.0 A in firmware.
- **Rear high-power USB-C:** 100 W instead of 140 W. No PD140 board and no H11 harness; IO port 1 becomes
  a 100 W channel (20 V / 5 A). The IO change is in progress; until it lands, PD140/H11 references below are stale.

**Open (⚠):**
- Mean Well CN100 mating connector.
- The Waveshare 4.3" RS-485/power header.
- His J1 connector type.
- Whether the Coolgear 140W board's USB-C sits at an edge.
- The BAT BUS pre-charge scheme.
