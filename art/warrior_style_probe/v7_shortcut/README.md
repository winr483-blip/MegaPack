# Warrior scroll shortcut v2 (proposal)

`export_1x/Shortcut/*.png` is a drop-in for `Assets/Warrior/Scroll/Shortcut/`. The file names, the 48x40 size and the
layer order match ScrollShortcut.cs (roll_closed / roll_open, tail_0..2, seal_0..3, glint_0..1), so no code changes.
Build: `python src/shortcut.py` (export) and `python src/sheet.py` (`shortcut_v2_proposal.png`).

- The roll: light aged parchment (the outside of the sheet). It reads as paper, not wood, and shows up on both a dark
  and a day background. Its edges are smoked; a coiled end shows on the left; the edge of the outer sheet runs along
  the roll.
- A cinnabar ribbon wraps the roll in two turns, with a flat wax seal carrying the gold diagonal cut of the brand.
  The ribbon ends have gold beads and short tassels.
- Forged gold finials on dark wooden rollers. On hover the free edge of the sheet drops down, showing a gold rule
  and a line of ink script.
- Outline: 1 px ink plus a 1 px umber halo, the same as the v5 HUD.
