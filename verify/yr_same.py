import json, glob, os
J = {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob("runs/yr_review/s1*.json")}
print(len(J), "runs;", "all blank eeprom", all(j["eeprom"] == "blank" for j in J.values()), "all ROM ok", all(j["rom"].startswith("9bef1128") for j in J.values()))
for a in ("s11_run1_rr", "s11_dir1_rr", "s11_end1_rr", "s12_rf3_ii8", "s12_rf4_ii8", "s12_rf4_ii", "s12_rf4_ir", "s12_rf4_rr", "s12_rf1_ii8", "s12_rf2_ii8", "s12_rf4_a4_full"):
    x, y = J[a + "_a"], J[a + "_b"]; print(a, "a = b:", all(x[k] == y[k] for k in ("digest", "writes", "tasks", "LAST_INPUT_VI", "GRAND_STAR_VI", "flagword", "list_sha1")), "pictures equal", x["pics"] == y["pics"], x["core"][9:24], y["core"][9:24])
print("stereo:", {k: (j["sound"], j["derail"], j["flagword"], j["GRAND_STAR_VI"], j["select_vi"]) for k, j in J.items() if "st_" in k})
print({k: (j["file_sha1"][:12]) for k, j in J.items() if k.endswith("_a")})
