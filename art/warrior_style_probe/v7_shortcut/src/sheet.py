import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shortcut import layers, compose, ROOT, W, H
import hud

OLD = r'C:\Users\Notebook\Documents\My Games\Terraria\tModLoader\ModSources\RagnarokClasses\Assets\Warrior\Scroll\Shortcut'
OLDL = {n[:-4]: Image.open(os.path.join(OLD, n)).convert('RGBA') for n in os.listdir(OLD)}
NEW = layers()
STATES = [('покой', 'roll_closed', 0, 0, None), ('наведение', 'roll_open', 1, 0, 0),
          ('есть что открыть', 'roll_closed', 2, 2, None), ('клик', 'roll_closed', 0, 3, None)]
Z = 6
FB = ImageFont.truetype('palab.ttf', 22); FS = ImageFont.truetype('pala.ttf', 17)
cellw, cellh = W * Z + 24, H * Z + 24
SW = 60 + len(STATES) * cellw
SH = 90 + 4 * (cellh + 60) + 400
sheet = Image.new('RGB', (SW, SH), (14, 10, 7))
d = ImageDraw.Draw(sheet)
d.text((30, 22), 'ЯРЛЫК СВИТКА ВОИНА · было / стало (48×40, ×%d)' % Z, font=FB, fill=(230, 199, 126))
y = 80
for setname, LYR in (('сейчас в моде', OLDL), ('предложение v2', NEW)):
    for bgname in ('dark', 'day'):
        d.text((30, y), '%s · %s фон' % (setname, 'тёмный' if bgname == 'dark' else 'дневной'), font=FS, fill=(201, 176, 124))
        y += 26
        for i, (lab, rn, tk, sk, gk) in enumerate(STATES):
            bgc = (hud.bg_dark if bgname == 'dark' else hud.bg_day)(W + 4, H + 4, seed=i + 3)
            bg = Image.fromarray(bgc.img).convert('RGBA')
            im = compose(LYR, rn, tk, sk, gk)
            bg.alpha_composite(im, (2 + (2 if rn == 'roll_open' else 0), 2))
            x = 30 + i * cellw
            sheet.paste(bg.resize(((W + 4) * Z, (H + 4) * Z), Image.NEAREST).convert('RGB'), (x, y))
            if setname.startswith('сейчас') and bgname == 'dark':
                pass
            d.text((x, y + (H + 4) * Z + 2), lab, font=FS, fill=(150, 120, 80))
        y += cellh + 30
# in-game scale (x2) on a day background next to a vanilla-sized slot
d.text((30, y), 'в игре: ×2 (масштаб окна 3) — слева сейчас, справа v2', font=FS, fill=(201, 176, 124))
y += 26
bgc = hud.bg_day(220, 56, seed=9)
bg = Image.fromarray(bgc.img).convert('RGBA')
bg.alpha_composite(compose(OLDL, 'roll_closed', 0, 0), (8, 6))
bg.alpha_composite(compose(NEW, 'roll_closed', 0, 0), (70, 6))
bgc2 = hud.bg_dark(220, 56, seed=9)
bg2 = Image.fromarray(bgc2.img).convert('RGBA')
bg2.alpha_composite(compose(OLDL, 'roll_closed', 0, 2), (8, 6))
bg2.alpha_composite(compose(NEW, 'roll_closed', 0, 2), (70, 6))
row = Image.new('RGBA', (220, 112)); row.paste(bg, (0, 0)); row.paste(bg2, (0, 56))
sheet.paste(row.crop((0, 0, 130, 112)).resize((260 * 2 // 2 * 2, 448), Image.NEAREST).convert('RGB'), (30, y)) if False else None
sheet.paste(row.crop((0, 0, 130, 112)).resize((260, 224), Image.NEAREST).convert('RGB'), (30, y))
sheet = sheet.crop((0, 0, SW, y + 236))
sheet.save(os.path.join(ROOT, 'shortcut_v2_proposal.png'))
print(sheet.size)
