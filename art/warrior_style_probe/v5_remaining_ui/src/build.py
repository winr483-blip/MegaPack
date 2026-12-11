"""Build everything in v5_remaining_ui/: mocks, animations, keyframes sheet and the clean 1x export.

    python build.py            all
    python build.py export     only export_1x/ + keyframes sheet (re-uses rendered animation frames)
"""
import os
import sys
import json
import numpy as np
from PIL import Image, ImageDraw
from common import Layer, Canvas, P, A, FPS, SHEET_BG, TEXT, rgb, font, node, wax, glyph, ROOT
import ui as UI
import scroll
import hud

KEY = (255, 0, 255)
EXP = os.path.join(ROOT, 'export_1x')


def keyed(W, H, fn):
    cv = Canvas(W, H)
    cv.img[:] = KEY
    fn(cv)
    a = ~(cv.img == A(KEY, np.uint8)).all(-1)
    out = np.zeros((H, W, 4), np.uint8)
    out[..., :3] = cv.img
    out[..., 3] = a * 255
    return Image.fromarray(out, 'RGBA')


def save(im, *parts):
    p = os.path.join(EXP, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p)
    return os.path.relpath(p, EXP).replace('\\', '/')


def export():
    files = {}
    # ---- 9-slice frames. Window: 96x96 with 18px margins; the centre 60px holds whole meander units (period 10)
    for th_name, th in scroll.THEMES.items():
        def win(cv, th=th):
            cv.img[18:78, 18:78] = KEY
            orig_W, orig_H = scroll.W, scroll.H
            scroll.W, scroll.H = 96, 96
            try:
                scroll.frame(cv, th)
            finally:
                scroll.W, scroll.H = orig_W, orig_H
        files['window_%s' % th_name] = save(keyed(96, 96, win), 'frames', 'window_frame_%s_9slice_m18.png' % th_name)

    def card(cv, hi=False):
        cv.img[:] = P['ink']
        UI.double_frame(cv, P, 0, 0, 32, 32, hi=hi)
    files['card'] = save(keyed(32, 32, card), 'frames', 'card_frame_9slice_m8.png')
    files['card_focus'] = save(keyed(32, 32, lambda c: card(c, True)), 'frames', 'card_frame_focus_9slice_m8.png')

    def dragon_card(cv):
        cv.img[:] = P['ink']
        PF = dict(P)
        PF.update(gold_hi=P['cin_hi'], gold=P['cin'], gold_lo=P['cin_lo'])
        UI.double_frame(cv, PF, 0, 0, 32, 32, hi=True, cracked=[(14, 0, 3)])
    files['card_dragon'] = save(keyed(32, 32, dragon_card), 'frames', 'card_frame_dragon_9slice_m8.png')

    for st in ('active', 'learned'):
        def btn(cv, st=st):
            scroll.button(cv, 1, 1, 47, 23, st)
        files['button_' + st] = save(keyed(48, 24, btn), 'buttons', 'button_%s_9slice_m6.png' % st)
    files['button_pressed'] = save(keyed(48, 24, lambda c: scroll.button(c, 1, 1, 47, 23, 'active', pressed=True)),
                                   'buttons', 'button_active_pressed_9slice_m6.png')

    def meander_tile(cv):
        cv.img[:] = P['ink']
        UI.meander(cv, P, -10, 30, 2)
    files['meander_tile'] = save(keyed(20, 11, meander_tile), 'frames', 'meander_band_tile_20x11.png')

    # ---- the parchment plate behind both windows (fixed 540x336, same as the mocks) and the scroll paper
    bg = Canvas(scroll.W, scroll.H)
    UI.window_bg(bg, P)
    files['window_bg'] = save(bg.pil(1), 'frames', 'window_parchment_plate_540x336.png')
    sp = Canvas(scroll.W, scroll.H)
    UI.window_bg(sp, P)
    scroll.scroll_paper(sp, scroll.THEMES['sword'])
    files['scroll_paper'] = save(sp.pil(1).crop((10, 48, 328, 306)), 'frames', 'technique_scroll_paper_318x258.png')
    # ---- technique nodes: 3 states x (normal, key) + breathing frames of the available state
    for key, r, size, kind in ((False, 10, 30, 'crescent'), (True, 13, 36, 'sun')):
        for st in ('learned', 'available', 'sealed'):
            breaths = (0, 1, 2) if st == 'available' else (1,)
            for b in breaths:
                L = Layer(size, size)
                node(L, size / 2, size / 2, r, kind, st, key=key, breath=b)
                tag = '' if st != 'available' else '_breath%d' % b
                files['node_%s_%s%s' % ('key' if key else 'normal', st, tag)] = save(
                    L.rgba(), 'nodes', 'node_%s_%s%s.png' % ('key' if key else 'normal', st, tag))
    L = Layer(42, 42)
    node(L, 21, 21, 10, 'crescent', 'learned', selected=True)
    files['node_selected_brackets'] = save(L.rgba(), 'nodes', 'node_selected_example.png')
    for g in ('blade', 'dash', 'cross', 'wind', 'crescent', 'sheath', 'eye', 'sun', 'wave', 'shards', 'gate'):
        for col_name in ('gold_hi', 'ink'):
            L = Layer(18, 18)
            glyph(L, g, (9, 9), P[col_name], 1.0)
            files['glyph_%s_%s' % (g, col_name)] = save(L.rgba(), 'glyphs', '%s_%s.png' % (g, col_name))
    for st in ('intact', 'cracked'):
        L = Layer(14, 14)
        wax(L, 7, 7, 4.5, st)
        files['wax_' + st] = save(L.rgba(), 'nodes', 'wax_seal_%s.png' % st)
    # ---- combat HUD sprites
    names = ['sword', 'water', 'north', 'dragon']
    for k, (title, sub, fn) in enumerate(hud.HUDS):
        for v, fx, tag in ((0.0, 0, '000'), (0.25, 0, '025'), (0.5, 0, '050'), (0.6, 0, '060'), (0.75, 0, '075'),
                           (1.0, 0, '100'), (1.0, 1, '100_burst'), (1.0, 2, '100_pulse_a'), (1.0, 3, '100_pulse_b'),
                           (1.0, 4, 'release')):
            L = fn(v, fx, 3)
            files['hud_%s_%s' % (names[k], tag)] = save(L.rgba(), 'hud', names[k], 'hud_%s_%s.png' % (names[k], tag))
    # ---- palette
    pal = {k: '#%02x%02x%02x' % tuple(int(c) for c in v) for k, v in P.items() if hasattr(v, '__len__') and len(v) == 3
           and not isinstance(v, str)}
    pal.update({'bg_%d' % i: '#%02x%02x%02x' % tuple(int(c) for c in v) for i, v in enumerate(P['bg'])})
    pal['hud_halo'] = '#%02x%02x%02x' % tuple(int(c) for c in hud.HALO)
    with open(os.path.join(EXP, 'palette.json'), 'w', encoding='utf8') as f:
        json.dump(pal, f, indent=2, ensure_ascii=False)
    sw = Image.new('RGB', (len(pal) * 24, 24))
    for i, (k, h) in enumerate(pal.items()):
        sw.paste(Image.new('RGB', (24, 24), h), (i * 24, 0))
    sw.save(os.path.join(EXP, 'palette.png'))
    return files


