"""Record controller input from power-on, one entry per controller poll (one per game frame).

    t = Tas()                    # power-on
    t.step(A, 0, 80, n=3)        # three game frames
    t.save_movie("runs/x.json")
    Tas.replay("runs/x.json")    # fresh process recommended

Branching uses save states for searching only. The movie is always the full input list from power-on.
"""
import json
import pathlib

from n64 import N64, pad, sym

MARIO = sym("gMarioStates")


class Tas:
    def __init__(self, **kw):
        self.m = N64(**kw)
        self.log = []

    def step(self, buttons=0, x=0, y=0, n=1):
        value = pad(buttons, x, y)
        for _ in range(n):
            start = self.m.polls
            self.m.pad(buttons, x, y)
            for _ in range(600):
                self.m.frame()
                if self.m.polls != start:
                    break
            else:
                raise RuntimeError(f"no controller poll in 600 VIs (vi {self.m.vi})")
            self.log += [value] * (self.m.polls - start)
        return self

    def until(self, cond, buttons=0, x=0, y=0, limit=2000):
        for i in range(limit):
            if cond(self):
                return i
            self.step(buttons, x, y)
        raise RuntimeError(f"condition not met in {limit} frames")

    # state for searching
    def save(self): return self.m.save(), len(self.log)

    def load(self, s):
        self.m.load(s[0])
        del self.log[s[1]:]

    # common variables (US)
    @property
    def level(self): return self.m.s16(sym("gCurrLevelNum"))
    @property
    def action(self): return self.m.u32(MARIO + 0x0C)
    @property
    def pos(self): return tuple(self.m.f32(MARIO + 0x3C + 4 * i) for i in range(3))
    @property
    def speed(self): return self.m.f32(MARIO + 0x54)
    @property
    def yaw(self): return self.m.s16(MARIO + 0x2E)
    @property
    def sound_mode(self): return self.m.u8(sym("gSoundMode"))

    def info(self):
        x, y, z = self.pos
        return (f"f{len(self.log)} vi{self.m.vi} lvl{self.level} act{self.action:08x} "
                f"pos({x:.1f},{y:.1f},{z:.1f}) spd{self.speed:.2f} yaw{self.yaw & 0xffff:04x}")

    def save_movie(self, path, **meta):
        pathlib.Path(path).write_text(json.dumps(
            {"rom_sha1": "9bef1128717f958171a4afac3ed78ee2bb4e86ce", "start": "power-on, blank EEPROM",
             "unit": "one u32 per controller poll: buttons<<16 | x<<8 | y", "polls": len(self.log),
             "vi": self.m.vi, **meta, "input": [f"{v:08x}" for v in self.log]}))

    @staticmethod
    def load_movie(path):
        return [int(v, 16) for v in json.loads(pathlib.Path(path).read_text())["input"]]
