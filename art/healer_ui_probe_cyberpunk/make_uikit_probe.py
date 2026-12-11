"""Healer UI probe v5: the interface language only. No scene, no props.

One empty open window built from dull riveted sheets, plus the base elements:
tabs, item slots (empty / hover / filled), buttons (idle / hover / pressed), scrollbar,
close button, divider, tooltip. Katana Zero-like mood: dark, muted, magenta accent.
Two materials: A dark gunmetal, B dull grey-white sheets in shadow.
Static, 1 art pixel = 1 screen pixel. Usage: python make_uikit_probe.py <out_dir>
"""
import os
import sys

from PIL import Image

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def band(x, y, v, n):
    v = max(0.0, min(1.0, v)) * (n - 1)
    lo = int(v)
    f = v - lo
    if f < .3:
        return lo
    if f > .7:
        return min(n - 1, lo + 1)
    return min(n - 1, lo + (1 if (f - .3) / .4 > (BAYER[y % 4][x % 4] + .5) / 16 else 0))


def h2(a, b, s=0):
    return ((a * 73856093) ^ (b * 19349663) ^ (s * 83492791)) % 1000 / 1000.0


MAT = {
    'A': dict(name='dark gunmetal',
              tones=[(44, 40, 56), (54, 49, 68), (64, 58, 80), (76, 69, 94), (90, 82, 110)],
              hi=(124, 114, 148), lo=(28, 25, 36), out=(12, 10, 16), seam=(22, 20, 30),
              rivet=[(150, 140, 172), (96, 88, 118), (40, 36, 52)],
              well=[(16, 14, 22), (22, 20, 30), (30, 27, 40)],
              grime=(52, 44, 46), blood=(92, 30, 40), rust=(96, 62, 52)),
    'B': dict(name='dull grey-white',
              tones=[(84, 84, 86), (100, 100, 100), (116, 116, 114), (132, 131, 127), (148, 147, 141)],
              hi=(180, 178, 170), lo=(58, 58, 62), out=(14, 14, 18), seam=(42, 42, 46),
              rivet=[(200, 198, 190), (128, 128, 126), (60, 60, 64)],
              well=[(18, 18, 22), (26, 26, 30), (36, 36, 40)],
              grime=(86, 78, 66), blood=(104, 34, 38), rust=(118, 82, 58)),
}
ACC = (255, 70, 170)        # magenta: active / selected
ACC_D = (130, 34, 96)
CYAN = (90, 230, 240)

WX, WY, WW, WH = 10, 12, 236, 160        # window in the canvas
CW, CH = 360, 186


