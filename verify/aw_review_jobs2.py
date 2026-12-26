"""Skeptic job list 2: S-04 questions, all from power-on with verify/aw_review_play.py."""
import json
P, AW, V2 = "verify/aw_review_play.py", "runs/saveflag_run_aw_1.json", "runs/final/saveflag_run_v2_checked.json"
jobs = []


def add(name, src, *a):
    o = f"runs/aw_review/{name}.txt"
    jobs.append([o, P, o, src, *a])


# whole runs: other machine settings, and RAM pages of both runs at the same polls (same poll = same game frame after 2314)
pg = "pages=2392,2600,2900,3100,3400,4000,4300,5200"
add("full_aw1", AW, "full", pg)
add("full_v2", V2, "full", pg)
add("aw1_exp", AW, "full", "opt=expansion")
add("aw1_cpuint", AW, "opt=cpuinterp", "watch=1500")
add("aw1_rspint", AW, "opt=rspinterp", "watch=1500")
# negative result "changing only polls 2310 to 2312 of hit 2 always leaves the same second task": wider inputs than one button
W = dict(v2_c2310_2311="2310:00140000,2311:00140000", v2_all4c="2310:001f0000,2311:001f0000,2312:001f0000", v2_R0_c="2311:00040000,2312:00000000", v2_mash="2310:c03f5050,2311:e03fb0b0,2312:c03f50b0,2313:e03f0000",
         v2_L="2310:00300000,2311:00300000", v2_dpad="2310:0f100000,2311:0f100000", v2_stickfull="2309:00107f7f,2310:00107f7f,2311:00107f7f", v2_c2309_c2311="2309:00180000,2311:00180000")
for k, v in W.items():
    add(k, V2, "set=" + v)
# how exact is the C press at 2311, and does more input next to it break it
W = dict(aw_c_stick="2311:00147f00", aw_c_A="2311:80140000", aw_c_R0="2311:00040000", aw_c_start="2311:10140000", aw_c2310_2311="2310:00140000", aw_c2311_2312="2311:00140000,2312:00140000", aw_4c="2311:001f0000", aw_none="2311:00100000",
         aw_drop2307="2307:001042f9", aw_drop2298="2298:00102ba8", aw_drop2300="2300:00102fa0", aw_drop2296="2296:00100000", aw_drop2267="2267:201000b0")
for k, v in W.items():
    add(k, AW, "set=" + v)
json.dump(jobs, open("runs/aw_review/jobs2.json", "w"))
print(len(jobs))
