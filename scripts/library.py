"""Run library: keeps a protected copy of every run that could count, with its hash and proof logs.

    python scripts/library.py            copy new entries, check all hashes, rewrite runs/library/README.md
Entries are written by hand in runs/library/entries.json. A stored file is never overwritten: a changed source gets a new name."""
import hashlib, json, pathlib, shutil, stat, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
L = ROOT / "runs/library"
GRADE = {
    "A": "Reaches the end in cm, our sound model built from console measurements (research/S-16), and survives several timing shifts there or fills the gaps of a partner. **Best candidates we have for real hardware.** Not proven there.",
    "B": "Works only in a small part of the timings of cm, only in older settings, or is barely tested. Less likely on a console.",
    "C": "Only finishes in the fast setting (rr). Not viable as it is. Kept as a target.",
}


def sha(p):
    return hashlib.sha1(p.read_bytes()).hexdigest()


def clock(vi):
    s = vi / 59.826
    return f"{int(s // 60)}:{s % 60:04.1f}"


ent = json.loads((L / "entries.json").read_text(encoding="utf-8"))
lock = json.loads((L / "hashes.json").read_text()) if (L / "hashes.json").exists() else {}
bad = []
for x in ent:
    src, dst = ROOT / x["source"], L / (x["id"] + ".json")
    if x["id"] not in lock:
        assert not dst.exists(), f"{dst} exists without a hash"
        shutil.copyfile(src, dst)
        lock[x["id"]] = sha(dst)
        dst.chmod(stat.S_IREAD)
    if not dst.exists() or sha(dst) != lock[x["id"]]:
        bad.append(x["id"])
    for p in x["proof"]:
        if not (ROOT / p).exists():
            print("note: log not in this copy:", p)
(L / "hashes.json").write_text(json.dumps(lock, indent=1))
if bad:
    sys.exit("PROBLEM: " + "; ".join(bad))
ent.sort(key=lambda x: (x["grade"], x["last_input_vi"]))
o = ["# Run library", "",
     "Every run here starts at power-on with an empty save, uses controller input only and an unmodified US ROM (SHA-1 9bef1128717f958171a4afac3ed78ee2bb4e86ce).",
     "A run counts if it is likely possible on real hardware, needs no outside help or earlier save, and reaches the end. Fighting Bowser is optional.",
     "**No run has been tried on a console yet.** Time = last input, in video frames (VI) from power-on divided by 59.826.", "",
     "Files are write-protected copies. Written by `scripts/library.py` from `entries.json`; do not edit by hand.", ""]
for g, t in GRADE.items():
    o += [f"## Grade {g}", t, ""]
    rows = [x for x in ent if x["grade"] == g]
    if not rows:
        o += ["None yet.", ""]
        continue
    o += ["| Run | Time | Last input VI | Way to the end | Works in | Fails in | Independent review |", "|---|---|---|---|---|---|---|"]
    o += [f"| [{x['id']}]({x['id']}.json) | {clock(x['last_input_vi'])} | {x['last_input_vi']} | {x['ending']} | {x['works']} | {x['fails']} | {x['review']} |" for x in rows]
    o += [""]
o += ["## Proof and hashes", "| Run | SHA-1 | Source | Proof | Research |", "|---|---|---|---|---|"]
o += [f"| {x['id']} | `{lock[x['id']]}` | `{x['source']}` | {', '.join('`' + p + '`' for p in x['proof'])} | {x['research']} |" for x in ent]
o += ["", "Settings: rr = both recompilers, ii = both interpreters, ri and ir = mixed, ii8 = ii with sound lengths in steps of 8 bytes (research build).", ""]
(L / "README.md").write_text("\n".join(o), encoding="utf-8")
print(len(ent), "runs, all hashes match")
