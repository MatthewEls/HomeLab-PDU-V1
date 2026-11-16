"""Value -> JLC part for passives, cached in lib/passives.json so builds are repeatable.
R values: '10k', '8.87k', '49.9R', '1M', optional ' 1%'. C values: '100nF', '2.2uF/50V' (voltage after '/').
Capacitor voltage defaults to 16V; resistors to 1% when available."""
import json
import os
import re
from pathlib import Path

import jlc

CACHE = Path(os.environ.get("PICK_CACHE", Path(__file__).resolve().parents[1] / "lib" / "passives.json"))


def _r_text(v):
    v = v.split()[0]
    m = re.fullmatch(r"([\d.]+)([RkM]?)", v)
    num, unit = m.group(1), m.group(2)
    return num + {"R": "Ω", "": "Ω", "k": "kΩ", "M": "MΩ"}[unit]


def pick(kind, value, size):
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    key = f"{kind}|{value}|{size}"
    if key in cache:
        return cache[key]
    if kind == "R":
        r = jlc.passive("R", _r_text(value), size, tol="1%") or jlc.passive("R", _r_text(value), size)
    else:
        val, _, volt = value.partition("/")
        volt = volt or "16V"
        r = None
        for v in [volt] + [x for x in ("16V", "25V", "35V", "50V", "100V") if int(x[:-1]) > int(volt[:-1].split("k")[0] if "k" not in volt else 2000)]:
            r = jlc.passive("C", val, size, volt=v)
            if r:
                break
    if not r:
        raise SystemExit(f"no JLC part for {kind} {value} {size}")
    cache[key] = r["lcsc"]
    CACHE.write_text(json.dumps(cache, indent=1, sort_keys=True))
    return r["lcsc"]
