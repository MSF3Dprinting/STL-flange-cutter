# Changelog

All notable changes to Flange Cutter. Versions follow [semantic versioning](https://semver.org/).

## 1.1.0 (2026-11-30)

Printed pins with clips, for projects that have no bolts and nuts.

- New **Pin** button next to the bolt sizes (the row is now "Bolt size or pin"). With Pin, Flange
  Cutter makes printed pins with clips instead of bolts: you need no bolts, nuts or washers. Each pin
  goes through both flanges. Its head is a flat spring on one flange. On the other side a clip slides
  in from the flange's outer edge and stops in one of several small steps at the end of the pin, so the
  spring pulls the two parts together even when the printed flanges come out up to 0.3 mm thinner or
  1.2 mm thicker than set. To come loose, the clip would have to climb its step against the spring.
- Pin size 8 to 12 mm (8 mm normal), across the flange. The holes have the shape of the pin and turn
  with the flange, so a pin fits only one way round. The flange is 6 mm thick by default with pins
  (8 mm for the largest pins). The holes get a small bevel on the side you push the pins in from
  ("Pin heads on"). The 2D cut view shows each pin head and hole turned with the flange.
- Generate makes, for every cut with pins, a pin file with the pins and clips it needs plus 2 spares,
  and for every pin size a small fit test: two flange pieces with one hole, one pin and one clip. Make
  the fit test first; the manual and `report.txt` say how to change Extra pin hole size (in Advanced)
  if the pin is too tight or too loose.
- Every cut chooses bolts or pins on its own. The hardware list says "Nothing to buy" when every cut
  uses pins.
- New warnings for pins: the pin head or its clip does not sit on full-thickness flange, the wall
  leaves no room to push the pins in (those pins are red in the 2D view; the warning names the other
  head side when that would work), the wall is in the way of the clips, the clips of neighboring pins
  would run into each other, the pin holes print sideways, and the pin file is large.
- Settings files with pins open in 1.0.x with the notice "cut N bolt size" and use M4 bolts there;
  remembered settings with pins become M4 bolts in 1.0.x without a notice.

Also for bolts:

- The tool check now also sees a wall that narrows past the cut (inside flanges on cones and similar
  walls), so a few bolt lines move out or get "the wall blocks the tool space" (on six real molds:
  1 cut of 118).
- The cut list says "1 bolt" instead of "1 bolts".

## 1.0.2 (2026-11-19)

Fixes from the second test with real face-mask (TFO) molds.

- Molds whose edge is rounded in places, or ends in a sharp knife edge, are now cut correctly.
  Before, Flange Cutter could not tell the two faces of such a mold apart: the flange came in
  pieces, partly on the wrong face and past the mold's edge, some cuts said "too many bolts", and
  a part could come out not watertight. Now it also finds the edge from the direction of the wall, so the
  flange follows one face and stops at the edge, as on molds with a square edge. Molds that already
  worked see their two faces and their edge exactly as before.
- Where a flange ends at a rounded or knife edge, or where the edge changes its shape, the flange
  now stops flush with the edge. It used to stand past it, sometimes by several millimeters. On a
  square edge the flange ends as before.
- On a mold with a rounded edge, a raised pad on the inner face no longer makes part of one face
  count as the other. Neither does an engraved line on the outer face, unless it runs within about
  3.5 mm (one and a half wall thicknesses) of the rounded edge.
- A mold with a fully rounded edge no longer gets the warning "Flange Cutter could not find the
  edge of this mold". The warning now appears only when Flange Cutter still cannot tell the two
  faces of the mold apart, for example on a closed hollow model, which has no edge at all.
- Opening a model takes a little longer (about 1 second more for 200,000 triangles), because
  Flange Cutter now looks at the mold's faces in two ways. The log file says how the mold's edge
  was found, to help support.

## 1.0.1 (2026-11-07)

Fixes from the first test with real face-mask (TFO) molds.

- The flange now follows one face of the mold along the whole cut. Before, on wavy profiles (for
  example a cut through the nose) it could come in pieces, partly on the wrong face.
- The flange stops square and flush at the mold's edge instead of wrapping around it, also where
  the edge meets the cut at a slant. Where the edge is closer to the cut than the flange is thick,
  the flange gets thinner or shorter there instead of standing past the edge.
- Where the wall meets the cut at a slant, the flange is now joined to the wall over its whole
  thickness (no wedge-shaped gap), except within one flange width of the mold's edge and on very
  steep walls, where the wall-angle warning shows. It still never touches the mold face.
- Marks on the mold face (a raised pad or label, an engraved line) no longer confuse which face
  gets the flange, and two cavities joined in one mold each keep their mold face clean.
- A mold whose edge is rounded now gives a warning: Flange Cutter cannot tell its two faces apart
  there and chooses the flange side piece by piece. Check the flange in the preview.
- Fixed a flange that could disappear completely on cuts near a narrow opening of the mold.
- Fixed parts that were sometimes not watertight, or had sliver triangles, after export.
- 3D view: a click near the handles of the selected cut no longer selects another cut, so
  rotating one cut can no longer move another. A click on a cut's number selects that cut.
- The "Overlap into wall" setting is gone. The flange always reaches 0.6 mm into the wall (the
  old default), and deeper where the wall leans away from it.
- **No installer any more.** Flange Cutter comes as a portable ZIP only: extract it and
  double-click `FlangeCutter.exe`. If you installed 1.0.0 with Setup, uninstall it once from
  **Settings > Apps**; your settings stay.
- When an older version is still running, the new version offers to close it first. Before, a
  second start silently opened the old version.

## 1.0.0 (2026-11-06)

First release.

- Open an STL, check it and repair small problems (merged vertices, degenerate or duplicate
  faces, face winding, inside-out bodies). Warns when the model is probably in the wrong unit.
- Place one or more cut planes (up to 6, at any angle, crossing allowed) with move and rotate
  handles, presets and numeric fields.
- Every cut has its own settings: flange side (outside or inside), bolt size M3 to M6, bolt count
  or spacing, through-bolt and nut or nut pocket, flange thickness, width, hole diameter and
  advanced values.
- Live 2D and 3D preview of each cut's section, flange and bolts; per-cut errors and warnings in
  plain language, each with what to do.
- Generate builds all cuts at once. Every part is watertight after STL export, lies on a cut
  face, and is named A, B, C… Bolts of crossing cuts stay clear of each other's flanges and
  hardware.
- Downloads: one STL per part, or a ZIP with all parts, `report.txt` (parts, joins, hardware
  list, warnings) and `settings.json`. Save and load settings.
- Runs offline on 127.0.0.1 only; per-user installer and portable ZIP for Windows that never ask
  for admin rights.
