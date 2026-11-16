# Brief for every board-design agent (read fully before starting)

You are designing ONE circuit board of the HomeLab-PDU UPS add-on as a real KiCad 9 project. Several
agents design other boards in parallel, so stay inside your own folder `UPS/PCB/<board>/`.

## Read first
- `UPS/INTERCONNECT.md`: the board list, power tree, harness list (H1–H23), buses, temperature/fan map,
  and the "one parts kit" rule (same components everywhere).
- `UPS/README.md`: architecture (§2), power budget (§3), NUT/shutdown (§4), DC outputs (§5A), ESP control (§5B), shortlist (§6).
- `UPS/CAD/boards_2u.py`: target board sizes and where they sit (PWR 54×130, CTRL 38×70 → being grown to 38×90, BANK 54×100).
- `UPS/PCB/ctrl/ctrl_design.py`: the reference design file (controller). Copy its style. It shows the
  harness pin-outs that YOUR connectors must mate with (J1 PWR, J2 FRONT, J3 IO, J4 DC, J5 BANK/CAN, J6 SPDU).

## Toolchain (already installed, do not reinstall)
- **Schematic generator:** `UPS/PCB/tools/kigen.py`. Describe parts and nets in Python; it writes a real
  `.kicad_sch` with a wire and a label on every pin. Any pin that is neither connected nor `.NC()` aborts the build.
  - Parts: `d.part("Lib:Symbol", "U", value, footprint, lcsc=..., block=...)`, then `.conn({pin: net})` (pin by number or name).
  - Passives: `d.R(...)` and `d.C(...)` pick an in-stock JLC part automatically. Cap voltage goes after "/", e.g. "2.2uF/50V". Default 16V.
- **Required setup** at the top of your design file, before building:
  ```python
  import os; os.environ["PICK_CACHE"] = str(HERE / "passives.json")
  import pick; from kigen import Design; Design.picker = staticmethod(pick.pick)
  ```
- **Part search (offline JLC/LCSC database, 4.4M parts):** `/opt/eda/bin/python UPS/PCB/tools/jlc.py <MPN prefix>`.
  In Python: `jlc.search()`, `jlc.by_lcsc()`, `jlc.passive()`.
  - Prefer in-stock parts; prefer JLC basic/preferred.
  - Some big modules (ESP32-S3 modules) show no JLC stock. That's fine: they are global-sourced.
- **Symbols:** KiCad 9 standard libraries in `/usr/share/kicad/symbols`.
  - If a chip has no KiCad symbol, write one by hand into `UPS/PCB/<board>/<board>.kicad_sym`, with pins
    and numbers taken from the datasheet pin table.
  - Pass `lib_dirs=[HERE]` to `Design(...)`.
  - Never edit shared libraries.
- **Footprints:** KiCad 9 standard footprints only (`/usr/share/kicad/footprints/*.pretty`), e.g.
  `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm`, `Package_TO_SOT_SMD:SOT-23-6`, `Connector_JST:JST_GH_BM08B-GHS-TBT_1x08-1MP_P1.25mm_Vertical`.
  - Check that every symbol pin number exists as a pad in the chosen footprint (grep `(pad "N"` in the `.kicad_mod`).
  - EasyEDA (easyeda2kicad) is rate-limited. Don't use it.
  - Harness connectors are JST-GH compatible (CJT A1257WV-S-xP, vertical, max 12 pins): `Connector_JST:JST_GH_BMxxB-GHS-TBT_1xxx-1MP_P1.25mm_Vertical`
    with symbol `Connector_Generic_MountingPin:Conn_01xNN_MountingPin` (pin "MP" = mounting pads, connect it to GND).
    LCSC: 4P C225120, 6P C225122, 8P C225124, 12P C272988.
- **Datasheets:**
  - Download them: `curl -sL -A "Mozilla/5.0" -o ~/.local/eda/ds/<part>.pdf https://www.ti.com/lit/ds/symlink/<part>.pdf`.
    ti.com works; most other vendor sites are blocked by the firewall. Try analog.com for ADI parts.
  - Read with PyMuPDF: `PYTHONPATH=~/.local/eda/py /opt/eda/bin/python -c "import pymupdf; ..."`.
  - Use WebSearch when a site is blocked.
  - **Every component value must come from the datasheet's design procedure or an equation you show.**
- **Electrical rule check:** `cd UPS/PCB/<board> && kicad-cli sch erc --severity-all -o erc.rpt <board>.kicad_sch`.
  - Target **0 errors**.
  - Warnings only where explained in `DESIGN.md`.
  - Use `power:PWR_FLAG` on supply nets that no power_out pin drives.

## Deliverables in `UPS/PCB/<board>/`
1. `<board>_design.py`: the netlist source. Running it writes `<board>.kicad_sch` and `<board>.kicad_pro`.
2. `erc.rpt` with 0 errors.
3. `<board>.pdf` from `kicad-cli sch export pdf`.
4. `DESIGN.md` covering:
   - purpose, block diagram in words, and the connector pin-outs;
   - every calculation (dividers, inductors, current limits, thermal) with the datasheet section it comes from;
   - the BOM highlights (LCSC numbers, stock);
   - the target board size, placement notes for layout (hot parts, high-current paths, connector edges);
   - open questions.

**Not in scope:** PCB layout. The lead agent builds the layout pipeline next. Don't commit or push: the lead agent commits.

