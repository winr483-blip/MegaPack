# Warrior UI · v5 export (1x, parchment)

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
