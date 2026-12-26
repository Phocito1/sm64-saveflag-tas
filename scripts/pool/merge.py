import struct,sys
o=b"";n=0
for p in sys.argv[2:]:
    d=open(p,'rb').read(); n+=struct.unpack_from('<I',d)[0]; o+=d[4:]
open(sys.argv[1],'wb').write(struct.pack('<I',n)+o); print(n)
