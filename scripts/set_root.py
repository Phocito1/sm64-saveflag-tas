"""The research scripts expect the project in C:\\data\\N64. This replaces that folder with the one this copy is in. Run it once.
    python scripts/set_root.py"""
import pathlib

R = pathlib.Path(__file__).resolve().parents[1]
DRIVE = "C:"
OLD = ((DRIVE + "/data/N64", R.as_posix()), (DRIVE + "\\\\data\\\\N64", str(R).replace("\\", "\\\\")), (DRIVE + "\\data\\N64", str(R)),
       ("/c/data/N64", "/" + R.drive[:1].lower() + R.as_posix()[2:]))
changed = 0
for folder in ("scripts", "search", "verify"):
    for p in (R / folder).rglob("*"):
        if p.suffix not in {".py", ".sh", ".ps1", ".cs", ".cpp", ".cmake", ".txt"} or p == pathlib.Path(__file__).resolve():
            continue
        raw = p.read_bytes().decode("utf-8")
        new = raw
        for a, b in OLD:
            new = new.replace(a, b)
        if new != raw:
            p.write_bytes(new.encode("utf-8"))
            changed += 1
print(changed, "files now use", R)
