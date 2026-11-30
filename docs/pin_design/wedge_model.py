"""Flange pin with a spring head + edge clip, for the Flange Cutter app: formulas, beam model, 2D profiles.

Reference for porting (brief section 7). The .scad (flange_pin_clip.scad) uses the same formulas.

Frame (brief section 7): pin axis +z; head underside (head-side face) at z = 0; far face at z = G = 2T (nominal);
y along the flange; x across it, outward (towards the flange's outer edge) = +x; the mold wall is at -x.
Pin coordinates are the pin's own frame in its FREE state (head spring relaxed). When the joint is closed the pin is
pulled +z by the head deflection dh; in the pin frame the flanges then sit dh lower.

How it works. The pin head is an arch (a flat spring along the flange). The far end of the pin has a groove in each
flat (the faces along the flange). The roof of each groove is a staircase going down towards the wall: landings
0.8 mm long, each tilted so it rises towards the wall, with a vertical riser at its wall end. The clip slides in
from the flange's outer edge; a small tooth at the front of each of its two lips runs under a roof.
Use: press the head flat (its stop pads touch the flange), push the clip in until it stops (its tooth meets a riser
it cannot pass), let go of the head while keeping the clip pushed in. The roof comes down on the tooth, in the
corner of that landing. Pull = head spring force, set by the landing's height: 18-29 N for any stack in the envelope.
To loosen, the tooth would have to climb its tilted landing against the spring (spring-held lock, like the
prototype's bump); to tighten further it would have to pass a vertical riser (blocked). Remove: press the head flat
(the roof lifts off the tooth) and pull the clip out.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

MATERIALS = {  # flexural modulus (MPa), one-time strain limit, sustained (seated) target, friction (same material)
    "PLA": dict(E=3100.0, eps_once=0.020, eps_seat=0.014, mu=0.35),
    "PETG": dict(E=2000.0, eps_once=0.035, eps_seat=0.022, mu=0.40),
}


@dataclass
class Spec:
    # ---- inputs from the app / Customizer
    d: float = 8.0          # pin size across the flange (x) - the app's pin size
    T: float = 6.0          # flange thickness of each half (G = 2T)
    hc: float = 0.3         # extra hole size (total, app setting)
    e_thin: float = 0.3     # the printed stack may be this much thinner than 2T
    e_thick: float = 1.2    # ... or this much thicker
    material: str = "PLA"
    F_mid: float = 23.5     # pull in the middle of the seated range (N)

    # ---- fixed design values (mm) - Customizer "Advanced"
    p: float = 0.20         # pull step from one landing to the next (z)
    lam: float = 0.8        # landing length = click pitch (x); a multiple of the 0.2 mm layer (pin prints x-up)
    tilt: float = 0.4       # rise of each landing towards the wall (z) over its length
    tooth: float = 0.5      # clip tooth length (x)
    d0: float = 0.35        # head deflection at the low end of the seated range
    t_min: float = 1.1      # thinnest section of the head spring (at the feet)
    rise: float = 1.3       # free rise of the head spring underside at the middle
    foot: float = 0.3       # foot pad beyond the contact point
    head_add: float = 12.0  # head length = w + head_add (18 mm at d = 8 -> pins 20 mm apart)
    neck_w: float = 1.8     # neck width along y (frees the spring's middle)
    neck_z: float = 1.0     # the full bar starts this far into the head-side hole
    g: float = 1.4          # groove depth into each flat (y)
    lip_h: float = 2.0      # clip tooth top above the far face; lip body is 2 layers lower
    rail_w: float = 2.7     # clip rail width (y)
    rail_h: float = 4.0     # clip height
    base_t: float = 3.0     # clip base thickness (x)
    clr: float = 0.30       # lip to groove-bottom clearance (y): MSF sliding fit, printed-printed
    cap: float = 2.0        # pin material above the highest roof point
    end_ch: float = 0.6     # chamfer on the pin's far end
    t0: float = 0.0         # head spring thickness at the middle (solved)

    # ---- derived: pin and head
    @property
    def G(self): return 2 * self.T
    @property
    def w(self): return 0.75 * self.d                 # bar size along the flange
    @property
    def c(self): return 0.05 * self.d                 # corner bevel, outer-edge side (+x; top when printed)
    @property
    def c_key(self): return 0.15 * self.d             # bigger bevel on the wall side (-x; print bed side): one-way key
    @property
    def b(self): return self.d                        # head spring width (x)
    @property
    def head_len(self): return self.w + self.head_add
    @property
    def a(self): return self.head_len / 2 - self.foot  # half span to the foot contacts
    @property
    def pad_y0(self): return self.w / 2 + 1.2          # stop pads clear the hole and its 0.6 mm head-side bevel
    @property
    def pad_y1(self): return self.pad_y0 + 0.6
    @property
    def mat(self): return MATERIALS[self.material]

    # ---- derived: steps
    @property
    def e_tooth(self): return self.tooth * self.tilt / self.lam   # contact (tooth back edge) below the corner
    @property
    def h_eff(self): return self.tilt - self.e_tooth              # climb needed to loosen = "click height"
    @property
    def d_stop(self): return self.d0 + self.p + self.h_eff        # head deflection when its stop pads touch
    @property
    def seat_range(self): return (self.d0, self.d0 + self.p)
    @property
    def R(self): return self.e_thin + self.e_thick
    @property
    def n_pk(self):                                   # landings: room in the bar, capped at need + 1
        room = int(math.floor((self.d - 0.4) / self.lam + 1e-9))
        need = int(math.ceil(self.R / self.p - 1e-9)) + 1
        return min(room, need + 1)
    @property
    def spare(self): return max(0.0, ((self.n_pk - 1) * self.p - self.R) / 2)
    # landings are placed from the wall-side face so that every corner falls on a layer boundary (the pin prints
    # on its wall-side face), then moved towards the outer edge by any spare room, in whole layers (shorter clip)
    @property
    def shift(self): return 0.2 * math.floor((self.d - 0.8 - self.n_pk * self.lam) / 0.2 + 1e-9)
    def x_corner(self, k): return -self.d / 2 + 0.4 + self.shift + (self.n_pk - 1 - k) * self.lam   # wall-side end
    @property
    def x_in(self): return self.x_corner(0) + self.lam  # outer (+x) end of landing 0
    @property
    def C0(self):                                     # corner level of landing 0 (pin frame)
        return self.G + self.e_thick + self.spare + self.lip_h - self.d0 - self.p + self.e_tooth
    def C(self, k): return self.C0 - k * self.p
    @property
    def z_floor(self): return self.G - self.e_thin - self.spare - self.d_stop - 0.3
    @property
    def z_end(self): return self.C0 + self.cap

    # ---- derived: clip
    @property
    def y_lip0(self): return self.w / 2 - self.g + self.clr
    @property
    def y_rail0(self): return self.w / 2 + max(0.45, self.hc / 2 + 0.2)
    @property
    def y_rail1(self): return self.y_rail0 + self.rail_w
    @property
    def rail_len(self): return (self.d / 2 + 0.6) - self.x_corner(self.n_pk - 1)   # tooth front to base
    @property
    def clip_len(self): return self.rail_len + self.base_t
    @property
    def clip_wid(self): return 2 * self.y_rail1
    @property
    def pin_len(self): return self.z_end + self.rise + self.t0

    def solve_t0(self):
        k_target = self.F_mid / (self.d0 + self.p / 2)
        lo, hi = 0.6, 6.0
        for _ in range(60):
            self.t0 = 0.5 * (lo + hi)
            if head_beam(self)["k1"] < k_target: lo = self.t0
            else: hi = self.t0
        return self


# ---------------------------------------------------------------- head spring beam model
def thickness(s: Spec, y):
    y = np.abs(np.asarray(y, float))
    return np.where(y <= s.a, np.maximum(s.t_min, s.t0 * np.sqrt(np.clip(1 - y / s.a, 0, 1))), s.t_min)


def _beam(s: Spec, gap: float, n: int = 6001):
    """Arch as a beam simply supported at the foot contacts (y = +-a, free to slide), centre load P through a rigid
    neck (|y| < neck_w/2). The stop pads hang under the arch down to 'gap' above the face; they thicken it locally."""
    E, a, b = s.mat["E"], s.a, s.b
    y = np.linspace(s.neck_w / 2, a, n)
    zu = s.rise * (1 - (y / a) ** 2)                      # height of the arch underside above the face
    t = thickness(s, y) + np.where((y >= s.pad_y0) & (y <= s.pad_y1), np.maximum(0, zu - gap), 0)
    EI = E * b * t ** 3 / 12
    m_mid = (a - y) / 2                                   # moment for 1 N total at the middle
    yp = 0.5 * (s.pad_y0 + s.pad_y1)
    m_pad = np.where(y >= yp, a - y, a - yp)              # moment for 1 N at each pad
    f_mm = 2 * np.trapezoid(m_mid ** 2 / EI, y)           # middle deflection per N at the middle
    f_pm = np.trapezoid(m_mid * m_pad / EI, y)            # pad deflection per N at the middle
    f_pp = np.trapezoid(m_pad ** 2 / EI, y)               # pad deflection per N at each pad
    return y, t, m_mid, m_pad, f_mm, f_pm, f_pp


def head_beam(s: Spec) -> dict:
    """k1: stiffness at the middle before the stop pads touch; ratio: pad deflection / middle deflection;
    gap: free pad gap so the pads touch at d_stop; k2: stiffness once the pads touch; eps_per_N: peak surface
    strain per N before the pads touch; press_2pct: thumb force at which the strain reaches the one-time limit."""
    gap = 0.7 * s.d_stop
    for _ in range(8):
        y, t, m_mid, m_pad, f_mm, f_pm, f_pp = _beam(s, gap)
        gap = f_pm / f_mm * s.d_stop
    E, b = s.mat["E"], s.b
    k1 = 1 / f_mm
    def eps(P):                                           # peak strain at thumb force P (pads take a share past d_stop)
        dP = max(0.0, P - k1 * s.d_stop)
        M = P * m_mid - (f_pm / f_pp) * dP * m_pad
        return float(np.max(np.abs(6 * M / (E * b * t ** 2))))
    lim = next((P for P in np.arange(k1 * s.d_stop, 400, 0.5) if eps(P) > s.mat["eps_once"]), 400.0)
    return dict(k1=k1, ratio=f_pm / f_mm, gap=gap, k2=1 / (f_mm - 2 * f_pm ** 2 / f_pp),
                eps_per_N=eps(1.0), eps=eps, press_limit=float(lim))


# ---------------------------------------------------------------- 2D profiles (for the port)
def head_profile(s: Spec, n: int = 80):
    """Head outline in the yz plane (pin frame, free state), extruded over x = -d/2..d/2. Same as head2d() in the .scad.
    Returns (arch, pads, neck, gap): closed point lists. Arch: underside z = -rise*(1-(y/a)^2) for |y| <= a, then a
    45 deg chamfer to |y| = a + foot; top = underside - t(y) for |y| <= a, -t_min beyond. Points: y = -(a+foot),
    then n + 1 points evenly from -a to a (spacing 2a/n = 0.21 mm at d 8), then a + foot."""
    a, f = s.a, s.foot
    ys = np.concatenate([[-(a + f)], np.linspace(-a, a, n + 1), [a + f]])
    zu = np.where(np.abs(ys) <= a, -s.rise * (1 - (ys / a) ** 2), -(np.abs(ys) - a))
    zt = np.where(np.abs(ys) <= a, -s.rise * (1 - (ys / a) ** 2) - thickness(s, ys), -s.t_min)
    arch = list(zip(ys, zu)) + list(zip(ys[::-1], zt[::-1]))
    gap = head_beam(s)["gap"]
    z_top = -s.rise * (1 - (s.pad_y0 / a) ** 2) - 0.2          # pads reach 0.2 mm into the arch
    pads = [[(sg * s.pad_y0, z_top), (sg * s.pad_y1, z_top), (sg * s.pad_y1, -gap), (sg * s.pad_y0, -gap)] for sg in (1, -1)]
    neck = [(-s.neck_w / 2, -s.rise - 0.2), (s.neck_w / 2, -s.rise - 0.2), (s.neck_w / 2, s.neck_z + 0.2),
            (-s.neck_w / 2, s.neck_z + 0.2)]
    return arch, pads, neck, gap


def bar_section(s: Spec, extra: float = 0.0):
    """Bar section (xy), and the hole when extra = the app's extra hole size (offset by extra/2, mitred corners)."""
    h = extra / 2
    d2, w2, c, k = s.d / 2 + h, s.w / 2 + h, s.c, s.c_key
    t = h * (2 - math.sqrt(2))                                  # mitred offset (OpenSCAD offset(delta)) of the 45 deg bevels
    return [(d2 - c - t, -w2), (d2, -w2 + c + t), (d2, w2 - c - t), (d2 - c - t, w2),
            (-d2 + k + t, w2), (-d2, w2 - k - t), (-d2, -w2 + k + t), (-d2 + k + t, -w2)]


