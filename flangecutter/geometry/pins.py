"""Printed pins with a spring head and a clip: they join two flange halves without bolts or nuts.

The design is "flange pin and clip v1.0" (2026-11-29, made in a session of its own with the msf-3dp-design
skill). Its return sheet and Python model (docs/pin_design/) are the reference for every formula here; the
values below are its defaults for the app (decisions 73-83).

How it works. The pin is a bar, d wide across the flange and 0.75 d along it, in a keyed hole of the same shape:
the bevels on the wall side are bigger, so it fits one way only. Its head is a flat spring, an arch along the
flange whose feet stand on the head-side flange face. Past the far face the bar has a groove in each of its two
faces along the flange. The roof of each groove is a staircase: landings 0.8 mm long and 0.2 mm apart in height,
each tilted up towards the wall and ending in a vertical riser. To fit a pin: push it in, press the head flat
(its stop pads touch the flange), slide the clip in from the flange's outer edge until its teeth meet a riser,
let go. The spring pulls the roof down onto the teeth, in the corner of that landing. The landings cover a
printed stack from 2T - 0.3 to 2T + 1.2 mm with 0.7 mm of spring travel, so the pull stays at 18-29 N (PLA).
To back out, a tooth would have to climb its tilted landing against the spring (a positive lock); a deeper
landing is blocked by its riser.

Frames. Pin frame (assembly): pin axis +z, the head's underside (on the head-side flange face) at z = 0, the
far face at z = G = 2T; x across the flange, outward (towards its outer edge) +x, the wall at -x; y along the
flange. Pin coordinates are the free state (head relaxed); fitted, the pin sits dh further along +z. Clip frame
= its print position: x from the tooth front towards the base (outward), z = 0 on the far face, y as the pin's.
Print positions: the pin lies on its wall-side face (big bevels down), so the head spring and the steps lie in
the layer plane and every step corner falls on a layer boundary; the clip lies flat on its far-face side.
"""
from __future__ import annotations

import functools
import io
import math
from dataclasses import dataclass

import numpy as np
import trimesh
from manifold3d import CrossSection, JoinType, Manifold, OpType

from .mesh_io import stl_bytes, to_manifold

GRID = 0.01                 # the inputs snap to this
# ---- material (the design case: PLA, the usual printing plastic; PETG is softer and pulls about 35 % less)
E_FLEX = 3100.0             # MPa, PLA flexural modulus
EPS_ONCE = 0.020            # PLA one-time strain limit: the head pressed flat
EPS_SEAT = 0.014            # sustained strain target: the head while the pin is fitted
MU = 0.35                   # PLA on PLA
# ---- design values (RETURN_SHEET table 1)
F_MID = 23.5                # N: pull in the middle of the seated range (about +-22 % over it)
E_THIN, E_THICK = 0.3, 1.2  # the printed stack may be this much thinner or thicker than 2T (not measured)
STEP = 0.2                  # pull step from one landing to the next (z)
LANDING = 0.8               # landing length = click pitch (x): a multiple of the 0.2 mm layer (the pin prints x-up)
TILT = 0.4                  # rise of each landing towards the wall, over its length
TOOTH = 0.5                 # clip tooth length (x)
D0 = 0.35                   # head deflection at the low end of the seated range
T_MIN = 1.1                 # thinnest section of the head spring (at the feet)
RISE = 1.3                  # free rise of the head spring's underside at the middle
FOOT = 0.3                  # foot beyond the contact point (a 45 deg chamfer)
HEAD_ADD = 12.0             # head length = 0.75 d + this (pins 0.75 d + 14 apart)
NECK_W, NECK_Z = 1.8, 1.0   # neck width along y; the full bar starts this far into the head-side hole
PAD_IN, PAD_W = 1.2, 0.6    # stop pads from w/2 + PAD_IN, PAD_W wide: clear of the hole and its head-side bevel
GROOVE = 1.4                # groove depth into each pin face along the flange
LIP_H = 2.0                 # clip tooth top above the far face; the lip body is two layers lower
LAYER = 0.2
RAIL_W, CLIP_H, BASE_T = 2.7, 4.0, 3.0
CLIP_CLR = 0.3              # lip to groove bottom, per side: a sliding fit between printed parts
CAP, END_CH = 2.0, 0.6      # pin material above the highest roof point; chamfer on the pin's far end
CLIP_CB, CLIP_CT = 0.4, 0.6     # clip bottom and top chamfers
ARCH_POINTS = 80            # the head spring's underside and top: ARCH_POINTS + 1 points from -a to a
BEAM_POINTS = 6001
# ---- the app
PUSH_ROOM = 8.0             # free length above the head of a pin that starts into its hole: a thumb
ACROSS_RATIO = 1.5          # the flange layout keeps 1.5 d across the flange for the pin (wall gap + 0.75 d to the axis)
PLATE_GAP = 4.0             # between pieces on a plate and between fit-test pieces
PLATE_MAX = 170.0           # rows of a plate are at most this wide; larger plates get a warning
FIT_MARGIN = 3.0            # fit-test pieces reach this far past the head's feet along the flange
RIB_OUT, RIB_IN, RIB_H = 2.5, 1.0, 3.0   # the fit test's wall rib: past the wall line, into the piece, above it

