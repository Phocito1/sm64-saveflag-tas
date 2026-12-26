"""Summarize a BizHawk .bk2 N64 input log as runs of identical input.

    python scripts/bk2_summary.py external/movies/7161S/bk2/"Input Log.txt" [max_runs]
"""
import re
import sys

NAMES = ["AU", "AD", "AL", "AR", "dU", "dD", "dL", "dR", "St", "Z", "B", "A", "CU", "CD", "CR", "CL", "L", "R"]


def frames(path):
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\|..\|\s*(-?\d+),\s*(-?\d+),(.{18})\|", line)
        if m:
            yield int(m[1]), int(m[2]), "+".join(n for n, c in zip(NAMES, m[3]) if c != ".")


if __name__ == "__main__":
    data = list(frames(sys.argv[1]))
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    print(len(data), "frames; last nonzero", max(i for i, f in enumerate(data) if f != (0, 0, "")))
    start = 0
    shown = 0
    for i in range(1, len(data) + 1):
        if i == len(data) or data[i] != data[start]:
            print(f"{start:6d} x{i - start:<4d} stick({data[start][0]:4d},{data[start][1]:4d}) {data[start][2]}")
            shown += 1
            start = i
            if shown >= limit:
                break