def roof_points(s: Spec):
    """Roof of each groove in the xz plane (pin frame), from the outer edge (+x) towards the wall (-x)."""
    pts = [(s.d / 2 + 0.5, s.C0 - s.tilt), (s.x_in, s.C0 - s.tilt)]
    for k in range(s.n_pk):
        xc = s.x_corner(k)
        pts.append((xc, s.C(k)))                                   # landing k rises to its corner
        nxt = s.C(k + 1) - s.tilt if k < s.n_pk - 1 else s.C(k) - s.tilt - s.p
        pts.append((xc, nxt))                                      # vertical riser
    pts.append((-s.d / 2 - 0.5, pts[-1][1]))
    return pts


def clip_lip_profile(s: Spec):
    """Lip side profile in the xz plane, clip frame (x' = 0 at the tooth front, z' = 0 on the far face)."""
    body = s.lip_h - 0.4
    return [(0, 0), (s.rail_len + 0.3, 0), (s.rail_len + 0.3, body), (s.tooth, body), (s.tooth, s.lip_h), (0, s.lip_h)]


# ---------------------------------------------------------------- use: where the clip stops, forces
def seat(s: Spec, stack_dev: float):
    """Head pressed flat (dh = d_stop): the tooth passes onto landing k if its top fits under the landing's low end.
    The clip stops in the corner of the deepest such landing; after letting go, dh = S + lip_h - (C(k) - e)."""
    S = s.G + stack_dev
    top_pressed = S + s.lip_h - s.d_stop
    k_ok = [k for k in range(s.n_pk) if top_pressed <= s.C(k) - s.tilt + 1e-9]
    if not k_ok:
        return None
    k = max(k_ok)
    return k, S + s.lip_h - (s.C(k) - s.e_tooth)