D_STOP = D0 + STEP + (TILT - TOOTH * TILT / LANDING)   # head deflection when its stop pads touch the flange
K_SLOPE = math.atan(TILT / LANDING)


def q(v: float) -> float:
    """Snap a size to the 0.01 mm grid (as cutter.GRID)."""
    return round(v / GRID) * GRID


# ---------------------------------------------------------------- the head spring (beam model)
def _thickness(y: np.ndarray, a: float, t0: float) -> np.ndarray:
    """Head spring thickness: t0 sqrt(1 - |y|/a) (about uniform strain), never under T_MIN."""
    y = np.abs(np.asarray(y, float))
    return np.where(y <= a, np.maximum(T_MIN, t0 * np.sqrt(np.clip(1 - y / a, 0, 1))), T_MIN)


def _beam(d: float, t0: float, gap: float):
    """The arch as a beam simply supported at its foot contacts (y = +-a, free to slide), loaded in the middle
    through the rigid neck. The stop pads hang under the arch down to `gap` above the face and thicken it there.
    Returns (t, moment per N in the middle, moment per N at each pad, and the three compliances)."""
    w = 0.75 * d
    a, y0p, y1p = (w + HEAD_ADD) / 2 - FOOT, w / 2 + PAD_IN, w / 2 + PAD_IN + PAD_W
    y = np.linspace(NECK_W / 2, a, BEAM_POINTS)
    zu = RISE * (1 - (y / a) ** 2)
    t = _thickness(y, a, t0) + np.where((y >= y0p) & (y <= y1p), np.maximum(0, zu - gap), 0)
    ei = E_FLEX * d * t ** 3 / 12
    m_mid = (a - y) / 2
    yp = 0.5 * (y0p + y1p)
    m_pad = np.where(y >= yp, a - y, a - yp)
    f_mm = 2 * np.trapezoid(m_mid ** 2 / ei, y)       # middle deflection per N in the middle
    f_pm = np.trapezoid(m_mid * m_pad / ei, y)        # pad deflection per N in the middle
    f_pp = np.trapezoid(m_pad ** 2 / ei, y)           # pad deflection per N at each pad
    return t, m_mid, m_pad, f_mm, f_pm, f_pp


def _head_beam(d: float, t0: float) -> dict:
    """k1: stiffness in the middle before the stop pads touch; gap: the pads' free gap, so they touch at D_STOP;
    k2: stiffness once they touch; eps(P): peak surface strain at a thumb force P."""
    gap = 0.7 * D_STOP
    for _ in range(8):
        t, m_mid, m_pad, f_mm, f_pm, f_pp = _beam(d, t0, gap)
        gap = f_pm / f_mm * D_STOP
    k1 = 1 / f_mm

    def eps(P: float) -> float:                       # past D_STOP the pads take a share
        dP = max(0.0, P - k1 * D_STOP)
        M = P * m_mid - (f_pm / f_pp) * dP * m_pad
        return float(np.max(np.abs(6 * M / (E_FLEX * d * t ** 2))))

    return {"k1": k1, "gap": gap, "ratio": f_pm / f_mm, "k2": 1 / (f_mm - 2 * f_pm ** 2 / f_pp), "eps": eps}


