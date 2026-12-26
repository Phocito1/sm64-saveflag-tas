"""S-20: builds external/pc/<name>.dll from scripts/<name>.cpp (as sv_build.py).  python scripts/pc_build.py [name]"""
import os, pathlib, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]; B = R / "external/msys/msys64/ucrt64/bin"; n = sys.argv[1] if len(sys.argv) > 1 else "pc_scan"
(R / "external/pc").mkdir(exist_ok=True); env = dict(os.environ, PATH=f"{B};{os.environ['PATH']}")
p = subprocess.run([str(B / "clang++.exe"), "-O3", "-march=native", "-std=c++20", "-shared", "-static", "-o", str(R / f"external/pc/{n}.dll"), str(R / f"scripts/{n}.cpp")], env=env, capture_output=True, text=True)
print(p.returncode, p.stderr[-3000:])
