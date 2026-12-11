"""v5 shared toolkit: palette, technique glyphs, tree nodes, carved grooves, wax seals, RGBA layers, encoders.

Reuses the approved v3 art code (read-only import of v3/src)."""
import os
import sys
import shutil
import subprocess
import numpy as np
from PIL import Image

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)                                   # v5_remaining_ui/
sys.path.insert(0, os.path.join(ROOT, '..', 'v3', 'src'))

from lib import Canvas, Xf, sweep, dither, shift, erode, dilate, font, ellipse, poly, blob, value_noise, quantize  # noqa
from palettes import PARCH as P  # noqa: E402

A = np.array
FPS = 24
SHEET_BG = (14, 10, 7)
TEXT = (190, 160, 115)
WHITE_HOT = (255, 244, 214)


def rgb(c):
    return tuple(int(v) for v in c)


def unit(v):
    v = A(v, float)
    return v / (np.linalg.norm(v) + 1e-9)


def put_px(cv, x, y, col):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < cv.W and 0 <= y < cv.H:
        cv.put(_one(cv, x, y), col)


def _one(cv, x, y):
    m = np.zeros((cv.H, cv.W), bool)
    m[y, x] = True
    return m


class Layer(Canvas):
    """Canvas with a coverage mask, for sprites exported on transparency"""

    def __init__(self, W, H):
        super().__init__(W, H)
        self.a = np.zeros((H, W), bool)

    def put(self, m, col):
        self.img[m] = col
        self.a |= m

    def outline(self, col=None, width=1):
        col = P['ink'] if col is None else col
        for _ in range(width):
            ring = dilate(self.a) & ~self.a
            ring |= (shift(self.a, 1, 1) | shift(self.a, -1, -1) | shift(self.a, 1, -1) | shift(self.a, -1, 1)) & ~self.a
            self.put(ring, col)

    def rgba(self):
        out = np.zeros((self.H, self.W, 4), np.uint8)
        out[..., :3] = self.img
        out[..., 3] = self.a * 255
        return Image.fromarray(out, 'RGBA')

    def onto(self, cv, x, y):
        h, w = self.H, self.W
        sub = cv.img[y:y + h, x:x + w]
        sub[self.a] = self.img[self.a]