@functools.lru_cache(maxsize=32)
def head(d: float) -> dict:
    """The head spring of a d pin: its middle thickness t0 solved for the stiffness F_MID / (D0 + STEP/2), the
    stop pad gap, and the strains seated (top of the range) and pressed flat."""
    k_target = F_MID / (D0 + STEP / 2)
    lo, hi, t0 = 0.6, 6.0, 0.0
    for _ in range(60):
        t0 = 0.5 * (lo + hi)
        if _head_beam(d, t0)["k1"] < k_target:
            lo = t0
        else:
            hi = t0
    hb = _head_beam(d, t0)
    return {"t0": t0, "k1": hb["k1"], "gap": hb["gap"], "ratio": hb["ratio"], "k2": hb["k2"],
            "eps_seat": hb["eps"](hb["k1"] * (D0 + STEP)), "eps_press": hb["eps"](hb["k1"] * D_STOP)}


# ---------------------------------------------------------------- sizes
@dataclass(frozen=True)
class PinSpec:
    """One pin and its clip: size d (across the flange), grip G (both flange halves, 2 T) and the extra hole
    size. Hashable: the cache key of the solids and the group key of the fit tests."""

    d: float
    grip: float
    hole_clearance: float       # the hole is the bar grown by this (in total) on each axis

    # ---- pin and head
    @property
    def w(self) -> float:
        """Bar size along the flange."""
        return 0.75 * self.d

    @property
    def c_out(self) -> float:
        """Corner bevels on the outer-edge side (+x)."""
        return 0.05 * self.d

    @property
    def c_wall(self) -> float:
        """The bigger corner bevels on the wall side (-x): the one-way key, and the face the pin prints on."""
        return 0.15 * self.d

    @property
    def head_len(self) -> float:
        return self.w + HEAD_ADD

    @property
    def a(self) -> float:
        """Half span of the head spring, to its foot contacts."""
        return self.head_len / 2 - FOOT

    @property
    def pad_y(self) -> tuple[float, float]:
        return self.w / 2 + PAD_IN, self.w / 2 + PAD_IN + PAD_W

    @property
    def t0(self) -> float:
        return head(self.d)["t0"]

    @property
    def head_h(self) -> float:
        """How far the relaxed head stands above the head-side face."""
        return RISE + self.t0

    # ---- steps
    @property
    def e_tooth(self) -> float:
        """Contact (the tooth's back edge) below a landing's corner."""
        return TOOTH * TILT / LANDING

    @property
    def n_pk(self) -> int:
        """Landings: as many as the stack range needs plus one, if the bar has room."""
        room = int(math.floor((self.d - 0.4) / LANDING + 1e-9))
        need = int(math.ceil((E_THIN + E_THICK) / STEP - 1e-9)) + 1
        return min(room, need + 1)

    @property
    def steps_fit(self) -> bool:
        room = int(math.floor((self.d - 0.4) / LANDING + 1e-9))
        return room >= int(math.ceil((E_THIN + E_THICK) / STEP - 1e-9)) + 1

    @property
    def spare(self) -> float:
        return max(0.0, ((self.n_pk - 1) * STEP - E_THIN - E_THICK) / 2)

    @property
    def shift(self) -> float:
        """Landings start from the wall-side face (every corner on a layer boundary), moved outward by the spare
        room in whole layers (a shorter clip)."""
        return LAYER * math.floor((self.d - 0.8 - self.n_pk * LANDING) / LAYER + 1e-9)

    def x_corner(self, k: int) -> float:
        """Wall-side end (the corner) of landing k; k = 0 is the outermost one, for the thickest stack."""
        return -self.d / 2 + 0.4 + self.shift + (self.n_pk - 1 - k) * LANDING

    @property
    def x_in(self) -> float:
        return self.x_corner(0) + LANDING

    @property
    def c0(self) -> float:
        """Corner height of landing 0, pin frame."""
        return self.grip + E_THICK + self.spare + LIP_H - D0 - STEP + self.e_tooth

    def corner_z(self, k: int) -> float:
        return self.c0 - k * STEP

    @property
    def z_floor(self) -> float:
        return self.grip - E_THIN - self.spare - D_STOP - 0.3

    @property
    def z_end(self) -> float:
        return self.c0 + CAP

    @property
    def length(self) -> float:
        """Whole pin, head top to far end (relaxed)."""
        return self.z_end + self.head_h

    # ---- clip
    @property
    def y_lip0(self) -> float:
        return self.w / 2 - GROOVE + CLIP_CLR

    @property
    def y_rail0(self) -> float:
        return self.w / 2 + max(0.45, self.hole_clearance / 2 + 0.2)

    @property
    def y_rail1(self) -> float:
        return self.y_rail0 + RAIL_W

    @property
    def rail_len(self) -> float:
        """Clip, tooth front to base."""
        return (self.d / 2 + 0.6) - self.x_corner(self.n_pk - 1)

    @property
    def clip_len(self) -> float:
        return self.rail_len + BASE_T

    @property
    def clip_wid(self) -> float:
        return 2 * self.y_rail1

    # ---- the app
    @property
    def hole_d(self) -> float:
        """Hole size across the flange (the bar's d plus the extra size)."""
        return q(self.d + self.hole_clearance)

    @property
    def hole_w(self) -> float:
        """Hole size along the flange."""
        return q(self.w + self.hole_clearance)

    @property
    def across(self) -> float:
        """Room the flange layout keeps across the flange for a pin (as the bolts' washer diameter)."""
        return q(ACROSS_RATIO * self.d)

    @property
    def protrusion(self) -> float:
        """How far a pin stands out of a flange face: the head, or the far end past the thinnest stack with the
        head pressed flat."""
        return max(self.head_h, self.far_reach)

    @property
    def insert_room(self) -> float:
        """Free length the head side needs along the axis: the whole pin, standing in line before it goes in,
        plus PUSH_ROOM for a thumb on its head."""
        return q(self.length + PUSH_ROOM)

    def head_box(self, margin: float = 0.0) -> tuple[float, float, float, float]:
        """(x0, x1, y0, y1) of the head on the head-side face."""
        return (-self.d / 2 - margin, self.d / 2 + margin, -self.head_len / 2 - margin, self.head_len / 2 + margin)

    def clip_box(self, margin: float = 0.0) -> tuple[float, float, float, float]:
        """(x0, x1, y0, y1) the far side needs on the far face: the pin's end, and the path of the clip from the
        outside, where it starts with its tooth front just past the pin, to its deepest landing."""
        return (-self.d / 2 - margin, self.d / 2 + 0.6 + self.clip_len + margin,
                -self.y_rail1 - margin, self.y_rail1 + margin)

    @property
    def far_reach(self) -> float:
        """How far the pin's end stands past the far face at most: the thinnest stack, the head pressed flat."""
        return self.z_end - (self.grip - E_THIN) + D_STOP

    @property
    def far_room(self) -> float:
        """Free length the far side needs along the axis at the least: the pin's end, plus 0.5 mm."""
        return q(self.far_reach + 0.5)

    def seat_box(self) -> tuple[float, float, float, float]:
        """(x0, x1, y0, y1) of far face the clip bears on next to the pin: it must be flange."""
        return (-self.d / 2, self.d / 2 + 0.6, -self.y_rail1, self.y_rail1)

    @property
    def shape(self) -> tuple[float, float, float]:
        """What the printed pin and clip depend on (the extra hole size moves the clip's rails only past 0.5)."""
        return (self.d, self.grip, round(self.y_rail0, 6))


