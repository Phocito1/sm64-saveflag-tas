"""S-18: builds external/sv/<name>.dll from scripts/<name>.cpp.  python scripts/sv_build.py [name]"""
import os, pathlib, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]; B = R / "external/msys/msys64/ucrt64/bin"; n = sys.argv[1] if len(sys.argv) > 1 else "sv_eval"
(R / "external/sv").mkdir(exist_ok=True); env = dict(os.environ, PATH=f"{B};{os.environ['PATH']}")
p = subprocess.run([str(B / "clang++.exe"), "-O3", "-march=native", "-std=c++20", "-shared", "-static", "-o", str(R / f"external/sv/{n}.dll"), str(R / f"scripts/{n}.cpp")], env=env, capture_output=True, text=True)
print(p.returncode, p.stderr[-3000:])
