# Pin and clip design record ("flange pin and clip v1.0")

The printed pin and clip of Flange Cutter 1.1.0 were designed in a separate design session on
2026-11-29, from a brief written for it, and then built into the app formula for formula
(`flangecutter/geometry/pins.py`; decisions 73-83 in `docs/DECISIONS.md`). These are the design's own
files, kept as the reference for that code.

| File | What it is |
|---|---|
| `RETURN_SHEET.md` | Every dimension as a formula of the pin size, the flange thickness and the extra hole size, with the forces, the room each piece needs, the hole shape, the print position and the design decisions. |
| `wedge_model.py` | The same formulas and the head spring's beam model in Python. `python wedge_model.py` prints the numbers. `pins.py` was ported from it, and `tests/test_geometry.py` checks the return sheet's numbers. |
| `flange_pin_clip.scad` | The OpenSCAD source of the pin, the clip and the design's test kit. It needs `common.scad` and `helpers.scad` next to it. |

Notes:

- The design's renders, STL files, check logs and tools are not kept here.
- In `RETURN_SHEET.md`, `calc/wedge_model.py` is `wedge_model.py` in this folder.
- The print test results are in `docs/ACCEPTANCE.md` (A11), not in the return sheet's empty test table.
- The test kit in the .scad has its three test holes in the same order on both strips. Stacked cut face to
  cut face with the keyed holes lined up, hole +0.2 meets hole +0.4. The print test used the app's own
  fit tests instead.
- These files record version 1.0 of the design. Change the pin in `pins.py`, not here.