# ---------------------------------------------------------------- use: where the clip stops, forces
def seat(spec: PinSpec, stack_dev: float) -> tuple[int, float] | None:
    """Head pressed flat (deflection D_STOP): the teeth pass onto landing k if their top fits under that
    landing's low end; the clip stops in the corner of the deepest such landing. Returns (k, head deflection
    after letting go), or None for a stack outside the range."""
    s = spec.grip + stack_dev
    top = s + LIP_H - D_STOP
    ok = [k for k in range(spec.n_pk) if top <= spec.corner_z(k) - TILT + 1e-9]
    if not ok:
        return None
    k = max(ok)
    return k, s + LIP_H - (spec.corner_z(k) - spec.e_tooth)


@functools.lru_cache(maxsize=64)
def mechanics(spec: PinSpec) -> dict:
    """Pull on the pin at the thin, designed and thick stack, the thumb force to press the head flat, the pull
    it takes to drag a clip out without pressing the head, and the head strains. Beam model, PLA."""
    h = head(spec.d)
    k1 = h["k1"]
    tt = math.tan(K_SLOPE)
    pulls, holds = {}, []
    for name, dev in (("thin", -E_THIN), ("designed", 0.0), ("thick", E_THICK)):
        r = seat(spec, dev)
        pulls[name] = None if r is None else k1 * r[1]
        if r is not None:
            top = k1 * (r[1] + TILT - spec.e_tooth)       # the spring at the end of the climb
            holds.append(top * ((tt + MU) / (1 - MU * tt) + MU))
    return {"t0": h["t0"], "stiffness": k1, "pad_gap": h["gap"], "pull_range": (k1 * D0, k1 * (D0 + STEP)),
            "pull": pulls, "press": k1 * D_STOP, "hold": min(holds) if holds else 0.0,
            "strain_seated": h["eps_seat"], "strain_pressed": h["eps_press"]}


