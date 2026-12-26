"""Check the segment boundaries of research/baseline-1key.md against the published 1 Key movie input.

    python scripts/base_segments.py "external/movies/7161S/bk2/Input Log.txt" [--idle N]

Reads the movie only. No emulator, no game state. Frames are BizHawk video frames, counted from 0.
Each boundary must fall where the movie input changes. Prints every segment length and the list of
stretches of at least N frames (default 60) without any input.
"""
import sys

from bk2_summary import frames

FPS = 60.0  # TASVideos lists this movie as 15539 frames at 60 fps = 258.983 s

# (first frame, name, kind). kind: fixed = no useful player control, play = controlled, text = dialog, menu
SEGMENTS = [
    (0, "Power-on, logo, title until Start", "fixed"),
    (511, "Title exit, file select, start of level load", "menu"),
    (741, "Intro: letter, flight, pipe", "fixed"),
    (3429, "Lakitu's text", "text"),
    (3493, "Castle Grounds: pipe to moat jump, sandbar BLJ", "play"),
    (3857, "Drop into VCUtM and load", "fixed"),
    (3983, "VCUtM welcome text", "text"),
    (4069, "VCUtM: run to the elevator", "play"),
    (4451, "VCUtM: fixed camera set in pause menu", "menu"),
    (4523, "VCUtM: elevator BLJ and void out", "play"),
    (4767, "Back in the moat, PU route, moat door", "play"),
    (6017, "Door and basement load", "fixed"),
    (6125, "Basement: SBLJ to the BitFS entrance", "play"),
    (6427, "Load BitFS", "fixed"),
    (6541, "BitFS", "play"),
    (7519, "Pipe, load Bowser 2", "fixed"),
    (7933, "Bowser 2 opening text", "text"),
    (7977, "Bowser 2 fight, throw, hit", "play"),
    (8949, "Bowser 2 closing text", "text"),
    (9035, "Key falls, wait, grab", "play"),
    (9691, "Key cutscene and exit", "fixed"),
    (10055, "Save menu", "menu"),
    (10075, "Basement to DDD painting", "play"),
    (10165, "Load DDD, star select", "fixed"),
    (10377, "Load DDD, wait for landing", "fixed"),
    (10594, "Pause, exit course", "menu"),
    (10600, "Load lobby", "fixed"),
    (10666, "Lobby to the upstairs key door", "play"),
    (10811, "Key door cutscene", "fixed"),
    (11264, "Second floor to the 50 star door", "play"),
    (11516, "50 star door text", "text"),
    (11580, "Clock punch, stairs, BitS entry", "play"),
    (11850, "Load BitS", "fixed"),
    (11965, "BitS", "play"),
    (13357, "Pipe, load Bowser 3", "fixed"),
    (13665, "Bowser 3 opening text", "text"),
    (13747, "Bowser 3 fight, three throws", "play"),
    (14967, "Bowser 3 closing text", "text"),
    (15305, "Grand Star appears, last input", "fixed"),
]


def main():
    data = list(frames(sys.argv[1]))
    n = len(data)
    idle_min = int(sys.argv[sys.argv.index("--idle") + 1]) if "--idle" in sys.argv else 60
    print(f"{n} frames, {n / FPS:.3f} s at {FPS:g} fps")
    totals = {}
    bad = 0
    for i, (start, name, kind) in enumerate(SEGMENTS):
        end = SEGMENTS[i + 1][0] if i + 1 < len(SEGMENTS) else n
        length = end - start
        totals[kind] = totals.get(kind, 0) + length
        idle = sum(f == (0, 0, "") for f in data[start:end])
        edge = start == 0 or data[start] != data[start - 1]
        bad += not edge
        print(f"{start:6d} {end - 1:6d} {length:5d} {length / FPS:7.2f} s idle {idle:5d} {kind:5s} "
              f"{'edge ' if edge else 'NOEDGE'} {name}")
    print("totals:", ", ".join(f"{k} {v} ({v / FPS:.2f} s)" for k, v in totals.items()), "sum", sum(totals.values()))
    print("boundaries not on an input change:", bad)
    print(f"stretches without input, {idle_min}+ frames:")
    start = None
    for i in range(n + 1):
        empty = i < n and data[i] == (0, 0, "")
        if empty and start is None:
            start = i
        elif not empty and start is not None:
            if i - start >= idle_min:
                print(f"  {start:6d}-{i - 1:6d} {i - start:5d} {(i - start) / FPS:6.2f} s")
            start = None


if __name__ == "__main__":
    main()
