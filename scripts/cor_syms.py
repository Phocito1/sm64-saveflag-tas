"""Symbols for the corruption hunt, including file-local statics that the linker map does not list.

    python scripts/cor_syms.py            writes runs/cor/syms.json   [[start, end, name, kind], ...]  kind: t text, d data/bss
    python scripts/cor_syms.py <hex> ...  names addresses
Statics come from the IDO .mdebug tables inside external/sm64/build/us/**/*.o; section bases come from the linker map.
"""
import bisect
import functools
import json
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SM = ROOT / "external/sm64"
OUT = ROOT / "runs/cor/syms.json"
AREAS = [(0x80000400, 0x80025C00), (0x801C1000, 0x80246000), (0x80246000, 0x80367260), (0x80378800, 0x8038EEF0),
         (0x8016F000, 0x801BEB30), (0x8038F800, 0x80400000)]


def elf_sections(raw):
    shoff, shsz, shn, shstr = struct.unpack_from(">I", raw, 32)[0], *struct.unpack_from(">HHH", raw, 46)
    secs = [struct.unpack_from(">10I", raw, shoff + i * shsz) for i in range(shn)]
    names = secs[shstr][4]
    name = lambda o: raw[names + o:raw.index(b"\0", names + o)].decode()
    return {name(s[0]): s for s in secs}


def statics(path):
    """(name, storage section, value, is_proc) for the local symbols of one IDO object file."""
    raw = path.read_bytes()
    if raw[:4] != b"\x7fELF":
        return []
    md = elf_sections(raw).get(".mdebug")
    if not md:
        return []
    h = struct.unpack_from(">HH23I", raw, md[4])
    if h[0] != 0x7009:
        return []
    # fields after magic/vstamp: ilineMax cbLine cbLineOffset idnMax cbDnOffset ipdMax cbPdOffset isymMax cbSymOffset ioptMax
    # cbOptOffset iauxMax cbAuxOffset issMax cbSsOffset issExtMax cbSsExtOffset ifdMax cbFdOffset crfd cbRfdOffset iextMax cbExtOffset
    f = h[2:]
    sym_off, ss_off, nfd, fd_off = f[8], f[14], f[17], f[18]
    out = []
    for i in range(nfd):
        adr, rss, iss_base, cb_ss, isym_base, csym = struct.unpack_from(">6I", raw, fd_off + 72 * i)
        for k in range(csym):
            iss, value, bits = struct.unpack_from(">III", raw, sym_off + 12 * (isym_base + k))
            st, sc = bits >> 26, bits >> 21 & 31
            if st in (2, 6, 14) and sc in (1, 2, 3, 13, 14, 15):
                s = ss_off + iss_base + iss
                nm = raw[s:raw.index(b"\0", s)].decode(errors="replace")
                out.append((nm, {1: ".text", 2: ".data", 3: ".bss", 13: ".sdata", 14: ".sbss", 15: ".rodata"}[sc], value, st != 2))
    return out


def build():
    text = (SM / "build/us/sm64.us.map").read_text().splitlines()
    pts, secs = {}, []
    for line in text:
        m = re.match(r"\s*(\.\w+)?\s+0x([0-9a-f]{8,16})\s+0x([0-9a-f]+)\s+(\S+\.o\)?)\s*$", line)
        if m:
            sec, a, n, obj = m[1] or "", int(m[2], 16) & 0xFFFFFFFF, int(m[3], 16), m[4]
            if a >= 0x80000000 and n:
                secs.append((sec, a, n, obj))
                pts.setdefault(a, (obj.split("/")[-1].rstrip(")") + sec, sec == ".text"))
            continue
        m = re.match(r"\s+0x([0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*$", line)
        if m and int(m[1], 16) & 0xFFFFFFFF >= 0x80000000:
            pts[int(m[1], 16) & 0xFFFFFFFF] = (m[2], None)
    bases = {(o, s): (a, n) for s, a, n, o in secs}
    ns = 0
    for o in sorted({o for _, _, _, o in secs if o.startswith("build") and o.endswith(".o")}):
        p = SM / o
        if not p.exists():
            continue
        stem = p.stem
        for nm, sec, v, proc in statics(p):
            b = bases.get((o, sec))
            if b and v < b[1] and nm:
                a = b[0] + v
                if a not in pts or pts[a][0].startswith(p.name):
                    pts[a] = (f"{stem}:{nm}", proc)
                    ns += 1
    secs.sort(key=lambda s: s[1])
    starts = [s[1] for s in secs]
    addr = sorted(a for a in pts if any(lo <= a < hi for lo, hi in AREAS))
    out = []
    for a, b in zip(addr, addr[1:] + [0x80400000]):
        i = bisect.bisect_right(starts, a) - 1
        sec = secs[i] if i >= 0 and a < secs[i][1] + secs[i][2] else None
        area_end = next(hi for lo, hi in AREAS if lo <= a < hi)
        end = min(b, area_end)
        out.append([a, end, pts[a][0], "t" if sec and sec[0] == ".text" else "d"])
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out))
    print("symbols", len(out), "statics", ns)


@functools.lru_cache(None)
def table():
    if not OUT.exists():
        build()
    t = json.loads(OUT.read_text())
    return t, [r[0] for r in t]


def name(a, off=True):
    t, s = table()
    i = bisect.bisect_right(s, a) - 1
    if i < 0 or a >= t[i][1]:
        return hex(a)
    return t[i][2] + (f"+{a - t[i][0]:x}" if off and a != t[i][0] else "")


def addr(nm):
    for r in table()[0]:
        if r[2] == nm or r[2].endswith(":" + nm):
            return r[0]
    raise KeyError(nm)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        build()
    for q in sys.argv[1:]:
        try:
            print(q, name(int(q, 16)))
        except ValueError:
            print(q, hex(addr(q)))