def problems(spec: PinSpec) -> list[str]:
    """The design's own checks (its asserts), as short texts; empty when the pin works."""
    out = []
    h = head(spec.d)
    if not spec.steps_fit:
        out.append("the pin is too small for the stack range")
    if h["t0"] < T_MIN - 1e-3:
        out.append("the head spring would be thinner than its minimum")
    if spec.z_floor <= spec.grip / 2 + 0.5:
        out.append("the flange is too thin for the groove floor")
    if spec.pad_y[0] <= spec.w / 2 + spec.hole_clearance / 2 + 0.8:
        out.append("the stop pads would sit over the hole")
    if h["eps_seat"] > EPS_SEAT + 1e-4:
        out.append(f"the head strains {100 * h['eps_seat']:.2f} % while fitted")
    if h["eps_press"] > EPS_ONCE + 1e-4:
        out.append(f"the head strains {100 * h['eps_press']:.2f} % when pressed flat")
    return out


# ---------------------------------------------------------------- 2D helpers
def _ccw(pts) -> np.ndarray:
    """Points as a counterclockwise polygon (positive area for CrossSection)."""
    p = np.asarray(pts, float)
    x, y = p[:, 0], p[:, 1]
    return p if np.dot(x, np.roll(y, -1)) - np.dot(np.roll(x, -1), y) > 0 else p[::-1].copy()


def _cs(*polys) -> CrossSection:
    """Union of polygons: each made counterclockwise, overlaps count once (the positive fill rule)."""
    return CrossSection([_ccw(p) for p in polys])


def _along_x(cs: CrossSection, x0: float, x1: float) -> Manifold:
    """A (y, z) profile extruded over x0..x1. (u, v, w) -> (x0 + w, u, v) is a rotation, never a mirror."""
    return cs.extrude(x1 - x0).transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def _along_y(cs: CrossSection, y0: float, y1: float) -> Manifold:
    """An (x, z) profile extruded over y0..y1: (u, v, w) -> (u, y1 - w, v), a rotation."""
    return cs.extrude(y1 - y0).transform(np.array([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]], float))


def _hull(*rings: tuple) -> Manifold:
    """Convex hull of planar point rings, each (points (n, 2), z)."""
    return Manifold.hull_points(np.vstack([np.c_[np.asarray(p, float), np.full(len(p), z)] for p, z in rings]))


def bar_section(spec: PinSpec, extra: float = 0.0) -> np.ndarray:
    """The bar's section in its xy plane, grown by extra/2 on every side with mitred corners (the hole when
    extra = the extra hole size). Small bevels on the outer-edge side (+x), big ones on the wall side."""
    h = extra / 2
    d2, w2, c, k = spec.d / 2 + h, spec.w / 2 + h, spec.c_out, spec.c_wall
    t = h * (2 - math.sqrt(2))              # how far a mitred offset moves the ends of a 45 deg bevel
    return np.array([(d2 - c - t, -w2), (d2, -w2 + c + t), (d2, w2 - c - t), (d2 - c - t, w2),
                     (-d2 + k + t, w2), (-d2, w2 - k - t), (-d2, -w2 + k + t), (-d2 + k + t, -w2)], float)


