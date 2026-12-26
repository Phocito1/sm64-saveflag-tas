// Read-only: (skeptic review of N-06/N-07) plays an input list from power-on in BizHawk 2.11.1's Ares64 waterbox core, without EmuHawk and
// without any window. Memory domains are only peeked. No state is loaded.
//   ext_review_bizhawk.exe <movie.json> <Interpreter|Recompiler> <log> <cap in video frames> [index:hex,.. or -] [poll from which RDRAM is dumped every frame]
// The exe must sit next to a "dll" folder that points to external/bizhawk/dll.
// One movie entry is used per controller poll. The input of each frame is written to <log>.frames, which is what a .bk2
// Input Log would hold.
using System;
using System.Collections.Generic;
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
    public byte[] GetFirmware(FirmwareID id, string msg) { Console.WriteLine("firmware asked: " + id.Firmware); return null; }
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
    public uint Value; public ControllerDefinition Def; public HashSet<string> Asked = new HashSet<string>();
    static readonly Dictionary<string, int> Bits = new Dictionary<string, int> {
        {"A", 31}, {"B", 30}, {"Z", 29}, {"Start", 28}, {"DPad U", 27}, {"DPad D", 26}, {"DPad L", 25}, {"DPad R", 24},
        {"L", 21}, {"R", 20}, {"C Up", 19}, {"C Down", 18}, {"C Left", 17}, {"C Right", 16} };
    public ControllerDefinition Definition { get { return Def; } }
    public IReadOnlyCollection<ValueTuple<string, int>> GetHapticsSnapshot() { return new ValueTuple<string, int>[0]; }
    public bool IsPressed(string b) {
        Asked.Add(b);
        int bit;
        return b.StartsWith("P1 ") && Bits.TryGetValue(b.Substring(3), out bit) && (Value >> bit & 1) != 0;
    }
    public int AxisValue(string n) {
        Asked.Add(n);
        if (n == "P1 X Axis") return (sbyte)(Value >> 8 & 255);
        if (n == "P1 Y Axis") return (sbyte)(Value & 255);
        return 0;
    }
    public void SetHapticChannelStrength(string name, int strength) { }
}

