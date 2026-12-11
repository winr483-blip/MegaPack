"""Shared helpers of the cutscene mock-ups and the neutral class menu. Frames are 640 x 360 (shown at x2), 24 fps."""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

import gametex as G
import hero

W, H, FPS = 640, 360, 24
GROUND = 292
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0
BAYER_FULL = np.tile(BAYER, (H // 4, W // 4))
FONT = G.TerrariaFont()


# ------------------------------------------------------------------ small things
def clamp(t, a=0.0, b=1.0):
    return max(a, min(b, t))


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def prog(f, start, end):
    return clamp((f - start) / max(1, end - start))


def blit(dst, src, x, y, alpha=1.0):
    x, y = int(round(x)), int(round(y))
    if alpha <= 0 or x >= dst.width or y >= dst.height or x + src.width <= 0 or y + src.height <= 0:
        return
    if alpha < 1:
        a = np.asarray(src).copy()
        a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
        src = Image.fromarray(a, 'RGBA')
    dst.alpha_composite(src, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))


def solid(colour, alpha=1.0, size=(W, H)):
    return Image.new('RGBA', size, tuple(colour) + (int(255 * clamp(alpha)),))


def wash(img, colour, alpha):
    if alpha > 0:
        img.alpha_composite(solid(colour, alpha))


def dither_mix(a, b, t):
    """b over a, pixel by pixel in an ordered pattern (no soft crossfades in pixel art)"""
    m = BAYER_FULL < clamp(t)
    out = np.asarray(a).copy()
    out[m] = np.asarray(b)[m]
    return Image.fromarray(out, 'RGBA')


def noise(w, h, cell, seed):
    rng = np.random.default_rng(seed)
    g = rng.random((h // cell + 3, w // cell + 3)).astype(np.float32)
    im = Image.fromarray(g).resize(((w // cell + 3) * cell, (h // cell + 3) * cell), Image.BICUBIC)
    return np.asarray(im)[:h, :w]


# ------------------------------------------------------------------ text, in the game's font
@lru_cache(maxsize=2048)
def text_tile(s, colour, scale=1.0):
    w, h = int(FONT.width(s, scale)) + 40, int(FONT.line * scale) + 18
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    FONT.draw(im, s, 6, 6, colour, scale=scale, spread=2)
    a = np.asarray(im).astype(np.float32)
    al = a[..., 3:4]
    a[..., :3] = np.where(al > 0, a[..., :3] * 255.0 / np.maximum(al, 1), 0)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')


@lru_cache(maxsize=512)
def small_tile(s, colour, scale):
    """smaller than the font's own size: shrink the finished line by area, so no thin stroke drops out"""
    big = text_tile(s, colour, 1.0)
    return big.resize((max(1, round(big.width * scale)), max(1, round(big.height * scale))), Image.BOX)


def text(img, s, x, y, colour=(255, 255, 255), scale=1.0, center=False, alpha=1.0, chars=None):
    """chars: how many letters are already typed (the line keeps its final place while it types)"""
    if center:
        x -= FONT.width(s, scale) / 2
    if chars is not None:
        s = s[:max(0, int(chars))]
    if s:
        if scale < 1:
            blit(img, small_tile(s, tuple(colour), scale), x - 6 * scale, y - 6 * scale, alpha)
        else:
            blit(img, text_tile(s, tuple(colour), scale), x - 6, y - 6, alpha)


# ------------------------------------------------------------------ the game's own art
def panel(w, h, colour=(63, 82, 151), alpha=0.86):
    """the game's own UI panel (nine slices of 12 px corners)"""
    def nine(tex, tint):
        out = Image.new('RGBA', (w, h))
        cuts = [(0, 12), (12, 16), (16, 28)]
        xs, ys = [(0, 12), (12, w - 12), (w - 12, w)], [(0, 12), (12, h - 12), (h - 12, h)]
        for i, (sx0, sx1) in enumerate(cuts):
            for j, (sy0, sy1) in enumerate(cuts):
                part = tex.crop((sx0, sy0, sx1, sy1)).resize((xs[i][1] - xs[i][0], ys[j][1] - ys[j][0]), Image.NEAREST)
                out.alpha_composite(part, (xs[i][0], ys[j][0]))
        return hero.tint(out, tint)

    back = nine(G.load('UI/PanelBackground'), colour)
    a = np.asarray(back).copy()
    a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
    back = Image.fromarray(a, 'RGBA')
    back.alpha_composite(nine(G.load('UI/PanelBorder'), (0, 0, 0)))
    return back


def cursor(img, x, y):
    d = ImageDraw.Draw(img)
    pts = [(x, y), (x, y + 17), (x + 5, y + 13), (x + 8, y + 20), (x + 12, y + 18), (x + 9, y + 12), (x + 15, y + 11)]
    d.polygon(pts, fill=(255, 112, 150, 255), outline=(30, 10, 20, 255))
    d.line([(x + 2, y + 4), (x + 2, y + 12)], fill=(255, 196, 214, 255))


@lru_cache(maxsize=1)
def ground_strip():
    grass, dirt = G.load('Tiles_2'), G.load('Tiles_0')
    out = Image.new('RGBA', (W + 64, H - GROUND + 16))
    rng = np.random.default_rng(4)
    for i in range((W + 64) // 16):
        v = int(rng.integers(1, 4))
        out.alpha_composite(grass.crop((18 * v, 0, 18 * v + 16, 16)), (i * 16, 0))
        for j in range(1, (H - GROUND) // 16 + 1):
            v = int(rng.integers(1, 4))
            out.alpha_composite(dirt.crop((18 * v, 18, 18 * v + 16, 34)), (i * 16, j * 16))
    return out


# ------------------------------------------------------------------ the sky the menu and the ranger share
def gradient(stops):
    ys = np.linspace(0, 1, H)
    cols = np.stack([np.interp(ys, [s for s, _ in stops], [c[k] for _, c in stops]) for k in range(3)], -1)
    # quantised in steps with ordered dithering between them
    step = 7.0
    v = cols[:, None, :] / step + (BAYER_FULL[..., None] - 0.5)
    rgb = (np.round(v) * step).clip(0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, np.full((H, W), 255, np.uint8)]), 'RGBA')


def hills(seed, base, amp, colour, top_light):
    prof = noise(W + 80, 1, 46, seed)[0] * amp + noise(W + 80, 1, 11, seed + 1)[0] * amp * 0.18
    yy = np.arange(H)[:, None]
    top = (base - prof).astype(int)[None, :]
    a = np.zeros((H, W + 80, 4), np.uint8)
    a[yy >= top] = colour + (255,)
    a[(yy >= top) & (yy < top + 2)] = top_light + (255,)
    grain = noise(W + 80, H, 3, seed + 2) > 0.66
    a[(yy >= top + 3) & grain] = tuple(max(0, c - 8) for c in colour) + (255,)
    return Image.fromarray(a, 'RGBA')


@lru_cache(maxsize=2)
def world(night):
    if night:
        sky = gradient([(0, (8, 10, 30)), (0.55, (20, 32, 70)), (0.8, (46, 76, 112)), (1, (60, 96, 120))])
        d = ImageDraw.Draw(sky)
        rng = np.random.default_rng(9)
        for _ in range(150):
            x, y = int(rng.integers(0, W)), int(rng.integers(0, 220))
            c = int(rng.integers(120, 235))
            d.point((x, y), fill=(c, c, min(255, c + 20), 255))
            if rng.random() < 0.08:
                d.point([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], fill=(c // 2, c // 2, c // 2 + 40, 255))
        blit(sky, hills(21, 262, 74, (22, 34, 62), (48, 70, 104)), -20, 0)
        blit(sky, hills(33, 292, 46, (14, 22, 40), (34, 52, 74)), -40, 0)
    else:
        sky = gradient([(0, (84, 122, 190)), (0.55, (132, 170, 214)), (0.82, (206, 206, 202)), (1, (220, 208, 190))])
        blit(sky, hills(21, 262, 74, (104, 130, 164), (150, 172, 196)), -20, 0)
        blit(sky, hills(33, 292, 46, (74, 108, 108), (112, 146, 128)), -40, 0)
    return sky


def ground(img, night, dx=0, dy=0):
    g = ground_strip()
    if night:
        g = hero.tint(g, (104, 118, 170))
    blit(img, g, -32 + dx, GROUND + dy)


# ------------------------------------------------------------------ the neutral class menu
CLASSES = [
    ('Воин', 273, ['Ближний бой.', 'Четыре школы меча на выбор.']),
    ('Стрелок', 98, ['Дальний бой.', 'Дрон-помощник и три прошивки.']),
    ('Маг', 165, ['Магия.', 'Три разных покровителя.']),
    ('Призыватель', 1309, ['Миньоны и хлысты.', 'Своих механик пока нет.']),
    ('Разбойник', 279, ['Метательное оружие.', 'Скрытность и радиопейджер.']),
    ('Целитель', 29, ['Полевой врач.', 'Зелья лечения не пьёт.']),
    ('Бард', 508, ['Инструменты и баффы команде.', 'Своих механик пока нет.']),
]
SLOT_X = [48 + i * 82 for i in range(7)]
SLOT_Y = 288
HERO_X, HERO_Y = 150, 150
BUTTON = (452, 226, 120, 34)


def slot_center(i):
    return SLOT_X[i] + 26, SLOT_Y + 26


def held(img, n, x, y):
    """the weapon in the hero's hand, upright pixels, never rotated"""
    im = G.load('Item_%d' % n)
    blit(img, im.resize((im.width * 2, im.height * 2), Image.NEAREST), x - 6, y - im.height)


def menu_frame(sel, mouse, pressed=False, appear=1.0, show_ui=True):
    img = world(False).copy()
    ground(img, False)
    # the hero, twice as large, standing on a small rise of its own
    man = hero.frame().resize((80, 112), Image.NEAREST)
    feet = GROUND + 2
    blit(img, man, HERO_X - 40, feet - 112)
    if sel is not None:
        name, icon, lines = CLASSES[sel]
        held(img, icon, HERO_X + 4, feet - 22)
    if not show_ui:
        return img
    ui = Image.new('RGBA', (W, H))
    text(ui, 'Выбери класс', W / 2, 22, scale=1.5, center=True)
    if sel is not None:
        name, icon, lines = CLASSES[sel]
        blit(ui, panel(316, 198), 296, 74)
        text(ui, name, 316, 86, (255, 236, 120), scale=1.4)
        for i, s in enumerate(lines):
            text(ui, s, 316, 128 + i * 24)
        text(ui, 'Выбор навсегда.', 316, 184, (255, 150, 130))
        text(ui, 'Чужое оружие слабее на 50%.', 316, 204, (214, 214, 232))
        bx, by, bw, bh = BUTTON
        hover = bx <= mouse[0] <= bx + bw and by <= mouse[1] <= by + bh
        blit(ui, panel(bw, bh, (110, 140, 220) if hover else (73, 94, 171), 1.0), bx, by + (2 if pressed else 0))
        text(ui, 'Выбрать', bx + bw / 2, by + 7 + (2 if pressed else 0), (255, 236, 120) if hover else (255, 255, 255), center=True)
    for i, (name, icon, _) in enumerate(CLASSES):
        slot = G.load('Inventory_Back14' if i == sel else 'Inventory_Back')
        up = -4 if i == sel else 0
        blit(ui, slot, SLOT_X[i], SLOT_Y + up)
        im = G.load('Item_%d' % icon)
        blit(ui, im, SLOT_X[i] + 26 - im.width / 2, SLOT_Y + 26 + up - im.height / 2)
        text(ui, name, SLOT_X[i] + 26, SLOT_Y + 56, (255, 236, 120) if i == sel else (255, 255, 255), scale=0.8, center=True)
    cursor(ui, *mouse)
    blit(img, ui, 0, 0, appear)
    return img


def path_at(keys, f):
    """mouse positions: [(frame, (x, y)), ...]"""
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, a), (f1, b) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            t = smooth(prog(f, f0, f1))
            return int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t)
    return keys[-1][1]


def menu(pick):
    """the menu up to the click on `pick` (0 warrior, 1 ranger); yields frames"""
    other = 1 - pick
    bx, by, bw, bh = BUTTON
    keys = [(0, (330, 330)), (10, (330, 330)), (28, slot_center(other)), (46, slot_center(other)),
            (60, slot_center(pick)), (78, slot_center(pick)), (94, (bx + 66, by + 14)), (110, (bx + 66, by + 14))]
    for f in range(106):
        mouse = path_at(keys, f)
        sel = None if f < 24 else (other if f < 56 else pick)
        img = menu_frame(sel, mouse, pressed=100 <= f < 104, appear=smooth(prog(f, 0, 12)))
        yield img
