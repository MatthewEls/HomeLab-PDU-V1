# HomeLab PDU – Battery Backup (DC UPS) Module

**Status:** design spec, draft 1 (2026-11-15). Nothing here is built or tested yet.
Figures marked *(est.)* are calculations from typical part ratings, not measurements.

An optional battery backup for the [ShrikeLab HomeLab PDU](../README.md). It keeps the PDU's
24V rail alive through a mains outage, tells the connected PCs to shut down cleanly, and
switches them back on when mains returns.

This is a derivative of the HomeLab PDU and is released under the same licence, CERN-OHL-S v2.

---

## Locked decisions (2026-11-15), shell phase

> **2026-11-16: one parts kit for every version.** Every design (19", both 10" depths, internal
> battery, expansion banks) uses the same components and shared boards. A version only differs in
> how many blocks it fits. The kit and every board-to-board cable are in [`INTERCONNECT.md`](INTERCONNECT.md).

1. **2U single chassis with an internal shelf** for both 19" and 10". The PSU and electronics
   compartment sits on top, the battery compartment below, and the shelf is a heat/fire barrier.
   The 2U ears allow 6 rack screws per side. Expansion banks still chain below.
2. **10" in two versions:** his original depth (230.5mm) with the HRP-300, and a deeper version
   (≈ 300mm) with the **HRP-450**. The 19" uses **2 × HRP-450**, which also needs ≈ 300mm depth (see
   `PART_ENVELOPES.md`).
