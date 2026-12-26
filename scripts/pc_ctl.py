"""S-20: controls for pc_code.py -> runs/pc/list.ctl.json: [address, hex bytes, 0]. Nothing written, debug byte set, eval_script_op returns 1 (S-13 point 3: gives "The End"), the harmless end of the z buffer, an endless loop in play_mode_normal."""
from pc_lib import *
import n64
ev = n64.sym("eval_script_op") & 0xFFFFFF if "eval_script_op" in n64.symbols() else 0x37E1A0
L = [[0x32D58C, "01000000", 0], [ev, "03e0000824020001", 0], [0x6B18, "00" * 32, 0], [n64.sym("play_mode_normal") & 0xFFFFFF, "1000ffff00000000", 0], [0x32D58C, "00000000", 0]]
print([(hex(a), d) for a, d, _ in L]); json.dump(L, open(D / "list.ctl.json", "w"))
