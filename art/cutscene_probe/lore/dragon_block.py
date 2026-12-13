"""Block-in of the whole dragon around the hand-drawn head: flat shapes only, to fix pose and proportions
before every part is drawn by hand. Not for showing.
    python dragon_block.py -> scratch png given as argv[1]
"""
import sys
import numpy as np
from PIL import Image, ImageDraw
import dragon_head as D

CW, CH = 320, 200
HX, HY = 4, 30                       # where the head sprite sits
PARTS = {
    'wing': [(150, 56), (176, 20), (204, 2), (240, 0), (300, 14), (318, 40), (296, 46), (300, 70), (278, 70), (270, 92),
             (246, 84), (232, 96), (200, 78)],
    'far_leg': [(150, 112), (160, 140), (150, 168), (164, 178), (138, 180), (136, 150)],
    'neck': [(70, 42), (88, 34), (108, 36), (130, 52), (140, 70), (126, 112), (112, 118), (102, 96), (88, 82), (72, 72)],
    'body': [(110, 60), (140, 50), (180, 52), (230, 66), (270, 84), (300, 96), (320, 104), (320, 132), (290, 128),
             (250, 136), (200, 146), (150, 142), (118, 128), (106, 100)],
    'hind': [(220, 96), (262, 98), (272, 130), (262, 152), (270, 172), (282, 180), (250, 182), (248, 160), (232, 140)],
    'fore': [(120, 104), (142, 108), (138, 140), (120, 164), (126, 176), (96, 180), (100, 168), (114, 144)],
}
COL = {'wing': (60, 22, 26), 'far_leg': (40, 18, 24), 'neck': (110, 50, 40), 'body': (100, 46, 38), 'hind': (130, 62, 44),
       'fore': (140, 70, 48)}


def main():
    im = Image.new('RGB', (CW, CH), (16, 8, 12))
    d = ImageDraw.Draw(im)
    for k in ('wing', 'far_leg', 'body', 'neck', 'hind', 'fore'):
        d.polygon(PARTS[k], fill=COL[k])
    d.line([(0, 180), (CW, 180)], fill=(60, 30, 24))
    spr = D.sprite()
    a = spr[..., 3] > 0
    arr = np.array(im)
    arr[HY:HY + D.H0, HX:HX + D.W0][a] = spr[..., :3][a]
    Image.fromarray(arr).resize((CW * 3, CH * 3), Image.NEAREST).save(sys.argv[1])


if __name__ == '__main__':
    main()
