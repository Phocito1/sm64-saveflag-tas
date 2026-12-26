import re,struct,pathlib,subprocess
R=pathlib.Path(r"C:\data\N64"); rom=(R/"roms/baserom.us.z64").read_bytes()
mp=(R/"external/sm64/build/us/sm64.us.map").read_text()
S={}
for l in mp.splitlines():
    m=re.match(r"\s+0x([0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*(=.*)?$",l)
    if m: S.setdefault(m[2],int(m[1],16))
for n in ["_scriptsSegmentRomStart","_scriptsSegmentRomEnd","_endingSegmentRomStart","_endingSegmentRomEnd","_introSegmentRomStart","_introSegmentRomEnd","_menuSegmentRomStart","level_main_scripts_entry","script_func_global_1","level_ending_entry","level_intro_splash_screen","level_intro_mario_head_regular","level_intro_mario_head_dizzy","level_intro_entry_4","_entrySegmentRomStart","level_script_entry"]: print(n,hex(S.get(n,0)))
a=S["_scriptsSegmentRomStart"]; seg=rom[a:S["_scriptsSegmentRomEnd"]]
o=0;i=0
while o<0xA00:
    t,s=seg[o],seg[o+1]
    if not s: print(hex(o),"STOP",seg[o:o+16].hex()); break
    if t not in(0x22,0x21): print(hex(o),f"{t:02x}",seg[o:o+s].hex(" ",4))
    o+=s
