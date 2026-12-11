"""The warrior: ink on smoked parchment, the art already approved for the class (the scroll, the school pictures, the
swordsman of the "Sword of Light" cutscene). Plain words."""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

import gametex as G
import stage as S
from stage import W, H, blit, text, clamp, smooth, prog

PROBE = r'C:\Projects\RagnarokFargoDLC\.claude\worktrees\warrior-style-probe-v3-971f82\art\warrior_style_probe\v3\src'
sys.path.append(PROBE)
from lib import Canvas, Xf, render_figure  # noqa: E402
import figures as F  # noqa: E402
import emblems as E  # noqa: E402
from palettes import PARCH as P  # noqa: E402

ART = G.REPO + r'\src\RagnarokClasses\Assets\Warrior' + '\\'


def asset(n):
    return Image.open(ART + n + '.png').convert('RGBA')


PAGES = [asset('Scroll/page_' + n) for n in ('sword', 'water', 'north', 'dragon')]
EDGE_T, EDGE_B = asset('Scroll/paper_edge_top'), asset('Scroll/paper_edge_bottom')
KNOB_T, KNOB_B = asset('Scroll/knob_top'), asset('Scroll/knob_bottom')
CARDS = asset('Schools/cards')
ROLL = asset('Scroll/Shortcut/roll_closed')

GOLD, CREAM, CIN = (230, 199, 126), (240, 226, 190), (240, 102, 63)
INK = (12, 8, 6)
rng = np.random.default_rng(5)
PX, PY = 50, 12


def card(school, f):
    x = (f % 29) * 112
    y = school * 224
    return CARDS.crop((x, y, x + 112, y + 112))


