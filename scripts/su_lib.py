"""S-05: the shorter setup. head() = published US 1 Key movie with the new headset menu (runs/su/menu_fast.json) in front, all controller input.
Movie poll q is poll q + SHIFT here (it was q + 59 with the old menu)."""
import json
import pathlib
import m64lib

ROOT = pathlib.Path(__file__).resolve().parents[1]
CASTLE, MOVIE_CASTLE = 224, 171          # poll at which Castle Grounds is loaded here and in the movie
SHIFT = CASTLE - MOVIE_CASTLE


def head():
    menu = [int(v, 16) for v in json.load(open(ROOT / "runs/su/menu_fast.json"))["input"]]
    return menu[:CASTLE - 10] + m64lib.load()[MOVIE_CASTLE - 10:]


def save(path, e, **k):
    json.dump({"rom_sha1": "9bef1128717f958171a4afac3ed78ee2bb4e86ce", "start": "power-on, blank EEPROM", "unit": "one u32 per controller poll: buttons<<16 | x<<8 | y",
               "polls": len(e), **k, "input": [f"{v:08x}" for v in e]}, open(path, "w"))


if __name__ == "__main__":
    save(ROOT / "runs/su/head_movie.json", head(), note="S-05: new headset menu + published US 1 Key movie (rcombs' resync)")
