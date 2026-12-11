# STUDY ONLY - not for the mod. Pixel transfer of the Flipper One screen mascot from the user's reference photo:
# crop, 5 tone levels, then removal of compression specks (pixels with no same-tone neighbour take the majority).
import sys
import numpy as np
from PIL import Image
src = sys.argv[1]
box = tuple(int(v) for v in sys.argv[2].split(',')) if len(sys.argv) > 2 else (432, 110, 560, 240)
pal = np.array([(15, 63, 31), (31, 138, 62), (72, 232, 112), (140, 245, 130), (180, 255, 150)], np.uint8)
g = np.array(Image.open(src).convert('L').crop(box)).astype(float)
lo, hi = np.percentile(g, 2), np.percentile(g, 95)
t = np.clip((g - lo) / (hi - lo), 0, 1)
idx = np.digitize(t, [0.2, 0.4, 0.6, 0.8])
H, W = idx.shape
for _ in range(2):
    out = idx.copy()
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            nb = idx[y - 1:y + 2, x - 1:x + 2].ravel()
            same = (nb == idx[y, x]).sum() - 1
            if same == 0:
                vals, cnt = np.unique(np.delete(nb, 4), return_counts=True)
                out[y, x] = vals[cnt.argmax()]
    idx = out
img = pal[idx]
Image.fromarray(img).save('dolphin_study_1x.png')
Image.fromarray(img).resize((W * 5, H * 5), Image.NEAREST).save('dolphin_study_x5.png')
print('ok', W, H)
