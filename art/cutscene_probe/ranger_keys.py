"""python ranger_keys.py

Six key frames of the reworked in-world arrival of the ranger, out/ranger_keys.png (sheet) and out/ranger_key_N.png.
The world behind is a stand-in: in the game it is the player's own world.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
import gametex as G  # noqa: E402
import hero  # noqa: E402
import ranger as R  # noqa: E402
import stage as S  # noqa: E402
from stage import GROUND, H, W, blit, text  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
PARTS = G.REPO + r'\src\RagnarokClasses\Ranger\Parts' + '\\'
CYAN, CYAN_HI = R.CYAN, R.CYAN_HI
BAR = 32


def layer():
    return Image.new('RGBA', (W, H))


def sky():
    img = S.world(True).copy()
    S.ground(img, True)
    return img


# ------------------------------------------------------------------ the player, with the game's own arm turned at the shoulder
def arm_image(cell=(7, 0)):
    out = Image.new('RGBA', (hero.CW, hero.CH))
    for name, colour in (('Player_0_7', hero.SKIN), ('Player_0_8', hero.UNDER), ('Player_0_13', hero.SHIRT), ('Player_0_9', hero.SKIN)):
        out.alpha_composite(hero.tint(hero.cell(name, *cell), colour))
    return out


def player_flat(img, x, lift):
    """thrown onto the back, head to the right, face up"""
    body = hero.frame(legs=5, front=(3, 0)).transpose(Image.FLIP_LEFT_RIGHT).transpose(Image.ROTATE_270)
    bb = body.getbbox()
    blit(img, body, x - body.width // 2, GROUND - bb[3] - lift)


def player(img, x, legs=0, arm=None, turn=None, flip=False, lift=0):
    """arm: a composite cell as it is; turn: the hanging arm swung forward by that many degrees. Returns the hand."""
    body = hero.frame(legs=legs, front=arm if turn is None else None).copy()
    hand = (13.0, 40.0)
    if turn is not None:
        body.alpha_composite(arm_image().rotate(turn, center=(14, 29), resample=Image.NEAREST))
        a = math.radians(turn)
        hand = (14 + 11 * math.sin(a), 29 + 11 * math.cos(a))
    if flip:
        body = body.transpose(Image.FLIP_LEFT_RIGHT)
        hand = (39 - hand[0], hand[1])
    left, top = x - 20, GROUND - 53 - lift
    blit(img, body, left, top)
    return left + hand[0], top + hand[1]


# ------------------------------------------------------------------ small drawn things
def glow(img, x, y, r, colour, a):
    """a dithered halo, no soft gradients"""
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - x, yy - y) / r
    k = np.clip(1 - d, 0, 1) * a
    m = k > S.BAYER_FULL
    arr = np.asarray(img).astype(np.int16).copy()
    arr[..., :3][m] += (np.array(colour, np.int16) * 0.45).astype(np.int16)
    img.paste(Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGBA'))


def puffs(img, spots, colour=(104, 96, 112)):
    """smoke: lumpy clusters of small discs, thinned by an ordered pattern instead of soft alpha"""
    yy, xx = np.mgrid[0:H, 0:W]
    arr = np.asarray(img).copy()
    rng = np.random.default_rng(int(sum(x + y for x, y, _, _ in spots)))
    for x, y, r, a in spots:
        for _ in range(7):
            cx, cy = x + rng.normal(0, r * 0.55), y + rng.normal(0, r * 0.4)
            rr = r * rng.uniform(0.45, 0.8)
            d = np.hypot(xx - cx, yy - cy)
            body = (d <= rr) & (a / 200.0 > S.BAYER_FULL)
            lit = body & (np.hypot(xx - cx + rr * 0.35, yy - cy + rr * 0.45) > rr * 0.95)
            arr[body] = colour + (255,)
            arr[body & (np.hypot(xx - cx + rr * 0.3, yy - cy + rr * 0.35) < rr * 0.55)] = tuple(min(255, v + 26) for v in colour) + (255,)
            arr[lit] = tuple(max(0, v - 26) for v in colour) + (255,)
    img.paste(Image.fromarray(arr, 'RGBA'))


def chips(img, seed, n, x0, x1, y0, y1, colours, size=(2, 4)):
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    for _ in range(n):
        x, y, s = int(rng.uniform(x0, x1)), int(rng.uniform(y0, y1)), int(rng.integers(*size))
        d.rectangle((x, y, x + s - 1, y + s - 1), fill=colours[int(rng.integers(0, len(colours)))] + (255,))


DIRT = [(92, 66, 62), (70, 48, 52), (112, 82, 68), (54, 92, 70)]
FIRE = [(255, 214, 96), (255, 148, 44), (255, 244, 206)]


def furrow(img, x0, x1):
    """the trench the capsule ploughs: shallow where it first touches, deeper towards where it stops, torn soil along the lips.
    It ends under the capsule's own heap of soil, so it has no visible far end."""
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(5)
    depth = 2.0
    for x in range(x0, x1, 2):
        k = (x - x0) / (x1 - x0)
        depth = max(1.0, min(3 + 13 * k, depth + rng.integers(-1, 2) * 1.6 + 0.3))
        b = GROUND + int(depth * min(1.0, 0.2 + (x1 - x) / 34.0))
        d.rectangle((x, GROUND, x + 1, b), fill=(38, 27, 36, 255))
        d.rectangle((x, GROUND, x + 1, GROUND + int(depth * 0.35)), fill=(24, 17, 27, 255))
        d.rectangle((x, b, x + 1, b + 1), fill=(104, 70, 62, 255))
        d.point((x + int(rng.integers(0, 2)), b + 2), fill=(62, 42, 48, 255))
        if rng.random() < 0.13:
            d.rectangle((x, b - 2, x + 1, b - 1), fill=FIRE[int(rng.integers(0, 2))] + (255,))
        h = int(rng.integers(0, 2 + int(4 * k)))
        if h:
            d.rectangle((x, GROUND - h, x + 1, GROUND - 1), fill=DIRT[int(rng.integers(0, 3))] + (255,))
            d.point((x, GROUND - h), fill=(140, 106, 92, 255))
    chips(img, 6, 30, x0 - 26, x1 - 30, GROUND - 12, GROUND - 1, DIRT)


