"""external/cmo_src: the console sound model (cm_src) with the two Accu64-only changes taken back (SI busy fix, no freeze on unmapped addresses),
to see whether console_run_3 depends on them. Then build with build.sh."""
import pathlib, shutil
R = pathlib.Path(__file__).resolve().parents[2]
S, D = R / "external/cmo_src", pathlib.Path(__file__).parent
if not S.exists():
    shutil.copytree(R / "external/cm_src", S)
for f in ("ares/n64/si/io.cpp", "ares/n64/memory/bus.hpp"):
    a, b = (R / "external/ares-src" / f).read_bytes(), S / f
    print(f, "differed from ares:", a != b.read_bytes())
    b.write_bytes(a)
c = (R / "verify/cm_ares/CMakeLists.txt").read_text().replace("external/cm_src", "external/cmo_src").replace("n64headless_cm", "n64headless_cmo")
c = c.replace("${CMAKE_CURRENT_SOURCE_DIR}/api.inc", "${CMAKE_CURRENT_SOURCE_DIR}/../cm_ares/api.inc").replace('  "${CMAKE_CURRENT_SOURCE_DIR}" "${GEN}"', '  "${CMAKE_CURRENT_SOURCE_DIR}/../cm_ares" "${GEN}"')
(D / "CMakeLists.txt").write_text(c)
(D / "build.sh").write_bytes((R / "verify/cm_ares/build.sh").read_text().replace("verify/cm_ares", "verify/cmo_ares").replace("n64headless_cm", "n64headless_cmo").encode())
s = (R / "verify/mine_cm.py").read_text(encoding="utf-8")
(R / "verify/mine_cmo.py").write_text(s.replace("n64headless_cm/", "n64headless_cmo/"), encoding="utf-8")
