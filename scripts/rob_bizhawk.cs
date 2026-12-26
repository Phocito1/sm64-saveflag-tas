// S-03 step 4b. SEARCH ONLY (save states): late C-down patterns on known tails in BizHawk 2.11.1's Ares64 core (ares v138), no window. Memory is only read.
//   rob_bizhawk.exe steer <head movie.json> <tails.txt> <Interpreter|Recompiler> <log> <seconds> <seed>
//   rob_bizhawk.exe rows  <movie.json> <Interpreter|Recompiler> <log> <last VI>   per VI: vi polls timer audio-frame-count audio-random AI-lengths x3 index
//   rob_bizhawk.exe batch <head movie.json> <tails.txt> <Interpreter|Recompiler> <log> 0 0     each tail once from the state at poll 2248
//   rob_bizhawk.exe play  <movie.json> <Interpreter|Recompiler> <log> <VIs after the end of the input>     from power-on, no state
// tails.txt: one tail per line: id hex hex .. ; the head is the first 2249 entries of the movie. A hit = the save block 0x207700..0x20772F changed.
// The exe must sit next to a "dll" folder that points to external/bizhawk/dll. Based on verify/ext_review_bizhawk.cs.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Text.RegularExpressions;
using BizHawk.Emulation.Common;
using BizHawk.Emulation.Cores;
using BizHawk.Emulation.Cores.Consoles.Nintendo.Ares64;