def lying_capsule(img, x, opened):
    pod = R.pod_frame(0).transpose(Image.FLIP_LEFT_RIGHT)
    blit(img, pod, x - 48, GROUND + 3 - 72)
    if opened:                       # the lid is gone: a dark round hole, the light of the bay inside
        d = ImageDraw.Draw(img)
        d.ellipse((x - 14, GROUND - 30, x + 6, GROUND - 10), fill=(12, 18, 36, 255), outline=(30, 34, 52, 255), width=2)
        d.arc((x - 11, GROUND - 27, x + 3, GROUND - 13), 20, 160, fill=CYAN + (255,), width=2)
        glow(img, x - 4, GROUND - 20, 30, CYAN, 0.55)


def drone(img, frame, cx, cy):
    blit(img, R.drone_frame(frame), cx - 24, cy - 24)


def drone_box(frame):
    return R.drone_frame(frame).getbbox()


def part(name):
    im = Image.open(PARTS + name + '.png').convert('RGBA')
    return im


def fall_capsule(img, cx, cy, tilt):
    cell = R.FALL.crop((tilt * 176, 0, tilt * 176 + 176, 176)).transpose(Image.FLIP_LEFT_RIGHT)
    blit(img, cell, cx - 88, cy - 88)


def streaks(img, seed, n, x0, x1, y0, y1, colour, a, length=(14, 40), slope=0.28):
    l = layer()
    d = ImageDraw.Draw(l)
    rng = np.random.default_rng(seed)
    for _ in range(n):
        x, y, ln = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(*length)
        d.line([(x, y), (x + ln, y + ln * slope)], fill=colour + (a,), width=1)
    img.alpha_composite(l)


# ------------------------------------------------------------------ the six frames
def key_signal():
    img = sky()
    d = ImageDraw.Draw(img)
    for i in range(90):              # the trail of something burning, far off
        x, y = 96 + i * 1.0, 104 + i * 0.36
        c = (255, 244, 206) if i > 80 else (255, 170, 70) if i > 50 else (150, 90, 80)
        d.rectangle((x, y, x + (2 if i > 70 else 1), y + (2 if i > 70 else 1)), fill=c + (255,))
    glow(img, 187, 137, 30, (255, 190, 110), 0.8)
    player(img, 318, arm=(4, 0), flip=True)        # turns round, shades the eyes
    return img


