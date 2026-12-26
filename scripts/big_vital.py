"""Read-only (natural state before the derail, survivor movie). Which 256-row write addresses cover the current level script command but not the
memory that the way to The End needs? Lists the addresses a picture command can give without any help from command word 1 (page classes)."""
import struct
from big_script import m, S, CUR, cmd   # noqa  (runs the movie to VCUtM)
from n64 import sym
from rsp_lib import symbolize
m.load(S)
u = m.u32
ST = 0x8038B8B8
seg = [u(sym("sSegmentTable") + 4 * i) for i in range(32)]
print("segments", [hex(v) for v in seg])
# script stack: sStackTop and sStackBase follow the commands in level_script.o data; find words that point into sStack
eng = range(0x8038BDA0, 0x8038BE40, 4)
print({hex(a): hex(u(a)) for a in eng if u(a)})
st = sym("gMainPoolState") if "gMainPoolState" in __import__("n64").symbols() else None
print("gMainPoolState", st and hex(u(st)), [hex(u(sym(k))) for k in ("sPoolFreeSpace", "sPoolStart", "sPoolEnd", "sPoolListHeadL", "sPoolListHeadR")])
if st:
    p = u(st)
    for _ in range(5):
        if not p: break
        w = [u(p + 4 * i) for i in range(4)]; print("  state", hex(p), [hex(x) for x in w]); p = w[3]
r = m.rdram()
W = lambda a: struct.unpack_from(">I", r, a)[0]
cands = [a for a in range(0x5C000, 0x1C1000, 4) if W(a + 8) == 0x801C0FF0 and 0x8005C000 <= W(a + 4) < 0x801C1000 and W(a) < 0x165000]
print("pool state blocks", [(hex(a), [hex(W(a + 4 * i)) for i in range(4)]) for a in cands])
CMD = cmd & 0xFFFFFF
VITAL = [(0x7E3C8, 0x7E460, "main script"), (0x7E71C, 0x7E720, "level table return")] + [(a, a + 16, "pool state") for a in cands] + [
    (0x200E00 + 0x1F00, 0x202E00, "main thread stack top"), (0x206800, 0x206E00, "game stack top"), (0x33A580, 0x33B300, "threads and Mario"), (0x246000, 0x33A580, "code"), (0x378800, 0x38BE40, "engine")]
def status(A, need=8):
    rows = [(A + 0x1FF8 * k & 0xFFFFFF) for k in range(256)]
    cov = lambda a, b: any(q < b and q + 0x1000 > a for q in rows)
    full = any(q <= CMD and q + 0x1000 >= CMD + need for q in rows)
    off = next((CMD - q for q in rows if q <= CMD < q + 0x1000), None)
    return full, off, [n for a, b, n in VITAL if cov(a, b)]
if __name__ == "__main__":
    ok = tot = cmdc = 0
    lst = []
    for A in range(0, 0x1000000, 8):
        k = (CMD - A) & 0xFFFFFF
        f, off, bad = (False, None, [])
        q, rem = divmod(k, 0x1FF8)
        if q < 256 and rem + 8 <= 0x1000:
            cmdc += 1
            f, off, bad = status(A)
            if f and not bad: ok += 1; lst.append(A)
        tot += 1
    print("24-bit write addresses", tot, "cover the command", cmdc, "and spare everything vital", ok, "=", ok / tot)
    print("ok ranges", hex(min(lst)) if lst else None, hex(max(lst)) if lst else None)
    print("page classes: address -> covers command, offset in the row, vital memory hit")
    for base in (0x1A8, 0x1B0, 0x1B8, 0x1C0, 0x1C8, 0x270, 0x278, 0x330):
        print(f"  {base:03x}:", [(hex(p << 12 | base), status(p << 12 | base)[0], status(p << 12 | base)[1] and hex(status(p << 12 | base)[1]), status(p << 12 | base)[2]) for p in range(8)])
