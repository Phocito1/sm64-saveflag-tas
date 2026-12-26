"""Compare the pool RSP interpreter (reserved opcodes do nothing) with ares, DMA for DMA, on captured derailed tasks.
    python scripts/pool/check.py <pkl> ..."""
import ctypes as C, pathlib, pickle, struct, sys, zlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import smp_lib
class Sim(smp_lib.Sim):
    def __init__(self):
        self.d = C.CDLL(str(smp_lib.ROOT / "external/pool/pool_rsp.dll"))
    def run(self, pc, limit=20000000):
        self.why = smp_lib.STOP[self.d.smp_run(pc, limit, 0, 0)]
        n = self.d.smp_log(None, 0); b = C.create_string_buffer(64 * max(n, 1)); self.d.smp_log(b, n)
        self.log = [struct.unpack_from("<8I", b.raw, 64 * i) + (b.raw[64 * i + 32:64 * i + 64],) for i in range(min(n, 20000))]
        r, i, d = (C.c_uint32 * 32)(), (C.c_uint32 * 6)(), C.create_string_buffer(4096)
        self.d.smp_mem(None, d, r, i); self.regs, self.dmem, (self.instr, self.pc, self.cmdn, self.bad, self.vbad, self.rdp) = list(r), d.raw, list(i)
        return self.why
if __name__ == "__main__":
    s, tot, ok = Sim(), 0, 0
    for p in sys.argv[1:]:
        q = pickle.load(open(p, "rb"))
        tasks = q["tasks"] if isinstance(q, dict) else q
        for c in tasks:
            s.load(zlib.decompress(c["ram"]), c["dmem"], c["imem"]); s.run(0, 1500000)
            real = [tuple(x[:6]) for x in c.get("dma", c.get("real", []))]; mine = [tuple(x[:6]) for x in s.log]
            m = min(len(real), len(mine)); n = next((i for i in range(m) if real[i] != mine[i]), m)
            full = n == len(real) == len(mine); lim = n == m and (s.why == "LIMIT" or len(real) >= 3000)
            tot += 1; ok += full or lim
            print(pathlib.Path(p).stem[-22:], c["vi"], c["task"] + 1, "ares", c.get("ndma", len(real)), "sim", len(mine), "same", n, "OK" if full else "OK-until-cut" if lim else "DIFF", s.why, "%03x" % s.pc, "instr", s.instr, "reserved", s.bad, "vector-skipped", s.vbad, "imem", [hex(x[1]) for x in s.log if x[2] & 0x1000 and not x[0]][:3] if s.bad or 1 else "")
            if n < m or not (full or lim): print("    ares", [tuple(map(hex, x)) for x in real[max(n-1,0):n + 2]], "\n    sim ", [tuple(map(hex, x)) for x in mine[max(n-1,0):n + 2]])
    print("tasks", tot, "equal", ok)