class Files : ICoreFileProvider {
    public string GetRetroSaveRAMDirectory(string corePath) { return Path.GetTempPath(); }
    public string GetRetroSystemPath(string corePath) { return Path.GetTempPath(); }
    public string GetUserPath(string sysID, bool temp) { return Path.GetTempPath(); }
    public byte[] GetFirmware(FirmwareID id, string msg) { return null; }
    public byte[] GetFirmwareOrThrow(FirmwareID id, string msg) { throw new Exception("firmware needed: " + id.Firmware); }
    public ValueTuple<byte[], GameInfo> GetFirmwareWithGameInfoOrThrow(FirmwareID id, string msg) { throw new Exception("firmware needed: " + id.Firmware); }
}
class Rom : IRomAsset {
    public byte[] Data; public GameInfo Info;
    public byte[] RomData { get { return Data; } }
    public byte[] FileData { get { return Data; } }
    public string Extension { get { return ".z64"; } }
    public string RomPath { get { return "baserom.us.z64"; } }
    public GameInfo Game { get { return Info; } }
}
class Pad : IController {
    public uint Value; public ControllerDefinition Def;
    static readonly Dictionary<string, int> Bits = new Dictionary<string, int> {
        {"A", 31}, {"B", 30}, {"Z", 29}, {"Start", 28}, {"DPad U", 27}, {"DPad D", 26}, {"DPad L", 25}, {"DPad R", 24},
        {"L", 21}, {"R", 20}, {"C Up", 19}, {"C Down", 18}, {"C Left", 17}, {"C Right", 16} };
    public ControllerDefinition Definition { get { return Def; } }
    public IReadOnlyCollection<ValueTuple<string, int>> GetHapticsSnapshot() { return new ValueTuple<string, int>[0]; }
    public bool IsPressed(string b) { int bit; return b.StartsWith("P1 ") && Bits.TryGetValue(b.Substring(3), out bit) && (Value >> bit & 1) != 0; }
    public int AxisValue(string n) { if (n == "P1 X Axis") return (sbyte)(Value >> 8 & 255); if (n == "P1 Y Axis") return (sbyte)(Value & 255); return 0; }
    public void SetHapticChannelStrength(string name, int strength) { }
}
class Program {
    const int HEAD = 2249; const uint R = 0x00100000, CD = 0x00040000, T = 0x32D5D4;
    static Assembly Res(object s, ResolveEventArgs e) {
        string p = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "dll", new AssemblyName(e.Name).Name + ".dll");
        return File.Exists(p) ? Assembly.LoadFrom(p) : null;
    }
    static int Main(string[] a) {
        AppDomain.CurrentDomain.AssemblyResolve += Res;
        try { Run(a); return 0; } catch (Exception x) { Console.WriteLine(x); return 1; }
    }
    static Ares64 core; static MemoryDomain ram; static Pad pad; static List<uint> movie; static int polls, vi; static StreamWriter log; static uint timerAddr;
    class State { public byte[] b; public int polls, vi; }
    static State Save() { var s = new MemoryStream(); var w = new BinaryWriter(s); ((IStatable)core).SaveStateBinary(w); w.Flush(); return new State { b = s.ToArray(), polls = polls, vi = vi }; }
    static void Load(State s) { ((IStatable)core).LoadStateBinary(new BinaryReader(new MemoryStream(s.b))); polls = s.polls; vi = s.vi; }
    static void Step() { pad.Value = polls < movie.Count ? movie[polls] : R; core.FrameAdvance(pad, true, true); vi++; if (!core.IsLagFrame) polls++; }
    static void Until(int p) { while (polls < p) Step(); }
    static string Block() { var s = ""; for (uint i = 0; i < 0x30; i += 4) s += ram.PeekUint(0x207700 + i, true).ToString("x8"); return s; }
    static uint U32(uint a) { return ram.PeekUint(a & 0x7fffff, true); }

    static Stopwatch sw = Stopwatch.StartNew(); static double limit; static string clean; static int runs, derails, hits, want; static uint tasksAddr; static Dictionary<string, int> ends = new Dictionary<string, int>();
    static MemoryDomain dmem; static uint dEnd; static string dPic, wantEnd = "1d1f40";
    static bool Odd() { uint q = dmem.PeekUint(0, true), r = dmem.PeekUint(4, true); return !(q == 1 && r >> 16 == 2) && !(q == 0 && r == 0x0f5f1080); }
    static HashSet<string> tried = new HashSet<string>();
    static bool wantPic; static List<string> pics = new List<string>();
    static string Pic() { var b = new byte[640 * 38]; for (uint i = 0; i < b.Length; i++) b[i] = ram.PeekByte(0x3B5000 + 640 * 158 + i); using (var m = System.Security.Cryptography.MD5.Create()) return BitConverter.ToString(m.ComputeHash(b)).Replace("-", "").ToLower().Substring(0, 8); }
    static void Finish(List<uint> tail, List<int> pat, string id) {
        // play on until the block changes, or 10 video frames after the last poll of the tail
        movie = movie.Take(HEAD).Concat(tail).ToList(); runs++;
        uint t = 0; int still = 0, extra = 0;
        var seenEnds = new HashSet<uint>(); pics.Clear(); dEnd = 0; dPic = ""; uint o0 = 0, o1 = 0; string p0 = ""; while (extra < 8) { if (dEnd == 0 && polls >= movie.Count - 14) { o0 = (U32(tasksAddr + 0x30) & 0xffffff) + U32(tasksAddr + 0x34); o1 = (U32(tasksAddr + 0x80) & 0xffffff) + U32(tasksAddr + 0x84); p0 = Pic(); } if (wantPic && polls >= movie.Count - 14) { string h = Pic(); if (pics.Count == 0 || pics[pics.Count - 1] != h) pics.Add(h); } Step(); if (dEnd == 0 && p0 != "" && Odd()) { uint n0 = (U32(tasksAddr + 0x30) & 0xffffff) + U32(tasksAddr + 0x34); dEnd = n0 == o0 ? o0 : o1; dPic = p0; seenEnds.Add(dEnd); } if (polls >= movie.Count) extra++; uint q = U32(timerAddr); still = q == t ? still + 1 : 0; t = q; if (still > 8) break; }
        if (still > 4) derails++;
        string b = Block();
        if (dEnd != 0 && wantEnd.Contains(dEnd.ToString("x"))) { want++; pool.Add(Tuple.Create(id, new List<int>(pat), 0)); log.WriteLine("RIGHT " + id + " late " + string.Join(".", pat) + " pic " + dPic + " block " + (b == clean ? "same" : b.Substring(0, 32))); } foreach (var x in seenEnds) { string h = x.ToString("x") + "/" + dPic; ends[h] = ends.ContainsKey(h) ? ends[h] + 1 : 1; }
        if (b != clean) { hits++; log.WriteLine("HIT " + id + " late " + string.Join(".", pat) + " end " + dEnd.ToString("x") + " pic " + dPic + " flags " + b.Substring(16, 8) + " timer " + t + " still " + still + " block " + b + " tail " + string.Join(" ", tail.Select(v => v.ToString("x8")))); }
    }
    static List<Tuple<string, List<int>, int>> pool = new List<Tuple<string, List<int>, int>>();   // inputs that reached a wanted list end
    static void Walk(State st, int k, int hi, List<uint> t, List<int> pat, string id, bool here = true) {
        if (sw.Elapsed.TotalSeconds > limit) return;
        if (k > hi) { if (!here) Load(st); Finish(t, pat, id); return; }
        movie = movie.Take(HEAD).Concat(t).ToList(); if (!here) Load(st); Until(HEAD + k); var s2 = Save(); Walk(s2, k + 1, hi, t, pat, id);
        if (pat.Count == 0 || pat[pat.Count - 1] < k - 1) {
            var u = new List<uint>(t); u[k] |= CD; 
            Walk(s2, k + 1, hi, u, new List<int>(pat) { k }, id, false);
        }
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    static void Run(string[] a) {
        const string root = @"C:\data\N64\";
        bool batch = a[0] == "batch", steer = a[0] == "steer" || a[0] == "trace" || batch; int o = steer ? 1 : 0;
        movie = Regex.Matches(File.ReadAllText(a[1]).Split(new[] { "\"input\"" }, StringSplitOptions.None)[1], "\"([0-9a-f]{8})\"").Cast<Match>().Select(m => Convert.ToUInt32(m.Groups[1].Value, 16)).ToList();
        foreach (var l in File.ReadLines(root + @"external\sm64\build\us\sm64.us.map")) { var m = Regex.Match(l, @"^\s+0x([0-9a-f]{8,16})\s+gGlobalTimer\s*$"); if (m.Success) timerAddr = (uint)Convert.ToUInt64(m.Groups[1].Value, 16); m = Regex.Match(l, @"^\s+0x([0-9a-f]{8,16})\s+gAudioTasks\s*$"); if (m.Success) tasksAddr = (uint)Convert.ToUInt64(m.Groups[1].Value, 16); }
        log = new StreamWriter(a[3 + o], true) { AutoFlush = true };
        var game = new GameInfo { Name = "Super Mario 64 (USA)", System = "N64", Hash = "9BEF1128717F958171A4AFAC3ED78EE2BB4E86CE", Region = "" };
        var lp = new CoreLoadParameters<Ares64.Ares64Settings, Ares64.Ares64SyncSettings> {
            Comm = new CoreComm(s => Console.WriteLine("msg " + s), (s, t) => { }, new Files(), CoreComm.CorePreferencesFlags.None, null),
            Game = game, Settings = new Ares64.Ares64Settings(),
            SyncSettings = new Ares64.Ares64SyncSettings { CPUEmulation = (LibAres64.CpuType)Enum.Parse(typeof(LibAres64.CpuType), a[2 + o]) }, DeterministicEmulationRequested = true };
        lp.Roms.Add(new Rom { Data = File.ReadAllBytes(root + @"roms\baserom.us.z64"), Info = game });
        core = new Ares64(lp); ram = core.ServiceProvider.GetService<IMemoryDomains>()["RDRAM"]; dmem = core.ServiceProvider.GetService<IMemoryDomains>()["RSP DMEM"]; pad = new Pad { Def = core.ControllerDefinition };
        if (a[0] == "rows") {
            int last = int.Parse(a[4]); var L = new Dictionary<string, uint>();
            foreach (var l in File.ReadLines(root + @"external\sm64\build\us\sm64.us.map")) { var m = Regex.Match(l, @"^\s+0x([0-9a-f]{8,16})\s+(gAudioFrameCount|gAudioRandom|gAiBufferLengths|gCurrAiBufferIndex)\s*$"); if (m.Success) L[m.Groups[2].Value] = (uint)Convert.ToUInt64(m.Groups[1].Value, 16); }
            while (vi < last) { Step(); uint q = U32(L["gAiBufferLengths"]), r = U32(L["gAiBufferLengths"] + 4);
                log.WriteLine(vi + " " + polls + " " + U32(timerAddr) + " " + U32(L["gAudioFrameCount"]) + " " + U32(L["gAudioRandom"]) + " " + (q >> 16) + " " + (q & 0xffff) + " " + (r >> 16) + " " + (U32(L["gCurrAiBufferIndex"]) & 255)); }
            return;
        }
        if (!steer) {
            int after = int.Parse(a[4]); string b = null; uint t = 0; int still = 0, longest = 0, stop = 1 << 30;
            while (vi < stop) {
                Step(); if (polls >= movie.Count - 3 && stop == 1 << 30) stop = vi + after;
                string q = polls > 2200 ? Block() : b; if (q != b) { log.WriteLine("vi " + vi + " poll " + polls + " block " + q + " flags " + q.Substring(16, 8)); b = q; }
                uint g = U32(timerAddr); if (vi % 500 == 0 && polls > 2200) log.WriteLine("  vi " + vi + " timer " + g + " still " + still); if (g == t) still++; else { if (still > 25 && polls > 2200) log.WriteLine("vi " + vi + " stood still " + still); if (polls > 2200) longest = Math.Max(longest, still); still = 0; } t = g;
            }
            log.WriteLine("END " + a[1] + " " + a[2] + " vi " + vi + " poll " + polls + " timer " + t + " still " + still + " longest " + longest + " block " + b + " s " + sw.Elapsed.TotalSeconds.ToString("0")); return;
        }
        limit = double.Parse(a[4 + o]); int seed = int.Parse(a[5 + o]); if (a.Length > 6 + o) wantEnd = a[6 + o];
        Until(HEAD - 1); clean = Block(); var home = Save();
        log.WriteLine("head vi " + vi + " poll " + polls + " s " + sw.Elapsed.TotalSeconds.ToString("0") + " state MB " + home.b.Length / 1e6 + " block " + clean);
        if (a[0] == "trace") {          // per VI near the derail, each tail once from the state at poll 2248
            log.WriteLine("domains " + string.Join(", ", core.ServiceProvider.GetService<IMemoryDomains>().Select(d => d.Name + ":" + d.Size.ToString("x"))));
            var dm = core.ServiceProvider.GetService<IMemoryDomains>().FirstOrDefault(d => d.Name.Contains("DMEM"));
            foreach (var line in File.ReadAllLines(a[2])) {
                var c = line.Trim().Split(' '); movie = movie.Take(HEAD).Concat(c.Skip(1).Select(v => Convert.ToUInt32(v, 16))).ToList(); Load(home); log.WriteLine("TRACE " + c[0]);
                Until(movie.Count - 14);
                for (int i = 0; i < 40; i++) { string p = Pic(); Step(); string dh = ""; if (dm != null) for (uint q = 0; q < 0x40; q += 4) dh += dm.PeekUint(q, true).ToString("x8");
                    log.WriteLine(vi + " poll " + polls + " timer " + U32(timerAddr) + " pic before " + p + " after " + Pic() + " ends " + ((U32(tasksAddr + 0x30) & 0xffffff) + U32(tasksAddr + 0x34)).ToString("x") + " " + ((U32(tasksAddr + 0x80) & 0xffffff) + U32(tasksAddr + 0x84)).ToString("x") + " states " + U32(tasksAddr + 0x48) + " " + U32(tasksAddr + 0x98) + " afc " + U32(tasksAddr - 0x20) + " dmem " + (dh.Length > 40 ? dh.Substring(0, 40) : dh)); }
            }
            return;
        }
        if (batch) { wantPic = true;
            foreach (var line in File.ReadAllLines(a[2])) {
                var c = line.Trim().Split(' '); var tl = c.Skip(1).Select(v => Convert.ToUInt32(v, 16)).ToList(); int h0 = hits, d0 = derails; ends.Clear();
                Load(home); Finish(tl, new List<int>(), c[0]); log.WriteLine("BATCH " + c[0] + " stopped " + (derails - d0) + " block changed " + (hits - h0) + " " + Block().Substring(0, 32) + " ends " + string.Join(" ", ends.Keys) + " pics " + string.Join(" ", pics));
            }
            return;
        }
        var seen = new HashSet<string>(File.Exists(a[3 + o] + ".done") ? File.ReadAllLines(a[3 + o] + ".done") : new string[0]); var rnd = new Random(seed);
        while (sw.Elapsed.TotalSeconds < limit) {
            string[] all; using (var f = new StreamReader(new FileStream(a[2], FileMode.Open, FileAccess.Read, FileShare.ReadWrite))) all = f.ReadToEnd().Split(new[] { '\n' }, StringSplitOptions.RemoveEmptyEntries);
            var left = all.Where(x => !seen.Contains(x.Split(' ')[0])).ToList(); if (left.Count == 0) { System.Threading.Thread.Sleep(3000); continue; }
            var w = left[rnd.Next(left.Count)].Trim().Split(' '); seen.Add(w[0]);
            var tail = w.Skip(1).Select(v => Convert.ToUInt32(v, 16)).ToList(); int L = tail.Count;
            movie = movie.Take(HEAD).Concat(tail).ToList(); Load(home); Until(HEAD + L - 18);
            if (a.Length > 7 + o) {         // random C-down presses in the last 24..7 polls, never on neighbouring polls
                Load(home); Until(HEAD + L - 25); var s0 = Save();
                for (int q = 0; q < 60 && sw.Elapsed.TotalSeconds < limit; q++) {
                    var u = new List<uint>(tail); var ps = new List<int>(); double den = 0.08 + 0.3 * rnd.NextDouble();
                    for (int k = L - 24; k <= L - 7; k++) if ((ps.Count == 0 || ps[ps.Count - 1] < k - 1) && rnd.NextDouble() < den) { ps.Add(k); u[k] |= CD; }
                    Load(s0); Finish(u, ps, w[0]);
                }
                seen.Remove(w[0]);
                // small changes of an input that already had a wanted list end: same end, other sound state
                for (int q = 0; q < 60 && pool.Count > 0 && sw.Elapsed.TotalSeconds < limit; ) {
                    var g = pool[rnd.Next(pool.Count)]; var bt = all.First(x => x.StartsWith(g.Item1 + " ")).Trim().Split(' ').Skip(1).Select(v => Convert.ToUInt32(v, 16)).ToList(); int n = bt.Count;
                    Load(home); Until(HEAD + n - 25); var s1 = Save();
                    for (int z = 0; z < 20; z++, q++) {
                        var ps = new HashSet<int>(g.Item2); int ch = 1 + rnd.Next(2);
                        for (int y = 0; y < ch; y++) { int k = n - 24 + rnd.Next(18); if (ps.Contains(k)) { ps.Remove(k); if (rnd.Next(2) == 0) ps.Add(Math.Min(n - 7, Math.Max(n - 24, k + (rnd.Next(2) == 0 ? 1 : -1)))); } else ps.Add(k); }
                        var o2 = ps.OrderBy(x => x).ToList(); if (Enumerable.Range(1, Math.Max(0, o2.Count - 1)).Any(x => o2[x] == o2[x - 1] + 1)) continue;
                        if (!tried.Add(g.Item1 + " " + string.Join(".", o2))) continue;
                        var u = new List<uint>(bt); foreach (var k in o2) u[k] |= CD; Load(s1); Finish(u, o2, g.Item1);
                    }
                }
            } else
            Walk(Save(), L - 17, L - 8, tail, new List<int>(), w[0]);
            if (sw.Elapsed.TotalSeconds < limit) File.AppendAllText(a[3 + o] + ".done", w[0] + "\n");
            log.WriteLine(sw.Elapsed.TotalSeconds.ToString("0") + " s " + w[0] + " runs " + runs + " stopped " + derails + " block changed " + hits + " right end " + want + " ends " + string.Join(" ", ends.OrderByDescending(q => q.Value).Take(14).Select(q => q.Key + ":" + q.Value))); ends.Clear();
        }
        log.WriteLine("RESULT runs " + runs + " stopped " + derails + " hits " + hits);
    }
}