README = """# Warrior UI · v5 export (1x, parchment)

Clean 1x pixel sprites for the developer. One art pixel = one texture pixel here; the game is expected to draw
them point-sampled at whole scales (the mocks use x3 for windows and x4 for the combat HUD). Never filtered,
never rotated, never at fractional scale.

## frames/  (9-slice; `_m<N>` = margin in px on every side)
- `window_frame_<school>_9slice_m18.png` 96x96, margins 18. The centre stretch of each edge is exactly 60 px =
  6 whole units of the meander / wave-scale / shard band (period 10): tile it, do not stretch it.
  Schools: sword (meander), water (seigaiha wave scales), north (chipped diamonds on a thread),
  dragon (dark iron, cracks with smouldering cinnabar).
- `meander_band_tile_20x11.png` the band alone (period 10) for custom lengths.
- `card_frame_9slice_m8.png`, `card_frame_focus_9slice_m8.png`, `card_frame_dragon_9slice_m8.png` 32x32, margins 8.

- `window_parchment_plate_540x336.png` the smoked-parchment plate both windows sit on.
- `technique_scroll_paper_318x258.png` the hanging scroll of the tree (rods, tier rules, lit current-rank row
  for rank IV; tiers are 34 px apart, rows centred at y = 28, 62, 96, 130, 164, 198, 232 from the top of this image).

## buttons/
- `button_active_9slice_m6.png`, `button_active_pressed_9slice_m6.png`, `button_learned_9slice_m6.png` 48x24, margins 6.
  Labels ("ВЫСЕЧЬ ТЕХНИКУ" / "ИЗУЧЕНО") are drawn by the game's font: gold #e6c77e on active, ink #080605 on learned.

## nodes/  technique tree
- `node_normal_*` 30x30 (r = 10), `node_key_*` 36x36 (octagon, r = 13; the God-tier node in the mock uses r = 15).
- states: `learned`, `available_breath0/1/2` (loop 1,1,2,2,1,1, each held 2 frames at 24 fps = the breathing rim), `sealed`.
- `wax_seal_intact.png` (sealed nodes), `wax_seal_cracked.png` (available nodes); on carving the wax splits in two
  halves that slide apart 2/5/9 px over 3 frames and fade.
- `node_selected_example.png` shows the focus brackets (4 px L-corners, 4 px outside the node).
- Groove between nodes: 3.4 px channel, edges #3a2a14 / centre #080605; learned grooves pour gold from the parent
  over 5 frames (edge #6e5226, centre #b48a44, top #e6c77e).

## glyphs/
Technique glyphs, 18x18, in two inks: `_gold_hi` (on dark plates) and `_ink` (engraved into gold plates).
blade, dash, cross, wind, crescent, sheath, eye, sun (Sword of Light), wave, shards, gate.

## hud/<school>/
Combat HUD sprites with their outline already baked in (1 px ink + 1 px umber halo #22180e - keep both, they
are what keeps the HUD legible on the bright day sky):
- sword 96x26 · water 64x46 · north 86x22 · dragon 58x54
- `hud_<school>_000/025/050/060/075/100.png` charge levels (the game can redraw the fill itself: see below),
  `_100_burst` (first 2 frames of ready), `_100_pulse_a/_b` (ready idle, swap every 2 frames),
  `_release` (2 frames when the technique is used, then back to 000).
- fills: sword - groove along the scabbard from the guard to the tip; water - the wave body along its arc from
  the root, then foam claws + the central seal light up; north - 4 shards, one per mark; dragon - cracks fill with
  cinnabar from the ground up, at 100 % the gate's mouth glows and embers rise.
- battle cycle used in `combat_hud_anim.*` (24 fps, 84 frames): charge 0-43, ready burst 44-47, ready pulse 48-63
  (swap every 4 frames), release 64-71, rest 72-83. North gains marks on frames 8/18/28/38, Dragon absorbs blows on
  6/14/20/28/34/42 (1 px jolt on each).

## palette.json / palette.png
All colours of the approved smoked-parchment palette plus the HUD halo.

## animations (in ../)
- `school_scroll_showcase.*` 96 frames at 24 fps (the technique-tree screen; superseded by v6): focus learned
  node (0-17) -> focus jumps, card re-inks top-down (18-23) -> available node breathes (24-41) -> button pressed
  (42-45) -> chisel flash, wax splits (46-53) -> groove fills gold, button becomes ИЗУЧЕНО (54-65) -> hold.
- `combat_hud_anim.*` 84 frames at 24 fps, schedule above.

Generators: `../src/` (common.py, scroll.py, hud.py, build.py); they import the approved v3 art code read-only.
"""