def _crect(x0: float, x1: float, y0: float, y1: float, cf: float, cb: float) -> np.ndarray:
    """Rectangle with 45 deg corner cuts cf on its two x0 corners and cb on its two x1 corners."""
    pts = [(x0 + cf, y0), (x1 - cb, y0), (x1, y0 + cb), (x1, y1 - cb), (x1 - cb, y1), (x0 + cf, y1),
           (x0, y1 - cf), (x0, y0 + cf)]
    out = [p for i, p in enumerate(pts) if np.hypot(*np.subtract(p, pts[i - 1])) > 1e-9]
    return np.array(out, float)


def _inset(pts: np.ndarray, c: float) -> np.ndarray:
    """A convex polygon moved in by c (sharp corners: a convex polygon's inward offset)."""
    out = CrossSection([_ccw(pts)]).offset(-c, JoinType.Miter)
    return np.vstack(out.to_polygons())


def _chamfered_prism(pts: np.ndarray, h: float, cb: float, ct: float) -> Manifold:
    """A convex outline extruded to h with 45 deg chamfers cb at the bottom and ct at the top."""
    return _hull((_inset(pts, cb), 0.0), (pts, cb), (pts, h - ct), (_inset(pts, ct), h))


# ---------------------------------------------------------------- solids
def head_profile(spec: PinSpec) -> CrossSection:
    """The head in the yz plane, free state: the arch (underside -RISE (1 - (y/a)^2), then a 45 deg chamfer to
    |y| = a + FOOT; top = underside - t(y)), the two stop pads hanging under it, and the neck."""
    a, t0 = spec.a, spec.t0
    ys = np.concatenate([[-(a + FOOT)], np.linspace(-a, a, ARCH_POINTS + 1), [a + FOOT]])
    inner = np.abs(ys) <= a
    zu = np.where(inner, -RISE * (1 - (ys / a) ** 2), -(np.abs(ys) - a))
    zt = np.where(inner, -RISE * (1 - (ys / a) ** 2) - _thickness(ys, a, t0), -T_MIN)
    arch = np.vstack([np.c_[ys, zu], np.c_[ys[::-1], zt[::-1]]])
    y0p, y1p = spec.pad_y
    gap = head(spec.d)["gap"]
    z_top = -RISE * (1 - (y0p / a) ** 2) - 0.2                 # the pads reach 0.2 mm into the arch
    pads = [np.array([(s * y0p, z_top), (s * y1p, z_top), (s * y1p, -gap), (s * y0p, -gap)]) for s in (1, -1)]
    neck = np.array([(-NECK_W / 2, -RISE - 0.2), (NECK_W / 2, -RISE - 0.2), (NECK_W / 2, NECK_Z + 0.2),
                     (-NECK_W / 2, NECK_Z + 0.2)])
    return _cs(arch, *pads, neck)


def roof_points(spec: PinSpec) -> np.ndarray:
    """Roof of each groove in the xz plane (pin frame), from the outer edge (+x) towards the wall (-x)."""
    pts = [(spec.d / 2 + 0.5, spec.c0 - TILT), (spec.x_in, spec.c0 - TILT)]
    for k in range(spec.n_pk):
        xc = spec.x_corner(k)
        pts.append((xc, spec.corner_z(k)))                         # landing k rises to its corner
        low = spec.corner_z(k + 1) - TILT if k < spec.n_pk - 1 else spec.corner_z(k) - TILT - STEP
        pts.append((xc, low))                                      # vertical riser
    pts.append((-spec.d / 2 - 0.5, pts[-1][1]))
    return np.array(pts, float)


