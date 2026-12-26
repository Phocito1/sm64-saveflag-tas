"""RESEARCH ONLY (forced write, L2). Target 1 written while paused, then Start is pressed to unpause."""
from pay_lib import *
from pay_more import watch

m = castle(extra=60)
m.pad(0x1000)
m.frame(4)
m.pad()
m.frame(40)
print("paused, play mode", obs(m)["mode"])
raw64(m, 0x8033B250, 0x0000001700010000)
m.frame(120)
print("120 VIs later", obs(m))
m.pad(0x1000)
m.frame(4)
m.pad()
print("after Start:", watch(m, 200))