def star(cv, c, r):
    x, y = int(round(c[0])), int(round(c[1]))
    for k in range(-r, r + 1):
        col = P['gold_hi'] if abs(k) <= max(1, r // 2) else P['gold']
        put_px(cv, x + k, y, col)
        put_px(cv, x, y + k, col)
    if r >= 3:
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            put_px(cv, x + dx, y + dy, P['gold'])
    put_px(cv, x, y, WHITE_HOT)


def sparks_ring(cv, c, r0, r1, n, seed, cols=None):
    rng = np.random.default_rng(seed)
    cols = cols or [P['gold_hi'], P['gold'], P['cin_hi']]
    for k in range(n):
        a = 2 * np.pi * k / n + rng.uniform(-0.25, 0.25)
        u = A([np.cos(a), np.sin(a)])
        p0 = A(c, float) + u * r0
        p1 = A(c, float) + u * rng.uniform(r0 + 1.5, r1)
        cv.put(cv.mask(sweep([p0, p1], [1.3, 0], 2, (False, False)), 0.3), cols[k % len(cols)])


# ------------------------------------------------------------------ technique glyphs (~14 px, centred)
def stroke(cv, pts, w, col, thr=0.36):
    cv.put(cv.mask(sweep([A(p, float) for p in pts], w if isinstance(w, list) else [w] * len(pts), 4,
                         (False, False)), thr), col)


def glyph(cv, kind, c, col, s=1.0):
    x, y = c
    p = lambda dx, dy: (x + dx * s, y + dy * s)
    if kind == 'blade':      # drawn katana, point up
        stroke(cv, [p(0, 2), p(0.3, -3), p(0, -7)], [1.8 * s, 1.6 * s, 0.2], col)
        stroke(cv, [p(-3.2, 2.6), p(3.2, 2.6)], 1.4 * s, col)
        stroke(cv, [p(0, 3), p(0, 7)], 1.8 * s, col)
    elif kind == 'dash':     # level thrust with speed lines
        stroke(cv, [p(-2, 0), p(4, -0.3), p(7.5, 0)], [1.7 * s, 1.5 * s, 0.2], col)
        stroke(cv, [p(-2.5, -2.4), p(-2.5, 2.4)], 1.3 * s, col)
        stroke(cv, [p(-6.5, 0), p(-3.2, 0)], 1.6 * s, col)
        for dy, x0 in ((-4, -7), (4, -6)):
            stroke(cv, [p(x0, dy), p(x0 + 5, dy)], 1.0 * s, col)
    elif kind == 'cross':    # two blades crossed
        stroke(cv, [p(-6, 6), p(6, -6)], [1.6 * s, 0.4], col)
        stroke(cv, [p(6, 6), p(-6, -6)], [1.6 * s, 0.4], col)
        stroke(cv, [p(-6, 3.5), p(-3.5, 6)], 1.3 * s, col)
        stroke(cv, [p(6, 3.5), p(3.5, 6)], 1.3 * s, col)
    elif kind == 'wind':     # three gusts
        for dy, L in ((-4, 1.0), (0, 1.25), (4, 0.9)):
            stroke(cv, [p(-6 * L, dy), p(0, dy - 1.2), p(5 * L, dy), p(6 * L, dy + 1.6)], 1.2 * s, col)
    elif kind == 'crescent':  # moon-cut arc
        pts = [p(-6, 4), p(-3, -3), p(3, -6), p(7, -5)]
        stroke(cv, pts, [0.6, 2.6 * s, 2.2 * s, 0.3], col)
        stroke(cv, [p(-4, 6), p(3, 1)], 1.0 * s, col)
    elif kind == 'sheath':   # iai: hilt out of the saya with a glint
        stroke(cv, [p(-7, 2.5), p(1, 0)], 2.2 * s, col)
        stroke(cv, [p(1.6, -2.4), p(2.6, 2.4)], 1.3 * s, col)
        stroke(cv, [p(3, -0.6), p(7.5, -2)], 1.8 * s, col)
        stroke(cv, [p(1, -5), p(1, -3)], 1.0 * s, col)
        stroke(cv, [p(-0.5, -4), p(2.5, -4)], 1.0 * s, col)
    elif kind == 'eye':
        stroke(cv, [p(-7, 0), p(0, -4.2), p(7, 0)], 1.2 * s, col)
        stroke(cv, [p(-7, 0), p(0, 4.2), p(7, 0)], 1.2 * s, col)
        cv.put(cv.mask(ellipse(p(0, 0), 1.9 * s, 1.9 * s)), col)
    elif kind == 'sun':      # Sword of Light: blade through a sun
        for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
            u = A([np.cos(a), np.sin(a)])
            stroke(cv, [p(*(u * 4.4)), p(*(u * 7.2))], [1.4 * s, 0.3], col)
        cv.put(cv.mask(ellipse(p(0, 0), 3.0 * s, 3.0 * s)), col)
    elif kind == 'wave':
        stroke(cv, [p(-7, 4), p(-5, -2), p(0, -5), p(5, -4), p(6, 0), p(3, 1)], [1.0, 2.0 * s, 2.0 * s, 1.6 * s, 1.2, 0.4], col)
        stroke(cv, [p(-7, 6), p(7, 6)], 1.0 * s, col)
    elif kind == 'shards':
        for dx in (-5, 0, 5):
            cv.put(cv.mask([A([p(dx, -5), p(dx + 2, 0), p(dx, 5), p(dx - 2, 0)])]), col)
    elif kind == 'gate':
        stroke(cv, [p(-8, -5), p(-4, -3.6), p(4, -3.6), p(8, -5)], 1.6 * s, col)
        stroke(cv, [p(-6, -1.5), p(6, -1.5)], 1.2 * s, col)
        stroke(cv, [p(-4, -3), p(-4, 6)], 1.8 * s, col)
        stroke(cv, [p(4, -3), p(4, 6)], 1.8 * s, col)


# ------------------------------------------------------------------ wax seal
def wax(cv, cx, cy, r=4.5, state='intact', fall=0):
    """cinnabar sealing-wax drop. state: intact | cracked | split (halves sliding apart by `fall` px)"""
    if state == 'split':
        for side in (-1, 1):
            m = cv.mask(ellipse((cx, cy), r, r * 0.9))
            yy, xx = np.mgrid[0:cv.H, 0:cv.W]
            half = m & ((xx + 0.5 - cx) * side > 0.3 * (yy - cy))
            half = shift(half, -side * (fall // 2), -fall)
            cv.put(half, P['cin_lo'] if fall > 3 else P['cin'])
            cv.put(half & ~shift(half, 1, 1), P['cin_dk'])
        return
    m = cv.mask(ellipse((cx, cy), r, r * 0.9))
    lumps = cv.mask(ellipse((cx + r * 0.7, cy - r * 0.6), r * 0.35, r * 0.3)) | \
        cv.mask(ellipse((cx - r * 0.8, cy + r * 0.4), r * 0.3, r * 0.3))
    m |= lumps
    dark = state == 'intact'
    cv.put(m, P['cin_lo'] if dark else P['cin'])
    cv.put(m & ~shift(m, -1, -1), P['cin'] if dark else P['cin_hi'])
    cv.put(m & ~shift(m, 1, 1), P['cin_dk'])
    # stamped mark: a tiny crossed blade
    cv.put(cv.mask(sweep([A([cx - r * 0.45, cy + r * 0.45]), A([cx + r * 0.45, cy - r * 0.45])], [1.0, 1.0], 2,
                         (False, False)), 0.45), P['cin_dk'])
    if state == 'cracked':
        stroke(cv, [(cx - r * 0.2, cy - r), (cx + r * 0.15, cy - r * 0.1), (cx - r * 0.1, cy + r * 0.9)], 1.0,
               P['gold_hi'], 0.4)


# ------------------------------------------------------------------ tree nodes and grooves
def node_shape(cv, cx, cy, r, key):
    if key:  # tsuba-like octagon for key techniques
        a = np.linspace(np.pi / 8, 2 * np.pi + np.pi / 8, 8, endpoint=False)
        return cv.mask([np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)])
    return cv.mask(ellipse((cx, cy), r, r))


def node(cv, cx, cy, r, kind, state, key=False, breath=1, selected=False, flash=0, seal_state=None, seal_fall=0):
    """state: learned | available | sealed. breath 0..2 (available rim), flash 0..2 (carving)"""
    outer = node_shape(cv, cx, cy, r, key)
    inner = node_shape(cv, cx, cy, r - 2.5, key)
    ring = outer & ~inner
    lit_edge = outer & ~shift(outer, -1, -1)
    dark_edge = outer & ~shift(outer, 1, 1)
    if state == 'available' and breath:
        halo = node_shape(cv, cx, cy, r + 2.5, key) & ~outer
        cv.put(dither(halo, 0.5 if breath == 1 else 1.0), P['cin_lo'] if breath == 1 else P['cin'])
    if state == 'learned' or flash:
        cv.put(ring, P['gold'])
        cv.put(ring & lit_edge, P['gold_hi'])
        cv.put(ring & dark_edge, P['gold_lo'])
        cv.put(inner, P['gold_lo'])
        cv.put(dither(inner & ~shift(inner, -2, -2), 0.5), P['gold'])
        if flash == 1:
            cv.put(inner, P['gold_hi'])
            glyph(cv, kind, (cx, cy), WHITE_HOT, 1.05 if key else 0.85)
        else:
            glyph(cv, kind, (cx + 0.6, cy + 0.6), P['gold_hi'], 1.05 if key else 0.85)
            glyph(cv, kind, (cx, cy), P['ink'], 1.05 if key else 0.85)
    elif state == 'available':
        cv.put(ring, P['gold'])
        cv.put(ring & lit_edge, P['gold_hi'] if breath != 0 else P['gold'])
        cv.put(ring & dark_edge, P['cin'] if breath else P['gold_lo'])
        cv.put(inner, P['ink'])
        glyph(cv, kind, (cx, cy), P['gold_hi'] if breath == 2 else P['gold'], 1.05 if key else 0.85)
    else:  # sealed
        cv.put(ring, P['gold_dk'])
        cv.put(ring & lit_edge, P['gold_lo'])
        cv.put(inner, P['ink'])
        glyph(cv, kind, (cx, cy), P['bg'][3], 1.05 if key else 0.85)
    ss = seal_state or {'sealed': 'intact', 'available': 'cracked', 'learned': None}[state]
    if ss:
        wax(cv, cx + r * 0.62, cy + r * 0.62, 4.5 if key else 4.0, ss, seal_fall)
    if selected:
        L = 4
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            x0, y0 = int(cx + sx * (r + 4)), int(cy + sy * (r + 4))
            m = np.zeros((cv.H, cv.W), bool)
            m[y0, min(x0, x0 - sx * L):max(x0, x0 - sx * L) + 1] = True
            m[min(y0, y0 - sy * L):max(y0, y0 - sy * L) + 1, x0] = True
            cv.put(m, P['gold_hi'])


def groove(cv, a, b, fill=0.0, rev=False):
    """carved channel between two nodes; fill 0..1 pours gold from a towards b"""
    a, b = A(a, float), A(b, float)
    wide = cv.line_mask([a, b], 3.4, 0.4, 2)
    mid = cv.line_mask([a, b], 1.2, 0.4, 2)
    cv.put(wide, P['gold_dk'])
    cv.put(mid, P['ink'])
    if fill > 0:
        e = a + (b - a) * min(fill, 1.0)
        fw = cv.line_mask([a, e], 3.4, 0.4, 2)
        fm = cv.line_mask([a, e], 1.2, 0.4, 2)
        cv.put(fw, P['gold_lo'])
        cv.put(fm, P['gold'])
        cv.put(fw & ~shift(fw, 0, -1), P['gold_hi'])
        if fill < 1.0:
            star(cv, e, 2)


# ------------------------------------------------------------------ output
def save_anim(frames, stem, out_dir):
    fdir = os.path.join(out_dir, 'frames_' + stem)
    if os.path.isdir(fdir):
        shutil.rmtree(fdir)
    os.makedirs(fdir)
    for k, im in enumerate(frames):
        im.save(os.path.join(fdir, 'f%03d.png' % k))
    ims, starts = [], []
    for k, im in enumerate(frames):
        if not (ims and np.array_equal(np.asarray(ims[-1]), np.asarray(im))):
            ims.append(im)
            starts.append(k)
    starts.append(len(frames))
    cs = [int(round(k * 100 / FPS)) for k in starts]
    durs = [(b - a) * 10 for a, b in zip(cs, cs[1:])]
    pal = [im.convert('P', palette=Image.ADAPTIVE, colors=255, dither=Image.NONE) for im in ims]
    pal[0].save(os.path.join(out_dir, stem + '.gif'), save_all=True, append_images=pal[1:], duration=durs, loop=0,
                disposal=1)
    exe = shutil.which('ffmpeg')
    if exe:
        pat = os.path.join(fdir, 'f%03d.png')
        subprocess.run([exe, '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', pat, '-vf',
                        'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '10',
                        '-tune', 'animation', '-movflags', '+faststart', os.path.join(out_dir, stem + '.mp4')],
                       check=True)
        subprocess.run([exe, '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', pat, '-c:v', 'libwebp_anim',
                        '-lossless', '1', '-loop', '0', os.path.join(out_dir, stem + '.webp')], check=False)