class K:
    def __init__(self, m):
        self.m = m
        self.c = {}

    def p(self, x, y, col):
        if 0 <= x < CW and 0 <= y < CH:
            self.c[(x, y)] = col

    def g(self, x, y):
        return self.c.get((x, y), (0, 0, 0))

    def blend(self, x, y, col, a):
        if (x, y) in self.c:
            self.c[(x, y)] = mix(self.c[(x, y)], col, a)

    # ------------------------------------------------------------ sheet panel
    def panel(self, x0, y0, x1, y1, cols=4, rows=2, seed=0, bevel=True, rivets=True, grime=True):
        m = self.m
        sw = (x1 - x0) / float(cols)
        sh = (y1 - y0) / float(rows)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                ci, ri = int((x - x0) / sw), int((y - y0) / sh)
                lx, ly = x - x0 - int(ci * sw), y - y0 - int(ri * sh)
                v = .78 - .5 * (y - y0) / float(y1 - y0) + .12 * (h2(ci, ri, seed) - .5)
                col = m['tones'][band(x, y, v, 5)]
                if grime and y1 - y < 10 and h2(x // 3, y, seed + 1) < .5:
                    col = mix(col, m['grime'], .35)
                if (lx == 0 and ci > 0) or (ly == 0 and ri > 0):
                    col = m['seam']
                elif (lx == 1 and ci > 0) or (ly == 1 and ri > 0):
                    col = mix(col, m['hi'], .35)
                self.p(x, y, col)
        if rivets:
            for ci in range(cols):
                for ri in range(rows):
                    sx0, sy0 = x0 + int(ci * sw), y0 + int(ri * sh)
                    sx1, sy1 = x0 + int((ci + 1) * sw) - 1, y0 + int((ri + 1) * sh) - 1
                    for x in range(sx0 + 4, sx1 - 2, 9):
                        self.rivet(x, sy0 + 3)
                        self.rivet(x, sy1 - 3)
                    for y in range(sy0 + 12, sy1 - 8, 9):
                        self.rivet(sx0 + 3, y)
                        self.rivet(sx1 - 3, y)
        if bevel:
            for x in range(x0, x1 + 1):
                self.p(x, y0, m['out']); self.p(x, y1, m['out'])
                self.p(x, y0 + 1, m['hi']); self.p(x, y1 - 1, m['lo'])
            for y in range(y0, y1 + 1):
                self.p(x0, y, m['out']); self.p(x1, y, m['out'])
                if y0 < y < y1:
                    self.p(x0 + 1, y, mix(m['hi'], m['tones'][2], .4)); self.p(x1 - 1, y, m['lo'])

    def rivet(self, x, y):
        r = self.m['rivet']
        self.p(x, y, r[0]); self.p(x + 1, y, r[1]); self.p(x, y + 1, r[1]); self.p(x + 1, y + 1, r[2])
        self.blend(x + 2, y + 1, (0, 0, 0), .3); self.blend(x + 1, y + 2, (0, 0, 0), .3)

    def well(self, x0, y0, x1, y1):
        """recessed area: dark, shadow on the top-left, lit lip on the bottom-right"""
        m = self.m
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if x in (x0, x1) or y in (y0, y1):
                    col = m['out'] if (x == x0 or y == y0) else m['hi']
                elif x == x0 + 1 or y == y0 + 1:
                    col = m['well'][0]
                else:
                    col = m['well'][1] if (y - y0) < (y1 - y0) * .6 else m['well'][2]
                self.p(x, y, col)

    def plate(self, x0, y0, x1, y1, state='idle'):
        """raised plate (button / tab / slider)"""
        m = self.m
        dy = 1 if state == 'pressed' else 0
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if x in (x0, x1) or y in (y0, y1):
                    col = m['out']
                elif y == y0 + 1 + dy or x == x0 + 1:
                    col = m['hi'] if state != 'pressed' else m['tones'][1]
                elif y == y1 - 1 or x == x1 - 1:
                    col = m['lo']
                else:
                    col = m['tones'][3] if state == 'hover' else m['tones'][2] if state == 'idle' else m['tones'][1]
                self.p(x, y, col)
        self.p(x0 + 2, y0 + 2 + dy, self.m['rivet'][0])
        self.p(x1 - 2, y0 + 2 + dy, self.m['rivet'][0])
        self.p(x0 + 2, y1 - 2, self.m['rivet'][1])
        self.p(x1 - 2, y1 - 2, self.m['rivet'][1])

    def led(self, x, y, col, on=True):
        self.p(x - 1, y - 1, self.m['out']); self.p(x + 2, y - 1, self.m['out'])
        for dx in range(2):
            for dy in range(2):
                self.p(x + dx, y + dy, (col if (dx, dy) != (0, 0) else mix(col, (255, 255, 255), .5)) if on else mix(col, (0, 0, 0), .78))
        if on:
            for (hx, hy) in ((x - 1, y), (x + 2, y + 1), (x, y - 1), (x + 1, y + 2)):
                self.blend(hx, hy, col, .3)

    def strip(self, x0, x1, y, col):
        for x in range(x0, x1 + 1):
            self.p(x, y, col)


def build(key):
    m = MAT[key]
    k = K(m)
    # canvas: plain dark, so the kit is judged on its own
    for y in range(CH):
        for x in range(CW):
            k.p(x, y, (10, 9, 13) if key == 'A' else (11, 11, 13))
    # window drop shadow
    for y in range(WY + 3, WY + WH + 4):
        for x in range(WX + 3, WX + WW + 4):
            k.p(x, y, (4, 4, 6))
    x0, y0, x1, y1 = WX, WY, WX + WW - 1, WY + WH - 1
    k.panel(x0, y0, x1, y1, cols=4, rows=2, seed=3)
    # corner brackets: bent strips bolted over the corners
    for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        for i in range(10):
            for j in range(3):
                for (x, y) in ((cx + sx * i, cy + sy * j), (cx + sx * j, cy + sy * i)):
                    col = m['out'] if j == 2 or i == 9 else (m['hi'] if j == 0 else m['tones'][4])
                    k.p(x, y, col)
        k.rivet(cx + sx * 5 - (1 if sx < 0 else 0), cy + sy * 1 - (1 if sy < 0 else 0))
    # header channel: a recessed groove across the top (title will go here in the game font)
    k.well(x0 + 6, y0 + 5, x1 - 22, y0 + 16)
    k.led(x0 + 10, y0 + 10, ACC)
    k.led(x0 + 16, y0 + 10, CYAN, on=False)
    # close: round red push-button in its own collar, no cross glyph
    cx, cy = x1 - 12, y0 + 10
    for y in range(cy - 6, cy + 7):
        for x in range(cx - 6, cx + 7):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** .5
            if d <= 3.6:
                s = (x - cx) + (y - cy)
                col = (236, 110, 100) if s <= -3 else (200, 60, 56) if s <= 0 else (150, 34, 34) if s <= 3 else (96, 20, 24)
                k.p(x, y, col)
            elif d <= 4.6:
                k.p(x, y, (50, 10, 14))
            elif d <= 5.8:
                k.p(x, y, m['hi'] if (x - cx) + (y - cy) < 0 else m['lo'])
            elif d <= 6.4:
                k.p(x, y, m['out'])
    # tabs: three sheet-metal tabs, the active one raised and lit
    tx = x0 + 6
    for i, st in enumerate(('active', 'idle', 'idle')):
        w = 34
        if st == 'active':
            k.plate(tx, y0 + 20, tx + w, y0 + 32, 'hover')
            k.strip(tx + 3, tx + w - 3, y0 + 30, ACC)
        else:
            k.plate(tx, y0 + 22, tx + w, y0 + 32, 'idle')
            k.strip(tx + 3, tx + w - 3, y0 + 30, ACC_D)
        tx += w + 3
    # divider under the tabs: a seam with a rivet row
    for x in range(x0 + 4, x1 - 3):
        k.p(x, y0 + 35, m['out']); k.p(x, y0 + 36, m['hi'])
    # slots: empty / empty / hover / filled
    sx = x0 + 10
    for i, st in enumerate(('empty', 'empty', 'hover', 'filled', 'empty')):
        k.well(sx, y0 + 42, sx + 20, y0 + 62)
        if st == 'hover':
            for x in range(sx + 1, sx + 20):
                k.p(x, y0 + 42, ACC); k.p(x, y0 + 62, ACC_D)
            for y in range(y0 + 43, y0 + 62):
                k.p(sx, y, ACC); k.p(sx + 20, y, ACC_D)
        if st == 'filled':
            # neutral placeholder item (an ampoule-shaped silhouette, no detail)
            for y in range(y0 + 46, y0 + 59):
                for x in range(sx + 8, sx + 13):
                    col = (70, 76, 90) if y < y0 + 49 else mix(ACC, (0, 0, 0), .35 + .1 * (x - sx - 8))
                    if x == sx + 8:
                        col = mix(col, (255, 255, 255), .3)
                    k.p(x, y, col)
        sx += 25
    # buttons: idle / hover / pressed
    bx = x0 + 10
    for st in ('idle', 'hover', 'pressed'):
        k.plate(bx, y0 + 70, bx + 44, y0 + 84, st)
        k.led(bx + 38, y0 + 76 + (1 if st == 'pressed' else 0), ACC, on=(st != 'idle'))
        bx += 50
    # content well: list / text area
    k.well(x0 + 10, y0 + 92, x1 - 22, y1 - 12)
    for i in range(5):
        y = y0 + 98 + i * 10
        if y > y1 - 16:
            break
        for x in range(x0 + 14, x1 - 28):
            k.p(x, y + 8, m['well'][0] if i != 1 else ACC_D)
        if i == 1:     # selected row
            for x in range(x0 + 12, x0 + 14):
                for yy in range(y, y + 8):
                    k.p(x, yy, ACC)
    # scrollbar: recessed track, riveted slider
    k.well(x1 - 18, y0 + 42, x1 - 10, y1 - 12)
    k.plate(x1 - 17, y0 + 70, x1 - 11, y0 + 90, 'idle')
    for y in range(y0 + 76, y0 + 85, 3):
        k.p(x1 - 15, y, m['out']); k.p(x1 - 14, y, m['out'])
    # wear: scratches, a rust run, a faint old blood wipe low on the right
    for (x, y, n) in ((x0 + 150, y0 + 48, 7), (x0 + 60, y1 - 7, 9), (x0 + 196, y0 + 64, 5)):
        for i in range(n):
            k.blend(x + i, y + i // 3, m['hi'], .45)
    for i in range(9):
        k.blend(x0 + 140, y0 + 6 + i, m['rust'], .4 if i < 4 else .2)
    for y in range(y1 - 30, y1 - 2):
        for x in range(x1 - 60, x1 - 3):
            e = ((x - (x1 - 32)) / 28.0) ** 2 + ((y - (y1 - 14)) / 12.0) ** 2
            if e <= 1 and h2(x // 2, y, 9) < .55 and (x, y) in k.c:
                k.blend(x, y, m['blood'], .22)
    # tooltip: separate small plate with a magenta edge
    tx0, ty0, tx1, ty1 = WX + WW + 14, WY + 40, WX + WW + 100, WY + 76
    for y in range(ty0 + 2, ty1 + 3):
        for x in range(tx0 + 2, tx1 + 3):
            k.p(x, y, (4, 4, 6))
    k.panel(tx0, ty0, tx1, ty1, cols=1, rows=1, seed=8, rivets=False, grime=False)
    for y in range(ty0 + 1, ty1):
        k.p(tx0 + 1, y, ACC); k.p(tx0 + 2, y, ACC_D)
    for i, w in enumerate((56, 44, 62)):
        for x in range(tx0 + 7, tx0 + 7 + w):
            k.p(x, ty0 + 8 + i * 9, m['tones'][0])
            k.p(x, ty0 + 9 + i * 9, m['tones'][0])
    for (x, y) in ((tx0 + 4, ty0 + 3), (tx1 - 4, ty0 + 3), (tx0 + 4, ty1 - 4), (tx1 - 4, ty1 - 4)):
        k.rivet(x, y)
    img = Image.new('RGB', (CW, CH))
    pix = img.load()
    for (x, y), col in k.c.items():
        pix[x, y] = tuple(max(0, min(255, int(v))) for v in col)
    return img


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    S = 4
    imgs = [build(k) for k in 'AB']
    sheet = Image.new('RGB', (CW * S, CH * S * 2 + 12), (0, 0, 0))
    for i, (k, im) in enumerate(zip('AB', imgs)):
        im.save(os.path.join(out, 'uikit_%s_1x.png' % k))
        big = im.resize((CW * S, CH * S), Image.NEAREST)
        big.save(os.path.join(out, 'uikit_%s_4x.png' % k))
        sheet.paste(big, (0, i * (CH * S + 12)))
    sheet.save(os.path.join(out, 'uikit_probe_AB.png'))
    print('ok')


if __name__ == '__main__':
    main()