@functools.lru_cache(maxsize=16)
def pin_solid(spec: PinSpec) -> Manifold:
    """One pin in its frame, free state (module docstring). Manifold is immutable, so caching is safe."""
    d, ze = spec.d, spec.z_end
    head_ = _along_x(head_profile(spec), -d / 2, d / 2)
    bar = bar_section(spec)
    body = _hull((bar, NECK_Z), (bar, ze - END_CH), (_inset(bar, END_CH), ze))
    roof = roof_points(spec)
    prof = CrossSection([_ccw(np.vstack([[(d / 2 + 0.5, spec.z_floor)], roof, [(-d / 2 - 0.5, spec.z_floor)]]))])
    y_in, y_out = spec.w / 2 - GROOVE, spec.w / 2 + 1.0
    grooves = Manifold.batch_boolean([_along_y(prof, y_in, y_out), _along_y(prof, -y_out, -y_in)], OpType.Add)
    return head_ + (body - grooves)


@functools.lru_cache(maxsize=16)
def clip_solid(spec: PinSpec) -> Manifold:
    """One clip in its frame, which is its print position: two rails with a lip each (the lips run in the
    pin's grooves, a tooth at their front end), joined by a base. The lips' inner bottom edges get a small
    chamfer against the first layer's squish (they run 0.15 mm from the pin's core)."""
    rl, y0, y1, yl = spec.rail_len, spec.y_rail0, spec.y_rail1, spec.y_lip0
    parts = [_chamfered_prism(_crect(0.0, rl + 0.5, s * y0 if s > 0 else -y1, y1 if s > 0 else -y0, 0.8, 0.0),
                              CLIP_H, CLIP_CB, CLIP_CT) for s in (1, -1)]
    parts.append(_chamfered_prism(_crect(rl, spec.clip_len, -y1, y1, 0.0, 1.0), CLIP_H, CLIP_CB, CLIP_CT))
    body = LIP_H - 2 * LAYER
    lip = CrossSection([_ccw([(0, 0), (rl + 0.3, 0), (rl + 0.3, body), (TOOTH, body), (TOOTH, LIP_H), (0, LIP_H)])])
    parts += [_along_y(lip, yl, y0 + 0.3), _along_y(lip, -y0 - 0.3, -yl)]
    clip = Manifold.batch_boolean(parts, OpType.Add)
    cutters = [_along_x(CrossSection([_ccw([(s * yl - 0.5, -0.1), (s * yl + 0.5, -0.1), (s * yl, 0.4)])]),
                        -1.0, rl - 0.5) for s in (1, -1)]
    return clip - Manifold.batch_boolean(cutters, OpType.Add)


def print_pose(spec: PinSpec) -> np.ndarray:
    """3x4 matrix: pin frame -> print position. The pin lies on its wall-side face (x = -d/2 on the sheet), its
    axis along print X with the head at X = 0: (x, y, z) -> (z + head height, -y, x + d/2), a rotation."""
    return np.array([[0, 0, 1, spec.head_h], [0, -1, 0, 0], [1, 0, 0, spec.d / 2]], float)


def seated_clip(spec: PinSpec, stack_dev: float, k: int | None = None) -> Manifold:
    """The clip in the pin frame where it sits in landing k (default: where it stops for this stack), on the far
    face of a stack 2T + stack_dev. For checks and pictures."""
    k = seat(spec, stack_dev)[0] if k is None else k
    return clip_solid(spec).translate((spec.x_corner(k), 0.0, spec.grip + stack_dev))


