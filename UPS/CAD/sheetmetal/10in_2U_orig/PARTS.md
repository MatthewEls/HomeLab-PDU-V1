# 10in_2U_orig - sheet-metal parts

Bends: 90 deg, inside radius = t, K = 0.44 (confirm with the bending shop). Finish: powder coat;
mask PEM fasteners and the protective-earth stud.

| # | Part | Qty | Material | Flat size (mm) | Bends | Holes on flanges | Files | Notes |
|---|---|---|---|---|---|---|---|---|
| 01 | front panel | 1 | 2.0 mm mild steel | 254.0 × 88.1 | 0 | 0 | `01_front_panel.step`, `01_front_panel_flat.dxf` | flat 2 mm faceplate, ears with 6 rack slots per side; PEM FH-M3 studs into the tray/lid tabs; PEM standoffs for the display; fans screw to the back |
| 02 | rear panel | 1 | 1.5 mm mild steel | 225.8 × 99.9 | 4 | 10 | `02_rear_panel.step`, `02_rear_panel_flat.dxf` | vent field; connector cut-outs; returns screw to tray/lid |
| 03 | base tray | 1 | 1.5 mm mild steel | 383.8 × 239.9 | 4 | 22 | `03_base_tray.step`, `03_base_tray_flat.dxf` | U-section; PEM nuts for lid, shelf, rear brackets, panels |
| 04 | lid | 1 | 1.2 mm mild steel | 236.8 × 240.4 | 3 | 7 | `04_lid.step`, `04_lid_flat.dxf` | side flanges overlap the walls; screws into wall PEM nuts |
| 05 | shelf | 1 | 1.5 mm mild steel | 235.4 × 204.5 | 2 | 6 | `05_shelf.step`, `05_shelf_flat.dxf` | carries the PSUs and boards; heat/fire barrier over the battery; side flanges only (the battery compartment needs the front and rear edges clear) |
| 06 | rear bracket | 2 | 1.5 mm mild steel | 99.4 × 63.7 | 1 | 4 | `06_rear_bracket.step`, `06_rear_bracket_flat.dxf` | adjustable rear support (pair, mirror the second) |

## Fit check

Board holes off their plate: none
Clashes (overlap > 0.05 mm^3; wires not checked): 27
- bms_hdr@bank x cell_caps: 2.7 mm^3, x -30.8..-30.5, y 8.6..12.6, z 68.4..71.8
- bms_hdr@bank x cells: 4259.6 mm^3, x -98.8..-25.8, y 2.6..17.6, z 30.5..81.3
- bms_hdr@bank x holder: 1.1 mm^3, x -30.5..-27.5, y 6.6..7.5, z 65.3..66.1
- bms_hdr@ctrl x bms_hdr@pwr: 118.2 mm^3, x 96.2..100.0, y 7.3..11.6, z -25.7..-12.6
- bms_hdr@ctrl x comp_black@pwr: 34.0 mm^3, x 95.8..100.0, y 7.3..9.0, z -42.1..-37.4
- bms_hdr@pwr x pcb@ctrl: 83.2 mm^3, x 100.0..101.5, y 6.6..12.6, z -25.7..-9.8
- breaker x psu: 979.9 mm^3, x 77.2..100.0, y 50.1..70.8, z -103.3..-93.2
- cell_caps x comp_black@bank: 2.7 mm^3, x -31.1..-30.5, y 8.3..11.1, z 36.3..39.2
- cell_caps x pcb@bank: 0.2 mm^3, x -31.1..-30.5, y 6.5..6.6, z 43.8..79.7
- cells x comp_black@bank: 377.1 mm^3, x -59.9..-3.7, y 6.6..11.1, z 31.7..72.1
- cells x comp_inductor@bank: 17.9 mm^3, x -81.0..-75.0, y 8.8..11.1, z 58.7..64.8
- cells x comp_metal@bank: 3640.5 mm^3, x -93.2..-12.4, y 6.6..14.6, z 31.9..81.5
- cells x comp_metal@bank_so: 123.6 mm^3, x -100.4..-4.5, y 1.5..5.0, z 35.3..81.8
- cells x fan_frame@bot: 150.9 mm^3, x -72.0..42.4, y 11.9..23.1, z 93.2..94.3
- cells x pcb@bank: 5618.5 mm^3, x -100.4..-3.0, y 5.0..6.6, z 33.5..83.2
- comp_black@pwr x pcb@ctrl: 0.6 mm^3, x 100.0..100.0, y 6.6..9.0, z -42.1..-37.4
- comp_metal@bank_so x holder: 70.9 mm^3, x -101.5..-4.5, y -0.0..5.0, z 30.8..81.8
- comp_metal@ctrl_brk x pcb@pwr: 20.2 mm^3, x 101.6..103.0, y 5.0..6.6, z -11.2..-2.2
- comp_metal@pwr_so x pcb@ctrl: 14.9 mm^3, x 100.0..101.5, y 2.0..5.0, z -57.0..-52.5
- fan_frame@bot x holder: 111.0 mm^3, x -70.7..46.0, y 1.0..26.0, z 93.2..95.8
- fan_hub@bot x holder: 3.7 mm^3, x 44.2..46.0, y 16.0..26.0, z 95.4..95.8
- holder x pcb@bank: 120.1 mm^3, x -103.0..-27.5, y 5.0..6.6, z 29.2..67.8
- pcb@ctrl x pcb@pwr: 144.6 mm^3, x 100.0..101.6, y 5.0..6.6, z -58.8..-2.2
- pcb_disp@disp x psu: 396.0 mm^3, x 0.8..29.0, y 43.5..80.6, z 107.7..109.3
- psu x screw@disp: 54.4 mm^3, x 23.5..28.5, y 75.1..80.1, z 108.2..111.2
- psu x sheet:03_base_tray: 271.8 mm^3, x 105.8..107.3, y 43.8..63.0, z -77.0..-62.0
- psu x sheet:06_rear_bracket: 22.5 mm^3, x 107.3..108.8, y 43.8..44.8, z -77.0..-62.0