def keyframes_sheet(path):
    sc_ids = [(10, 'фокус на изученном узле'), (20, 'фокус прыгнул, карточка проявляется'), (34, 'доступный узел дышит'),
              (44, 'кнопка нажата'), (46, 'вспышка резца'), (50, 'сургуч раскололся и падает'),
              (58, 'желоб заливается золотом'), (80, 'ИЗУЧЕНО, печатей 2')]
    hd_ids = [(0, 'покой'), (20, 'набор'), (44, 'вспышка готовности'), (54, 'готовность, пульс'),
              (64, 'разрядка'), (76, 'сброс')]
    sfr = [Image.open(os.path.join(ROOT, 'frames_school_scroll_showcase', 'f%03d.png' % i)).convert('RGB') for i, _ in sc_ids]
    hfr = [Image.open(os.path.join(ROOT, 'frames_combat_hud_anim', 'f%03d.png' % i)).convert('RGB') for i, _ in hd_ids]
    sth = [im.resize((im.width * 2 // 3, im.height * 2 // 3), Image.NEAREST) for im in sfr]   # x2 of the art grid
    hth = [im.resize((im.width // 2, im.height // 2), Image.NEAREST) for im in hfr]           # x2 of the art grid
    pad, gap, cap = 28, 18, 40
    W = pad * 2 + max(sth[0].width * 2 + gap, hth[0].width * 3 + gap * 2)
    H = 120 + 50 + 4 * (sth[0].height + cap) + 60 + 2 * (hth[0].height + cap) + pad
    sheet = Image.new('RGB', (W, H), SHEET_BG)
    d = ImageDraw.Draw(sheet)
    d.text((pad, 26), 'ВОИН · v5 — ключевые кадры', font=font('palab.ttf', 40), fill=rgb(P['gold_hi']))
    d.text((pad, 76), '24 fps · пергамент · кадры уменьшены до ×2 от сетки арта', font=font('pala.ttf', 22), fill=TEXT)
    y = 120

    def block(title, ims, ids, cols, y):
        d.text((pad, y), title, font=font('palab.ttf', 28), fill=rgb(P['gold']))
        y += 46
        for j, im in enumerate(ims):
            x = pad + (j % cols) * (im.width + gap)
            yy = y + (j // cols) * (im.height + cap)
            sheet.paste(im, (x, yy))
            i, note = ids[j]
            d.text((x, yy + im.height + 8), 'кадр %d · %.2f с · %s' % (i, i / FPS, note), font=font('pala.ttf', 20),
                   fill=TEXT)
        return y + ((len(ims) + cols - 1) // cols) * (ims[0].height + cap) + 14

    y = block('1 · school_scroll_showcase — 4.0 с', sth, sc_ids, 2, y)
    y = block('2 · combat_hud_anim — 3.5 с', hth, hd_ids, 3, y)
    sheet.crop((0, 0, W, y)).save(path)


if __name__ == '__main__':
    only_export = 'export' in sys.argv
    if not only_export:
        scroll.static_mock(os.path.join(ROOT, 'school_scroll_ui.png'))
        scroll.themes_strip(os.path.join(ROOT, 'school_scroll_themes_strip.png'))
        scroll.showcase(ROOT)
        hud.sheet_4schools(os.path.join(ROOT, 'combat_hud_4schools.png'))
        hud.anim(ROOT)
    files = export()
    with open(os.path.join(EXP, 'README.md'), 'w', encoding='utf8') as f:
        f.write(README)
    keyframes_sheet(os.path.join(ROOT, 'v5_keyframes_sheet.png'))
    print('exported', len(files), 'sprites')
