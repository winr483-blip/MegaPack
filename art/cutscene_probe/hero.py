"""A fresh Terraria character, put together from the game's own layers in its default colours."""
from functools import lru_cache

import numpy as np
from PIL import Image

import gametex as G

CW, CH = 40, 56
SKIN, EYE, HAIR = (255, 125, 90), (105, 90, 75), (215, 90, 55)
SHIRT, UNDER, PANTS, SHOES = (175, 165, 140), (160, 180, 215), (255, 230, 175), (160, 105, 60)


def tint(im, c):
    a = np.asarray(im, np.float32).copy()
    a[..., :3] *= np.array(c, np.float32) / 255.0
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')


def strip(name, frame):
    t = G.load(name)
    f = Image.new('RGBA', (CW, CH))
    f.alpha_composite(t.crop((0, frame * CH, CW, min(t.height, (frame + 1) * CH))))
    return f


def cell(name, col, row):
    return G.load(name).crop((col * CW, row * CH, (col + 1) * CW, (row + 1) * CH))


@lru_cache(maxsize=256)
def frame(legs=0, front=(2, 0), back=(7, 2), flip=False):
    """legs: 0 standing, 5 in the air, 6-19 walking. front/back: composite arm cells."""
    out = Image.new('RGBA', (CW, CH))

    def put(layer, colour):
        out.alpha_composite(tint(layer, colour))

    def arm(c):
        put(cell('Player_0_7', *c), SKIN)
        put(cell('Player_0_8', *c), UNDER)
        put(cell('Player_0_13', *c), SHIRT)
        put(cell('Player_0_9', *c), SKIN)

    bob = -2 if 7 <= legs <= 9 or 14 <= legs <= 16 else 0
    if back:
        arm(back)
    put(strip('Player_0_10', legs), SKIN)
    put(strip('Player_0_11', legs), PANTS)
    put(strip('Player_0_12', legs), SHOES)
    for name, colour in (('Player_0_3', SKIN), ('Player_0_4', UNDER), ('Player_0_6', SHIRT), ('Player_0_5', SKIN)):
        layer = Image.new('RGBA', (CW, CH))
        layer.alpha_composite(cell(name, 0, 0), (0, max(0, bob)), (0, max(0, -bob)))
        put(layer, colour)
    head = Image.new('RGBA', (CW, CH))
    head.alpha_composite(tint(strip('Player_0_0', 0), SKIN))
    head.alpha_composite(strip('Player_0_1', 0))
    head.alpha_composite(tint(strip('Player_0_2', 0), EYE))
    head.alpha_composite(tint(strip('Player_Hair_1', 0), HAIR))
    out.alpha_composite(head, (0, max(0, bob)), (0, max(0, -bob)))
    if front:
        arm(front)
    return out.transpose(Image.FLIP_LEFT_RIGHT) if flip else out