class Program {
    static Assembly Res(object s, ResolveEventArgs e) {
        string p = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "dll", new AssemblyName(e.Name).Name + ".dll");
        return File.Exists(p) ? Assembly.LoadFrom(p) : null;
    }
    static int Main(string[] a) {
        AppDomain.CurrentDomain.AssemblyResolve += Res;
        try { Run(a); return 0; } catch (Exception x) { Console.WriteLine(x); return 1; }
    }
    static MemoryDomain ram, dmem, imem;
    static bool dumped;
    static byte[] Copy(MemoryDomain d, int n) { var b = new byte[n]; for (int i = 0; i < n; i++) b[i] = d.PeekByte(i); return b; }
    static uint U32(uint v) { return ram.PeekUint(v & 0x7fffff, true); }
    static float F32(uint v) { return BitConverter.ToSingle(BitConverter.GetBytes(U32(v)), 0); }

    [MethodImpl(MethodImplOptions.NoInlining)]
    static void Run(string[] a) {
        const string root = @"C:\data\N64\";
        var syms = new Dictionary<string, uint>();
        foreach (var l in File.ReadLines(root + @"external\sm64\build\us\sm64.us.map")) {
            var m = Regex.Match(l, @"^\s+0x([0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*$");
            if (m.Success && !syms.ContainsKey(m.Groups[2].Value)) syms[m.Groups[2].Value] = (uint)Convert.ToUInt64(m.Groups[1].Value, 16);
        }
        var movie = Regex.Matches(File.ReadAllText(a[0]).Split(new[] { "\"input\"" }, StringSplitOptions.None)[1], "\"([0-9a-f]{8})\"")
            .Cast<Match>().Select(m => Convert.ToUInt32(m.Groups[1].Value, 16)).ToList();
        if (a.Length > 4 && a[4].Contains(":")) foreach (var e in a[4].Split(',')) movie[int.Parse(e.Split(':')[0])] = Convert.ToUInt32(e.Split(':')[1], 16);
        
        var log = new StreamWriter(a[2]) { AutoFlush = true };

        var game = new GameInfo { Name = "Super Mario 64 (USA)", System = "N64", Hash = "9BEF1128717F958171A4AFAC3ED78EE2BB4E86CE", Region = "" };
        var lp = new CoreLoadParameters<Ares64.Ares64Settings, Ares64.Ares64SyncSettings> {
            Comm = new CoreComm(s => Console.WriteLine("msg " + s), (s, t) => Console.WriteLine("note " + s), new Files(), CoreComm.CorePreferencesFlags.None, null),
            Game = game, Settings = new Ares64.Ares64Settings(),
            SyncSettings = new Ares64.Ares64SyncSettings { CPUEmulation = (LibAres64.CpuType)Enum.Parse(typeof(LibAres64.CpuType), a[1]) },
            DeterministicEmulationRequested = true };
        lp.Roms.Add(new Rom { Data = File.ReadAllBytes(root + @"roms\baserom.us.z64"), Info = game });
        var core = new Ares64(lp);
        var domains = core.ServiceProvider.GetService<IMemoryDomains>();
        log.WriteLine("domains " + string.Join(", ", domains.Select(d => d.Name + ":" + d.Size.ToString("x"))));
        ram = domains["RDRAM"];
        dmem = domains.FirstOrDefault(d => d.Name.Contains("DMEM"));
        imem = domains["RSP IMEM"];   // audio microcode starts with addi $24,$zero,0x360 = 20180360 at 0x080
        var pad = new Pad { Def = core.ControllerDefinition };
        int polls = 0, vi = 0, level = -1, area = -1, sound = -1, still = 0, longest = 0; uint act = 0, flags = 0, timer = 0, credits = 0;
        int cap = int.Parse(a[3]);
        while (vi < cap) {
            pad.Value = polls < movie.Count ? movie[polls] : 0;
            core.FrameAdvance(pad, true, true);
            vi++;
            if (!core.IsLagFrame) polls++;
            uint M = syms["gMarioStates"], t = U32(syms["gGlobalTimer"]);
            int lv = (short)ram.PeekUshort(syms["gCurrLevelNum"] & 0x7fffff, true), ar = (short)ram.PeekUshort(syms["gCurrAreaIndex"] & 0x7fffff, true), sm = ram.PeekByte(syms["gSoundMode"] & 0x7fffff);
            uint ac = U32(M + 12), fl = U32(0x80207708), cr = U32(syms["gCurrCreditsEntry"]);
            string where = "vi " + vi + " poll " + polls + " timer " + t + " L" + lv + "." + ar + " act " + ac.ToString("x8") + " pos " + F32(M + 0x3C).ToString("0") + "," + F32(M + 0x40).ToString("0") + "," + F32(M + 0x44).ToString("0") + " flags " + fl.ToString("x8");
            if (t == timer) still++; else { if (still >= 25 && vi > 900) log.WriteLine(where + " | stood still " + still + " video frames"); if (still > longest && vi > 900) longest = still; still = 0; }
            timer = t;
            if (a.Length > 5 && polls >= int.Parse(a[5]) && still < 3 && vi < 6000) { log.WriteLine(where); File.WriteAllBytes(a[2] + "." + vi + ".rdram", Copy(ram, 0x400000)); }
            if (sm != sound) { log.WriteLine(where + " | sound mode " + sm); sound = sm; }
            if (lv != level || ar != area) { log.WriteLine(where + " | level"); level = lv; area = ar; }
            if (fl != flags) { log.WriteLine(where + " | SAVE FLAGS CHANGED"); flags = fl; }
            if (ac != act && (ac == 0x1909 || ac == 0x132E || ac == 0x1300 || ac == 0x20001305)) log.WriteLine(where + " | action");
            act = ac;
            if (cr != 0 && credits == 0) { credits = 1; log.WriteLine(where + " | CREDITS"); cap = Math.Min(cap, vi + 300); }
        }
        log.WriteLine("END vi " + vi + " poll " + polls + " timer " + timer + " still " + still + " longest " + longest + " flags " + flags.ToString("x8") + " credits " + credits);
        core.Dispose();
    }
}