## Design rules
- 24V bus nominal 24V, up to ~26V. Parts on it must be rated ≥ 40V (60V preferred) and protected with a TVS, as on CTRL.
- 3.3V logic. I²C remote boards get pull-ups at CTRL already, so no extra pull-ups on your side, except one optional DNP pair.
- Every logic line that leaves the board gets a 100Ω series resistor.
- Outputs default OFF at reset (pull-downs on enables).
- Temperature: a 10k B3950 NTC on the hottest spot of your board, read by your ADC or the I²C ADC.
- Reuse the kit:
  - ESP32-S3 (MINI-1 on small boards); LMR16006 24V→12V, TPS563201 12V→3.3V for logic rails;
  - SN65HVD230 CAN; SP3485EN RS-485;
  - TCA9535 expander; TPS1663 eFuse for ports ≤ 6A; LM5069 for higher-current switching; INA228 for power metering.
- Mounting: M3 holes (`MountingHole:MountingHole_3.2mm_M3_Pad_Via`) at 4mm from the corners, as in `UPS/CAD/boards_2u.py` (`_corner_holes`).

---

# Phase 2: PCB layout (read this when the lead asks you to lay out your board)

**Pipeline:** `UPS/PCB/tools/pcbgen.py`. Run it with the **system** Python, which has KiCad's pcbnew:
`/usr/bin/python3 UPS/PCB/tools/pcbgen.py UPS/PCB/<board>/<board>_layout.py [--no-route]`.

It runs: netlist from your schematic → KiCad standard footprints → your fixed placements → auto-placement of
the rest next to the parts they share nets with → outline/zones/net classes → Freerouting 2.1 (headless) →
zone fill → DRC → Gerbers, drill, pick-and-place, BOM, STEP, renders. All outputs go to `<board>/fab/`,
`<board>/drc.rpt` and `<board>/<board>-top.png`/`-iso.png`.

**Reference:** `UPS/PCB/ctrl/ctrl_layout.py`. Copy its style. Each layout file defines:
- `NAME`, `W`, `H` (mm; origin top-left), `LAYERS = 4`.
- `FIXED = {"=Value": (x, y, rot[, "B"])}`: hand-placed parts, keyed by their schematic **value** (`"=Value#2"`
  for the 2nd part with that value) or by reference.
  - Place by hand: every connector (board edges and the CAD positions), big ICs, inductors, power FETs,
    sense resistors, terminals and mounting holes.
  - Group each switching converter tightly (input cap, switch, diode/FET, inductor loop).
- `NEAR = {"=Value": "=OtherValue" | (x, y)}`: optional pull for auto-placed parts.
- `KEEPOUT = [(x0, y0, x1, y1)]`: areas the auto-placer must not use.
- `SPACING = 0.6`: courtyard gap that leaves routing channels.
- `BACK_OK = True`: lets small passives go on the back when the front is full. Only allow it if nothing
  presses against the back of your board.
- `ZONES = [("GND", "In1.Cu")]`: zones present **during** routing. Keep In1 as a solid GND plane: the
  router then gives every GND pad its own via.
- `ZONES_AFTER = [("GND", "B.Cu"), ("GND", "F.Cu"), ("NET", "F.Cu", (x0, y0, x1, y1), priority)]`: pours added
  **after** routing.
  - High-current copper (10–35A paths) belongs here as rectangles on F.Cu/B.Cu/In2.Cu, with priority > 0
    so it wins over the GND pour.
  - Size the copper from IPC-2152, 2oz outer: about 3mm width per amp for a 10°C rise is very conservative;
    use a pour and stitch it with vias.
- `NETCLASSES = {"Name": dict(width, clearance, via, drill, nets=[patterns])}`.

**Lessons from CTRL. Follow them or the router stalls:**
1. **Never give GND or 3V3 a width wider than your finest pin** (0.25mm). The plane does the current work.
   Only nets whose pads are all big (power terminals, inductors, FETs, connectors) get wide classes.
2. **Leave In2 as a signal layer.** Freerouting cannot route on a layer filled with a pour.
3. **Set `ROUTE_PASSES = 100`.** It converges late; CTRL needed about 80 passes.
4. **Through-hole parts block both sides.** The placer handles this, but fixed THT parts near back-side
   passives need room.
5. **Target:** DRC with **0 errors and 0 unconnected items** (`grep -E "^\[" drc.rpt | sort | uniq -c`).
   Starved-thermal warnings on pours are OK if explained.

**Do not edit the shared `tools/pcbgen.py`.** If you need behaviour it lacks:
- create `<board>/pcbgen_local.py` that imports it and overrides what you need, **or**
- post-process the board with pcbnew in your own script after it runs (e.g. hand-drawn power copper,
  stitching vias, custom footprints in `<board>/<board>.pretty` with a project `fp-lib-table`).

Write any footprint KiCad lacks from the datasheet land pattern, then verify the pad numbers against your symbol.

**Board outlines must match the CAD:**
- PWR 54 × 130, BANK 54 × 100, IO 191 × 49, DC 70 × 74, FRONT-L 30 × 81, FRONT-U 24 × 20.
- SPDU: his exact Edge_Cuts and hole positions (from his IPC netlist and position file).
- M3 holes as in `UPS/CAD/boards_2u.py`. Tell the lead if you need a different size or hole pattern;
  don't change the CAD yourself.

**Report back with:**
- the DRC summary;
- the board size and layer usage;
- the high-current copper widths and current density;
- the render path;
- anything you could not resolve.

Also add a "Layout" section to your DESIGN.md.