3. **USB-C mix (19"):** 1 × 100W (PD 3.0, 20V 5A, buck-boost from 24V on the IO board), 3 × 65W, 1 × 30W.
   *(Was 1 × 140W PD 3.1 EPR on a separate board; changed to 100W on 2026-11-17, see `INTERCONNECT.md`.)*
4. **Chassis fans: Noctua NF-A4x20 (40 × 40 × 20) everywhere,** the fan in his original design. The PSUs keep their built-in fans at the front, as in his design.
5. **Temperature sensors in every zone:** inlet, each PSU, electronics, exhaust, each battery
   compartment and each bank. They drive fan curves, alarms and a history in the UI.
6. **Order of work:** part envelopes → lock the shells and panel cut-outs → board outlines →
   PCBs → firmware.
7. **Purpose:** built for Matthew, with all files handed to ShrikeLab to share (CERN-OHL-S, credit
   kept).
8. **Front displays: IPS LCD only** (no OLED, because the screen runs 24/7 and OLED burns in).
   - The backlight dims after a few minutes, sleeps overnight, and wakes on a button press, an alarm
     or mains loss.
   - The UI uses a dark theme with a slight periodic pixel shift.

   | Unit | Default screen | Alternatives |
   |---|---|---|
   | 19" 2U | **Waveshare ESP32-S3-Touch-LCD-4.3** (800×480, 5-point touch, its own ESP32-S3 + PSRAM), centred | 1.9" bar, top or bottom centre; (5.0" bare panel considered, too big as a Waveshare board) |
   | 10" 2U | **Waveshare ESP32-S3-Touch-LCD-2.8** (240×320, touch, its own ESP32-S3), portrait, centred | 1.9" bar, top or bottom centre |
   | 1U units | **1.9" 170×320 IPS bar** | — |

   **Mounting:**
   - Window in the sheet-metal front, cut to the active area plus 1mm.
   - 1.5mm cover lens (acrylic or glass, black border print) bonded inside the window.
   - The bare panel is bonded with a VHB frame to a front display board, with its FPC in a ZIF socket.
   - The board sits on **4 × M3 self-clinching standoffs** in the front panel, masked from the
     powder coat.
   - **19":** the Waveshare 4.3" board is the display controller (ESP32-S3 + PSRAM on board). It needs
     5V from a small buck off the 24V bus and links to the UPS controller over UART/RS-485 (confirm
     the headers on the purchased board). Its touch glass is the front surface, so it has no extra
     lens. It sits on 4 × M2.5 press-in standoffs, with the hole positions to confirm from Waveshare's
     outline drawing. Chosen because it's sold worldwide (and at a reasonable price in South Africa).
   - The SPI panels (10" and 1U) run from the main controller.

Real part dimensions and their sources: [`PART_ENVELOPES.md`](PART_ENVELOPES.md).

---

## 0. Main version (Matthew's build), 19" 2U

**Top 1U: PDU-UPS. Bottom 1U: battery shelf.** All bent sheet metal, powder coated.

![Main version, front](renders/19in_Main-Front-Straight.png)
![Main version, rear](renders/19in_Main-Rear-Straight.png)
![Main version, inside](renders/19in_Main-PDU_UPS-Internal.png)

### Power
- **Two of ShrikeLab's HRP-300-24 PSUs, side by side.**
  - Both feed one 24V bus through an **LTC4370** diode-OR controller with current balancing. So
    they share the load: **≈ 600W usable with both** (2 × 336W with ~10% margin).
  - Either can fail without the bus dropping: **≈ 300W with one**.
- **Load shedding with one PSU.** The XPM52C USB-C modules hold fixed power profiles (no
  renegotiation, as in his design), so instead of lowering every port the firmware keeps the
  **highest-priority outputs at full power** and switches off the rest:
  1. charging is paused first;
  2. then AUX and USB-A ports;
  3. then USB-C ports, from the bottom of a user-set priority list, until the load fits.
- **Mains input: single.** One IEC C14 inlet with fuse and switch, split internally to both PSUs
  (≈ 3.2A at 230V in total).
  - Each PSU has its own **T3.15A fuse** on its mains feed, so a fault in one PSU blows only its own
    fuse and the other keeps running.
  - The inlet fuse is sized above both together (T6.3A).
  - Redundancy therefore covers a **PSU failure**, not a mains failure. The battery covers mains failure.

### Outputs (all on one side of the rear)

| Type | Count | Rating | Switching |
|---|---|---|---|
| USB-C PD (his XPM52C modules) | 5 | 65W each | eFuse per port (TPS1663) |
| USB-A | 5 | 5V, 2.4A each (BC1.2/Apple charging detect) | USB power switch per port |
| Barrel 5.5 × 2.1mm | 6 | 2 × 12V, 2 × 53.5V (48V jumper), 2 × AUX 5–22V; 100W total | eFuse per port |

Every output can be switched by the ESP, along with battery backup and the whole system (§5B).

### Layout and airflow

Top view, front at the bottom of the page:

`[ PSU A ]  [ output board · UPS board · DC board ]  [ PSU B ]`

- **PSUs on the outer edges** with the electronics in the middle.
- **PSU cooling uses the HRP-300's own fans,** as in his design. The PSUs are mounted **terminals at
  the rear**, so each PSU's fan end sits right behind the front grilles at ±159mm. No extra fans
  sit in front of the PSUs.
  - From Mean Well's datasheet: the fan is at the end opposite the terminal block, and air flows
    from the terminal end out through the fan end. The fan runs above 35 ± 15% load or at an
    internal temperature of 50°C or more.
  - The PSUs draw air in at the rear (the terminal end, through the rear vents) and blow it out
    through the front grilles.
- **Two chassis fans** (±70mm) cool the middle electronics, blowing the **same direction** as the PSU
  fans so the box has one airflow path. Together with the 2 PSU fans that's 4 fans.
- **PSU health:** each HRP-300's **DC-OK** signal (CN100 pin 3) is wired to the ESP. The HRP-300
  has **no remote on/off** (CN100 only has DC-OK and remote sense), so "whole system off" is a soft
  off. The rear rocker is the hard mains off.

### Rear (seen from behind), mirror-symmetric where it matters

`[ AC IN | PSU B vents | BATTERY · BMS · LAN · DC ×6 · USB-A ×5 · USB-C ×5 | PSU A vents | POWER ]`

- **Intake vents** sit behind each PSU (|X| 126–175mm), at the same position on both sides.
- **Low-voltage connectors** are all in the span between the two PSU vent areas. Behind each PSU's
  terminal end there's a 48mm gap.
- **Mains:** a compact fused C14 inlet at one outer end and a 2-pole mains rocker at the other.
  Inside, the feed runs inlet → rocker → one T3.15A fuse per PSU → PSU terminals, all at the rear.

### Power budget *(est.)*

| | Max |
|---|---|
| 5 × USB-C (100 + 3 × 65 + 30) | 325W |
| 5 × USB-A | 60W |
| 6 × barrel | 100W |
| Charging | 65–100W |
| **Total** | **≈ 550–585W**, within 600W with both PSUs; shedding applies with one |

| Battery shelf (576Wh nominal, ≈ 485Wh usable) | Runtime |
|---|---|
| 150W | ≈ 3h15 |
| Network only (~50W) | ≈ 9h |

---

## 0B. 10" version (Matthew's build): his PDU + UPS unit, 2U

![10in stack, front](renders/10in_Stack-Front-Straight.png)

- **Two 1U units:** his 10" PDU on top and our 10" UPS unit underneath. They're linked at the rear
  by two XT60 jumpers (PDU **PSU OUT** → UPS **24V IN**, UPS **24V OUT** → PDU **24V IN**) and a GX12-4
  **CTRL** cable (RS-485).
- **Both fronts are one-piece sheet metal on his grid:**
  - Fans at ±47.5mm (his positions, already symmetric).
  - Button at his -89mm with its 3 LEDs above it.
  - USB-C service port mirrored at +89mm.
  - Centre: "HOMELAB PDU" on the PDU, the OLED on the UPS.
- **PDU rear (sheet metal):**
  - His USB-C window is kept.
  - XT60 PSU OUT, GX12 CTRL and XT60 24V IN along the bottom.
  - Intake vents above them, behind the PSU's terminal end.
- **Smart PDU board v2** (`renders/SmartPDU-Board.png`): a drop-in replacement for his PCB.
  - **Same as his:** the exact outline (90 × 130mm, from his Edge_Cuts) and his connector positions
    (from his PCBWay position file): J1 power in, J2 button, J17/J18 fans, J20 sense, and the five
    output channels at a 17mm pitch.
  - **Removed:** Q1 and its gate network.
  - **Added:**
    - one **eFuse per USB-C channel** where F2–F6 were (on/off, current limit, current monitor);
    - an **ESP32-S3-MINI-1** with a 3V3 buck;
    - an **RS-485** transceiver with a JST-PH 4 **CTRL** header;
    - PWM FETs for his two fan headers;
    - a front header for the LEDs and USB.
  - **With the UPS:** the UPS's ESP32-S3 commands the board over RS-485.
  - **Without a UPS:** the ESP32-S3 runs it standalone over Wi-Fi (web UI, MQTT / Home Assistant).
    That covers his issue #31.
- **Limits compared with the main version:**
  - one PSU (300W, shared with charging, so the firmware throttles charging);
  - no DC barrel or USB-A outputs.

![10in stack, rear](renders/10in_Stack-Rear.png)
![Smart PDU board](renders/SmartPDU-Board.png)

---

## 0C. Expansion battery banks (both versions), daisy-chained

![10in chain](renders/10in_Chain-Front-Straight.png)
![19in chain, rear](renders/19in_Chain-Rear.png)

**Add capacity by stacking battery banks under the UPS, one cable pair per bank.**

| | 10" bank (1U, his 10" shell) | 19" bank (1U, = the battery shelf) |
|---|---|---|
| Cells | 6S2P, 12 × 32700 (230Wh) | 6S5P, 30 × 32700 (576Wh) |
| Front | his grid: fans ±47.5 (10mm thick), LEDs above the button (BMS on/off), "BATTERY BANK" | symmetric 19" front, 4 fans, button + LEDs |
| Rear | XT90 **BAT IN** / **BAT OUT**, GX12-7 **BUS IN** / **BUS OUT** | same, plus a 40A breaker |
| Plugs into | the UPS unit's **BATTERY EXP** + **BANK** ports, or the bank above | the main unit's **BATTERY** + **BMS** ports, or the bank above |

**The chain is identical on every unit.** IN sits at the bottom (y 10) and OUT at the top (y 31), at the
same X, so every chain cable runs straight down.

**Each bank carries its own protection and a small bank board.** Two LiFePO4 packs at different charge
levels must never be connected directly: the equalising current can exceed 100A.
- **BMS + fuse** per bank.
- **Discharge through an ideal diode** to the shared battery bus. Banks can only supply the bus, never
  each other, and the fullest bank naturally supplies first.
- **Charge through a current-limited switch** (≈ 5A). A full and an empty bank equalise slowly; the
  firmware watches the switch temperature and pauses if needed.
- **ESP32-S3 + CAN** on each bank board:
  - it reads its own BMS and reports to the UPS controller over the CAN bank bus;
  - it takes its ID from its position in the chain;
  - the last bank (nothing on BUS OUT) switches its own bus termination on.
- **Each bank powers its own fans and electronics** from its own cells.

**The UPS controller:**
- shows total capacity and runtime across all banks;
- can enable or disable each bank;
- spreads the charging current over the banks within the PSU headroom (charging is still paused
  first when a PSU is lost).

**Runtime** *(est., usable ≈ 85% of nominal)*:

| Setup | Energy | 150W load | Network only (50W) |
|---|---|---|---|
| 10" UPS alone | 230Wh | ≈ 1h20 | ≈ 3h50 |
| 10" UPS + 2 banks | 690Wh | ≈ 3h55 | ≈ 11h40 |
| 19" main + 1 shelf | 576Wh | ≈ 3h15 | ≈ 9h40 |
| 19" main + 3 shelves | 1.7kWh | ≈ 9h50 | ≈ 29h |

- **Firmware limit:** 8 banks per chain (CAN IDs). In practice it's limited by rack space and cable
  rating.
- **Pass-through busbars and XT90s** are rated 40A. Backup current at 350W + 100W DC is ≈ 27A at a
  near-empty 6S pack.
- **10" UPS unit change:** its two fans are now 10mm thick (NF-A4x10), so its pack sits 10mm further
  forward. That leaves room behind the pack for the GX12 BANK and CTRL sockets; the XT90 expansion port
  sits above the 24V XT60s.

---

## 1. Requirements

| # | Requirement | Target |
|---|---|---|
| R1 | Output | Regulated **24V**, up to **350W** (one 5-port PDU assembly: 5 × 65W = 325W max) |
| R2 | Switchover | Automatic in hardware, no MCU involvement. The PDU's USB-C ports must not drop or renegotiate |
| R3 | Runtime | ≥ 15 min at full load, so a "shut down after 10 min" policy has margin |
| R4 | Graceful shutdown | PCs are told to shut down over the network, using a standard protocol (NUT) |
| R5 | Shutdown policies | Configurable: at X% battery, at Y minutes remaining, or after N minutes on battery |
| R6 | Auto power-on | After a shutdown, outputs are cut, then restored when mains is back and stable |
| R7 | Form factors | 10" UPS unit stacked under the PDU; 19" Single with the UPS in its empty half; 19" 2U (redundant-PSU PDU-UPS + battery shelf). All inside ShrikeLab's shells |
| R8 | PDU compatibility | No changes to the PDU's PCB. It only sees a normal 24V supply |
| R9 | Monitoring | Battery %, runtime, load watts, voltages, temperatures, available over the network |
| R10 | Safety | Cell-level battery protection, fusing, thermal cut-off, no charging out of temperature range |
| R11 | DC outputs (19" versions only) | 6 identical 5.5 × 2.1mm barrel jacks: 2 × 12V, 2 × 53.5V (48V jumper), 2 × AUX set in the UI (5–22V); **100W total**; voltage stickers |
| R12 | Remote control | An ESP controls every output (each USB-C port, each DC jack), battery backup on/off, and the whole system |
| R13 | Cooling | 10" units: 2 fans. 19" units: 4 fans |
| R14 | Build (Matthew's version) | All enclosure parts, **including front and rear panels**, in bent sheet metal, powder coated. No printed panels |

### What the PDU expects (from the repo)

| Item | Value | Source |
|---|---|---|
| Main rail | 24V, from a Meanwell HRP-300-24 (300W) | README, `PCB/README.md` |
| Input fuse per 5-port board | F1, BOM value "15A" (MPN listed is 0451020.MRL) | `PCB/README.md` BOM |
| Rail protection diodes | SMCJ26A / SMBJ26A on +24V (start conducting ≈ 28.9V) | BOM, position files |
| Fan buck | LM2596S or MP1584EN (MP1584EN: ≤ 28V input) | `PCB/README.md` |
| USB-C modules | XPM52C, 65W, input 8–30V (silkscreen); chip rated to 31V | [Beyond Logic review](https://www.beyondlogic.org/review-usb-pd-65w-fast-charging-module-xpm52c/) |
| Output switch | Q1 P-MOSFET on the 24V feed, driven by the latching button on J2 | BOM, `PCB/README.md` |

**Design consequence:** feeding the PDU a *regulated 24V* keeps every one of these in spec at all
battery charge levels. Feeding it raw battery voltage would push some of them out of spec (an 8S pack
at 29.2V trips the protection diodes and exceeds the MP1584EN rating; a 7S pack near empty draws more
than the input fuse at full load).

---

## 2. Architecture

The UPS sits **inline** between the PDU's PSU and the PDU board:

```mermaid
flowchart LR
    MAINS[Mains] --> PSU[HRP-300-24<br/>inside PDU]
    PSU -- "24V IN" --> ID[Ideal diode<br/>LM74700]
    ID --> BUS((24V bus))
    BUS <--> CHG[BQ25822<br/>buck charge /<br/>boost backup]
    CHG <--> BMS[Smart BMS 6S] <--> PACK[6S LiFePO4 pack<br/>32700 cells]
    BUS --> HS[Output switch<br/>LM5069 hot-swap]
    HS -- "24V OUT" --> PDU[PDU board<br/>5 × USB-C]
    MCU[ESP32-S3 + W5500<br/>Ethernet] -. I2C .- CHG
    MCU -. UART .- BMS
    MCU -. enable .- HS
    MCU -. I2C .- MON[INA228<br/>load meter]
    MCU == "NUT over LAN" ==> PCS[PCs: upsmon]
```

**Normal operation (mains on):**
- The PSU feeds the bus through the ideal diode, and the bus feeds the PDU.
- The BQ25822 charges the battery from the bus in buck mode, so the battery stays *below* 24V.

**Outage:**
- The BQ25822 sees its ACUV input (sensed on the PSU side of the ideal diode) drop.
- It enters reverse (boost) mode on its own and regulates the bus at 24V from the battery.
- The ideal diode stops the battery feeding back into the dead PSU.
- The MCU is notified, but the switchover doesn't depend on it.

**Mains returns:** ACUV rises, the BQ25822 leaves reverse mode, the PSU takes the load again, and charging resumes.

### Why the BQ25822

TI's "standalone buck and boost backup supply controller" ([product page](https://www.ti.com/product/BQ25822), datasheet SLUSG44A):

- 4.4–70V on the bus side and 0–70V on the battery side; supports 1–16 cell LiFePO4 profiles.
- **Automatic reverse (backup) mode**, triggered in hardware by the ACUV comparator (1.1V reference, 50mV hysteresis).
- Reverse-mode bus regulation from 3.3 to 65V in 20mV steps (±2%). 24V is a valid setting.
- Charge current 0.8–40A and bus-side current limit 0.8–40A, both with 2.5mΩ sense resistors. That gives headroom over our ~21A.
- 16-bit ADC (bus V/I, battery V/I, thermistor), I2C control or standalone resistor setup, JEITA thermistor handling.
- Synchronous buck/boost with external N-FETs, 200–600kHz, 5×6mm VQFN-36. Status: active, production data.

Alternatives considered:
- **BQ25756** (4-switch buck-boost): works with an 8S pack, but reverse mode has to be enabled by the
  host (`EN_REV`). That means a gap while the MCU reacts, which breaks R2.
- **Raw 8S pack on the bus with the PSU raised to float voltage** (classic lead-acid style):
  simplest, but the bus swings 22–29V, which breaks the PDU limits in §1. Rejected.
- **Meanwell DRS-480 all-in-one UPS PSU:** about 85mm tall, so it doesn't fit 1U.

### Things the BQ25822 does *not* do (from the parts of the datasheet read so far)

- **No input power-path FET:** it doesn't isolate the PSU, so we add an ideal-diode controller
  (LM74700 + N-FET) on the PSU input.
- **No stated switchover time:** this has to be measured on the bench. Bulk capacitance on the bus
  covers the gap; the PDU board already has 7 × 470µF. The XPM52C modules tolerate input down to
  8V, so a short dip toward 20V shouldn't affect the USB-C outputs. This still needs verifying (§7).
- **No cell balancing or cell-level protection:** a separate BMS is required.

---

## 3. Power budget and battery sizing

### Battery: 6S LiFePO4, 32700 cells

| | Value |
|---|---|
| Cell | LiFePO4 32700, 3.2V, 6.0Ah, ≈ 32 × 70.5mm, ≈ 140g, 3C (18A) continuous *(typical datasheets; pick one and verify)* |
| Pack voltage | 6S: 17.4V (2.9V/cell cutoff) – 19.2V nominal – 21.6V full (3.6V/cell) |
| Why 6S | The charger is a buck converter, so the pack must stay below the 24V bus. 21.6V full leaves ≈ 2.4V headroom |

### Pack options

| Option | Cells | Energy (nominal) | Usable *(est.)* | Footprint (cells + holder) | Fits his enclosures? |
|---|---|---|---|---|---|
| **6S2P (chosen)** | 12 | 230Wh | ≈ 195Wh | 150 × 200mm | ✅ 10" Single tray and the empty half of the 19" Single, with room for the electronics |
| 6S3P | 18 | 345Wh | ≈ 290Wh | 223 × 200mm | ❌ only by leaving no room for the electronics; would need a deeper or 2U enclosure |
| 6S1P, 33140 cells (15Ah) | 6 | 288Wh | ≈ 245Wh | ≈ 206 × 145mm | Possibly; worth evaluating if the cells are available locally |

Usable energy assumes about 90% of capacity between the cutoffs, times about 94% converter efficiency.

**Decision (2026-11-15):** stay within ShrikeLab's enclosure dimensions, so both form factors use the
same 6S2P core (§5).

### Runtime with 6S2P *(est.)*

| Load | Runtime |
|---|---|
| 325W (5 PCs flat out) | ≈ 36 min |
| 150W (mixed) | ≈ 78 min |
| 60W (5 PCs idle) | ≈ 3h15 |

### Currents *(est.)*

| Path | Value |
|---|---|
| Bus at 350W | 14.6A at 24V |
| Battery in backup at 350W | ≈ 19.4A nominal, ≈ 21.4A near cutoff (17.4V); 10.7A per cell (1.8C, within the typical 3C rating) |
| Charging | Default 3A (≈ 65W; 2P from empty in ≈ 4.5h). Capped by firmware to what the PSU has spare (§3.1) |

### 3.1 PSU headroom

The HRP-300-24 is rated 300W, while the PDU's maximum load is 325W. Charging on top of that can overload it. Three layers handle this:

1. **Firmware:** the ESP32 reads total PSU current (bus V/I from the BQ25822 plus load from the INA228)
   and lowers the charge current so the PSU stays under about 280W.
2. **Hardware fallback:** the BQ25822's input voltage limit (VAC_DPM) cuts charging back
   automatically if the PSU starts to sag into current limit.
3. **Worst case:** if the PSU sags below ACUV, the battery simply assists the bus. That's safe, just
   not intended as a normal state.

Swapping in an HRP-450-24 (218 × 105 × 41mm, fits 1U) removes the constraint entirely.

---

## 4. Shutdown and auto power-on

### 4.1 Network UPS Tools (NUT)

The ESP32 runs a **NUT server** (`upsd` protocol, TCP 3493) over wired Ethernet (W5500). Every PC runs
the stock NUT client (`upsmon`), so no custom software is needed:

| Platform | Client |
|---|---|
| Proxmox, Debian, Ubuntu, TrueNAS | `nut-client` / `upsmon` |
| Windows | WinNUT |
| Home Assistant | NUT integration |

Variables served: `ups.status` (OL / OB / LB / FSD / CHRG), `battery.charge`, `battery.runtime`,
`battery.voltage`, `battery.temperature`, `input.voltage`, `output.voltage`, `ups.load`,
`ups.realpower`, `ups.delay.shutdown`, `ups.delay.start`.

### 4.2 Policies (configurable in a web UI)

| Policy | Example | Effect |
|---|---|---|
| Ride-through | ignore outages < 10s | No OB alert for blips |
| Timer | shut down after 10 min on battery | Sets FSD |
| Low battery | at 30% or < 8 min runtime remaining | Sets LB + FSD |
| Grace period | 180s after FSD | Time for PCs to shut down before outputs are cut |
| Restart condition | mains stable 60s **and** battery ≥ 20% | Prevents boot loops on a flickering supply |

### 4.3 Sequence

```mermaid
stateDiagram-v2
    [*] --> Online
    Online --> OnBattery: mains lost (BQ25822 auto-reverse)
    OnBattery --> Online: mains back before policy fires
    OnBattery --> ShuttingDown: policy fires → FSD to all clients
    ShuttingDown --> OutputsOff: grace period over → LM5069 off
    OutputsOff --> Waiting: mains back
    Waiting --> OutputsOff: mains lost again
    Waiting --> Online: mains stable + battery ≥ min → outputs on
```

**Why the outputs must be cut:** a PC that shuts down on a still-powered USB-C port never sees power
drop and return, so its BIOS "power on after AC loss" setting never fires. Cutting the bus and then
restoring it is what brings the PCs back. Optional Wake-on-LAN covers machines without that BIOS setting.

**Output switch:** an LM5069 hot-swap controller with an N-FET and a sense resistor on the 24V OUT
line. It gives on/off control, inrush limiting into the PDU's ≈ 3.3mF of bulk capacitance, and a
programmable circuit breaker. Because the switch is in our unit, the PDU board needs no changes
(R8); we don't depend on Q1/J2.

---

## 5. Mechanical

**Rule: stay within ShrikeLab's enclosures.** We reuse his trays and lids unchanged and only add new
front and rear panels plus internals. Depth isn't standardised: EIA-310 fixes rack width, 1U height
(44.45mm) and hole spacing, but not depth. His trays are 230.5mm (10") and 270mm (19") deep, which
suits shallow 10" cabinets, so we keep those.

### PDU dimensions (measured from the STEP files in `ASSEMBLY/CAD`)

| Part | Size / position (mm) |
|---|---|
| 10" Single tray | 254 (incl. ears) × 43 × 230.5; inside ≈ 211 wide |
| 19" Single tray | 483.2 (incl. ears) × 43 × 270; inside ≈ 438 wide (lid 438.8) |
| 19" Single layout | PDU (PSU + board) in the right half; the left half (≈ 215 × 253) is empty "cable storage" |
| HRP-300 PSU | 214.5 × 41 × 137 |
| PDU board (edge cuts) | 90 × 130 (r2 corners, a half-round notch in each long side) |

### 5.0 Two build tracks

| | Upstream-compatible | **Matthew's build** |
|---|---|---|
| Shell | his sheet-metal trays and lids | the same trays and lids (bent, powder coated) |
| Front / rear panels | his **printed** panels, edited (`CAD/his_mods/*.stl`) | **bent sheet metal, powder coated**, same outlines and cut-outs, laser cut |
| Internal brackets (divider, internal wall) | printed | sheet metal |
| Cell holders | printed or off-the-shelf 32700 holders | off-the-shelf 32700 holders (plastic, internal only) |

**Sheet-metal panel rules for Matthew's build** (to apply when the panels are converted to flat patterns):
- **Material:**
  - Fronts with rack ears: 1.5mm mild steel (or 2mm aluminium).
  - Rears and brackets: 1.2mm, which is his tray thickness.
  - Bend radius equal to the thickness; K-factor from the bending shop.
- **Panel shape:** each panel gets a 90° return flange top and bottom (≈ 10mm) for stiffness, and is
  fixed to the tray with PEM nuts.
- **Edge distances:** keep cut-outs ≥ 2.5 × thickness from a bend line, and holes ≥ 1 × thickness
  from an edge.
- **Powder coat:** adds ≈ 60–100µm per side, so open cut-outs by +0.2mm and connector screw holes to
  the next clearance size.
- **Masking:** mask PEM threads, and a **protective-earth stud** on every panel and tray. Mains PE
  must bond to bare metal.
- **Fan grilles:** laser-cut ring pattern (his style) or a standard 40mm round-hole pattern. Labels
  are stickers or laser-etched.
- **Output:** a DXF flat pattern and STEP per part.

### 5.1 One core, two enclosures

Both versions use the **same UPS core**: a 6S2P pack (cells lying along the width, 2 across × 6
deep, 150 × 200mm) and a 57mm-wide electronics column beside it with the main board (rear) and the
BMS (front). One cell holder and one PCB serve both.

| | 10" unit (stacks under the PDU) | 19" Single (UPS in the empty left half) |
|---|---|---|
| Tray / lid | his `10in_Single` Metal_Tray / Metal_Lid | his `19in_Single` tray / lid |
| Front | new panel: button (his position), 1.3" OLED, 3 status LEDs, 40mm fan grille (his style) | new left-half panel replacing his blank `Front_2` |
| Rear | new panel: XT60 24V IN, XT60 24V OUT, RJ45, honeycomb vents | new left-half rear panel, mirroring his `Rear_1` |
| Link to the PDU | two short XT60 jumper cables at the rear | internal cables over his internal wall to the PSU and PDU board |
| Fan | 40mm at the front of the electronics column | same |


### 5.2 Renders (concept; see `CAD/`)

| | |
|---|---|
| ![10in internal](renders/10in_UPS-Internal.png) | ![10in front](renders/10in_UPS-Front.png) |
| 10" unit, lid off | 10" unit, front |
| ![10in rear](renders/10in_UPS-Rear.png) | ![19in](renders/19in_Single_UPS-Internal.png) |
| 10" unit, rear: 24V IN / OUT, LAN | 19" Single with the UPS in the left half (lid shown transparent) |
| ![stack](renders/10in_Stack-Front.png) | ![stack rear](renders/10in_Stack-Rear.png) |
| His 10" PDU stacked on the UPS | Stack, rear |

### 5.3 19" 2U model: redundant PSUs + battery shelf

| | Top 1U: PDU-UPS | Bottom 1U: battery shelf |
|---|---|---|
| Shell | his `19in_Dual` tray, lid, fronts, rears | his `19in_Single` tray and lid |
| Contents | **Left half:** his PDU assembly unchanged (PSU A + board, 5 USB-C outputs). **Right half:** PSU B + our UPS board where his second PDU board would sit | 6S5P LiFePO4 (30 × 32700, 10 across × 3 deep), BMS, MIDI fuse, 40A DC breaker. **No converter electronics** |
| Front | one-piece symmetric front (§5.5A); upstream track: his fronts with the OLED/LED edit | one-piece symmetric front, 4 fans, centred label |
| Rear | his left rear unchanged (IEC A + USB-C window); his right rear with the USB-C window replaced by XT90 BATTERY, GX12 BMS, RJ45 LAN (IEC B kept) | XT90 BATTERY, GX12 BMS, breaker, vents |
| Links | XT90 battery cable + GX12 7-pin cable (BMS UART, NTC, shelf fans) between the two units at the rear | |

**Redundancy:** both HRP-300s feed one 24V bus, each through its own ideal diode (LM74700 + FET) on
the UPS board. Each has its own IEC inlet, so they can sit on different mains feeds. One HRP-300
(≈ 336W) carries the full 5-port load (325W max) on its own. The firmware reports each PSU
separately ("PSU A failed" is a NUT alert, not an outage) and throttles charging when only one is up.
BQ25822 ACUV sensing takes a diode-OR of both PSU outputs *before* the ideal diodes, so backup starts
only when **both** are gone.

**Battery shelf energy** *(est.)*: 576Wh nominal, ≈ 485Wh usable.

| Load | Runtime |
|---|---|
| 325W | ≈ 1h30 |
| 150W | ≈ 3h15 |
| 60W | ≈ 8h |

Backup current is unchanged (≈ 21A at 350W), so each cell carries only ≈ 4.3A.

| | |
|---|---|
| ![2U front](renders/19in_2U-Front.png) | ![2U rear](renders/19in_2U-Rear.png) |
| 2U, front | 2U, rear: two IEC inlets, USB-C outputs, battery + BMS cables |
| ![2U top](renders/19in_2U-PDU_UPS-Internal.png) | ![2U shelf](renders/19in_2U-Battery-Internal.png) |
| PDU-UPS, lid off: PSU A + PDU board (left), PSU B + UPS board (right) | Battery shelf, lid off |

### 5.4 Rear-panel updates for his originals

His **10" Single** and **19" Single** get modified rear panels so they can use an external UPS. These are
his own STL files edited in place (patch + cut + raised labels), so they are drop-in replacements in
the same coordinates: `CAD/his_mods/`.

| His file | Change |
|---|---|
| `10in_Single-Rear.stl` | Vent block (behind the PSU's terminals) → XT60 **24V IN** + XT60 **PSU OUT** |
| `19in_Single-Rear_1.stl` | Vents between the USB-C window and IEC inlet → two XT60s stacked (**PSU OUT** / **24V IN**) |
| `19in_Dual-Rear_1.stl` | (2U model) USB-C window → XT90 **BATTERY**, GX12 **BMS**, RJ45 **LAN** |
| `19in_Dual-Front_1.stl` | (2U model) OLED window + 3 status LEDs between his fans |
| `19in_Dual-Divider.STL` | (2U model) 14 × 16mm cable notch for the 24V links between the halves |

Wiring inside his PDU: PSU +V/-V → **PSU OUT**; **24V IN** → board J1. Without a UPS, a short XT60
loop plug (PSU OUT → 24V IN) restores the original behaviour.

![His panels, modified](renders/His-Panel-Mods.png)

![10in stack, rear](renders/10in_Stack-Rear.png)

*10" stack with the jumper cables: PDU PSU OUT → UPS 24V IN, UPS 24V OUT → PDU 24V IN.*

### 5.5 Connector rules (so nothing can be plugged in wrong)

| Connection | Connector | Why |
|---|---|---|
| Regulated 24V bus (PSU OUT / 24V IN / 24V OUT) | **XT60** | 30A rating, cheap, matches 15A bus |
| Raw battery (6S, 17–22V, up to ~25A) | **XT90** | Different size from XT60, so a battery can never be plugged into a 24V bus port |
| BMS data + shelf fans | **GX12 7-pin** | UART, NTC, fan 12V/PWM/tach; locking, can't be confused with power |
| Network | RJ45 | |

All panel cut-outs are nominal (see `CAD/his_panel_mods.py`). Check them against the actual
connectors before printing.

### 5.5A Symmetric 19" fronts (Matthew's build)

Every 19" front in Matthew's build is **one piece** (sheet metal, no print-bed split) and
**mirror-symmetric** about the centre:

`[ear] LEDs over BUTTON · fan · fan | OLED | fan · fan · LEDs over USB-C [ear]`

- **Fans:** ±70 and ±159mm, which are his right-half fan positions mirrored. They line up vertically
  between the 2U top unit and the shelf.
- **One button per unit**, under the left LED group (16mm latching-style metal button, short body so
  it clears the PSU and pack).
  - **Controller units** (19" Single, 2U top): short press shows the status on the OLED; hold 3s
    for soft power on/off of the whole unit (outputs, charging, backup); hold 10s to force everything
    off.
  - **Battery shelf:** BMS master on/off, i.e. a battery isolation/wake switch.
- **LEDs at each end:**
  - Controller units, left: PSU A, PSU B, battery. Right: on-line, on-battery, fault.
  - Shelf, left: charge level. Right: BMS charge, discharge, fault.
- **USB-C service port** under the right LEDs on the controller units: ESP32-S3 USB for firmware
  and the serial console. The shelf has none there.
- **OLED:** centred on the controller units. The shelf has a centred label instead.
- **10" UPS unit:** follows the same rule, with the button under its three LEDs.
- **Upstream printed track:** keeps his two-half fronts with the edits in `his_mods/`.

![2U front, straight on](renders/19in_2U-Front-Straight.png)

### 5.6 Cooling (fan count is a requirement)

| Unit | Fans | Position | Part (proposed) |
|---|---|---|---|
| 10" UPS unit | **2** × 40 × 20mm | his 10" grid, X = ±47.5mm (lines up with the PDU above) | Noctua NF-A4x20 PWM (same family as his) |
| 19" Single + UPS half | **4** | symmetric at X = ±70 / ±159mm (his right-half positions mirrored) | NF-A4x20 PWM |
| 19" main version, top (PDU-UPS) | **2 chassis fans + 2 PSU fans** | chassis fans at ±70mm; the PSUs' own fans sit behind the ±159mm grilles (his orientation, terminals rear) | NF-A4x20 PWM + HRP-300 built-in |
| 19" 2U battery shelf | **4** × 40 × 10mm | symmetric at X = ±70 / ±159mm, lined up with the unit above | NF-A4x10 PWM (only 10mm depth is free in front of the pack) |

- **Airflow:** front intake to rear exhaust, as in his design.
- **Fan control:** 12V fans driven by the UPS controller from a 24V → 12V buck, PWM by temperature
  (pack NTC, board sensor, BMS temperatures). They run at minimum when idle and full on battery or
  when charging hot.
- **Shelf fans:** powered over the BMS link. The GX12 becomes **7-pin**: UART TX/RX, GND, NTC,
  +12V fan, PWM, tach.
- **Converter heat:** backup at 350W is ≈ 21A through the BQ25822 FETs and inductor, so expect
  roughly 15–20W of loss *(est.)*.

### 5.7 CAD files

- `CAD/ups_cad.py` (build123d): 10" unit and 19" Single layouts. `CAD/his_panel_mods.py`
  (trimesh + manifold3d): edits his panels. `CAD/ups_cad_2u.py`: 2U model and 10" stack scenes.
  Run them in that order with `/opt/eda/bin/python`.
- `CAD/step/`: STEP files of our new parts (front and rear panels, cell holder).
- `CAD/render/`: three.js renderer (headless Chromium). Install with `npm install`, then render with
  `DSF=2 node render.js ../build/<scene> out.png`.
- The PCB, BMS and wiring are placeholder blocks for checking fit, not the real board.

---

### 5.8 Case parts for manufacture (sheet metal)

`CAD/sheetmetal_case.py` turns the 2U chassis into parts a laser-cut and bending shop can make,
for all three variants (`19in_2U`, `10in_2U_orig`, `10in_2U_deep`). For each part it writes:
- a folded STEP model;
- a flat-pattern DXF with CUT and BEND layers;
- an SVG preview.

Each variant also gets a `PARTS.md` table in `CAD/sheetmetal/<variant>/`. Renders are in
`renders/sheetmetal/`.

| # | Part | Material | 19" flat size | Notes |
|---|---|---|---|---|
| 01 | Front panel | 2.0mm | 482.6 × 88.1 | Flat faceplate with ears. PEM FH-M3 studs on the back pass through the tray and lid tabs, so no screws show on the front. PEM standoffs hold the display; the fans screw to the back. |
| 02 | Rear panel | 1.5mm | 453 × 100 | Vent field and connector cut-outs. 10mm returns on all four sides, inside the box. |
| 03 | Base tray | 1.5mm | 611 × 309 | Floor and both walls in one U. Front tabs sit between the fans. PEM nuts for the lid, shelf, brackets and rear panel. |
| 04 | Lid | 1.2mm | 464 × 310 | Side flanges overlap the walls outside. Front tabs take the faceplate studs. |
| 05 | Shelf | 1.5mm | 463 × 291 | PSU M4 holes from the Mean Well drawing, board standoffs and a grommet. 15mm flanges down on all sides. |
| 06 | Rear bracket ×2 | 1.5mm | 99 × 64 | Slotted for depth adjustment. Rack flange on the 2U hole pitch. |

**Bend assumptions:** 90° bends, inside radius R = t, K = 0.44. The shop should confirm these
for their tooling; the DXFs regenerate in about a minute.

**Checks on the generated parts:**
- No two parts overlap in the assembled positions.
- All 88 fastener positions are pin-tested through both mating parts.

**Still to confirm with real parts:**
- the HRP-300 cross hole spacing (assumed 75mm);
- the display standoff positions (Waveshare outline drawing);
- the PEM part numbers against the shop's stock.

## 5A. DC outputs (19" versions)

For networking gear: TP-Link Omada ER605 V2 (12V / 1A), TL-SG108PE V5 (53.5V / 1.31A, 64W PoE budget).
The OC200 takes PoE from the SG108PE (or 5V USB), so it needs no barrel jack.

| Port | Voltage | Source | Limit |
|---|---|---|---|
| DC1, DC2 | 12V fixed | buck from the 24V bus (TI LMR33630, 3A) | 1.5A per port |
| DC3, DC4 | 53.5V fixed (jumper: 48V) | boost from the 24V bus (TI LM5155 + external FET) | 1.4A per port |
| AUX1, AUX2 | 5–22V, set in the web UI (20mV steps) | TI TPS55288 each (I²C buck-boost, current limit up to 6.35A) | set per port |

- **Total power** for all six is capped at **100W** by firmware. If it's exceeded, the AUX ports shed first.
- **Per-port switch and protection:** each port has a TPS1663 eFuse (60V, 6A) for on/off,
  current limit, overvoltage cut-off and current monitoring.
- **Jacks are identical** 5.5 × 2.1mm (centre positive), as requested. Voltage is shown by **stickers**
  (`stickers/dc_port_stickers.svg`, colour per voltage) plus the OLED and web UI.
- **AUX safeguards:** AUX ports start **off** at power-up. The ESP sets the voltage, measures it back,
  and only switches the port on if the reading matches the configured value.
- **Feed:** the board takes power from the 24V bus **before** the PC output switch, so the network
  can stay up after the PCs shut down. On battery, the DC ports stay on until a separate, lower
  threshold (default 15%); each port's on-battery policy is configurable.
- **Location:**
  - 2U top unit: the DC board sits in front of the UPS board, with the jacks in a 2 × 3 grid in the
    right-hand rear panel.
  - 19" Single: the DC board sits in the free front area of his PDU half, with its harness running
    through a notch in his internal wall (`his_mods/19in_Single-Internal_UPS.stl`) to the jacks on the
    UPS-half rear panel. The pack moves 13mm forward to clear them.
- **Runtime for the network alone** *(est.)*: ~50W of network load lasts ≈ 3h40 on the 6S2P core and ≈ 9h
  on the 2U shelf.

## 5B. Remote control (ESP)

The ESP32-S3 on the UPS board is the system controller. It's reachable over Ethernet (web UI, REST,
MQTT with Home Assistant discovery, NUT) and Wi-Fi as a fallback.

| Function | How it's switched | Measured |
|---|---|---|
| Each of the 5 USB-C ports | **New "smart" PDU board** (drop-in for his PCB, see below): one TPS1663 eFuse per port, replacing his single Q1 switch | per-port current and power |
| All USB-C ports (whole PDU) | LM5069 hot-swap on the UPS output | bus current and power (INA228) |
| Each DC jack | TPS1663 eFuse per port on the DC board | per-port current |
| Battery backup on/off | BQ25822 `EN_REV` (backup) and `CE` (charging) over I²C; BMS charge/discharge FETs over the BMS UART | battery V/I, SoC, cell voltages, temperatures |
| Whole system | Soft power-off: all outputs off, charger and backup off, fans idle. The ESP stays alive on standby so it can be switched back on remotely. Locally: hold the front button 3s (10s forces everything off) | — |
| Fans | PWM per fan group | tach |

- **Hard off:** removing mains is the IEC switch(es); for the battery, it's the shelf breaker or BMS
  shutdown. Whether the HRP-300 can be switched off remotely is still to be checked; if it can't,
  the PSU stays powered while the system is soft-off.
- **Default state after a power cut:** "restore last state" (configurable per output).

### Smart PDU board (replacement for his PCB)

Switching each USB-C port needs a switch per port. His board has one P-FET (Q1) for all five, so the
plan is a **drop-in replacement board**:
- Same outline (90 × 130mm from his edge cuts), mounting holes and J1/J2/J3–J12 positions, so
  it fits every variant and his PD modules and harnesses.
- Five TPS1663 eFuses with current monitoring.
- A 4-pin link (RS-485 + 24V/GND) to the UPS controller.
- Used without a UPS, it also answers his issue #31 (remote control and monitoring).

---

## 6. Component shortlist (first pass)

LCSC/JLC stock and prices are **still to be checked** (LCSC search is blocked by bot protection from
here; next step is the offline JLC parts database).

| Block | Candidate | Why | Notes |
|---|---|---|---|
| Charge + backup controller | **TI BQ25822** | Automatic backup mode, 40A capable, 70V | Read the ACUV divider, MOSFET selection and timing sections; SDAA092 app note |
| Power FETs (charger) | 40–60V N-FET, < 3mΩ, PowerPAK/TOLL | ≈ 21A boost | Size from the datasheet's §7.2 design procedure |
| Inductor | 4.7–10µH, ≥ 30A saturation, low DCR | ≈ 21A plus ripple | Shielded, e.g. 17 × 17mm class |
| Input ideal diode | TI **LM74700-Q1** + N-FET | Blocks back-feed into the PSU, low loss at 15A | |
| Output switch | TI **LM5069** + N-FET + sense resistor | On/off, inrush limiting, circuit breaker | |
| Load meter | TI **INA228** | 85V, 20-bit, power/energy registers, I2C | On the 24V OUT shunt |
| MCU | **ESP32-S3-WROOM-1** (LCSC C2913202, library pull tested) | Wi-Fi fallback, USB for flashing | |
| Ethernet | WIZnet **W5500** + magnetics jack | Wired NUT server; not dependent on Wi-Fi | SPI |
| Logic supply | 24V → 3.3V buck (≥ 1A), e.g. TPS62933 class | Runs from the bus, so it stays alive on battery | |
| BMS | Smart 6S LiFePO4 BMS, ≥ 40A, UART (JK-BMS family) | Cell protection and balancing; SoC and cell voltages over UART (its "RS485" port is 3.3V UART-TTL; [esphome-jk-bms](https://github.com/syssi/esphome-jk-bms)) | Confirm the exact 6S-capable model |
| Cells | LiFePO4 32700 6Ah, 3C | Common, cheap, safe chemistry | Buy matched cells from a reputable seller |
| Fuses | Pack fuse ≈ 30A (ANL/MIDI or blade); PSU side 20A | | |
| Bus connectors | Molex Mini-Fit Jr (matches the PDU harness) or XT60 | | |
| DC out: 12V | TI LMR33630 buck (36V in, 3A) | 2 × 12V jacks | |
| DC out: 53.5V | TI LM5155 boost controller + 100V FET | 2 × 53.5V jacks (48V by jumper) | ≈ 80W rating |
| DC out: AUX | TI TPS55288 (2.7–36V in, 0.8–22V out over I²C) | 2 configurable jacks | One per port |
| Port switches | TI TPS1663 eFuse (60V, 6A, current monitor) | 6 DC ports + 5 USB-C ports (smart PDU board) | |
| PSU sharing | ADI LTC4370 two-supply diode-OR current-balancing controller + 2 × N-FET pairs | Main version: PSU A + PSU B share the load | Replaces the 2 × LM74700 |
| USB-A 5V | 5V / 12A buck from 24V (e.g. TI TPS566242 class, or 2 × 6A) + TPS2553 USB power switch per port + TPS2514 charge-detect | 5 × USB-A, 2.4A each | |
| Mains | IEC C14 inlet with fuse holder (T6.3A) and switch; 2 × T3.15A inline fuses, one per PSU | Single input, split internally to both PSUs | |
| Barrel jacks | 5.5 × 2.1mm panel jack, M8 (DC-099 style) | Identical for all 6 ports; stickers mark the voltage | Check the current rating ≥ 5A |
| Fans | **Noctua NF-A4x20 PWM everywhere** (decided 2026-11-16: his fan, one part for all versions) | Cooling requirement R13 | The 10mm NF-A4x10 is dropped; the 1U layouts that used it (10" bank at his 230.5mm depth, 19" shelf) need re-checking |
| Bank board (each bank) | Ideal diode (LM74700 + FET, discharge), current-limited charge switch (~5A), ESP32-S3-MINI-1, CAN transceiver (e.g. TCAN1042), auto-termination | Daisy-chained expansion banks | One per bank |
| Bank connectors | XT90 panel IN/OUT, GX12-7 IN/OUT (CAN H/L, GND, chain-ID, wake, 2 spare) | | |

---

## 7. Open questions and bench tests

| # | Question | How to answer |
|---|---|---|
| Q1 | XPM52C behaviour during the switchover dip (do ports renegotiate?) | Bench: PSU + bench supply, drop the input to 18V for 1–10ms and watch with a USB-C tester and scope |
| Q2 | BQ25822 switchover time and the bus bulk capacitance needed | Datasheet §5.6 / §6.3.3, the SDAA092 app note, then measure |
| Q3 | BQ25822 charge-voltage setting for 21.6V (FB divider) | Datasheet VFB_REG table |
| Q4 | Which 6S BMS: UART protocol support and current rating | Pick a model, check against esphome-jk-bms |
| Q5 | Can the HRP-300 tolerate back-feed if the ideal diode fails? (protection only) | Datasheet / Meanwell support; add a fuse |
| Q6 | ~~10" depth~~ Decided: stay within his enclosures (6S2P) | — |
| Q7 | One UPS per 5-port assembly for the 10-port variants, or a 2-channel unit? | Decide after v1 |

---

## 8. Plan

1. **This spec:** agree requirements, architecture and pack size.
2. **Datasheet deep-dive:** BQ25822 design procedure (FETs, inductor, ACUV divider, compensation), LM5069, LM74700.
3. **Simulation:** ngspice/TI models for the switchover and inrush.
4. **Schematic** in KiCad; ERC; BOM checked against JLC stock.
5. **Bench test of a TI EVM**, if one exists, plus XPM52C tests (Q1) before committing to a PCB.
6. **PCB layout:** 4-layer, 2oz outer layers; DRC; JLC production files.
7. **Enclosures** in build123d: concept done (§5). Next: convert all panels to **sheet-metal flat patterns** (DXF + STEP) for Matthew's build.
8. **Firmware:** ESP32 NUT server, policy engine, web UI, BMS and BQ25822 drivers.
9. **Build, test, document.**
