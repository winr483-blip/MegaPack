import numpy as np, cv2, time
from raster import look_at, perspective, render
from scene_north import build
t=time.time(); S=build(); T,N,M,O=S.arrays(); print('tris',len(T), round(time.time()-t,1))
W,H=1000,516
V=look_at((1.0,5.0,-15.5),(-0.5,1.3,4.5)); P=perspective(36,W/H)
t=time.time(); g=render(T,N,M,O,P@V,W,H); print('render',round(time.time()-t,1))
n=g['n']; img=((n*0.5+0.5)*255).astype(np.uint8); img[g['mat']<0]=0
cv2.imwrite('../layers_check/gbuf.png',img[...,::-1])
