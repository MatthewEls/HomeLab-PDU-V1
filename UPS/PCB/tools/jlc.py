"""Offline JLC/LCSC part search on the jlcparts database (https://github.com/yaqwsx/jlcparts).

    python jlc.py W5500                 # manufacturer part number pattern (SQL LIKE, % added)
    python jlc.py -c "Ethernet" RJ45    # restrict to a category/subcategory substring
DB path: $JLC_DB or ~/.local/eda/jlcparts/cache.sqlite3
"""
import json
import os
import sqlite3
import sys

DB = os.environ.get("JLC_DB", os.path.expanduser("~/.local/eda/jlcparts/cache.sqlite3"))


def connect():
    c = sqlite3.connect(DB)
    c.execute("CREATE INDEX IF NOT EXISTS idx_mfr ON jlc_components(mfr)")
    return c


def price1(p):
    try:
        return float(p.split(",")[0].split(":")[1])
    except Exception:
        return None


def search(pattern, cat=None, desc=None, limit=12, min_stock=1):
    c = connect()
    q = ("SELECT lcsc, mfr, package, manufacturer, library_type, preferred, stock, price, description, subcategory "
         "FROM jlc_components WHERE mfr LIKE ? AND stock >= ?")
    args = [pattern + "%", min_stock]
    if cat:
        q += " AND (category LIKE ? OR subcategory LIKE ?)"
        args += [f"%{cat}%", f"%{cat}%"]
    if desc:
        q += " AND description LIKE ?"
        args.append(f"%{desc}%")
    q += " ORDER BY (library_type='base') DESC, preferred DESC, stock DESC LIMIT ?"
    args.append(limit)
    return [dict(lcsc=f"C{r[0]}", mfr=r[1], package=r[2], maker=r[3],
                 type=("basic" if r[4] == "base" else ("preferred" if r[5] else "extended")),
                 stock=r[6], price=price1(r[7]), desc=r[8][:90], sub=r[9]) for r in c.execute(q, args)]


def by_lcsc(code):
    c = connect()
    r = c.execute("SELECT lcsc, mfr, package, manufacturer, library_type, stock, price, description, attributes, datasheet "
                  "FROM jlc_components WHERE lcsc = ?", (int(str(code).lstrip("C")),)).fetchone()
    return None if r is None else dict(lcsc=f"C{r[0]}", mfr=r[1], package=r[2], maker=r[3], type=r[4], stock=r[5],
                                       price=price1(r[6]), desc=r[7], attrs=json.loads(r[8]), datasheet=r[9])


if __name__ == "__main__":
    a = sys.argv[1:]
    cat = None
    if a and a[0] == "-c":
        cat, a = a[1], a[2:]
    for pat in a:
        print(f"== {pat}")
        for r in search(pat, cat):
            print(f"  {r['lcsc']:>10} {r['mfr'][:26]:26} {r['package'][:18]:18} {r['type']:9} stock {r['stock']:>8} ${r['price']}  {r['desc'][:60]}")


def passive(kind, value, package="0402", volt=None, tol=None):
    """Pick an in-stock JLC part for a resistor/capacitor/inductor value, preferring basic parts.
    value as printed by LCSC, e.g. '10kΩ', '4.7kΩ', '49.9Ω', '100nF', '22uF', '18pF'."""
    c = connect()
    sub = {"R": "%Chip Resistor%", "C": "%Multilayer Ceramic Capacitors%", "FB": "%Ferrite%"}[kind]
    q = ("SELECT lcsc, mfr, library_type, preferred, stock, price, description FROM jlc_components "
         "WHERE subcategory LIKE ? AND package = ? AND stock > 1000 AND (' ' || description || ' ') LIKE ?")
    args = [sub, package, f"% {value} %"]
    if volt:
        q += " AND description LIKE ?"
        args.append(f"%{volt}%")
    if tol:
        q += " AND description LIKE ?"
        args.append(f"%{tol}%")
    q += " ORDER BY (library_type='base') DESC, preferred DESC, stock DESC LIMIT 1"
    r = c.execute(q, args).fetchone()
    if not r:
        return None
    return dict(lcsc=f"C{r[0]}", mfr=r[1], type="basic" if r[2] == "base" else ("preferred" if r[3] else "extended"),
                stock=r[4], desc=r[6][:80])
