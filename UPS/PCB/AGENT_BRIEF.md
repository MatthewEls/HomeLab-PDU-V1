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
