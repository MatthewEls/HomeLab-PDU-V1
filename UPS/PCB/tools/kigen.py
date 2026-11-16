"""
kigen - write real KiCad 9 schematics from a Python netlist.

Every part is a real library symbol (KiCad standard libraries, or symbols fetched from LCSC/EasyEDA with
easyeda2kicad into the project library). Every pin gets a short wire and a net label, or a no-connect
flag when the design says so. Pins that are neither connected nor declared NC stop the build, so
nothing is left floating by accident. The result opens in KiCad like any hand-drawn schematic and is
checked with KiCad's own ERC (kicad-cli).

    d = Design("ctrl", "UPS controller (CTRL)")
    u = d.part("RF_Module:ESP32-S3-WROOM-1", "U1", "ESP32-S3-WROOM-1-N16R2", fp, lcsc="C2913206", block="MCU")
    u.conn(EN="EN", IO0="BOOT", GND="GND", **{"3V3": "+3V3"})
    d.R("10k", "+3V3", "EN", block="MCU")          # passives get refs and footprints automatically
    d.write(folder)
"""
import math
import os
import re
import uuid as _uuid
from pathlib import Path

KICAD_SYM = Path(os.environ.get("KICAD9_SYMBOL_DIR", "/usr/share/kicad/symbols"))
GRID = 1.27


# ----------------------------------------------------------------------------- S-expressions
def parse(text):
    tokens = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+', text)
    stack, cur = [], []
    for t in tokens:
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done = cur
            cur = stack.pop()
            cur.append(done)
        else:
            cur.append(t)
    return cur[0]


def dump(x, ind=0):
    if not isinstance(x, list):
        return x
    if not any(isinstance(e, list) for e in x):
        return "(" + " ".join(dump(e) for e in x) + ")"
    pad = "\t" * (ind + 1)
    out = "(" + " ".join(dump(e) for e in x if not isinstance(e, list))
    for e in x:
        if isinstance(e, list):
            out += "\n" + pad + dump(e, ind + 1)
    return out + "\n" + "\t" * ind + ")"


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def uq(s):
    return s[1:-1].replace('\\"', '"').replace("\\\\", "\\") if isinstance(s, str) and s.startswith('"') else s


def find(node, key):
    return [e for e in node if isinstance(e, list) and e and e[0] == key]


def uid():
    return str(_uuid.uuid4())


# ----------------------------------------------------------------------------- symbol libraries
class Library:
    """Loads symbols from .kicad_sym files (standard or project), resolving `extends`."""

    def __init__(self, extra_dirs=()):
        self.dirs = [KICAD_SYM] + [Path(d) for d in extra_dirs]
        self.cache = {}

    def _file(self, lib):
        for d in self.dirs:
            f = d / f"{lib}.kicad_sym"
            if f.exists():
                return f
        raise FileNotFoundError(f"symbol library {lib} not found in {self.dirs}")

    def _lib(self, lib):
        if lib not in self.cache:
            tree = parse(self._file(lib).read_text())
            self.cache[lib] = {uq(s[1]): s for s in find(tree, "symbol")}
        return self.cache[lib]

    def symbol(self, lib_id):
        lib, name = lib_id.split(":", 1)
        syms = self._lib(lib)
        if name not in syms:
            raise KeyError(f"{lib_id} not found")
        s = [list(e) if isinstance(e, list) else e for e in syms[name]]
        ext = find(s, "extends")
        if ext:
            base = self.symbol(f"{lib}:{uq(ext[0][1])}")
            bname = uq(base[1])
            props = {uq(p[1]): p for p in find(s, "property")}
            merged = [e for e in base if not (isinstance(e, list) and e[0] == "property" and uq(e[1]) in props)]
            merged += list(props.values())
            for e in merged:                                   # rename sub-symbols to this symbol's name
                if isinstance(e, list) and e[0] == "symbol":
                    e[1] = q(uq(e[1]).replace(bname, name, 1))
            merged[1] = q(name)
            s = merged
        return s


