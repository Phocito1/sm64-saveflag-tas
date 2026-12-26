"""Skeptic: static checks. Input files against the searched ones, stereo edits, source differences.   python verify/cv_misc.py"""
import difflib, glob, hashlib, json, pathlib
R = pathlib.Path(__file__).resolve().parents[1]
inp = lambda p: [int(v, 16) for v in json.load(open(p))["input"]]
sha = lambda e: hashlib.sha1(" ".join(f"{v:08x}" for v in e).encode()).hexdigest()[:12]
known = {}
for p in glob.glob(str(R / "runs/cs/*.json")) + glob.glob(str(R / "runs/final/*.json")) + glob.glob(str(R / "runs/library/*.json")):
    try:
        known.setdefault(sha(inp(p)), []).append(pathlib.Path(p).name)
    except Exception:
        pass
for n in range(1, 7):
    j = json.load(open(R / f"runs/console_run_{n}.json"))
    e = [int(v, 16) for v in j["input"]]
    print("run", n, sha(e), len(e), "last", max(i for i, v in enumerate(e) if v) + 1, "same input as", known.get(sha(e)), {k: v for k, v in j.items() if k != "input"})
a, b, c = (inp(R / f"runs/console_run_{n}.json") for n in (3, 4, 5))
for n, x in ((4, b), (5, c)):
    df = [i for i in range(len(a)) if a[i] != x[i]]
    print("run 3 against", n, "differs at", len(df), df[:1], df[-1:])
print("run 3 polls 90..250 not 0:", [(i, f"{v:08x}") for i, v in enumerate(a[:250]) if v])
out = R / "runs/cv_review/cm_vs_ares.diff"
out.parent.mkdir(parents=True, exist_ok=True)
A, B = R / "external/ares-src", R / "external/cm_src"
t = []
for d in ("ares", "nall", "libco", "thirdparty"):
    fs = {p.relative_to(A) for p in (A / d).rglob("*") if p.is_file()} | {p.relative_to(B) for p in (B / d).rglob("*") if p.is_file()}
    for f in sorted(fs):
        x, y = A / f, B / f
        if not x.exists() or not y.exists():
            t.append(f"only in {'cm_src' if y.exists() else 'ares-src'}: {f}\n")
        elif x.read_bytes() != y.read_bytes():
            t += difflib.unified_diff(x.read_text(errors="replace").splitlines(1), y.read_text(errors="replace").splitlines(1), "ares/" + str(f), "cm/" + str(f), n=2)
out.write_text("".join(t), encoding="utf-8")
print("diff lines", len(t))
