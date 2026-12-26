"""Play a stored input file from power-on in the console sound model of S-16. Controller input only: writes, states and hooks are blocked.
    python scripts/cm_play.py <movie.json> <log.txt> <model> [phase shift in Count] [stop:<video frame>] [k:v ...]
Models (all with both interpreters, external/n64headless_cm):
  cm     best model: measured sound unit, measured RSP words, measured BREAK rule
  cmg    cm, and the same RSP words with every rd (guess)
  cmn    cm without the RSP words (as ares treats them)
  con12, con28, ii, ii8: old settings, for comparison
Phase shift: 0 = measured sample phase after a cold power-on; 733 = the other half of a stereo frame; others = a divider that was already running."""
import collections, ctypes as C, hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import n64
import rsp_vk  # noqa: F401  (sets n64.DLL, so the choice below comes after it)
n64.DLL = ROOT / "external/n64headless_cm/libn64.dll"
MODELS = {"cm": (32, 5), "cmg": (32, 7), "cmn": (32, 0), "con12": (12, 0), "con28": (28, 0), "ii": (0, 0), "ii8": (2, 0)}


def setup(m, model, phase=0, extra=()):
    """Set a model on a fresh n64.N64(recompiler=False). For other scripts too. Call it before the first frame."""
    ai, rspx = MODELS[model]
    for k, v in [(3, ai), (4, phase), (5, rspx)] + [tuple(map(int, kv.split(":"))) for kv in extra]:
        m.d.n64_rob_knob(C.c_int(k), C.c_longlong(v))


def kind(w):
    """What a console does with an undefined word: ('addr' measured, 'move' guess, 'store' measured, or '-')"""
    op, rs, rd = w >> 26, w >> 21 & 31, w >> 11 & 31
    if op in (0x2A, 0x2C, 0x2D, 0x2E, 0x2F):
        return "store"
    if (op == 0x11 and rs in (4, 5, 12, 13)) or (op == 0x10 and rs == 5):
        return "addr" if rd in (0, 16) else "move"
    return "-"


def words(m, at=0):
    m.d.n64_cm_words.restype = C.c_uint32
    n = m.d.n64_cm_words(None, 0, 0)
    b = (C.c_uint32 * (4 * max(n - at, 1)))()
    m.d.n64_cm_words(b, at, n - at)
    return n, [tuple(b[4 * i:4 * i + 4]) for i in range(n - at)]


if __name__ == "__main__":
    rom = ROOT / "roms/baserom.us.z64"
    assert hashlib.sha1(rom.read_bytes()).hexdigest() == "9bef1128717f958171a4afac3ed78ee2bb4e86ce"
    mv = json.load(open(sys.argv[1]))
    e = [int(v, 16) for v in mv["input"]]
    last = max(i for i, v in enumerate(e) if v) + 1
    model, rest = sys.argv[3], sys.argv[4:]
    phase = int(rest.pop(0)) if rest and ":" not in rest[0] else 0
    stop = next((int(r[5:]) for r in rest if r.startswith("stop:")), 20000)  # end early at this video frame
    rest = [r for r in rest if not r.startswith("stop:")]
    out = open(sys.argv[2], "w")
    m = n64.N64(rom=rom, recompiler=False)
    setup(m, model, phase, rest)
    m.d.n64_rob_knob(C.c_int(6), C.c_longlong(1))

    def blocked(*a, **k):
        raise RuntimeError("not controller input")

    for n in ("w32", "w16", "w8", "wf32", "set_reg", "set_freg", "load", "save", "on_cpu", "on_rsp"):
        setattr(m, n, blocked)
    m.movie(e)
    S = n64.sym
    LV, G, CR, DBG = S("gCurrLevelNum"), S("gMarioStates"), S("gCurrCreditsEntry"), 0x8032D58C
    LN, IX, AF = S("gAiBufferLengths"), S("gCurrAiBufferIndex"), S("gAudioFrameCount")

    def say(w):
        print(f"vi {m.vi} poll {m.polls} level {m.s16(LV)} act {m.u32(G + 12):08x} flags {m.u32(0x80207708):08x} dbg {m.u8(DBG):02x} {w}", file=out, flush=True)

    say(f"start {sys.argv[1]} {model} phase {phase} {' '.join(rest)} last input poll {last}")
    old, credit, done, stuck, af, seen = {}, None, 0, 0, None, 0
    lens, status, polls, pvi = [], None, 0, 0
    while m.vi < stop:
        m.frame()
        now = dict(level=m.s16(LV), flags=m.u32(0x80207708), dbg=m.u8(DBG), star=m.u32(G + 12) == 0x1909, credits=m.u32(CR) != 0)
        for k, v in now.items():
            if v != old.get(k):
                say(f"{k} -> {v:08x}" if k == "flags" else f"{k} -> {v}")
        old = now
        n, new = words(m, seen)
        if n > seen:
            seen = n
            c = collections.Counter(kind(w[2]) for w in new)
            say(f"undefined RSP words: {len(new)} by kind {dict(c)}; tasks {sorted({w[0] for w in new})[:6]}")
            for w in [w for w in new if kind(w[2]) != "-"][:20]:
                say(f"   {kind(w[2])} task {w[0]} pc {w[1]:03x} word {w[2]:08x} rt {w[3]:08x}")
            for (t, pc, w), k in collections.Counter((w[0], w[1], w[2]) for w in new if kind(w[2]) == "-").most_common(12):
                say(f"   other task {t} pc {pc:03x} word {w:08x} x{k}")
        a = m.u32(AF)
        if a != af:
            lens.append(m.s16(LN + 2 * m.u32(IX)))
            af, stuck = a, 0
        elif m.vi > 300:
            stuck += 1
            if stuck == 120:
                say("SOUND THREAD STOPPED (game frozen or sound dead)")
                status = "freezes"
            if stuck > 600:
                break
        if m.polls != polls:
            polls, pvi = m.polls, m.vi
        elif polls > 200 and m.vi - pvi > 400:
            say(f"GAME STOPPED: no controller poll since frame {pvi} (sound thread still counts: {stuck < 100})")
            break
        if m.polls >= last and not done:
            done = m.vi
            say("LAST INPUT")
        if now["credits"] and credit is None:
            credit = m.vi
        if credit and m.vi > credit + 400 or done and m.vi > done + 2500:
            break
    say("END")
    json.dump(lens, open(sys.argv[2].replace(".txt", "_len.json"), "w"))
