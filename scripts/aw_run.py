"""S-04: play input lists from POWER-ON (fresh process each, real pictures, no state, no RAM write, no hook) and record the first and the second derailed audio task.

    python scripts/aw_run.py <jobs.jsonl> <out.jsonl> <workers> [seconds]        resumable, one line per run
A job: {"name": .., "base": movie json ("input", or "tail" after head index 2249), "set": {"<poll>": hex entry}, "keep": 1 = also save a pkl of both task starts,
        "watch": video frames after the derail (default 5200)}
Entry for poll p = input[p - 1], the value the game gets when the poll counter becomes p."""
import collections
import hashlib
import json
import pathlib
import pickle
import subprocess
import sys
import time
import zlib

HEAD, R = 2249, 0x00100000
md = lambda b: hashlib.md5(b).hexdigest()[:8]


def entries(job):
    import m64lib
    j = json.load(open(job["base"]))
    e = [int(v, 16) for v in j["input"]] if "input" in j else m64lib.headset()[:HEAD] + [int(v, 16) for v in j["tail"]]
    if "input" not in j or len(e) < 3000:
        e += [R] * 9000
    for p, v in job.get("set", {}).items():
        e[int(p) - 1] = int(v, 16)
    return e


def worker(line):
    import rsp_vk  # noqa: F401
    from n64 import N64, sym
    job = json.loads(line)
    t0, e, watch = time.time(), entries(job), job.get("watch", 5200)
    p0 = job.get("from", 2296)
    m = N64()
    m.movie(e + [0] * 9000)
    while m.polls < p0:
        m.frame()
    T, AT, M, LV = sym("gGlobalTimer"), sym("gAudioTask"), sym("gMarioStates"), sym("gCurrLevelNum")
    m.dma_log(True)
    tasks, order, starts, vi1 = collections.OrderedDict(), [], [], None
    last, since, stops = m.u32(T), m.vi, []

    def snap():
        a = m.u32(AT)
        ost = m.read(a, 0x50)
        ptr, size = int.from_bytes(ost[48:52], "big") & 0xFFFFFF, int.from_bytes(ost[52:56], "big")
        ram, mem = m.rdram(), m.rsp_mem()
        return dict(ram=ram, dmem=mem, ost=ost, lst=(ptr, size), vi=m.vi, polls=m.polls, tasks=m.rsp_tasks)

    while True:
        near = vi1 is None or m.vi < vi1 + 2
        pre = snap() if near else None
        m.frame()
        for x in m.dma_log(True):
            if near and (not order or order[-1][0] != x[7]):
                order.append((x[7], m.vi, m.polls))
            if x[4]:
                t = tasks.get(x[7])
                if t is None:
                    t = tasks[x[7]] = dict(id=x[7], n=0, vi=m.vi, poll=m.polls, first=[hex(q) for q in x[:6]], w=[], r=[])
                    if len(tasks) < 3 and pre:
                        t["list"] = [hex(pre["lst"][0]), pre["lst"][1], md(pre["ram"][pre["lst"][0]:pre["lst"][0] + pre["lst"][1]])]
                        t["dmem"], t["imem"] = md(pre["dmem"][0]), md(pre["dmem"][1])
                        t["fb"] = [md(pre["ram"][0x38F800 + i * 0x25800:0x38F800 + (i + 1) * 0x25800]) for i in range(3)]
                        t["heap"] = md(pre["ram"][0x1C0000:0x207000])
                        starts.append(pre)
                t["n"] += 1
                t["last"], t["vi2"] = [hex(q) for q in x[:5]], m.vi
                if not x[0] and len(t["r"]) < 6:
                    t["r"].append([hex(q) for q in x[1:6]])
                vi1 = vi1 or m.vi
            if x[0] and x[7] in tasks and len(tasks[x[7]]["w"]) < 40:
                tasks[x[7]]["w"].append([hex(x[1]), x[3] + 8, x[4]])
        if near:
            for t in tasks.values():
                t.setdefault("flags", f"{m.u32(0x80207708):08x}")
        t = m.u32(T)
        if t != last:
            if m.vi - since >= 10 and vi1:
                stops.append([since, m.vi, last, m.polls])
            last, since = t, m.vi
        if vi1 is None and m.polls > job.get("to", 2330):
            break
        if vi1 and m.vi > vi1 + watch and m.vi - since > 40:
            break
        if vi1 and m.vi > vi1 + 300 and m.vi - since < 5 and (not stops or m.vi > stops[-1][1] + 250):
            break
    r = dict(name=job["name"], set=job.get("set", {}), base=job["base"], derail=vi1, tasks=list(tasks.values()), order=order[-14:], stops=stops,
             alive=m.vi - since < 40, still=m.vi - since, vi=m.vi, poll=m.polls, timer=m.u32(T), level=m.s16(LV), flags=f"{m.u32(0x80207708):08x}",
             block=m.rdram(0x2076F0, 0x30).hex(), pos=[round(m.f32(M + 0x3C + 4 * i)) for i in range(3)], s=round(time.time() - t0, 1))
    if job.get("keep"):
        for q in starts:
            q["ram"] = zlib.compress(q["ram"], 1)
        pathlib.Path(job["keep"]).write_bytes(pickle.dumps(dict(r=r, starts=starts)))
    print("RESULT " + json.dumps(r), flush=True)


def show(r):
    k = r["tasks"]
    s = [f"{r['name']:<26} derail {r['derail']}"]
    for t in k[:3]:
        s.append(f"[{t['id']} vi {t['vi']} {'/'.join(t['first'][1:5])} n {t['n']} list {t.get('list', ['', '', ''])[2]} w {t['w'][:2]}]")
    return " ".join(s) + f" stops {[b - a for a, b, *_ in r['stops']]} {'ALIVE' if r['alive'] else 'STOPPED'} flags {r['flags']} vi {r['vi']} s {r['s']}"


def main(jobs, out, workers, seconds=1e9):
    done = {json.loads(l)["name"] for l in open(out)} if pathlib.Path(out).exists() else set()
    todo = [j for j in map(json.loads, open(jobs)) if j["name"] not in done]
    f, log, run, t0 = open(out, "a"), open(str(out) + ".txt", "a"), [], time.time()
    while todo and time.time() - t0 < seconds or run:
        while todo and len(run) < workers and time.time() - t0 < seconds:
            j = todo.pop(0)
            run.append((j["name"], subprocess.Popen([sys.executable, __file__, "--worker", json.dumps(j)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True), time.time()))
        time.sleep(.2)
        for q in list(run):
            if q[1].poll() is not None or time.time() - q[2] > 400:
                if q[1].poll() is None:
                    q[1].kill()
                run.remove(q)
                o = q[1].stdout.read().splitlines()
                s = next((x[7:] for x in o if x.startswith("RESULT ")), None)
                if s:
                    f.write(s + "\n")
                    f.flush()
                    print(show(json.loads(s)), file=log, flush=True)
                else:
                    print("FAILED", q[0], o[-3:], file=log, flush=True)
    print("done", round(time.time() - t0), "s", file=log, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2])
    else:
        main(sys.argv[1], sys.argv[2], int(sys.argv[3]), *map(float, sys.argv[4:5]))
