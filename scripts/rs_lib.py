"""S-02 helpers on top of route_lib: movement search from saved states. Building only (L2); the product is an input list that is replayed from power-on."""
from route_lib import *

PLAIN = n64.ROOT / "external/n64headless/libn64.dll"     # same game behaviour, no pictures, twice as fast. Search only
LAWN_ACT = {}
JUMP, DJUMP, TJUMP, SFLIP, WKICK, HITWALL, LEDGE = 0x03000880, 0x03000881, 0x01000882, 0x01000887, 0x03000886, 0x000008A7, 0x0800034B
JLAND, DJLAND, FFLAND, WJUMP, CSLIDE = 0x04000470, 0x04000472, 0x04000471, 0x01000889, 0x04808459
AIR = 0x800


def grounded(p): return not p.act & AIR


def fresh(p, b):
    """True when none of the buttons b was held on the last poll."""
    return not (p.log and p.log[-1] >> 16 & b)


def timer(p): return p.m.u16(M + 0x1A)


def lj_buttons(p, off=0, okoff=0x1800, vmin=16):
    """Buttons for this poll that keep a chain of long jumps going."""
    a = p.act
    if a == LJ: return Z
    if a == WALK: return Z if p.v > vmin and off < okoff else 0
    if a == CSLIDE: return Z | (A if fresh(p, A) else 0)
    if a == LJ_LAND: return Z | (A if fresh(p, A) else 0)
    return 0


def turn_run(p, x, z, stop, limit=300, lj=True, okoff=0x1800, wob=0):
    """Head for a point with long jumps until stop(p). False when the limit is reached."""
    for i in range(limit):
        if stop(p): return True
        want = p.aim(x, z) + wob
        off = abs(cs16(want - p.yaw))
        p.step(lj_buttons(p, off, okoff) if lj else 0, *p.stick(want))
    return False


def search(p, variants, play, score, keep=1, verbose=None):
    """Plays play(p, *v) from the current state for every variant. score(p) -> number or None (failed), smaller is better.
    Leaves p in the best end state. Returns the list of (score, variant) sorted."""
    S = p.save(); out = []; best = None
    for v in variants:
        p.load(S)
        try:
            ok = play(p, *v)
            s = score(p) if ok is not False else None
        except Dead:
            s = None
        if s is not None:
            out.append((s, v))
            if best is None or s < best[0]:
                best = s, v, p.save()
                if verbose: print(verbose, s, v, p.info(), flush=True)
    if best is None:
        p.load(S); raise Dead("no variant works: " + (verbose or ""))
    p.load(best[2])
    return sorted(out, key=lambda q: q[0])
