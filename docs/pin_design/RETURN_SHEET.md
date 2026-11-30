# Return sheet — flange pin and clip v1.0 (for the Flange Cutter app)

Answers DESIGN_BRIEF.md v1.0, section 10. Frame of section 7: pin axis +z, head underside z = 0 on the head-side face,
far face z = G = 2T; y along the flange; x across it, outward (towards the flange's outer edge) +x, mold wall at −x.
Values at d = 8 mm, T = 6 mm, extra hole size hc = 0.3 mm, envelope −0.3 / +1.2 mm, PLA. Pin coordinates are the
free state (head relaxed). The same formulas run in `calc/wedge_model.py` (Python, same numbers as the .scad; its
profiles match the exported STLs: head outline within 0.006 mm², step roof within 0.0002 mm, holes identical).

**Files:** `flange_pin_clip.scad` (source), `stl/` (pin, clip, test kit, one file per item), `img/`
(`flange_pin_clip_sections.png` — sections through the joint; `flange_pin_clip_joint.png`; `flange_pin_clip_kit_sheet.png` — print plate).

## Test results (to fill in after printing the kit)
| Check | Result | Notes |
|---|---|---|
| a. Hole that lets the pin in with a firm push and no play (+0.2 / +0.3 / +0.4) | | |
| b. Clip goes in by hand with the head pressed, and stops — easy / firm / too hard | | |
| c. After release: any movement or rattle? Strips pulled apart by hand? | | |
| d. Shake, knock on a table, carry: any clip moves or comes out? | | |
| e. Thick stack (1 mm shim): still goes in and locks? | | |
| f. Thin stack (strip B thin): still tight, no play? | | |
| g. Overnight: still tight the next day? | | |
| h. Out and refit 3 times: cracks, breaks, whitening, bent spring? | | |

## Table 1 — dimensions
Inputs: d, T (G = 2T), hc, e_thin = 0.3, e_thick = 1.2 (R = e_thin + e_thick), pull F_mid = 23.5 N, modulus E.
Design constants (0.2 mm layers): step p = 0.2, landing λ = 0.8, tilt Δ = 0.4, tooth L_t = 0.5, low deflection d0 = 0.35,
spring t_min = 1.1, rise 1.3, foot 0.3, neck 1.8 wide to z = 1.0, groove g = 1.4, tooth top 2.0, rail 2.7 × 4, base 3,
lip clearance 0.3, cap 2.0, end chamfer 0.6.

| Dimension | Formula | d 8, T 6 |
|---|---|---|
| Bar across × along | d × w, w = 0.75d | 8.00 × 6.00 |
| Bevels, outer-edge side / wall side | c = 0.05d / c_k = 0.15d (45°) | 0.40 / 1.20 |
| Hole | bar section offset by hc/2, mitred (OpenSCAD offset(delta)); 0.6 × 45° head-side bevel and 0.3 cut-face bevel as today | 8.30 × 6.30 |
| Head length (y) × width (x) | (w + 12) × d | 18.0 × 8.0 |
| Spring half span (feet contact) | a = (w + 12)/2 − 0.3 | 8.70 |
| Spring underside | z = −1.3·(1 − (y/a)²) for \|y\| ≤ a; then 45° chamfer to \|y\| = a + 0.3 | −1.30 at the middle |
| Spring top | underside − t(y), t(y) = max(t_min, t0·√(1 − \|y\|/a)); −t_min beyond a | |
| Spring thickness t0 | beam model: stiffness k = F_mid / (d0 + p/2) | 1.506 (PETG 1.817); k = 52.2 N/mm |
| Stop pads (×2) | y = ±(w/2 + 1.2 … w/2 + 1.8), from 0.2 into the arch down to z = −gap; gap = (pad deflection / middle deflection) × d_stop | gap 0.532 |
| Neck | \|y\| ≤ 0.9, z from −1.5 to 1.2, full width | |
| Bar | from z = 1.0 to the end | |
| Contact below a step corner | e = L_t·Δ/λ | 0.25 |
| Climb to back out | h = Δ − e | 0.15 |
| Head travel to the stop pads | d_stop = d0 + p + h | 0.70 |
| Number of steps | n = min(floor((d − 0.4)/λ), ceil(R/p) + 2) | 9 |
| Spare at each end | ((n − 1)p − R)/2 | 0.05 |
| Step k corner (x), k = 0 outermost | x_k = −d/2 + 0.4 + s + (n − 1 − k)λ, s = 0.2·floor((d − 0.8 − nλ)/0.2) | 2.8 … −3.6 |
| Step k corner height | C_k = G + e_thick + spare + 2.0 − d0 − p + e − k·p | 14.95 … 13.35 |
| Step k (roof point list, +x to −x) | (x_k + λ, C_k − Δ) → (x_k, C_k) → riser down to (x_k, C_{k+1} − Δ); outside: flat at C_0 − Δ from d/2 + 0.5; after the last riser C_{n−1} − Δ − p to −d/2 − 0.5 | |
| Groove (each flat) | y from w/2 − g outward, z from z_floor up to the roof | core 3.2 wide |
| Groove floor | z_floor = G − e_thin − spare − d_stop − 0.3 | 10.65 |
| Pin end | z_end = C_0 + 2.0, 0.6 chamfer | 16.95 |
| Pin length | z_end + 1.3 + t0 | 19.76 |
| Clip lips (y) | from w/2 − g + 0.3 to the rails | 1.90 |
| Clip rails (y) | from w/2 + max(0.45, hc/2 + 0.2), 2.7 wide, 4 high | 3.45 … 6.15 |
| Clip rail length (tooth front to base) | (d/2 + 0.6) − x_{n−1} | 8.20 |
| Clip overall | (rail length + 3) × 2·(rail outer y) × 4 | 11.2 × 12.3 × 4.0 |
| Clip lip | 1.6 high; tooth 2.0 high (2 layers more) and 0.5 long at the front | |
| Clip corners | 45° cuts 0.8 (front of rails), 1.0 (base); 0.4 bottom and 0.6 top chamfers; 0.4 chamfer on the lips' inner bottom edges | |

Point spacing: the spring underside is a polyline of 81 points from −a to a (spacing 2a/80 = 0.2175 mm at d 8) plus the two
chamfer ends; steps are straight segments.

## Table 2 — forces and strain (PLA, E = 3100 MPa; PETG E = 2000 MPa gives the same forces with a 1.82 mm spring)
| Stack | Step | Head deflection | Pull on the pin | Push to fit (thumb on the head) + clip | Push to remove | Pull-out without pressing | Peak strain held / pressed |
|---|---|---|---|---|---|---|---|
| Thin, 2T − 0.3 | 7 | 0.40 mm | 20.9 N | 36.6 N + < 2 N | 36.6 N + < 2 N | ≥ 40 N | 0.97 % / 1.70 % |
| Designed, 2T | 6 | 0.50 mm | 26.1 N | 36.6 N + < 2 N | 36.6 N + < 2 N | ≥ 47 N | 1.21 % / 1.70 % |
| Thick, 2T + 1.2 | 0 | 0.50 mm | 26.1 N | 36.6 N + < 2 N | 36.6 N + < 2 N | ≥ 47 N | 1.21 % / 1.70 % |
| Any stack in the envelope | — | 0.35–0.55 mm | 18.3–28.7 N | | | ≥ 40 N | ≤ 1.33 % / 1.70 % |
Limits: PLA one-time 2.0 % (reached at 57 N on the head), held target 1.4 %. Pull scales with the real modulus (±20 % E → ±20 % pull).
A firm push near a step edge can skip one step: up to 31 N, 1.45 %.

## Table 3 — room each piece needs
| Direction | Needs | d 8, T 6 |
|---|---|---|
| Along the axis, head side | head 1.3 + t0 above the face; to fit: the whole pin (2T + 7.8) plus a thumb | 2.8 mm; 19.8 mm + thumb |
| Along the axis, far side | pin end past the far face (installed +0.35…0.55); clip 4 mm | 5.0 mm (5.3–5.5 installed); 4.0 mm |
| Along the flange, each way | head ±(0.375d + 6); clip ±(0.375d + 3.15) | ±9.0 mm; ±6.15 mm |
| Across, toward the wall | head and pin to −d/2 (wall at −(0.75d + 1)); clip front ≥ −d/2 + 0.4 | −4.0 (3.0 mm gap) |
| Across, outward | clip end 0.4–6.0 mm past the flange edge (1.2 at 2T); room to slide the clip in from outside | to +14.0 from the axis |
| Closest pin spacing | head length + 2 = 0.75d + 14 | 20 mm |

## Table 4 — hole shape and flange-face features
- Hole: the bar section offset by hc/2 with mitred corners, bevels 0.05d on the outer-edge side and 0.15d on the wall side — the pin fits one way only (steps facing the right way). Keep the 0.6 × 45° head-side bevel and the 0.3 mm cut-face bevel.
- Flange faces: nothing added. Head side: flat face within ±9 mm along the flange and ±4 mm across (feet at ±8.7, stop pads at ±4.2…4.8). Far side: flat face from the pin to the flange edge within ±6.2 mm along the flange.

## Table 5 — print position and count
| Piece | Print position | Count |
|---|---|---|
| Pin | lying on its wall-side face (big bevels down), head at one end; frame map: X = z + 1.3 + t0, Y = −y, Z = x + d/2 | needed + 2 spares |
| Clip | flat, the face that sits on the flange down; tooth end and base as drawn | one per pin + 2 spares |
| Both | 0.2 mm layers (required), 2 perimeters, 15 % infill, no supports, no brim, PLA | |

## Table 6 — fitting and removal
| # | Fit | Remove |
|---|---|---|
| 1 | Push the pin through both flanges from the head side, big bevels toward the wall | Press the head flat |
| 2 | Press the head flat with a thumb until the stop pads touch (≈ 37 N), fingers behind the flange | Slide the clip out |
| 3 | Slide the clip in from the outer edge, open end first, flat side on the flange, gently until it stops | Pull the pin out |
| 4 | Let go of the head, keeping the clip pushed in | |
| 5 | Check: no rattle (else repeat 2–4) | |

## Table 7 — sizes checked
| What | Values | How |
|---|---|---|
| Pin size d | 8, 9, 10, 11, 12 | model: pull 18.3–28.7 N, strain ≤ 1.33 % held at every size; render + checks at 8 and 12 |
| Flange thickness T | 2, 3, 6, 10, 20 | render + checks at 2 and 20; rule T ≥ 1.85 (groove floor above the cut plane) |
| Stack | 2T − 0.3 … + 1.2, 151 points | every point locks; pull 18.3–28.7 N |
| Extra hole size | −0.2 … 0.5 | render + checks |
| Material | PLA, PETG | render + checks; PETG strain 1.42 % held, 1.81 % pressed |
| Parameter sweep | 72 cases | 58 pass, 14 guarded slider ends (each valid with another setting), 0 fail |
Rule for other sizes: the steps fit when floor((d − 0.4)/0.8) ≥ ceil(R/0.2) + 1; clip 12.0 × (0.75d + 6.3) × 4 mm for d ≥ 9.

## Table 8 — decisions
| Decision | Reason |
|---|---|
| Spring in the pin head; the wedge is a rigid clip | a PLA wedge ≤ 15–20 mm cannot store enough spring energy for ≥ 9 N over 1.5 mm |
| 9 steps 0.2 mm apart | cover the 1.5 mm stack range with only 0.7 mm of spring travel; pull stays within ±22 % |
| Tilted landings (26.6°) with vertical risers | positive lock: backing out needs a climb steeper than the friction angle (19.3°) against the spring; going deeper is blocked |
| Pin printed on its wall-side face | spring and steps lie in the layer plane; step corners on layer boundaries; risers print as upward faces, never bridges; pull runs along the layers |
| One-way keyed hole | the steps run one way |
| Clip from the flange's outer edge | requester: no room along the flange; never from the wall side |
| Two-handed fitting | pressing the head lifts the steps off the clip, so it slides in freely and finds its step |
| Stop pads under the head | limit the travel to 0.7 mm (the clip finds the right step) and stop over-pressing (stiffness × 23) |
| Thinnest spring section 1.1 mm | "too thin" (prototype) balanced against strain: 2 % only above 57 N on the head |
| Clip tooth 2 layers proud, 0.5 mm long | its back edge rests mid-layer on the step; the lip behind clears the next layer down |
| Lip clearance 0.3 mm per side | MSF sliding fit between printed parts; the clip must slide in with a gentle push |
