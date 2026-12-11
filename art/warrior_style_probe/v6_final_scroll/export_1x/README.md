# Warrior UI · v6 final export (1x, smoked parchment)

**Where everything lives (final set for the developer):**
- combat HUD of the four schools -> `../../v5_remaining_ui/export_1x/hud/` (+ its README for fills and timings)
- the four school ornaments (meander / seigaiha / chipped diamonds / dragon iron) -> `../../v5_remaining_ui/export_1x/frames/`
- the cutscene "Sword of Light" -> `../../v4_anim/cutscene/` (gif/mp4/webp + frames)
- the window as a scroll-tablet and the branded accessory slots -> **this folder**

All UI animations run at 24 fps (the cutscene stays at 12). All sprites are 1 art px = 1 texture px, drawn point-sampled at whole scales only (windows x3 in the mocks, slots x2
in the inventory = 52 px, x4 on the review sheets). No filtering, rotation or fractional scale.

Game design this set supports (final): no technique tree. Progress = a straight ladder of 7 titles earned by combat
trials (double seal - boss + school trial - up to King) and Relic Branding. Dragon God (+1) is open from the start
("Запретный путь · Открыт с начала · Клятва навсегда"). One oath per character, the school can't be changed.

## scroll/  the scroll-tablet silhouette
- `roller_left_with_knobs_44x384.png` full roller with both forged finials (mirror it for the right side);
  `roller_tile_44x32.png` a repeatable middle piece (gold bands sit at fixed places in the full roller -
  for other heights rebuild from tile + `knob_top_44x18.png` / `knob_bottom_44x18.png`).
- `paper_edge_top_548x24.png`, `paper_edge_bottom_548x24.png` ragged, aged edges with burnt patches;
  `paper_full_sword_600x384.png` the whole sheet as used in the mocks (page at x=30, y=24).
- `page_<school>_540x336.png` the parchment page with that school's ornament border (sword, water, north, dragon).
- `tab_active_116x30.png`, `tab_idle_116x30.png` the bookmark ribbons. Their labels are game text:
  "ХРОНИКА ПУТИ" and "КЛЕЙМЕНИЕ РЕЛИКВИЙ" (gold #e6c77e on active, #be a073 on idle). In the mocks they sit at
  x 70-186 and 196-352 of the 600 px sheet.
- `cord_with_wax_20x26.png` cinnabar cords hanging from the bottom edge (x 132 and 468).
- `dragon_stone_breach_182x218.png` cracked stone slab with smouldering cinnabar showing through burnt paper; it sits
  behind the Dragon card on the 3 + 1 choice spread (page box 401,64 - 545,238; the burnt rim
  reaches about 24 px further out). The heading "ЧЕТВЁРТЫЙ ПУТЬ" sits above it at page y = 40.

## titles/  the ladder of 7 titles
`title_<n>_<name>_<state>.png`, states: `earned` (full colour), `trial` (half-carved, dashed cinnabar ring - the
title being tried for), `sealed` (dark). r = 13 (God r = 17). Names: Новичок, Ученик, Мастер, Святой, Король,
Император, Бог. The current title gets a soft gold halo in the mock (drawn by code, 4-8 px outside the medal).

## slots/  branded accessory slots (26x26; in game x2 = the 52 px inventory slot)
- `<school>/slot_<school>_t1|t2|t3.png` with the corner stamp, `_nostamp` without it; `slot_unbranded.png`.
- The item icon is never redrawn: draw the vanilla item sprite on top, centred.
- sword: umber with a thin diagonal gold cut (quiet behind the item) and sharp corner serifs;
  water: ink with a quiet Hokusai crest on the bottom edge; north: diagonal split, faint chipped diamonds,
  stitched gold frame; dragon: dark stone, cinnabar cracks in the frame (more and hotter per tier).
- `stamps/corner_stamp_t1|t2|t3_9x9.png` the 7x7 stamp with its 1 px surround: I gold diamond mark, II gold seal
  with a cinnabar heart, III burning cinnabar seal. It sits at slot (17,17).

## stamp/  the branding animation pieces
- `hammer/hammer_theta_<angle>.png` the brand hammer, re-drawn (not rotated) for each phase of its swing. It is a
  small 3D model (`../src/hammer.py`) seen from above with a slight southward tilt: ink-lacquered head with gilt
  bevels and meander bands, gold back cap with the school's mark, cinnabar seal face on the striking end, handle
  wrapped like a katana grip. theta 0 = upright, head towards the viewer; m16/m32 = wound back (the seal face turns
  to the viewer); 28/58/82 = falling forward; 90 = the seal face flat on the slot; 80/88 = recoil.
  Anchor: the slot centre is at (60,120) of the 120x160 canvas the sprites were cut from; each file is cropped to
  its bounding box, so place them by the table below or re-run hammer.py.
- `impact_sparks_0..2_72x40.png` the impact frames; `ink_smoke_age0..8_90x30.png` the ink puff over time.
- timing of `branding_stamp_showcase.*` (24 fps, 84 frames): select a plain relic 12, button down 22-25, the hammer
  drops in upright 26-31, winds back 32-41 (to -32), holds 42-44, falls 45-49 (-24, -2, 28, 58, 82; ghosts of the
  sweep on 47-49), strikes 50 (2 px shake 50-53, sparks 50-54, smoke 50-72), the slot is rebranded from 53, recoil
  56-58 (80, 88, 86), lifts back upright 59-68, leaves 69-74, the new stamp glints 70-77.
- `scroll_choice_burn_showcase.*` (24 fps, 48 frames): the 3 + 1 choice with the Dragon card already in place; the
  paper under it is burning from the first frame - the front (ragged cinnabar-gold, ash and sparks lifting off it)
  spreads from just inside the card's edges to the final breach over frames 0-28 (ease-out); the cracked slab shows
  through and its cracks heat up (cinnabar low -> mid -> hot at 12 and 24); then it smoulders - final state = the
  static mock. No prelude, no falling card.
- `scroll_unroll_showcase.*` (24 fps, 72 frames): rollers closed at the centre 0-3, roll apart 4-27 (ease-out, paper
  shaded 3 px where it curls into each roller), settle 28-31, tabs drop and cords appear 30-34, hold.

## palette
Same smoked-parchment palette as v5: `../../v5_remaining_ui/export_1x/palette.json`.

Generators: `../src/` (tablet.py, slots.py, spreads.py, build6.py); they import the approved v3/v4/v5 code read-only.
