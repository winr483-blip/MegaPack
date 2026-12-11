"""The ranger: the capsule comes down, the drone inside it picks you. Hologram light, no frames, plain words.

World coordinates are 640 x 360. A "close" shot is a 320 x 180 piece of the world at x2; text and holograms are drawn
after the camera, so they stay sharp.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

import gametex as G
import hero
import stage as S
from stage import W, H, GROUND, blit, text, clamp, smooth, prog

ART = G.REPO + r'\src\RagnarokClasses\Classes\Arrival' + '\\'
POD = Image.open(ART + 'Pod.png').convert('RGBA')
FALL = Image.open(ART + 'PodFall.png').convert('RGBA')
HATCH = Image.open(ART + 'PodHatch.png').convert('RGBA')
DRONE = Image.open(ART + 'Drone.png').convert('RGBA')

CYAN, CYAN_HI, ORANGE = (90, 214, 255), (206, 246, 255), (255, 150, 60)
POD_X = 420
HERO_START, HERO_STOP = 205, 352
HATCH_AT = (396, GROUND - 22)
rng = np.random.default_rng(11)
parts = []


def pod_frame(i):
    return POD.crop((i * 96, 0, i * 96 + 96, 80))


def drone_frame(i, k=2):
    im = DRONE.crop((i * 24, 0, i * 24 + 24, 24))
    return im.resize((24 * k, 24 * k), Image.NEAREST)


# ------------------------------------------------------------------ particles
def spawn(kind, x, y, vx, vy, life, colour, size=2):
    parts.append(dict(k=kind, x=x, y=y, vx=vx, vy=vy, t=0, life=life, c=colour, s=size))


def step_particles():
    for p in parts:
        p['t'] += 1
        p['x'] += p['vx']
        p['y'] += p['vy']
        if p['k'] == 'chunk':
            p['vy'] += 0.34
            if p['y'] > GROUND + 1 and p['vy'] > 0:
                p['y'], p['vx'], p['vy'] = GROUND + 1, p['vx'] * 0.4, 0
        elif p['k'] == 'smoke':
            p['vx'] *= 0.94
            p['vy'] = p['vy'] * 0.94 - 0.03
        elif p['k'] == 'ember':
            p['vy'] += 0.04
    parts[:] = [p for p in parts if p['t'] < p['life']]


def draw_particles(img):
    layer = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(layer)
    for p in parts:
        t = p['t'] / p['life']
        x, y = int(p['x']), int(p['y'])
        if p['k'] == 'smoke':
            r = int(p['s'] * (0.6 + 1.4 * t))
            a = int(200 * (1 - t))
            c = p['c']
            d.ellipse((x - r, y - r, x + r, y + r), fill=c + (a,))
            d.arc((x - r, y - r, x + r, y + r), 180, 300, fill=tuple(min(255, v + 34) for v in c) + (a,), width=2)
            d.arc((x - r, y - r, x + r, y + r), 0, 120, fill=tuple(max(0, v - 30) for v in c) + (a,), width=2)
        else:
            c = p['c']
            if p['k'] == 'ember' and t > 0.55:
                c = (190, 70, 30)
            s = p['s'] if t < 0.7 or p['k'] == 'chunk' else max(1, p['s'] - 1)
            d.rectangle((x, y, x + s - 1, y + s - 1), fill=c + (255,))
    img.alpha_composite(layer)


# ------------------------------------------------------------------ the fall
def bezier(u):
    a, b, c = np.array([712.0, -96.0]), np.array([596.0, 238.0]), np.array([POD_X, GROUND - 17.0])
    p = (1 - u) ** 2 * a + 2 * (1 - u) * u * b + u ** 2 * c
    v = 2 * (1 - u) * (b - a) + 2 * u * (c - b)
    return p, v / (np.linalg.norm(v) + 1e-6)


def fall_ease(u):
    return u ** 1.35


def draw_fall(img, f, u):
    pos, way = bezier(fall_ease(u))
    tilt = int(round(7 * clamp((u - 0.3) / 0.62)))
    cell = FALL.crop((tilt * 176, ((f // 2) % 4) * 176, tilt * 176 + 176, ((f // 2) % 4) * 176 + 176))
    tail = pos - way * 62
    for _ in range(16):
        j = rng.normal(0, 5, 2)
        spawn('ember', tail[0] + j[0], tail[1] + j[1], -way[0] * rng.uniform(0.4, 2.6) + rng.normal(0, 0.4),
              -way[1] * rng.uniform(0.4, 2.6) + rng.normal(0, 0.4), int(rng.integers(10, 30)),
              [(255, 214, 96), (255, 148, 44), (255, 244, 206)][int(rng.integers(0, 3))], int(rng.integers(2, 6)))
    spawn('smoke', tail[0] - way[0] * 14, tail[1] - way[1] * 14, rng.normal(0, 0.3), rng.normal(0, 0.3),
          int(rng.integers(44, 80)), (96, 88, 104), int(rng.integers(5, 11)))
    blit(img, cell, pos[0] - 88, pos[1] - 88)


def impact_burst():
    for _ in range(110):
        ang = rng.uniform(-math.pi * 0.95, -math.pi * 0.05)
        sp = rng.uniform(1.5, 7.5)
        spawn('chunk', POD_X + rng.normal(0, 26), GROUND - 2, math.cos(ang) * sp, math.sin(ang) * sp,
              int(rng.integers(26, 60)), [(150, 106, 74), (118, 82, 58), (92, 62, 46), (86, 140, 66)][int(rng.integers(0, 4))],
              int(rng.integers(2, 5)))
    for i in range(46):
        side = -1 if i % 2 else 1
        spawn('smoke', POD_X + side * rng.uniform(0, 50), GROUND - rng.uniform(0, 12), side * rng.uniform(0.6, 6.0),
              -rng.uniform(0, 0.8), int(rng.integers(24, 56)), (140, 112, 92), int(rng.integers(4, 10)))


# ------------------------------------------------------------------ the world, per frame
def world_frame(hx, legs=0, front=(2, 0), pod=None, flip=False):
    img = S.world(True).copy()
    S.ground(img, True)
    if pod is not None:
        blit(img, pod_frame(pod), POD_X - 48, GROUND + 3 - 72)
    if hx is not None:
        blit(img, hero.frame(legs=legs, front=front, flip=flip), hx - 20, GROUND - 53)
    return img


def camera(img, x0, y0):
    return img.crop((x0, y0, x0 + W // 2, y0 + H // 2)).resize((W, H), Image.NEAREST)


CLOSE = (262, GROUND - 148)


def to_screen(p):
    return (p[0] - CLOSE[0]) * 2, (p[1] - CLOSE[1]) * 2


def bars(img, t):
    h = int(30 * smooth(t))
    if h:
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, h), fill=(0, 0, 0, 255))
        d.rectangle((0, H - h, W, H), fill=(0, 0, 0, 255))


def say(img, s, x, y, f, start, colour=CYAN_HI):
    """the drone's words: light above it, typed letter by letter"""
    if f < start:
        return
    n = (f - start) * 1.3
    wdt = S.FONT.width(s)
    y = max(40, y)
    x = clamp(x, wdt / 2 + 12, W - wdt / 2 - 12)
    d = ImageDraw.Draw(img)
    lit = int(wdt * clamp(n / len(s)))
    d.rectangle((x - wdt / 2, y + 26, x - wdt / 2 + lit, y + 29), fill=CYAN + (255,))
    text(img, s, x - wdt / 2, y, colour, chars=n)