def pins_of(sym, unit=1):
    """[(number, name, type, x, y, angle, length, hidden)] for the given unit (plus unit-0 shared pins)."""
    name = uq(sym[1])
    out = []
    for sub in find(sym, "symbol"):
        m = re.match(re.escape(name) + r"_(\d+)_(\d+)$", uq(sub[1]))
        if not m or int(m.group(1)) not in (0, unit):
            continue
        for p in find(sub, "pin"):
            at = find(p, "at")[0]
            ln = find(p, "length")
            nm = find(p, "name")[0]
            nb = find(p, "number")[0]
            hidden = any(e == "hide" for e in p) or any(isinstance(e, list) and e[0] == "hide" and "yes" in e for e in p)
            out.append((uq(nb[1]), uq(nm[1]), p[1], float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0,
                        float(ln[0][1]) if ln else 2.54, hidden))
    return out


def units_of(sym):
    name = uq(sym[1])
    us = set()
    for sub in find(sym, "symbol"):
        m = re.match(re.escape(name) + r"_(\d+)_(\d+)$", uq(sub[1]))
        if m and int(m.group(1)) > 0:
            us.add(int(m.group(1)))
    return sorted(us) or [1]


def body_bbox(sym, unit=1):
    """Approximate body box from graphics (rectangles, polylines) and pin ends, in lib coords."""
    name = uq(sym[1])
    xs, ys = [0.0], [0.0]
    for sub in find(sym, "symbol"):
        m = re.match(re.escape(name) + r"_(\d+)_(\d+)$", uq(sub[1]))
        if not m or int(m.group(1)) not in (0, unit):
            continue
        for r in find(sub, "rectangle"):
            for k in ("start", "end"):
                v = find(r, k)[0]
                xs.append(float(v[1]))
                ys.append(float(v[2]))
        for pl in find(sub, "polyline"):
            for xy in find(find(pl, "pts")[0], "xy"):
                xs.append(float(xy[1]))
                ys.append(float(xy[2]))
        for c in find(sub, "circle"):
            v, rr = find(c, "center")[0], float(find(c, "radius")[0][1])
            xs += [float(v[1]) - rr, float(v[1]) + rr]
            ys += [float(v[2]) - rr, float(v[2]) + rr]
    for (_, _, _, x, y, a, l, _) in pins_of(sym, unit):
        xs.append(x)
        ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


# ----------------------------------------------------------------------------- design
FOOT = {   # default footprints for generic passives (JLC basic sizes)
    "R0402": "Resistor_SMD:R_0402_1005Metric", "R0603": "Resistor_SMD:R_0603_1608Metric",
    "R0805": "Resistor_SMD:R_0805_2012Metric", "R1206": "Resistor_SMD:R_1206_3216Metric",
    "C0402": "Capacitor_SMD:C_0402_1005Metric", "C0603": "Capacitor_SMD:C_0603_1608Metric",
    "C0805": "Capacitor_SMD:C_0805_2012Metric", "C1206": "Capacitor_SMD:C_1206_3216Metric",
    "C1210": "Capacitor_SMD:C_1210_3225Metric",
}


class Part:
    def __init__(self, design, lib_id, ref, value, footprint, fields, block, unit=1):
        self.d, self.lib_id, self.ref, self.value, self.footprint = design, lib_id, ref, value, footprint
        self.fields, self.block, self.unit = fields, block, unit
        self.sym = design.lib.symbol(lib_id)
        self.pins = pins_of(self.sym, unit)
        self.nets = {}          # pin number -> net
        self.nc = set()
        self.pos = None

    def _numbers(self, key):
        key = str(key)
        nums = [p[0] for p in self.pins if p[0] == key]
        if not nums:
            nums = [p[0] for p in self.pins if p[1] == key]
        if not nums:
            raise KeyError(f"{self.ref} ({self.lib_id}): no pin '{key}'. Pins: "
                           + ", ".join(sorted({f'{p[0]}:{p[1]}' for p in self.pins})))
        return nums

    def conn(self, mapping=None, **kw):
        for k, net in {**(mapping or {}), **kw}.items():
            for n in self._numbers(k):
                if n in self.nets and self.nets[n] != net:
                    raise ValueError(f"{self.ref} pin {n} already on {self.nets[n]}, not {net}")
                self.nets[n] = net
        return self

    def NC(self, *keys):
        for k in keys:
            self.nc.update(self._numbers(k))
        return self

    def __setitem__(self, key, net):
        self.conn({key: net})