def key_overhead():
    img = sky()
    streaks(img, 2, 70, 40, 330, 120, 250, (200, 230, 255), 110)
    rng = np.random.default_rng(12)
    puffs(img, [(236 - i * 22 + rng.integers(-4, 5), 180 - i * 7 + rng.integers(-5, 6), 5 + i * 1.1, 190 - i * 17) for i in range(9)], (112, 98, 118))
    chips(img, 3, 90, 60, 240, 130, 220, FIRE)
    fall_capsule(img, 344, 196, 5)
    glow(img, 396, 214, 46, CYAN, 0.6)
    chips(img, 4, 56, 262, 372, GROUND - 40, GROUND - 2, DIRT[:2] + [(70, 130, 78)], (2, 4))
    streaks(img, 7, 22, 205, 282, GROUND - 26, GROUND - 3, (120, 180, 130), 220, (10, 22), 0.05)
    player_flat(img, 312, 3)
    return img


def key_furrow():
    img = sky()
    furrow(img, 176, 436)
    lying_capsule(img, 472, False)
    puffs(img, [(486, 236, 9, 150), (496, 214, 13, 110), (502, 188, 17, 70)])
    chips(img, 14, 9, 370, 430, GROUND - 30, GROUND - 6, FIRE, (1, 3))
    glow(img, 436, GROUND - 6, 40, (255, 140, 50), 0.6)
    player(img, 254, legs=9, arm=(6, 0))            # already walking along the trench
    return img


def key_grounded():
    img = sky()
    furrow(img, 236, 452)
    lid = Image.open(R.ART + 'PodHatch.png').convert('RGBA')
    bb = lid.getbbox()
    blit(img, lid.crop((0, 0, lid.width, bb[3] - 9)), 394, GROUND - (bb[3] - 9) + 2)    # landed on its edge, half in the soil
    chips(img, 8, 16, 392, 426, GROUND - 3, GROUND + 3, DIRT)
    lying_capsule(img, 476, True)
    bb = drone_box(9)
    drone(img, 9, 372, GROUND - bb[3] + 24 + 1)      # belly on the ground, sparking
    glow(img, 372, GROUND - 14, 22, (255, 170, 70), 0.7)
    chips(img, 9, 16, 352, 394, GROUND - 36, GROUND - 16, FIRE, (1, 3))
    puffs(img, [(382, GROUND - 34, 5, 130), (388, GROUND - 48, 7, 80)])
    player(img, 342, legs=12, turn=55)               # steps up, reaching for it
    return img


def key_catch():
    img = sky()
    furrow(img, 214, 428)
    lying_capsule(img, 452, True)
    hx, hy = player(img, 306, turn=78)
    dx, dy = hx + 21, hy + 6                         # the wing rests on the hand, the tail hangs under it
    l = layer()
    d = ImageDraw.Draw(l)
    for y in range(GROUND - 26, GROUND - 6, 4):
        d.line([(dx - 2, dy - 4), (312, y)], fill=CYAN + (70,), width=1)
    d.line([(296, GROUND - 14), (316, GROUND - 14)], fill=CYAN_HI + (190,), width=1)
    img.alpha_composite(l)
    drone(img, 12, dx, dy)
    glow(img, dx, dy - 4, 24, CYAN, 0.5)
    chips(img, 11, 8, dx - 20, dx + 22, dy - 22, dy - 8, [CYAN_HI], (1, 3))
    return img


