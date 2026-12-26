import numpy as np
def img(fb):
    a=np.frombuffer(fb,">u2").reshape(240,320).astype(int); return np.stack([(a>>11&31)<<3,(a>>6&31)<<3,(a>>1&31)<<3],2).astype(np.uint8)
