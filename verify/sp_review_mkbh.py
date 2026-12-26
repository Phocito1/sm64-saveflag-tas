"""Skeptic review of S-03: makes the C# source of a power-on player for BizHawk's Ares64 core (helper classes copied from scripts/rob_bizhawk.cs, own main),
and the input lists to play (runs/sp_review/bh/*.json), each with a stereo control."""
import json
import pathlib
import sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from pair_verify import entries  # noqa: E402
D = ROOT / "runs/sp_review/bh"
D.mkdir(parents=True, exist_ok=True)
src = (ROOT / "scripts/rob_bizhawk.cs").read_text(encoding="utf8").replace("\r\n", "\n")
head = src[:src.index("class Program {")]
main = r'''
class Program {
    static Assembly Res(object s, ResolveEventArgs e) { string p = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "dll", new AssemblyName(e.Name).Name + ".dll"); return File.Exists(p) ? Assembly.LoadFrom(p) : null; }
    static int Main(string[] a) { AppDomain.CurrentDomain.AssemblyResolve += Res; try { Run(a); return 0; } catch (Exception x) { Console.WriteLine(x); return 1; } }
    static uint Sym(string n) { foreach (var l in File.ReadLines(@"C:\data\N64\external\sm64\build\us\sm64.us.map")) { var m = Regex.Match(l, @"^\s+0x([0-9a-f]{8,16})\s+" + n + @"\s*$"); if (m.Success) return (uint)Convert.ToUInt64(m.Groups[1].Value, 16); } throw new Exception(n); }
    // <movie.json> <Interpreter|Recompiler> <log> <video frames to watch after the game first stands still or the flags change>
    [MethodImpl(MethodImplOptions.NoInlining)]
    static void Run(string[] a) {
        var movie = Regex.Matches(File.ReadAllText(a[0]).Split(new[] { "\"input\"" }, StringSplitOptions.None)[1], "\"([0-9a-f]{8})\"").Cast<Match>().Select(q => Convert.ToUInt32(q.Groups[1].Value, 16)).ToList();
        var log = new StreamWriter(a[2]) { AutoFlush = true }; int watch = int.Parse(a[3]);
        var game = new GameInfo { Name = "Super Mario 64 (USA)", System = "N64", Hash = "9BEF1128717F958171A4AFAC3ED78EE2BB4E86CE", Region = "" };
        var lp = new CoreLoadParameters<Ares64.Ares64Settings, Ares64.Ares64SyncSettings> { Comm = new CoreComm(s => Console.WriteLine("msg " + s), (s, t) => { }, new Files(), CoreComm.CorePreferencesFlags.None, null),
            Game = game, Settings = new Ares64.Ares64Settings(), SyncSettings = new Ares64.Ares64SyncSettings { CPUEmulation = (LibAres64.CpuType)Enum.Parse(typeof(LibAres64.CpuType), a[1]) }, DeterministicEmulationRequested = true };
        lp.Roms.Add(new Rom { Data = File.ReadAllBytes(@"C:\data\N64\roms\baserom.us.z64"), Info = game });
        var core = new Ares64(lp); var ram = core.ServiceProvider.GetService<IMemoryDomains>()["RDRAM"]; var pad = new Pad { Def = core.ControllerDefinition };
        uint T = Sym("gGlobalTimer"), G = Sym("gMarioStates"), LV = Sym("gCurrLevelNum"), CR = Sym("gCurrCreditsEntry"), SM = Sym("gSoundMode");
        Func<uint, uint> U = x => ram.PeekUint(x & 0x7fffff, true); Func<uint, int> S = x => { uint w = U(x & ~3u); return (short)(((x & 2) == 0 ? w >> 16 : w) & 0xffff); };
        int vi = 0, polls = 0, still = 0, lvl = -99, ev = -1, longest = 0; uint timer = 0, flags = 0, act = 0; bool cred = false; int odd = 0; string low = ""; var dmem = core.ServiceProvider.GetService<IMemoryDomains>()["RSP DMEM"]; var ring = new Queue<byte[]>(); bool dumped = false;
        int end = 1 << 30;
        while (vi < 20000 && vi < end) {
            pad.Value = polls < movie.Count ? movie[polls] : 0x00100000; core.FrameAdvance(pad, true, true); vi++; if (!core.IsLagFrame) polls++;
            if (polls > movie.Count + 900) break;
            uint t = U(T), f = U(0x207708); int l = S(LV); uint ac = U(G + 12); int bs = still;
            still = t == timer ? still + 1 : 0; timer = t; if (vi > 1000 && still > longest) longest = still;
            if (still == 0 && bs > 25 && vi > 1000) log.WriteLine("vi " + vi + " stood still " + bs);
            if (polls > 2280 && polls < 2325 && !dumped && a.Length > 4) { var b = new byte[0x400000]; for (uint i = 0; i < b.Length; i += 4) { uint w = ram.PeekUint(i, true); b[i] = (byte)(w >> 24); b[i + 1] = (byte)(w >> 16); b[i + 2] = (byte)(w >> 8); b[i + 3] = (byte)w; } ring.Enqueue(b); if (ring.Count > 30) ring.Dequeue(); }
            string z = ""; if (vi > 4000 && vi < 6000) { for (uint i = 0; i < 0x20; i += 4) z += U(i).ToString("x8"); uint d0 = dmem.PeekUint(0, true), d1 = dmem.PeekUint(4, true); if (!(d0 == 1 && d1 >> 16 == 2) && !(d0 == 0 && d1 == 0x0f5f1080) && odd < 6) { odd++; log.WriteLine("vi " + vi + " poll " + polls + " DMEM not normal " + d0.ToString("x8") + " " + d1.ToString("x8")); } if (low != "" && z != low) log.WriteLine("vi " + vi + " poll " + polls + " first 32 bytes of RAM changed to " + z); low = z; }
            if (l != lvl) { lvl = l; log.WriteLine("vi " + vi + " poll " + polls + " timer " + t + " level " + l + " flags " + f.ToString("x8")); }
            if (f != flags && vi > 1000) { flags = f; log.WriteLine("vi " + vi + " poll " + polls + " FLAGS " + f.ToString("x8")); if (ev < 0) ev = vi; }
            if (ac == 0x1909 && act != ac) log.WriteLine("vi " + vi + " poll " + polls + " GRAND STAR"); act = ac;
            if (U(CR) != 0 && !cred) { cred = true; log.WriteLine("vi " + vi + " CREDITS pointer " + U(CR).ToString("x8")); if (lvl == 34) end = vi + 60; }
            if (still == 40 && vi > 1000 && ev < 0) { ev = vi; log.WriteLine("vi " + vi + " poll " + polls + " STANDS STILL, timer " + t); }
            if ((ev > 0 && vi == ev + 3) && !dumped && a.Length > 4) { dumped = true; int n = 0; foreach (var b in ring) File.WriteAllBytes(a[2] + "." + (vi - ring.Count + 1 + n++) + ".ram", b); ring.Clear(); }
            if (ev > 0 && still > watch) break;
        }
        log.WriteLine("END " + a[0] + " " + a[1] + " vi " + vi + " poll " + polls + " timer " + timer + " level " + lvl + " still " + still + " longest " + longest + " flags " + flags.ToString("x8") + " sound " + (U(SM & ~3u)).ToString("x8"));
    }
}
'''
(D / "sp_bh.cs").write_text(head + main, encoding="utf8")
for name, f in (("bhhit", "runs/rob/bhhit53_0.json"), ("fast3", "runs/saveflag_run_fast_3.json"), ("fast4", "runs/saveflag_run_fast_4.json"), ("v3", "runs/saveflag_run_v3.json")):
    e = json.load(open(ROOT / f))["input"]
    s = [f"{v:08x}" for v in entries([], "stereo12")]
    (D / f"{name}.json").write_text(json.dumps(dict(input=e)))
    (D / f"{name}_st.json").write_text(json.dumps(dict(input=e[:151] + s[151:182] + e[182:])))
    print(name, len(e), "stereo changes", sum(a != b for a, b in zip(e[151:182], s[151:182])))
