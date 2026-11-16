# Part envelopes (for locking the shells)

Mechanically significant off-the-shelf parts, with the best dimensions found so far.

**Confidence levels:**
- ✅ manufacturer datasheet
- ⚠️ retailer listing or conflicting sources: measure a sample before freezing
- ❓ not found

| Part | Use | Envelope (mm) | Mounting / cut-out | Conf. | Source |
|---|---|---|---|---|---|
| Mean Well **HRP-450-24** | 19" 2U (×2), 10" deep version | Body 218 × 105 × 41. Terminals at **both ends**: AC in +12 max, DC out +18 max, so **248 overall** | 4 × M4 bottom (152.4 pitch), 8 × M4 sides. Fan at the **AC end**; air flows **out of the AC end**. Fan on at 20 ± 10% load or 50°C. CN100: DC-OK, GND, +S, -S | ✅ | Mean Well HRP-450-SPEC (2026-04-03) |
| Mean Well **HRP-300-24** | 10" original-depth version | Body 199 × 105 × 41; terminal block at one end (+17 max), so ≈ 216 overall | 4 × M4 bottom (168.5 pitch). Fan at the end **opposite the terminals**; air flows terminal end → fan end. Fan on at 35 ± 15% load or 50°C | ✅ | Mean Well HRP-300-SPEC (2026-04-03) |
| Noctua **NF-A4x20 PWM** | 40mm chassis fans | 40 × 40 × 20 (22 with pads) | 32 × 32 hole pitch. 9.4 m³/h, 2.26 mmH₂O, 14.9 dB(A) | ✅ | noctua.at spec page |
| ~~Noctua NF-A4x10 PWM~~ | **dropped:** NF-A4x20 everywhere (ShrikeLab's fan, one part for all versions) | 40 × 40 × 10 | 32 × 32 | — | — |
| Amass **XT90E-M** | battery / bank power | ≈ 42 × 22.8 × 15.1 | 2 × Ø3.2, **32.4 pitch** | ⚠️ one retailer | Maplin listing |
| Amass **XT60E-M** | 24V links (10") | ≈ 27.1 × 9.1 × 16.7 | M2.5 or M3 (sources conflict); pitch not found | ⚠️ | retailer listings |
| **GX12** 4/7-pin panel socket | CTRL, bank bus | M12 thread | **Ø12** hole; depth behind panel not found | ⚠️ | listings |
| Schurter **4301** C14 inlet (+fuse) | mains inlet | snap-in | cut-out ≈ **27.6 × 31.6** for a 2.0mm panel (variant-specific; pick the variant for 1.5mm steel) | ⚠️ depth not found | DigiKey 4301.2063 |
| ~~1.3" OLED I²C (SH1106)~~ | **dropped** (OLED burns in on a 24/7 screen) | PCB 35.6 × 33 × 6.2 | 4 × Ø2.5 at **30.5 × 28** | ✅ (Adafruit board) | adafruit.com |
| 16mm latching button + LED ring | front button | Ø16 hole, M16 × 1 thread | rear depth not found (typ. 30–40, short-body ≈ 20) | ⚠️ | listings |
| JK BMS **B1A8S10P / B2A8S20P** (4–8S) | bank BMS (off-the-shelf) | **153 × 126–136 × 17.6** | — | ✅ (JK manual) | JK manual |
| Coolgear **CG-PD140UM-PCBA** | 140W EPR port (ready board) | 12–24V DC in, buck-boost, 28V 5A EPR | size not retrieved | ⚠️ | coolgear.com |
| **Waveshare ESP32-S3-Touch-LCD-4.3** | **19" 2U display (chosen)** | Board 106.1 × 67.8 (touch version; 105.4 × 67.1 without touch); 4.3" active area ≈ 95.0 × 53.9 | Window ≈ 96 × 55; 4 × M2.5 (positions from the outline drawing) | ⚠️ board size from Waveshare docs; hole positions to confirm | https://www.waveshare.com/esp32-s3-touch-lcd-4.3.htm |
| **5.0" IPS 800×480** (RGB) | 19" alternative (not chosen) | Module 120.7 × 75.8 × ~3; active area 108 × 64.8 | Window 109 × 65.8 | ⚠️ datasheet to confirm | **BuyDisplay ER-TFT050-6** (IPS, RGB, 120.70 × 75.80 × 2.8): https://www.buydisplay.com/ips-5-tft-lcd-display-module-wvga-800x480-high-resolution-for-mp4-gps · alt. Crystalfontz CFAF800480E0-050SN |
| **Waveshare ESP32-S3-Touch-LCD-2.8** | **10" 2U display (chosen 2026-11-16)**: ESP32-S3R8, ST7789 240×320, CST3530 touch, UART on an SH1.0 12-pin, 5V | ⚠️ outline in the docs drawing (V2 since June 2026) | ⚠️ | ⚠️ confirm IPS | https://docs.waveshare.com/ESP32-S3-Touch-LCD-2.8 |
| 2.8" IPS 240×320 bare panel (SPI) | superseded by the Waveshare board above | ≈ 50 × 69.2 × 2.45; active area 43.2 × 57.6 | Window 44.2 × 58.6 | ⚠️ confirm IPS on the BuyDisplay part | **Newhaven NHD-2.8-240320AF-CSXP-F** (IPS, no touch, 50 × 69.2 × 2.39): https://newhavendisplay.com/2-8-inch-ips-tft-without-touchscreen/ · alt. BuyDisplay ER-TFT028A3-4 (ST7789V, 50.2 × 69.3 × 2.8): https://www.buydisplay.com/2-8-inch-tft-lcd-display-capacitive-touch-screen-st7789v-spi-240x320 |
| **1.9" IPS 170×320** (SPI, ST7789) | 1U displays, 2U bar option | 49.72 × 25.80 × 1.4; active area 42.72 × 22.70 | Window 43.7 × 23.7 | ✅ | **BuyDisplay ER-TFT019-1** (bare panel): https://www.buydisplay.com/full-viewing-angle-spi-1-9-inch-ips-tft-lcd-display-panel-170x320-st7789 · prototyping: Waveshare 1.9" module https://www.waveshare.com/1.9inch-lcd-module.htm |
| LiFePO4 **32700** 6Ah | cells | Ø32.2 × 70.5 (with tab), ≈ 140g | 3C continuous | ⚠️ pick a named cell | vendor datasheets |

## What this means for the shell

1. **Depth for the HRP-450 is about 300mm.** It's 248mm with both terminal blocks, plus room to bend
   the AC and heavy DC wires at both ends (≈ 15–20mm each), plus the panels. That applies to the
   **19" 2U** (his 270mm isn't enough) and the **10" deep** version. The **10" original-depth**
   version keeps his 230.5mm with the HRP-300 (≈ 216mm overall).
2. **HRP-450 airflow.** To keep the PSU fans at the front (his convention), the HRP-450 goes in
   **AC end forward** and **DC end at the rear**. The mains runs from the rear inlet along the side
   in sleeving to the front terminals. The DC end at the rear sits close to the boards and outputs.
3. **The off-the-shelf 4–8S JK BMS is too big** (153 × 126mm). It doesn't fit beside a 12-cell pack
   in a 10" unit. Options:
   - integrate the BMS on our **bank board** (e.g. TI BQ76942, 3–10S, protection, balancing,
     coulomb counting, I²C straight to the ESP32-C3); or
   - find a smaller 6S UART BMS (Daly class).
4. **Measure samples before freezing:** the XT60E-M, GX12, 16mm button, C14 inlet variant and 32700
   cell + holder all have conflicting or missing figures. A small sample order (a few of each) settles
   them in an afternoon with calipers.