def key_choice():
    img = sky()
    lying_capsule(img, 520, True)
    hx, hy = player(img, 262, turn=82)
    blit(img, G.load('Item_98'), hx - 14, hy - 11)
    eye = (330, 210)
    spots = [(150, 148, 0, 'Порох'), (320, 108, 1, 'Экзо'), (484, 148, 2, 'Конструктор')]
    for x, y, i, name in spots:
        on = i == 2
        l = layer()
        d = ImageDraw.Draw(l)
        d.polygon([eye, (x - 40, y + 34), (x + 40, y + 34)], fill=CYAN + (56 if on else 26,))
        for k in range(y + 36, eye[1] + 1, 5):
            d.line([(0, k), (W, k)], fill=(0, 0, 0, 0))
        img.alpha_composite(l)
        pic = R.module_picture(i, 7)
        blit(img, pic, x - pic.width / 2, y + 30 - pic.height, 1.0 if on else 0.55)
        if on:
            R.brackets(img, (x - 66, y - 60, x + 66, y + 32), CYAN_HI, thick=2, arm=10)
        text(img, name, x, y + 38, CYAN_HI if on else (130, 170, 190), center=True)
    drone(img, 14, eye[0], eye[1])
    glow(img, eye[0], eye[1], 28, CYAN, 0.6)
    # the picked module is shown on the gun in hand: two constructor parts already sit on it, the third flies in
    d = ImageDraw.Draw(img)
    for name, x, y, fly in (('Collimator', hx + 14, hy - 12, False), ('Bipod', hx + 26, hy + 9, False), ('Extender', hx + 70, hy - 20, True)):
        p = part(name)
        if fly:
            for k in range(3):
                d.line([(x - 14 - k * 2, y + 3 + k * 2), (x - 28 - k * 3, y + 8 + k * 3)], fill=CYAN + (255,), width=1)
        blit(img, p, x - p.width / 2, y - p.height / 2)
        glow(img, x, y, 14, CYAN, 0.3)
    return img


def bars(img):
    d = ImageDraw.Draw(img)
    for y in (0, H - BAR):
        d.rectangle((0, y, W, y + BAR - 1), fill=(0, 0, 0, 255))
    for y in (BAR, H - BAR - 4):
        for x in range(0, W, 26):
            d.rectangle((x + 2, y, x + 23, y + 3), fill=(38, 120, 150, 255))
            d.line([(x + 2, y + 1), (x + 23, y + 1)], fill=CYAN + (255,))
    return img


def zoomed(img, cx, cy, width):
    """the camera closes in: a crop of the world blown up, the bars laid over it afterwards"""
    h = width * 9 // 16
    x, y = int(min(max(0, cx - width // 2), W - width)), int(min(max(0, cy - h // 2), H - h))
    return img.crop((x, y, x + width, y + h)).resize((1280, 720), Image.NEAREST)


FRAMES = [
    (key_signal, (258, 208, 440), '1. Чёрные полосы. Игрок оборачивается: в небе что-то горит'),
    (key_overhead, (320, 228, 400), '2. Капсула проходит над самой головой, игрока сбивает с ног'),
    (key_furrow, (350, 250, 420), '3. Капсула пропахала борозду, игрок идёт вдоль неё'),
    (key_grounded, (386, 258, 256), '4. Крышку вышибло. Дрон не может взлететь и падает'),
    (key_catch, (350, 262, 256), '5. Игрок подставляет руку: дрон садится и сканирует'),
    (key_choice, None, '6. Дрон показывает модули; выбранный виден на оружии'),
]


def bars_hd(img):
    b = bars(Image.new('RGBA', (W, H))).resize((1280, 720), Image.NEAREST)
    img.alpha_composite(b)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    shots = []
    for i, (make, cam, caption) in enumerate(FRAMES, 1):
        img = make()
        big = img.resize((1280, 720), Image.NEAREST) if cam is None else zoomed(img, *cam)
        bars_hd(big).convert('RGB').save(os.path.join(OUT, 'ranger_key_%d.png' % i))
        shots.append((big.convert('RGB'), caption))
    face = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 26)
    sheet = Image.new('RGB', (1280 * 2 + 12, (720 + 44) * 3), (18, 18, 22))
    d = ImageDraw.Draw(sheet)
    for i, (big, caption) in enumerate(shots):
        x, y = i % 2 * 1292, i // 2 * 764
        sheet.paste(big, (x, y))
        d.text((x + 10, y + 724), caption, font=face, fill=(235, 235, 240))
    sheet.resize((1612, 1432), Image.LANCZOS).save(os.path.join(OUT, 'ranger_keys.png'))
    print('ok')


if __name__ == '__main__':
    main()