def forces(s: Spec, stack_dev: float):
    hb = head_beam(s)
    k1, mu = hb["k1"], s.mat["mu"]
    r = seat(s, stack_dev)
    if r is None:
        return None
    k, dh = r
    F = k1 * dh
    th = math.atan(s.tilt / s.lam)
    tt = math.tan(th)
    F_top = k1 * (dh + s.h_eff)                      # spring force at the end of the climb
    hold = F_top * ((tt + mu) / (1 - mu * tt) + mu)  # pull needed to drag the clip out without pressing the head
    press = k1 * s.d_stop                            # thumb on the head until the pads touch
    x_tooth = s.x_corner(k)
    out_edge = x_tooth + s.clip_len - (0.75 * s.d + 2.0)   # clip end past the flange edge (axis-to-edge 0.75d + 2)
    return dict(landing=k, clicks=k + 1, dh=dh, F=F, press=press, hold=hold, out_edge=out_edge,
                eps_seat=hb["eps_per_N"] * F, eps_press=hb["eps_per_N"] * press)


if __name__ == "__main__":
    for mat in ("PLA", "PETG"):
        s = Spec(material=mat).solve_t0()
        hb = head_beam(s)
        print(f"== {mat}: d {s.d} T {s.T}  t0 {s.t0:.3f}  k1 {hb['k1']:.1f} N/mm  k2 {hb['k2']:.0f}  pad gap {hb['gap']:.3f}  2 % at {hb['press_limit']:.0f} N"
              f"  head {s.head_len:.1f}  pin {s.pin_len:.1f}  clip {s.clip_len:.1f} x {s.clip_wid:.1f} x {s.rail_h}")
        print(f"   landings {s.n_pk} cover {(s.n_pk-1)*s.p:.2f}  seat {s.seat_range}  d_stop {s.d_stop:.3f}  C0 {s.C0:.3f}"
              f"  floor {s.z_floor:.2f}  end {s.z_end:.2f}  h_eff {s.h_eff:.3f}")
        for dev in (-0.3, 0.0, 0.5, 1.0, 1.2):
            f = forces(s, dev)
            print(f"   stack {dev:+.1f}: " + ("cannot lock" if f is None else
                  f"landing {f['landing']}  dh {f['dh']:.2f}  pull {f['F']:.1f} N  press {f['press']:.1f} N  hold {f['hold']:.0f} N"
                  f"  past edge {f['out_edge']:+.1f}  eps seat {100*f['eps_seat']:.2f}% pressed {100*f['eps_press']:.2f}%"))
