"""S-13 (reads only, no write): when does the real junk write of a derailed play land, compared with the video interrupt, and in which state are the cache lines of sAudioEnabled (0x32D570) and the debug byte (0x32D580) then?
Uses the states runs/de/stop8.*.pkl made by de_mute9.py / de_mute10.py.     python scripts/de_when.py"""
import ctypes, glob
from de_lib import *
n64.DLL = ROOT / "external/n64headless_xr/libn64.dll"; m = n64.N64(recompiler=False)
m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2))
NAMES = ("find_floor_from_list", "alloc_display_list", "mtxf_mul", "note_set_vel_pan_reverb", "cur_obj_update", "geo_process_node_and_siblings", "find_wall_collisions", "sins", "osRecvMesg", "osSendMesg", "sequence_channel_process_script", "vec3f_copy", "__osDisableInt", "handle_vblank", "receive_new_tasks", "start_sptask", "osWritebackDCacheAll", "create_next_audio_frame_task", "handle_sp_complete", "osSpTaskLoad")
NM = {sym(s): s for s in NAMES if s in n64.symbols()}; AU, DB = 0x32D57C, 0x32D58C
rd = lambda a: struct.unpack(">I", m.rdram(a & 0x7FFFFC, 4))[0]
def dirty(a): a &= ~15; return [m.u32(0x80000000 | a + 4 * i) for i in range(4)] != [rd(a + 4 * i) for i in range(4)]
for g in sorted(glob.glob(str(O / "stop8.*.pkl"))):
    st, e, first = pickle.load(open(g, "rb")); m.on_cpu([], None); m.load(st); m.d.n64_rob_reset(); m.movie(e); m.dma_log(True); q = dict(n=0, on=None, big=0); H = []
    def hook(pc):
        ev = []
        for x in m.dma_log(True):
            if x[4] and x[7] != q["on"]: q["on"] = x[7]; ev.append("DERAIL task %d" % x[7])
            if x[0] and 0x32D000 <= x[1] < 0x32E000: ev.append("JUNK WRITE %x len %d" % (x[1], x[3] + 8))
        q["n"] += 1; H.append((q["n"], m.vi, NM.get(pc & 0xFFFFFFFF, hex(pc)), "A dirty" if dirty(AU) else "A clean", "D dirty" if dirty(DB) else "D clean", m.u8(0x80000000 | AU), m.u8(0x80000000 | DB), ev))
    m.on_cpu(list(NM), hook)
    while m.vi < first + 1: m.frame()
    m.on_cpu([], None); keep = set(); print(g[-22:], "first", first, "calls", len(H))
    for i, h in enumerate(H):
        if h[2] in ("handle_vblank", "receive_new_tasks", "start_sptask", "osWritebackDCacheAll", "handle_sp_complete", "create_next_audio_frame_task"): keep.add(i)
        if any("JUNK" in x for x in h[7]): keep |= set(range(i - 3, i + 4))
        if h[7] or i and h[3:7] != H[i - 1][3:7]: keep.add(i)
    for i in sorted(k for k in keep if 0 <= k < len(H)): print("    ", *H[i], flush=True)