def plate(spec: PinSpec, count: int) -> Manifold:
    """`count` pins, each with its clip beside it, in rows at most PLATE_MAX wide, PLATE_GAP apart (one body per
    piece)."""
    row = max(spec.head_len, spec.clip_wid)
    pair = [pin_solid(spec).transform(print_pose(spec)).translate((0.0, row / 2, 0.0)),
            clip_solid(spec).translate((spec.length + PLATE_GAP, row / 2, 0.0))]
    lx = spec.length + PLATE_GAP + spec.clip_len + PLATE_GAP
    ly = row + PLATE_GAP
    most = max(1, int((PLATE_MAX + PLATE_GAP) // lx))
    cols = min(most, max(1, math.ceil(math.sqrt(count * ly / lx))))
    return Manifold.compose([m.translate((q(k % cols * lx), q(k // cols * ly), 0.0))
                             for k in range(count) for m in pair])      # disjoint copies: no boolean


def hole_cutter(spec: PinSpec, thickness: float, head_side: int) -> Manifold:
    """What the flange loses for one pin, in plane coordinates with the pin's x (outward) along plane x (the
    caller turns it): the keyed bar hole through both halves, a 0.6 mm 45 deg bevel on the head-side face (room
    for the neck), and a 0.3 mm bevel at the cut face of both halves (first-layer squish) with a 0.1 mm band
    straight across z = 0, so the split cuts it squarely and no face lies on the plane. The far face keeps a
    sharp edge: the clip's rails bear next to it. head_side +1 = side A (z > 0), -1 = side B."""
    T, s, hc = thickness, head_side, spec.hole_clearance
    hole, inner = bar_section(spec, hc), bar_section(spec, hc - 0.1)
    band, flare = bar_section(spec, hc + 0.6), bar_section(spec, hc + 2.2)
    through = _hull((hole, -T - 1), (hole, T + 1))
    bevel = _hull((inner, s * (T - 0.65)), (flare, s * (T + 0.5)))
    joint = _hull((inner, -0.4), (band, -0.05), (band, 0.05), (inner, 0.4))
    return Manifold.batch_boolean([through, bevel, joint], OpType.Add)


def fit_test(spec: PinSpec, thickness: float) -> Manifold:
    """Two flange pieces with one pin hole, split as the app splits (union first, split last), both lying cut
    face down, and one pin and one clip in print position. The pieces are as wide as the flange (the wall at
    x = -(0.75 d + 1), the outer edge at 0.75 d + 2) and reach FIT_MARGIN past the head's feet. Each piece has a
    rib on its wall side, standing up past its outer face, as the wall does on the mold: with the ribs on the
    same side the keyed holes line up. Assembled: the two faces that lay on the print sheet go together, the
    piece with the bevelled hole on top; the pin goes in from there, its big bevels towards the ribs; the clip
    slides in under the lower piece from the edge away from the ribs."""
    T = thickness
    x0, x1 = -(0.75 * spec.d + 1.0), 0.75 * spec.d + 2.0
    half = spec.head_len / 2 + FIT_MARGIN
    stack = Manifold.cube((x1 - x0, 2 * half, 2 * T)).translate((x0, -half, -T)) - hole_cutter(spec, T, 1)
    a, b = stack.split_by_plane((0.0, 0.0, 1.0), 0.0)
    rib = Manifold.cube((RIB_OUT + RIB_IN, 2 * half, T + RIB_H))
    a = a + rib.translate((x0 - RIB_OUT, -half, 0.0))
    b = b + rib.translate((x0 - RIB_OUT, -half, -T - RIB_H))
    flip = np.array([[1, 0, 0, 0], [0, -1, 0, 0], [0, 0, -1, 0]], float)      # 180 deg about x: cut face down
    row = 2 * half + PLATE_GAP + max(spec.head_len, spec.clip_wid) / 2      # centre line of the pin and clip
    piece = RIB_OUT + (x1 - x0)
    return Manifold.compose([
        a.translate((RIB_OUT - x0, half, 0.0)),
        b.transform(flip).translate((RIB_OUT - x0 + piece + PLATE_GAP, half, 0.0)),
        pin_solid(spec).transform(print_pose(spec)).translate((0.0, row, 0.0)),
        clip_solid(spec).translate((spec.length + PLATE_GAP, row, 0.0))])


@functools.lru_cache(maxsize=16)
def pin_ok(spec: PinSpec) -> bool:
    """The pin and the clip in print position each stay watertight after STL export and reload, as one body of
    genus 0."""
    try:
        for one in (pin_solid(spec).transform(print_pose(spec)), clip_solid(spec)):
            tm = trimesh.load_mesh(io.BytesIO(stl_bytes(one)), file_type="stl")
            if not (tm.is_watertight and len(to_manifold(tm).decompose()) == 1 and one.genus() == 0):
                return False
        return True
    except Exception:  # noqa: BLE001 - any failure means the pin needs a look
        return False
