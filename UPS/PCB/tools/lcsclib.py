"""Fetch footprints (+3D STEP/WRL) and, when asked, symbols for LCSC parts into the project library
UPS/PCB/lib/ups_lcsc.{pretty,3dshapes,kicad_sym} with easyeda2kicad, and remember the names.

    fp = footprint("C12074")        -> "ups_lcsc:RJ45-TH_HR911105A"
    sym = symbol("C12074")          -> "ups_lcsc:HR911105A"
"""
import json
import re
import subprocess
import time
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "lib"
BASE = LIB / "ups_lcsc"
MAP = LIB / "lcsc_map.json"


def _load():
    return json.loads(MAP.read_text()) if MAP.exists() else {}


def _fetch(code, what):
    cmd = ["easyeda2kicad", "--lcsc_id", code, "--output", str(BASE), "--overwrite"] + what
    for attempt in range(6):                      # EasyEDA rate-limits bursts with HTTP 403: back off and retry
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        out = r.stdout + r.stderr
        if "403" not in out:
            break
        time.sleep(45 * (attempt + 1))
    fp = re.search(r"Footprint name\s*:\s*(\S+)", out)
    sy = re.search(r"Symbol name\s*:\s*(.+)", out)
    if "--footprint" in what and not fp:
        raise RuntimeError(f"easyeda2kicad failed for {code}:\n{out[-800:]}")
    time.sleep(8)                                 # stay polite between parts
    return (fp.group(1) if fp else None), (sy.group(1).strip() if sy else None)


def footprint(code):
    m = _load()
    if m.get(code, {}).get("fp"):
        return "ups_lcsc:" + m[code]["fp"]
    fp, _ = _fetch(code, ["--footprint", "--3d"])
    m = _load()
    m.setdefault(code, {})["fp"] = fp
    MAP.write_text(json.dumps(m, indent=1, sort_keys=True))
    return "ups_lcsc:" + fp


def symbol(code):
    m = _load()
    if m.get(code, {}).get("sym"):
        return "ups_lcsc:" + m[code]["sym"]
    _, sy = _fetch(code, ["--symbol"])
    m = _load()
    m.setdefault(code, {})["sym"] = sy
    MAP.write_text(json.dumps(m, indent=1, sort_keys=True))
    return "ups_lcsc:" + sy
