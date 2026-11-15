# HomeLab PDU – Battery Backup (DC UPS) Module

**Status:** design spec, draft 1 (2026-11-15). Nothing here is built or tested yet.
Figures marked *(est.)* are calculations from typical part ratings, not measurements.

An optional battery backup for the [ShrikeLab HomeLab PDU](../README.md). It keeps the PDU's
24V rail alive through a mains outage, tells the connected PCs to shut down cleanly, and
switches them back on when mains returns.

This is a derivative of the HomeLab PDU and is released under the same licence, CERN-OHL-S v2.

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
| PDU board (edge cuts) | 141.8 × 168.3 |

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
| Front | his left front unchanged; his right front with an OLED window + 3 LEDs added (his button becomes the UPS button) | his blank left front; new right half with vents and label |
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

### 5.6 Cooling (fan count is a requirement)

| Unit | Fans | Position | Part (proposed) |
|---|---|---|---|
| 10" UPS unit | **2** × 40 × 20mm | front: one over the battery bay, one over the electronics column | Noctua NF-A4x20 PWM (same family as his) |
| 19" Single + UPS half | **4** total: his 2 + our 2 | our half: one over the pack, one over the electronics | NF-A4x20 PWM |
| 19" 2U top (PDU-UPS) | **4**: his four front grilles | behind his `19in_Dual` fronts | NF-A4x20 (his parts list) |
| 19" 2U battery shelf | **4** × 40 × 10mm | front; his blank left front gets 2 grilles (`19in_Single-Front_2_Fans.stl`), our right front has 2 | NF-A4x10 PWM (only 10mm depth is free in front of the pack) |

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
7. **Enclosures** in build123d: concept done (§5); next is the PDU rear-panel variant and printable details.
8. **Firmware:** ESP32 NUT server, policy engine, web UI, BMS and BQ25822 drivers.
9. **Build, test, document.**