def glow(img, x, y, r, colour, strength=1.0):
    """light that falls off in ordered dither, no rings and no blur"""
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2) / r
    v = np.clip(1 - d, 0, 1) ** 1.4 * 7
    a = np.floor(v + S.BAYER_FULL) / 7.0 * 0.72 * strength
    layer = np.zeros((H, W, 4), np.uint8)
    layer[..., :3] = colour
    layer[..., 3] = (a.clip(0, 1) * 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(layer, 'RGBA'))


def holo_image(im):
    a = np.asarray(im).astype(np.float32)
    lum = (a[..., :3] @ np.array([0.3, 0.55, 0.15], np.float32)) / 255.0
    seen = lum[a[..., 3] > 0]
    lum = (lum - seen.min()) / max(0.05, seen.max() - seen.min())
    ramp = np.array([(24, 92, 150), (50, 160, 220), (120, 224, 255), (232, 252, 255)], np.float32)
    rgb = ramp[np.clip((lum * 4.2).astype(int), 0, 3)]
    alpha = a[..., 3].copy()
    alpha[::6] *= 0.6
    return Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), 'RGBA')


def x2(n):
    im = G.load('Item_%d' % n)
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)


def module_picture(i, f):
    if i == 0:                       # a magazine with a different capsule in every other seat
        m = Image.new('RGBA', (48, 84))
        d = ImageDraw.Draw(m)
        d.polygon([(6, 0), (42, 0), (46, 6), (46, 78), (40, 84), (8, 84), (2, 78), (2, 6)], fill=(36, 100, 150, 235))
        d.rectangle((6, 4, 42, 8), fill=(150, 228, 255, 255))
        seats = [(255, 120, 90), (206, 246, 255), (255, 190, 80), (206, 246, 255), (150, 255, 170), (206, 246, 255)]
        lit = (f // 5) % 6
        for k, c in enumerate(seats):
            y = 13 + k * 11
            d.rectangle((9, y, 33, y + 7), fill=c + (255 if k == lit else 205,))
            d.polygon([(34, y), (39, y + 3), (34, y + 7)], fill=c + (255 if k == lit else 205,))
            d.line([(9, y + 1), (31, y + 1)], fill=(255, 255, 255, 190))
        return m
    if i == 1:                       # two guns at once
        out = Image.new('RGBA', (124, 84))
        out.alpha_composite(holo_image(x2(95)), (40, 4))
        out.alpha_composite(holo_image(x2(98)), (6, 42))
        return out
    out = Image.new('RGBA', (124, 84))  # a gun being worked on
    out.alpha_composite(holo_image(x2(98)), (0, 36))
    out.alpha_composite(holo_image(x2(509)), (62, 0))
    return out


def brackets(img, box, colour, t=1.0, thick=4, arm=16):
    x0, y0, x1, y1 = box
    out = int((1 - smooth(t)) * 40)
    x0, y0, x1, y1 = x0 - out, y0 - out, x1 + out, y1 + out
    d = ImageDraw.Draw(img)
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.rectangle(sorted_box(cx, cy, cx + sx * arm, cy + sy * thick), fill=colour + (255,))
        d.rectangle(sorted_box(cx, cy, cx + sx * thick, cy + sy * arm), fill=colour + (255,))


def sorted_box(a, b, c, e):
    return min(a, c), min(b, e), max(a, c), max(b, e)


def visor(img, t, f):
    """the visor comes on: fat segments of light at the edges"""
    d = ImageDraw.Draw(img)
    text(img, 'ВИЗОР', 22, 40, CYAN_HI, alpha=smooth(t * 3))
    for i in range(10):
        if t * 14 > i:
            d.rectangle((22 + i * 13, 70, 22 + i * 13 + 9, 78), fill=CYAN + (255,))
    for i in range(18):
        if t * 22 > i:
            d.rectangle((22 + i * 9, 304, 22 + i * 9 + 6, 322), fill=(CYAN_HI if i % 6 == 0 else CYAN) + (255,))
    if t > 0.5:
        text(img, '30 / 30', 194, 300, CYAN_HI)
    sy = int((f * 11) % (H + 80)) - 40
    if t < 0.9:
        d.rectangle((0, sy, W, sy + 3), fill=CYAN + (110,))
        d.rectangle((0, sy + 6, W, sy + 7), fill=CYAN + (60,))


MODULES = [
    ('Порох', 'Эффекты в магазине.', 130),
    ('Экзо', 'Вторая пушка.', 320),
    ('Конструктор', 'Сборка своей пушки.', 510),
]


def module_screen(img, f, sel, chosen, rise):
    d = ImageDraw.Draw(img)
    text(img, 'Питания хватает на один модуль.', W / 2, 44, CYAN_HI, center=True, alpha=rise)
    for i, (name, line, x) in enumerate(MODULES):
        on = i == sel
        dim = 1.0 if chosen is None or i == chosen else max(0.0, rise)
        base_y = 306
        top = base_y - int(190 * smooth(rise))
        cone = Image.new('RGBA', (W, H))
        c = ImageDraw.Draw(cone)
        for step in range(3):
            half = 62 - step * 18
            c.polygon([(x - 8 + step * 2, base_y), (x - half, top + 24), (x + half, top + 24), (x + 8 - step * 2, base_y)],
                      fill=CYAN + (30 if on else 14,))
        blit(img, cone, 0, 0, dim)
        d.rectangle((x - 20, base_y, x + 20, base_y + 5), fill=(CYAN_HI if on else CYAN) + (int(255 * dim),))
        if rise < 0.6:
            continue
        bob = int(round(math.sin(f / 7.0 + i * 2) * 3))
        pic = module_picture(i, f)
        iy = 150 + bob - (8 if on else 0)
        blit(img, pic, x - pic.width / 2, iy - pic.height / 2, dim)
        text(img, name, x, 200, (255, 255, 255) if on else CYAN_HI, scale=1.25, center=True, alpha=dim)
        text(img, line, x, 236, CYAN_HI if on else (150, 208, 240), center=True, alpha=dim)
        if on:
            brackets(img, (x - 94, 104, x + 94, 264), CYAN_HI)


def scene(menu_last):
    """the whole scene, from the click in the menu"""
    parts.clear()
    # the menu falls apart into strips of light while the day turns to night
    night = world_frame(HERO_START)
    plain = S.menu_frame(1, (518, 240), show_ui=False)
    ui = np.asarray(menu_last).astype(np.int16)
    for f in range(30):
        t = prog(f, 0, 26)
        img = S.dither_mix(plain, night, smooth(t))
        d = ImageDraw.Draw(img)
        for y in range(0, H, 6):
            delay = (y * 37 % 100) / 260.0
            u = prog(t, delay, delay + 0.45)
            if 0 < u < 1:
                row = menu_last.crop((0, y, W, y + 3))
                diff = np.any(np.abs(ui[y:y + 3] - np.asarray(plain)[y:y + 3].astype(np.int16))[..., :3] > 6, axis=2)
                a = np.asarray(row).copy()
                a[..., :3] = CYAN
                a[..., 3] = np.where(diff, int(255 * (1 - u)), 0)
                blit(img, Image.fromarray(a, 'RGBA'), 0, y - int(u * u * 46))
        yield img

    # a star that is not a star
    for f in range(24):
        img = world_frame(HERO_START)
        x, y = 600 - f, 34 + f
        r = 1 + f // 6
        d = ImageDraw.Draw(img)
        d.rectangle((x - r, y - r, x + r, y + r), fill=(255, 244, 214, 255))
        if (f // 3) % 2 == 0:
            d.rectangle((x - r - 5, y, x + r + 5, y), fill=(255, 214, 150, 255))
            d.rectangle((x, y - r - 5, x, y + r + 5), fill=(255, 214, 150, 255))
        bars(img, prog(f, 4, 20))
        yield img

    # the fall
    for f in range(60):
        u = (f + 1) / 60.0
        img = world_frame(HERO_START)
        pos, _ = bezier(fall_ease(u))
        glow(img, pos[0], pos[1], 190, ORANGE, 0.25 + 0.45 * u)
        step_particles()
        draw_particles(img)
        draw_fall(img, f, u)
        S.wash(img, ORANGE, 0.16 * u * u)
        if u > 0.7:
            img = shake(img, rng, 2)
        bars(img, 1)
        yield img

    # the hit: white, a held breath, then the ground comes up
    parts.clear()
    impact_burst()
    for f in range(34):
        if f > 5:
            step_particles()
        img = world_frame(HERO_START - min(8, f * 2), front=(4, 0), pod=0)
        glow(img, POD_X, GROUND - 20, 150, ORANGE, max(0.0, 0.8 - f * 0.03))
        draw_particles(img)
        if f in (0, 1):
            S.wash(img, (255, 255, 255), 1.0 if f == 0 else 0.7)
        elif f < 8:
            S.wash(img, (255, 214, 150), 0.4 * (1 - f / 8))
        if 5 < f < 26:
            img = shake(img, rng, int(9 * (1 - (f - 5) / 21)) + 1)
        bars(img, 1)
        yield img

    def smoke_from_pod(f):
        if f % 3 == 0:
            spawn('smoke', POD_X + rng.uniform(-24, 30), GROUND - 44, rng.normal(0.25, 0.2), -rng.uniform(0.3, 0.8),
                  int(rng.integers(30, 54)), (92, 96, 118), int(rng.integers(3, 6)))

    for f in range(18):
        step_particles()
        smoke_from_pod(f)
        img = world_frame(HERO_START - 8, pod=0)
        draw_particles(img)
        img = camera(img, 168, CLOSE[1])
        bars(img, 1)
        yield img

    # walking up to it
    start = HERO_START - 8
    for f in range(66):
        step_particles()
        smoke_from_pod(f)
        t = prog(f, 0, 62)
        x = int(start + (HERO_STOP - start) * t)
        legs = 6 + (f // 2) % 14 if t < 1 else 0
        img = world_frame(x, legs=legs, pod=0)
        draw_particles(img)
        img = camera(img, int(168 + (CLOSE[0] - 168) * smooth(t)), CLOSE[1])
        bars(img, 1)
        yield img

    # the touch (close)
    for f in range(40):
        step_particles()
        smoke_from_pod(f)
        lit = int(clamp((f - 14) / 4, 0, 5))
        img = world_frame(HERO_STOP, front=(5, 0) if f > 7 else (2, 0), pod=lit)
        if f > 13:
            glow(img, 392, GROUND - 24, 46, CYAN, 0.7 * prog(f, 13, 30))
        draw_particles(img)
        img = camera(img, *CLOSE)
        d = ImageDraw.Draw(img)
        for ring in range(2):
            r = (f - 13 - ring * 7) * 7
            if 0 < r < 110:
                tx, ty = to_screen((374, GROUND - 22))
                for a in range(0, 360, 5):
                    px, py = tx + math.cos(math.radians(a)) * r, ty + math.sin(math.radians(a)) * r
                    d.rectangle((px, py, px + 3, py + 3), fill=CYAN_HI + (int(255 * (1 - r / 110)),))
        bars(img, 1)
        yield img

    # the hatch gives
    for f in range(26):
        step_particles()
        if f < 14:
            for _ in range(3):
                spawn('smoke', HATCH_AT[0] - 6, HATCH_AT[1] + rng.uniform(-6, 6), -rng.uniform(1.0, 3.2), -rng.uniform(0, 1.0),
                      int(rng.integers(14, 26)), (196, 220, 236), int(rng.integers(2, 4)))
        img = world_frame(HERO_STOP - min(10, f), front=(4, 0) if 2 < f < 16 else (2, 0), pod=5)
        glow(img, HATCH_AT[0], HATCH_AT[1], 74, CYAN, 0.95 - 0.4 * prog(f, 8, 26))
        draw_particles(img)
        t = prog(f, 3, 24)
        if t < 1:
            blit(img, HATCH, HATCH_AT[0] - 14 + 120 * t, HATCH_AT[1] - 14 - math.sin(t * math.pi) * 74 + 18 * t, 1 - prog(t, 0.75, 1))
        img = camera(img, *CLOSE)
        if f in (3, 4):
            S.wash(img, CYAN_HI, 0.5 if f == 3 else 0.25)
        bars(img, 1)
        yield img

    hx = HERO_STOP - 10
    rest = (386, GROUND - 82)

    # the drone, hurt
    for f in range(66):
        step_particles()
        img = world_frame(hx, pod=5)
        glow(img, HATCH_AT[0], HATCH_AT[1], 52, CYAN, 0.5)
        t = smooth(prog(f, 0, 30))
        x = HATCH_AT[0] + (rest[0] - HATCH_AT[0]) * t + math.sin(f / 3.0) * 3 * (1 - t)
        y = HATCH_AT[1] + (rest[1] - HATCH_AT[1]) * t + (14 * math.sin(prog(f, 30, 40) * math.pi))
        if f % 9 < 3 or 30 <= f < 36:
            for _ in range(3):
                spawn('ember', x + rng.normal(0, 8), y + 6, rng.normal(0, 1.1), rng.uniform(-1.0, 0.8),
                      int(rng.integers(6, 14)), (255, 214, 96), 1)
        draw_particles(img)
        blit(img, drone_frame(8 + (f // 4) % 4), x - 24, y - 24)
        img = camera(img, *CLOSE)
        sx, sy = to_screen((x, y))
        if f > 30:
            d = ImageDraw.Draw(img)
            for i in range(5):
                colour = (255, 96, 60) if i == 0 and (f // 5) % 2 == 0 else (86, 60, 70)
                d.rectangle((sx + 54, sy + 26 - i * 13, sx + 74, sy + 34 - i * 13), fill=colour + (255,))
            text(img, '4%', sx + 80, sy + 12, (255, 130, 90))
        say(img, 'Заряд на нуле.', sx - 30, sy - 78, f, 32)
        bars(img, 1)
        yield img

    for f in range(40):
        step_particles()
        img = world_frame(hx, pod=5)
        y = rest[1] + math.sin(f / 6.0) * 2
        draw_particles(img)
        blit(img, drone_frame(12 + (f // 6) % 2), rest[0] - 24, y - 24)
        img = camera(img, *CLOSE)
        sx, sy = to_screen((rest[0], y))
        say(img, 'Мне нужен носитель.', sx - 30, sy - 78, f, 3)
        bars(img, 1)
        yield img

    # the scan
    for f in range(52):
        step_particles()
        img = world_frame(hx, pod=5)
        dx, dy = rest[0] - 4, rest[1] + math.sin(f / 6.0) * 2
        u = prog(f, 4, 42)
        wave = 1 - abs(1 - u * 2)
        line = int(GROUND - 56 + 54 * wave)
        if 0 < u < 1:
            fan = Image.new('RGBA', (W, H))
            d = ImageDraw.Draw(fan)
            d.polygon([(dx - 8, dy + 4), (hx - 16, line), (hx + 18, line)], fill=CYAN + (70,))
            d.line([(dx - 8, dy + 4), (hx - 16, line)], fill=CYAN + (170,), width=1)
            d.line([(dx - 8, dy + 4), (hx + 18, line)], fill=CYAN + (170,), width=1)
            img.alpha_composite(fan)
            body = hero.frame()
            lit = np.asarray(body).copy()
            top = GROUND - 53
            keep = np.zeros(lit.shape[:2], bool)
            keep[max(0, line - top - 2):max(0, line - top + 3)] = True
            lit[..., :3] = CYAN_HI
            lit[..., 3] = np.where(keep, lit[..., 3], 0)
            blit(img, Image.fromarray(lit, 'RGBA'), hx - 20, top)
            ImageDraw.Draw(img).rectangle((hx - 18, line, hx + 19, line + 1), fill=CYAN_HI + (255,))
        blit(img, drone_frame(14 + (f // 4) % 2), dx - 20, dy - 24)
        img = camera(img, *CLOSE)
        sx, sy = to_screen((dx, dy))
        say(img, 'Подключаюсь к тебе.', sx - 20, sy - 78, f, 6)
        bars(img, 1)
        yield img

    # docking behind the shoulder
    for f in range(24):
        t = smooth(prog(f, 0, 18))
        dx = rest[0] - 4 + (hx - 16 - (rest[0] - 4)) * t
        dy = rest[1] + (GROUND - 42 - rest[1]) * t - math.sin(t * math.pi) * 22
        img = world_frame(None, pod=5)
        if f < 20:
            blit(img, drone_frame((f // 3) % 8), dx - 24, dy - 24)
        blit(img, hero.frame(), hx - 20, GROUND - 53)
        d = ImageDraw.Draw(img)
        for k in range(1, 7):
            tt = smooth(prog(f - k * 1.4, 0, 18))
            if 0 < tt < 0.98:
                tx = rest[0] - 4 + (hx - 16 - (rest[0] - 4)) * tt
                ty = rest[1] + (GROUND - 42 - rest[1]) * tt - math.sin(tt * math.pi) * 22
                d.rectangle((tx, ty, tx + 2, ty + 2), fill=CYAN + (255 - k * 30,))
        if f >= 18:
            glow(img, hx - 4, GROUND - 32, 60, CYAN, 1.0 - (f - 18) / 6)
        img = camera(img, *CLOSE)
        bars(img, 1)
        yield img

    # the visor
    for f in range(50):
        img = world_frame(hx, pod=5)
        if f < 5:
            S.wash(img, CYAN, 0.5 * (1 - f / 5))
        bars(img, 1 - prog(f, 0, 10))
        visor(img, prog(f, 2, 36), f)
        if f > 14:
            brackets(img, (POD_X - 56, GROUND - 56, POD_X + 56, GROUND + 6), ORANGE, prog(f, 14, 26), 3, 12)
            text(img, 'Капсула: пусто', POD_X, GROUND - 82, (255, 190, 120), center=True, chars=(f - 20) * 1.4)
        yield img

    # one module
    keys = [(0, (560, 330)), (30, (140, 190)), (44, (140, 190)), (58, (330, 190)), (70, (330, 190)),
            (84, (520, 190)), (94, (520, 190)), (110, (140, 190)), (150, (140, 190))]
    for f in range(150):
        img = world_frame(hx, pod=5)
        S.wash(img, (4, 10, 28), 0.74 * prog(f, 0, 10))
        mouse = S.path_at(keys, f)
        sel = None if f < 24 else 0 if mouse[0] < 235 else 1 if mouse[0] < 420 else 2
        chosen = 0 if f >= 118 else None
        rise = prog(f, 2, 24) if chosen is None else 1 - prog(f, 122, 140)
        module_screen(img, f, sel if chosen is None else 0, chosen, 1.0 if chosen is not None else rise)
        visor(img, 1.0, f)
        if f < 118:
            S.cursor(img, mouse[0], mouse[1] + 30)
        if 118 <= f < 122:
            S.wash(img, CYAN_HI, 0.55 - (f - 118) * 0.13)
        yield img

    for f in range(60):
        img = world_frame(hx, pod=5)
        S.wash(img, (4, 10, 28), 0.74 * (1 - prog(f, 0, 14)))
        blit(img, drone_frame((f // 3) % 8), hx - 56, GROUND - 82 + math.sin(f / 6.0) * 2)
        img = camera(img, 230, CLOSE[1])
        visor(img, 1.0, f)
        text(img, 'Порох установлен.', W / 2, 96, CYAN_HI, scale=1.25, center=True, chars=(f - 4) * 1.4)
        text(img, 'Терминал открывается на P.', W / 2, 132, CYAN_HI, center=True, chars=(f - 18) * 1.4)
        S.wash(img, (0, 0, 0), prog(f, 48, 59))
        yield img


def shake(img, r, amp):
    out = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    out.paste(img, (int(r.integers(-amp, amp + 1)), int(r.integers(-amp, amp + 1))))
    return out