class Design:
    def __init__(self, name, title, rev="0.1", paper="A1", lib_dirs=(), company="ShrikeLab HomeLab-PDU / UPS add-on"):
        self.name, self.title, self.rev, self.paper, self.company = name, title, rev, paper, company
        self.lib = Library(lib_dirs)
        self.parts = []
        self.counters = {}
        self.blocks = []        # (name, note)
        self.block_notes = {}
        self.notes = []

    # -- parts
    def _ref(self, prefix):
        self.counters[prefix] = self.counters.get(prefix, 0) + 1
        return f"{prefix}{self.counters[prefix]}"

    def block(self, name, note=""):
        if name not in self.block_notes:
            self.blocks.append(name)
        self.block_notes[name] = note
        return name

    def part(self, lib_id, ref, value, footprint, lcsc=None, block="MAIN", mpn=None, unit=1, dnp=False, **extra):
        prefix = re.match(r"[A-Z#]+", ref).group(0) if ref and not ref[-1].isdigit() else None
        if prefix:                                    # "U" -> next free U number
            ref = self._ref(prefix)
        fields = {}
        if lcsc:
            fields["LCSC"] = lcsc
        if mpn:
            fields["MPN"] = mpn
        fields.update(extra)
        if block not in self.block_notes:
            self.block(block)
        p = Part(self, lib_id, ref, value, footprint, fields, block, unit)
        p.dnp = dnp
        self.parts.append(p)
        return p

    picker = None          # callable(kind, value, size) -> LCSC code; set by the design (see pick.py)

    def _two(self, kind, lib_id, value, a, b, size, lcsc, block, **kw):
        if lcsc is None and Design.picker:
            lcsc = Design.picker(kind, value, size)
        p = self.part(lib_id, kind, value, FOOT[("R" if kind == "R" else "C") + size], lcsc=lcsc, block=block, **kw)
        p.conn({"1": a, "2": b})
        return p

    def R(self, value, a, b, size="0402", lcsc=None, block="MAIN", **kw):
        return self._two("R", "Device:R", value, a, b, size, lcsc, block, **kw)

    def C(self, value, a, b, size="0402", lcsc=None, block="MAIN", **kw):
        return self._two("C", "Device:C", value, a, b, size, lcsc, block, **kw)

    def note(self, text):
        self.notes.append(text)

    # -- checks
    def check(self):
        errs = []
        refs = set()
        for p in self.parts:
            if p.ref in refs:
                errs.append(f"duplicate ref {p.ref}")
            refs.add(p.ref)
            for (num, name, typ, *_r) in p.pins:
                if num not in p.nets and num not in p.nc:
                    errs.append(f"{p.ref} {p.value}: pin {num} ({name}) not connected and not marked NC")
        nets = {}
        for p in self.parts:
            for n, net in p.nets.items():
                nets.setdefault(net, []).append(f"{p.ref}.{n}")
        for net, pins in nets.items():
            if len(pins) < 2 and not net.startswith("NC_"):
                errs.append(f"net {net} has a single pin ({pins[0]})")
        if errs:
            raise SystemExit("design check failed:\n  " + "\n  ".join(errs))
        return nets

    # -- schematic output
    def _place(self):
        """Blocks in columns; parts in each block in rows. Returns the drawing extents."""
        x0, y0 = 30.0, 40.0
        col_x, col_w_max, y = x0, 0.0, y0
        page_h = {"A0": 841, "A1": 594, "A2": 420, "A3": 297, "A4": 210}[self.paper] - 30
        self.frames = []
        for b in self.blocks:
            members = [p for p in self.parts if p.block == b]
            if not members:
                continue
            # lay out the block's parts in rows of max width 230 mm
            rows, row, row_w = [], [], 0.0
            sizes = []
            for p in members:
                bx0, by0, bx1, by1 = body_bbox(p.sym, p.unit)
                lab_l = max([len(p.nets.get(n, "")) for (n, _, _, x, y, a, l, h) in p.pins if a == 0] + [0]) * 1.1
                lab_r = max([len(p.nets.get(n, "")) for (n, _, _, x, y, a, l, h) in p.pins if a == 180] + [0]) * 1.1
                lab_v = 8.0 if any(a in (90, 270) for (n, _, _, x, y, a, l, h) in p.pins) else 0.0
                w = (bx1 - bx0) + lab_l + lab_r + 16
                h = (by1 - by0) + 2 * lab_v + 14
                sizes.append((p, w, h, bx0, by0, bx1, by1, lab_l, lab_v))
            for s in sizes:
                if row and row_w + s[1] > 240:
                    rows.append(row)
                    row, row_w = [], 0.0
                row.append(s)
                row_w += s[1]
            if row:
                rows.append(row)
            bw = max(sum(s[1] for s in r) for r in rows) + 10
            bh = sum(max(s[2] for s in r) for r in rows) + 18
            if y + bh > page_h and y > y0:
                col_x += col_w_max + 12
                col_w_max, y = 0.0, y0
            self.frames.append((b, col_x, y, col_x + bw, y + bh))
            ry = y + 14
            for r in rows:
                rx = col_x + 6
                rh = max(s[2] for s in r)
                for (p, w, h, bx0, by0, bx1, by1, lab_l, lab_v) in r:
                    sx = rx + lab_l + 8 - bx0
                    sy = ry + lab_v + 6 + by1                 # lib y up -> sch y down
                    p.pos = (round(sx / GRID) * GRID, round(sy / GRID) * GRID)
                    rx += w
                ry += rh
            y += bh + 10
            col_w_max = max(col_w_max, bw)
        return col_x + col_w_max

    def write(self, folder):
        self.check()
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        width = self._place()
        root = uid()
        items = []
        lib_syms = {}
        for p in self.parts:
            if p.lib_id not in lib_syms:
                s = [e for e in p.sym]
                s = list(s)
                s[1] = q(p.lib_id)
                lib_syms[p.lib_id] = s
        L = 2.54
        for p in self.parts:
            sx, sy = p.pos
            props = [["property", q("Reference"), q(p.ref), ["at", f"{sx:.2f}", f"{sy - 2:.2f}", "0"],
                      ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", "left"]]],
                     ["property", q("Value"), q(p.value), ["at", f"{sx:.2f}", f"{sy + 2:.2f}", "0"],
                      ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", "left"]]],
                     ["property", q("Footprint"), q(p.footprint), ["at", f"{sx:.2f}", f"{sy:.2f}", "0"],
                      ["effects", ["font", ["size", "1.27", "1.27"]], ["hide", "yes"]]],
                     ["property", q("Datasheet"), q(p.fields.get("Datasheet", "")), ["at", f"{sx:.2f}", f"{sy:.2f}", "0"],
                      ["effects", ["font", ["size", "1.27", "1.27"]], ["hide", "yes"]]]]
            for k, v in p.fields.items():
                if k == "Datasheet":
                    continue
                props.append(["property", q(k), q(v), ["at", f"{sx:.2f}", f"{sy:.2f}", "0"],
                              ["effects", ["font", ["size", "1.27", "1.27"]], ["hide", "yes"]]])
            # move Reference/Value above/below the body
            bx0, by0, bx1, by1 = body_bbox(p.sym, p.unit)
            if any(pp[5] in (0.0, 180.0) for pp in p.pins):          # pins left/right: text above / below
                props[0][3] = ["at", f"{sx + bx0:.2f}", f"{sy - by1 - 1.5:.2f}", "0"]
                props[1][3] = ["at", f"{sx + bx0:.2f}", f"{sy - by0 + 2.5:.2f}", "0"]
            else:                                                     # pins up/down: text to the right
                props[0][3] = ["at", f"{sx + bx1 + 1.0:.2f}", f"{sy - 0.6:.2f}", "0"]
                props[1][3] = ["at", f"{sx + bx1 + 1.0:.2f}", f"{sy + 1.9:.2f}", "0"]
            inst = ["symbol", ["lib_id", q(p.lib_id)], ["at", f"{sx:.2f}", f"{sy:.2f}", "0"], ["unit", str(p.unit)],
                    ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"], ["dnp", "yes" if p.dnp else "no"],
                    ["uuid", q(uid())]] + props
            for (num, *_r) in {pp[0]: pp for pp in p.pins}.values():
                inst.append(["pin", q(num), ["uuid", q(uid())]])
            inst.append(["instances", ["project", q(self.name), ["path", q("/" + root), ["reference", q(p.ref)],
                                                                    ["unit", str(p.unit)]]]])
            items.append(inst)
            # wires + labels / no-connects
            for (num, name, typ, x, y, a, l, hidden) in p.pins:
                px, py = sx + x, sy - y
                ox, oy = -math.cos(math.radians(a)), math.sin(math.radians(a))
                ox, oy = round(ox), round(oy)
                if num in p.nc:
                    items.append(["no_connect", ["at", f"{px:.2f}", f"{py:.2f}"], ["uuid", q(uid())]])
                    continue
                net = p.nets[num]
                ex, ey = px + ox * L, py + oy * L
                items.append(["wire", ["pts", ["xy", f"{px:.2f}", f"{py:.2f}"], ["xy", f"{ex:.2f}", f"{ey:.2f}"]],
                              ["stroke", ["width", "0"], ["type", "default"]], ["uuid", q(uid())]])
                ang, just = {(1, 0): ("0", "left"), (-1, 0): ("180", "right"), (0, -1): ("90", "left"),
                             (0, 1): ("270", "right")}[(ox, oy)]
                items.append(["label", q(net), ["at", f"{ex:.2f}", f"{ey:.2f}", ang],
                              ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", just, "bottom"]], ["uuid", q(uid())]])
        for (b, x0, y0, x1, y1) in self.frames:
            items.append(["rectangle", ["start", f"{x0:.2f}", f"{y0:.2f}"], ["end", f"{x1:.2f}", f"{y1:.2f}"],
                          ["stroke", ["width", "0.3"], ["type", "dash"]], ["fill", ["type", "none"]], ["uuid", q(uid())]])
            items.append(["text", q(b), ["exclude_from_sim", "no"], ["at", f"{x0 + 3:.2f}", f"{y0 + 6:.2f}", "0"],
                          ["effects", ["font", ["size", "3", "3"], ["bold", "yes"]], ["justify", "left", "bottom"]],
                          ["uuid", q(uid())]])
            if self.block_notes.get(b):
                items.append(["text", q(self.block_notes[b]), ["exclude_from_sim", "no"], ["at", f"{x0 + 3:.2f}", f"{y0 + 10.5:.2f}", "0"],
                              ["effects", ["font", ["size", "1.6", "1.6"]], ["justify", "left", "bottom"]], ["uuid", q(uid())]])
        ny = 30.0
        for t in self.notes:
            items.append(["text", q(t), ["exclude_from_sim", "no"], ["at", f"{width + 15:.2f}", f"{ny:.2f}", "0"],
                          ["effects", ["font", ["size", "1.8", "1.8"]], ["justify", "left", "top"]], ["uuid", q(uid())]])
            ny += 4 + 3.2 * t.count("\n")
        sch = ["kicad_sch", ["version", "20250114"], ["generator", q("kigen")], ["generator_version", q("9.0")],
               ["uuid", q(root)], ["paper", q(self.paper)],
               ["title_block", ["title", q(self.title)], ["rev", q(self.rev)], ["company", q(self.company)],
                ["comment", "1", q("Generated by UPS/PCB/tools/kigen.py from the design file - edit the .py, not this file")]],
               ["lib_symbols"] + list(lib_syms.values())] + items + \
              [["sheet_instances", ["path", q("/"), ["page", q("1")]]], ["embedded_fonts", "no"]]
        (folder / f"{self.name}.kicad_sch").write_text(dump(sch) + "\n")
        pro = folder / f"{self.name}.kicad_pro"
        if not pro.exists():
            pro.write_text('{\n  "meta": {"filename": "%s.kicad_pro", "version": 1},\n  "schematic": {"drawing": {}},\n'
                           '  "board": {"design_settings": {}}\n}\n' % self.name)
        return folder / f"{self.name}.kicad_sch"