def feather(im, edge):
    """dither the rim of a picture away, so it reads as painted on the sheet and not as a box"""
    a = np.asarray(im).copy()
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / float(edge)
    bayer = np.tile(S.BAYER, (h // 8 + 2, w // 8 + 2))
    keep = d >= np.repeat(np.repeat(bayer, 2, 0), 2, 1)[:h, :w]
    a[..., 3] = np.where(keep, a[..., 3], 0)
    return Image.fromarray(a, 'RGBA')


def figure(parts_fn, size=(320, 180)):
    """something drawn with the approved ink renderer, cut out and put at the scroll's pixel size (x2)"""
    key = (255, 0, 255)
    cv = Canvas(size[0], size[1], key)
    parts_fn(cv)
    a = cv.img
    alpha = np.where(np.all(a == np.array(key, np.uint8), axis=2), 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([a, alpha]), 'RGBA').resize((size[0] * 2, size[1] * 2), Image.NEAREST)


def swordsman():
    return figure(lambda cv: render_figure(cv, F.warrior(F.pose_stance(), Xf(1.12, 104, 40)), P, light=(1, -1), rim2=False))


def paper(page):
    """the open sheet with its torn edges, on a table of ink"""
    img = Image.new('RGBA', (W, H), INK + (255,))
    blit(img, PAGES[page], PX, PY)
    blit(img, EDGE_T, PX - 4, PY - 8)
    blit(img, EDGE_B, PX - 4, PY + 336 - 16)
    return img


def rod(img, x):
    d = ImageDraw.Draw(img)
    tones = [(34, 20, 12), (74, 46, 24), (128, 88, 44), (176, 132, 70), (112, 76, 38), (70, 44, 22), (44, 27, 14), (24, 14, 8)]
    for i, c in enumerate(tones):
        d.rectangle((x - 8 + i * 2, 8, x - 7 + i * 2, 351), fill=c + (255,))
    for y in range(26, 340, 22):
        d.rectangle((x - 8, y, x + 7, y + 1), fill=(150, 110, 56, 255))
        d.rectangle((x - 8, y + 2, x + 7, y + 2), fill=(40, 24, 12, 255))
    blit(img, KNOB_T, x - 22, 0)
    blit(img, KNOB_B, x - 22, 342)


def unrolled(content, t):
    """the sheet between its two rods, t = 0 rolled shut, 1 wide open"""
    half = int(6 + 272 * smooth(t))
    img = Image.new('RGBA', (W, H), INK + (255,))
    blit(img, content.crop((W // 2 - half, 0, W // 2 + half, H)), W // 2 - half, 0)
    rod(img, W // 2 - half)
    rod(img, W // 2 + half)
    return img


def flecks(img, f, n=34):
    d = ImageDraw.Draw(img)
    for i in range(n):
        speed = 0.5 + (i % 5) * 0.22
        x = (i * 97 + f * speed * 2.2) % 520 + 60
        y = (i * 53 + f * speed + math.sin(f / 11.0 + i) * 7) % 300 + 30
        c = [(194, 52, 31), (180, 138, 68), (230, 199, 126)][i % 3]
        s = 2 if i % 4 else 4
        d.rectangle((int(x) // 2 * 2, int(y) // 2 * 2, int(x) // 2 * 2 + s - 1, int(y) // 2 * 2 + 1), fill=c + (255,))


def brush(img, t, y=312, x0=90, x1=360):
    """one stroke of the ground, drawn left to right"""
    def draw(cv):
        from lib import sweep
        end = x0 / 2 + (x1 - x0) / 2 * t
        pts = [(x0 / 2, y / 2 + 1), (x0 / 2 + (end - x0 / 2) * 0.5, y / 2 - 0.5), (max(end, x0 / 2 + 4), y / 2 + 0.5)]
        cv.put(cv.mask(sweep(pts, [1.0, 4.5, 0.5], 14)), P['ink'])
        cv.put(cv.mask(sweep([(p[0], p[1] - 2.5) for p in pts], [0.4, 0.8, 0.2], 14)), P['gold'])
    blit(img, figure(draw), 0, 0)


def rising(layer, t):
    """ink soaking upwards into the paper"""
    a = np.asarray(layer).copy()
    n = S.noise(W, H, 9, 3)
    level = (1 - (np.arange(H)[:, None] / H)) * 0.8 + n * 0.35
    a[..., 3] = np.where(level < t * 1.25, a[..., 3], 0)
    return Image.fromarray(a, 'RGBA')


# ------------------------------------------------------------------ the four ways in
def two_tone(img):
    a = np.asarray(img.convert('L'))
    out = np.zeros((H, W, 4), np.uint8)
    out[...] = (8, 6, 5, 255)
    out[a > 62] = (194, 52, 31, 255)
    return Image.fromarray(out, 'RGBA')


def cut_in(old, new, f):
    if f < 3:
        img = old.copy()
        d = ImageDraw.Draw(img)
        t = (f + 1) / 3.0
        a, b = (40, 330), (40 + 560 * t, 330 - 300 * t)
        d.line([a, b], fill=(194, 52, 31, 255), width=12)
        d.line([a, b], fill=(240, 226, 190, 255), width=4)
        return img
    if f < 7:
        img = two_tone(new)
        d = ImageDraw.Draw(img)
        d.line([(0, 352), (640, 8)], fill=(240, 226, 190, 255), width=10 - f)
        return img
    return new


def wave_in(old, new, f):
    t = prog(f, 0, 16)
    yy, xx = np.mgrid[0:H, 0:W]
    edge = -90 + 830 * smooth(t) + np.sin(yy / 22.0 + f / 3.0) * 26 + np.sin(yy / 7.0) * 6
    a = np.asarray(old).copy()
    n = np.asarray(new)
    a[xx < edge] = n[xx < edge]
    for width, colour in ((14, P['cin_dk']), (7, P['gold']), (3, P['gold_hi'])):
        band = (np.abs(xx - edge) < width) & (S.BAYER_FULL < 0.82) & (t < 1)
        a[band] = tuple(int(v) for v in colour) + (255,)
    return Image.fromarray(a, 'RGBA')


def split_in(old, new, f):
    """the old sheet slides away and leaves after-images of itself; the rods stay"""
    t = smooth(prog(f, 0, 14))
    if t >= 1:
        return new
    out = new.copy()
    box = (66, 0, 574, H)
    layer = Image.new('RGBA', (W, H))
    page = old.crop(box)
    shift = -560 * t ** 1.6
    for part, alpha in ((0.3, 0.25), (0.6, 0.45), (1.0, 1.0)):
        blit(layer, page, box[0] + shift * part, 0, alpha * (1 - t * 0.5))
    layer = layer.crop(box)
    blit(out, layer, box[0], 0)
    return out


def crack_layer(t):
    def draw(cv):
        r = np.random.default_rng(17)
        for k in range(9):
            ang = k / 9.0 * 6.283 + r.uniform(-0.2, 0.2)
            pts = [(160.0, 90.0)]
            for j in range(1, 2 + int(7 * t)):
                a = ang + r.uniform(-0.55, 0.55)
                pts.append((pts[-1][0] + math.cos(a) * 20, pts[-1][1] + math.sin(a) * 14))
            E.crack(cv, P, pts, seed=k, w=1.4)
    return figure(draw)


def break_in(old, new, f):
    if f < 12:
        img = old.copy()
        blit(img, crack_layer((f + 1) / 12.0), 0, 0)
        return img
    img = new.copy()
    if f < 20:
        S.wash(img, (240, 102, 63), 0.85 * (1 - (f - 12) / 8))
        out = Image.new('RGBA', (W, H), INK + (255,))
        out.paste(img, (int(rng.integers(-7, 8)), int(rng.integers(-5, 6))))
        return out
    return img


SCHOOLS = [
    ('Меч', ['Один быстрый', 'и очень сильный удар.'], cut_in),
    ('Вода', ['Отбиваешь удар', 'и отвечаешь.'], wave_in),
    ('Север', ['Приманки, уклонения,', 'удары сбоку.'], split_in),
    ('Дракон', ['Копишь чужие удары', 'и возвращаешь разом.'], break_in),
]


def school_frame(s, f):
    img = paper(s)
    pic = feather(card(s, f).resize((224, 224), Image.NEAREST), 14)
    blit(img, pic, 86, 68)
    name, lines, _ = SCHOOLS[s]
    colour = CIN if s == 3 else GOLD
    text(img, name, 348, 112, colour, scale=2.1, chars=(f - 6) * 0.8)
    d = ImageDraw.Draw(img)
    d.rectangle((350, 176, 350 + int(168 * smooth(prog(f, 12, 28))), 179), fill=(194, 52, 31, 255))
    for i, line in enumerate(lines):
        text(img, line, 348, 190 + i * 26, CREAM, chars=(f - 16 - i * 14) * 1.3)
    flecks(img, f + s * 40, 18)
    blit(img, unrolled_rods(), 0, 0)
    return img


def unrolled_rods():
    img = Image.new('RGBA', (W, H))
    rod(img, W // 2 - 278)
    rod(img, W // 2 + 278)
    return img


# ------------------------------------------------------------------ the four together
CARD_X = [66 + i * 132 for i in range(4)]
CARD_Y = 112


def seal_stamp():
    def draw(cv):
        E.seal(cv, P, 24, 24, 19)
    return figure(draw, (48, 48))


def four_frame(f):
    img = paper(0)
    d = ImageDraw.Draw(img)
    for i, x in enumerate(CARD_X):
        t = prog(f, i * 7, i * 7 + 10)
        if t <= 0:
            continue
        y = CARD_Y - int((1 - smooth(t)) * 30)
        d.rectangle((x - 3, y - 3, x + 114, y + 114), fill=(12, 8, 6, 255))
        d.rectangle((x - 1, y - 1, x + 112, y + 112), outline=(150, 112, 52, 255))
        blit(img, card(i, f + i * 7), x, y)
        text(img, SCHOOLS[i][0], x + 56, y + 124, CIN if i == 3 else GOLD, scale=1.15, center=True)
    text(img, 'Школу выбираешь в свитке, когда захочешь.', W / 2, 40, GOLD, center=True, chars=(f - 28) * 1.5)
    text(img, 'Выбор один на всю игру.', W / 2, 72, CREAM, center=True, chars=(f - 58) * 1.5)
    blit(img, unrolled_rods(), 0, 0)
    return img


def stamp_frame(man, f):
    img = paper(0)
    blit(img, rising(man, 1.0), 0, 0)
    brush(img, 1.0)
    flecks(img, f)
    text(img, 'Воин', 428, 100, GOLD, scale=2.4, center=True)
    text(img, 'Свиток открывается на K.', 428, 180, CREAM, center=True, chars=(f - 20) * 1.3)
    t = prog(f, 4, 10)
    if t > 0:
        blit(img, seal_stamp(), 428 - 48, 226 - (1 - t * t) * 190)
    if f >= 10:
        r = np.random.default_rng(2)
        d = ImageDraw.Draw(img)
        for _ in range(44):
            a, dist = r.uniform(0, 6.283), r.uniform(44, 44 + min(40, (f - 9) * 12))
            x0, y0 = 428 + math.cos(a) * dist, 274 + math.sin(a) * dist * 0.8
            s = int(r.integers(1, 3)) * 2
            d.rectangle((x0, y0, x0 + s - 1, y0 + s - 1), fill=(194, 52, 31, 255))
    blit(img, unrolled_rods(), 0, 0)
    return img


def scene(menu_last):
    man = swordsman()
    # ink takes the screen, spreading from the button
    n = S.noise(W, H, 22, 8) * 90 + S.noise(W, H, 6, 9) * 22
    yy, xx = np.mgrid[0:H, 0:W]
    dist = np.sqrt((xx - 512) ** 2 + (yy - 243) ** 2) + n
    base = np.asarray(menu_last)
    for f in range(24):
        r = 40 + 800 * smooth(prog(f, 0, 22)) ** 1.5
        a = base.copy()
        a[dist < r] = INK + (255,)
        a[(dist >= r) & (dist < r + 9) & (S.BAYER_FULL < 0.55)] = (46, 30, 18, 255)
        yield Image.fromarray(a, 'RGBA')
    for f in range(8):
        yield Image.new('RGBA', (W, H), INK + (255,))

    # the scroll opens
    sheet = paper(0)
    for f in range(30):
        yield unrolled(sheet, prog(f, 0, 28))

    # the swordsman soaks into it
    for f in range(66):
        img = paper(0)
        brush(img, smooth(prog(f, 0, 16)))
        blit(img, rising(man, prog(f, 8, 36)), 0, 0)
        flecks(img, f)
        text(img, 'Воин', 428, 124, GOLD, scale=2.4, center=True, chars=(f - 28) * 0.4)
        text(img, 'Четыре школы меча.', 428, 204, CREAM, center=True, chars=(f - 40) * 1.2)
        blit(img, unrolled_rods(), 0, 0)
        yield img
        last = img

    for s in range(4):
        for f in range(66):
            new = school_frame(s, f)
            img = SCHOOLS[s][2](last, new, f)
            yield img
        last = img

    # the four side by side
    for f in range(110):
        img = four_frame(f)
        if f < 10:
            img = S.dither_mix(last, img, f / 10.0)
        yield img
    shown = four_frame(110)

    # sealed: where to go next
    for f in range(66):
        img = stamp_frame(man, f)
        if f < 8:
            img = S.dither_mix(shown, img, f / 8.0)
        if 10 <= f < 18:
            out = Image.new('RGBA', (W, H), INK + (255,))
            amp = max(1, 7 - (f - 10))
            out.paste(img, (int(rng.integers(-amp, amp + 1)), int(rng.integers(-amp, amp + 1))))
            img = out
        yield img
        last = img
    for f in range(22):
        yield unrolled(last, 1 - prog(f, 0, 18))
    big = ROLL.resize((96, 80), Image.NEAREST)
    for f in range(40):
        img = S.world(False).copy()
        S.ground(img, False)
        blit(img, S.hero.frame().resize((80, 112), Image.NEAREST), 300, S.GROUND - 110)
        t = smooth(prog(f, 0, 20))
        x = 272 + (8 - 272) * t
        y = 140 + (252 - 140) * t - math.sin(t * math.pi) * 60
        blit(img, big, x, y)
        if f > 22:
            text(img, 'Свиток здесь (K)', 14, 224, CREAM, chars=(f - 22) * 1.3)
        if f < 6:
            img = S.dither_mix(Image.new('RGBA', (W, H), INK + (255,)), img, f / 6.0)
        S.wash(img, (0, 0, 0), prog(f, 34, 39))
        yield img
