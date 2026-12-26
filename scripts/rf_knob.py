"""S-12: do the timing knobs change the sound history at all? Plays an input list from power-on in ii8 (plain core) with a knob and writes the length register reads (game value) and the size of every audio DMA.
    python scripts/rf_knob.py <list json> <knob spec, e.g. none or s=1,p=1> <polls>    -> prints a digest, first differences are found by comparing the files runs/rf/knob_<spec>.json"""
import json, sys
import rf_lib as F
from n64 import sym
spec = sys.argv[2]; kn = [] if spec == "none" else [tuple(k.split("=")) for k in spec.split(",")]
m = F.console("ii8", False, kn); e = [int(v, 16) for v in json.load(open(sys.argv[1]))["input"]]; m.movie(e + [F.R] * 100)
L_ = sym("gAudioTask"); BUF, LEN = sym("gAiBufferLengths"), sym("gCurrAiBufferIndex")
out, last = [], None
while m.polls < int(sys.argv[3]):
    m.frame(); v = tuple(m.s16(BUF + 2 * i) for i in range(3)); out.append((m.vi, m.polls, v))
json.dump(out, open(F.D / f"knob_{spec.replace('=','').replace(',','_')}.json", "w")); print(spec, len(out), out[-1])
