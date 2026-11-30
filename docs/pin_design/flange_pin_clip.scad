/* ===== DESIGN SUMMARY =====
 * Part / purpose:    Pin + clip that lock the two flanges of a cut mold (Flange Cutter app). The pin head is a
 *                    flat spring that pulls the pin through the stack; a clip slides in from the flange's outer edge
 *                    under two stepped grooves in the pin end and is held in its step by the spring.
 * Version:           1.0 2026-11-29   Designer: Claude, msf-3dp-design skill v1.4.0
 * Critical part:     no (mold tooling)
 * Material:          PLA (on the shelf); PETG acceptable (thicker head spring from the material menu)
 * Environment:       room temperature, indoors; joint closed hours to overnight
 * Loads:             pull 18-29 N (PLA, d 8): pin tension along the pin's layers; head spring bends in its own
 *                    plane (the layer plane); steps loaded in compression; clip lip bends along its layers.
 *                    Hand estimates: calc/wedge_model.py
 * Print orientation: pin on its wall-side face (big bevels down): head spring and groove profiles in the layer
 *                    plane, every step corner on a layer boundary; clip flat, far-face side down; strips cut face
 *                    down. No supports, no brim.
 * Mating hardware:   none
 * Fits used:         one-way keyed bar hole, extra size = app setting (0.3 default); lip to groove 0.3 per side
 * Interfaces:        flange thickness T, stack 2T -0.3/+1.2 (requester's assumption, not measured)
 * Unverified values: stack envelope; PLA modulus 3100 MPa, friction 0.35 (assumed)
 * Flags:             none
 * Deviations:        no bottom chamfer on the 1.1-1.5 mm head spring (it would thin its first layer)
 * Verified:          checks/export/EXPORT_LOG.txt, checks/sweep_report_2026-11-29.txt
 * Not verified:      physical print, test kit checks a-h
 * Approval:          3D printing advisor
 * ========================== */

include <common.scad>
include <helpers.scad>

/* [Part selection] */
// Part to show or export
part = "pin"; // [pin:Pin, clip:Clip (the wedge), all:Pin and clip on one plate, kit:Test kit plate, strip_a:Test strip A (head side), strip_b:Test strip B (far side), strip_b_thin:Test strip B thin (T - 0.3), shim:Test shim 1 mm, assembly:Assembled view - not for printing]

/* [Main dimensions] */
// Pin size across the flange d, the app's pin size (mm)
pin_d = 8; // [8:1:12]
// Flange thickness T of each half; the stack is 2T (mm)
flange_t = 6; // [2:0.5:20]

/* [Interface / fit] */
// Extra hole size, total, the app setting chosen with the fit test (mm)
hole_extra = 0.3; // [-0.2:0.05:0.5]
// The printed stack may be this much thinner than 2T (mm)
stack_thin = 0.3; // [0:0.05:1]
// The printed stack may be this much thicker than 2T (mm)
stack_thick = 1.2; // [0:0.05:2]

/* [Spring and pull] */
// Filament of the pin; sets the head spring thickness
material = "PLA"; // [PLA:PLA, PETG:PETG]
// Pull in the middle of its range (N); the range is about -22 % / +22 %
pull_mid = 23.5; // [10:0.5:30]

/* [Advanced] */
// Pull step from one landing to the next (mm)
step_p = 0.2; // [0.1:0.05:0.4]
// Landing length = click pitch; keep a multiple of the 0.2 mm layer (mm)
landing_l = 0.8; // [0.6:0.2:1.4]
// Rise of each landing towards the wall (mm)
landing_tilt = 0.4; // [0.2:0.05:0.6]
// Clip tooth length; keep its back edge in the middle of a layer (mm)
tooth_l = 0.5; // [0.3:0.2:0.9]
// Head deflection at the low end of the pull range (mm)
defl_low = 0.35; // [0.2:0.05:0.6]
// Head length minus the bar size along the flange (mm)
head_add = 12; // [10:0.5:16]
// Thinnest section of the head spring (mm)
spring_t_min = 1.1; // [0.9:0.05:1.4]
// Free rise of the head spring underside (mm)
spring_rise = 1.3; // [1:0.1:2]
// Groove depth into each pin flat (mm)
groove_g = 1.4; // [1:0.1:2]
// Clip tooth height above the far face (mm)
lip_h = 2; // [1.6:0.2:2.8]
// Clip rail width (mm)
rail_w = 2.7; // [2:0.1:4]
// Clip height (mm)
clip_h = 4; // [3:0.5:6]
// Clip base thickness (mm)
base_t = 3; // [2:0.5:5]
// Clip lip to groove clearance per side; 0.3 = MSF sliding fit between printed parts (mm)
clip_clr = 0.3; // [0.1:0.05:0.5]

/* [Test kit] */
// Extra size of test hole 1 (mm); the dots beside a hole give its size in tenths
kit_hole_1 = 0.2; // [0:0.05:0.5]
// Extra size of test hole 2 (mm)
kit_hole_2 = 0.3; // [0:0.05:0.5]
// Extra size of test hole 3 (mm)
kit_hole_3 = 0.4; // [0:0.05:0.5]
// Pin spacing on the test strips (mm)
kit_pitch = 20; // [18:1:40]
// Pins and clips on the kit plate (3 + spares)
kit_n = 5; // [3:1:8]

/* [Preview] */
// Stack shown in the assembled view
show_stack = "nominal"; // [thin:Thinnest, nominal:2T, thick:Thickest]
// Show the flanges as ghosts in the assembled view
show_ghosts = true;

/* [Hidden] */
$fn = $preview ? fn_preview : fn_export;
EPS = 0.01;

// ===== Derived values =====
d = pin_d; T = flange_t; G = 2 * T;
w = 0.75 * d;                       // bar size along the flange
c_out = 0.05 * d;                   // corner bevel, outer-edge side (+x)
c_wall = 0.15 * d;                  // bigger bevel, wall side (-x): one-way key; the print bed side
E_mod = material == "PETG" ? 2000 : 3100;
b_spring = d;
head_len = w + head_add;
foot = 0.3;
a_span = head_len / 2 - foot;
neck_w = 1.8; neck_z = 1.0;
pad_y0 = w / 2 + 1.2; pad_y1 = pad_y0 + 0.6;
e_tooth = tooth_l * landing_tilt / landing_l;    // contact (tooth back edge) below the landing corner
h_eff = landing_tilt - e_tooth;                  // climb needed to loosen the clip
d_stop = defl_low + step_p + h_eff;              // head deflection when its stop pads touch the flange
k_target = pull_mid / (defl_low + step_p / 2);   // head stiffness (N/mm)

// head spring beam model (same as calc/wedge_model.py): arch simply supported at its feet, centre load through
// the neck; the stop pads hang under the arch down to the gap gp above the face and thicken it locally
function _zu(y) = spring_rise * (1 - pow(y / a_span, 2));
function _t(y, t0) = abs(y) <= a_span ? max(spring_t_min, t0 * sqrt(max(0, 1 - abs(y) / a_span))) : spring_t_min;
function _te(y, t0, gp) = _t(y, t0) + ((y >= pad_y0 && y <= pad_y1) ? max(0, _zu(y) - gp) : 0);
function _acc(v, i = 0, s = 0) = i >= len(v) ? s : _acc(v, i + 1, s + v[i]);
function _ys(n) = [for (i = [0 : n - 1]) neck_w / 2 + (i + 0.5) * (a_span - neck_w / 2) / n];
function _ei(y, t0, gp) = E_mod * b_spring * pow(_te(y, t0, gp), 3) / 12;
function _fmm(t0, gp, n = 300) = 2 * _acc([for (y = _ys(n)) pow((a_span - y) / 2, 2) / _ei(y, t0, gp)]) * (a_span - neck_w / 2) / n;
function _mp(y) = let(yp = (pad_y0 + pad_y1) / 2) y >= yp ? a_span - y : a_span - yp;
function _fpm(t0, gp, n = 300) = _acc([for (y = _ys(n)) (a_span - y) / 2 * _mp(y) / _ei(y, t0, gp)]) * (a_span - neck_w / 2) / n;
function _gap(t0, it = 6, gp = 0.7 * d_stop) = it == 0 ? gp : _gap(t0, it - 1, _fpm(t0, gp) / _fmm(t0, gp) * d_stop);
function _k(t0) = 1 / _fmm(t0, _gap(t0, 4));
function _bisect(lo, hi, it) = it == 0 ? (lo + hi) / 2 :
    let(mid = (lo + hi) / 2) (_k(mid) < k_target) ? _bisect(mid, hi, it - 1) : _bisect(lo, mid, it - 1);
spring_t0 = _bisect(0.6, 6, 30);
pad_gap = _gap(spring_t0);
pad_ratio = pad_gap / d_stop;
function _eps(P, n = 300) = max([for (y = _ys(n)) 6 * P * (a_span - y) / 2 / (E_mod * b_spring * pow(_te(y, spring_t0, pad_gap), 2))]);
eps_seat = _eps(k_target * (defl_low + step_p));    // peak strain, seated at the top of the range
eps_stop = _eps(k_target * d_stop);                 // peak strain, head pressed onto its stop pads
eps_seat_max = material == "PETG" ? 0.022 : 0.014;  // sustained target
eps_once_max = material == "PETG" ? 0.035 : 0.020;  // one-time limit

// steps in the groove roof: landings from the wall-side face (the print bed) so every corner is on a layer
// boundary, moved towards the outer edge by any spare room in whole layers
R_env = stack_thin + stack_thick;
n_room = floor((d - 0.4) / landing_l + 1e-9);
n_need = ceil(R_env / step_p - 1e-9) + 1;
n_pk = min(n_room, n_need + 1);
spare = max(0, ((n_pk - 1) * step_p - R_env) / 2);
shift = layer_h * floor((d - 0.8 - n_pk * landing_l) / layer_h + 1e-9);
function x_corner(k) = -d / 2 + 0.4 + shift + (n_pk - 1 - k) * landing_l;
x_in = x_corner(0) + landing_l;
C0 = G + stack_thick + spare + lip_h - defl_low - step_p + e_tooth;
function Cz(k) = C0 - k * step_p;
z_floor = G - stack_thin - spare - d_stop - 0.3;
cap_t = 2.0; end_ch = 0.6;
z_end = C0 + cap_t;
function roof_pts() = concat(
    [[d / 2 + 0.5, C0 - landing_tilt], [x_in, C0 - landing_tilt]],
    [for (k = [0 : n_pk - 1]) each [[x_corner(k), Cz(k)],
        [x_corner(k), k < n_pk - 1 ? Cz(k + 1) - landing_tilt : Cz(k) - landing_tilt - step_p]]],
    [[-d / 2 - 0.5, Cz(n_pk - 1) - landing_tilt - step_p]]);

// clip
y_lip0 = w / 2 - groove_g + clip_clr;
y_rail0 = w / 2 + max(0.45, hole_extra / 2 + 0.2);
y_rail1 = y_rail0 + rail_w;
rail_len = (d / 2 + 0.6) - x_corner(n_pk - 1);
clip_len = rail_len + base_t;
lip_body = lip_h - 2 * layer_h;

// seating, for the assembled view (head pressed flat, clip pushed in, head released)
function stack_dev(s) = s == "thin" ? -stack_thin : s == "thick" ? stack_thick : 0;
S_show = G + stack_dev(show_stack);
function seat_k(S) = max([for (k = [0 : n_pk - 1]) if (S + lip_h - d_stop <= Cz(k) - landing_tilt + 1e-6) k]);
k_show = seat_k(S_show);
dh_show = S_show + lip_h - (Cz(k_show) - e_tooth);

pin_len = z_end + spring_rise + spring_t0;
edge_x = 0.75 * d + 2;              // flange's outer edge from the pin axis (app layout)
wall_x = -(0.75 * d + 1);           // mold wall surface (app layout)

// ===== Input validation =====
assert(n_room >= n_need, str("The pin is too small for the stack range: needs ", n_need, " landings, room for ", n_room, ". Use a larger step or measure the stack."));
assert(tooth_l <= landing_l - 0.15, "Tooth must be shorter than the landing");
assert(spring_t0 >= spring_t_min - 0.001, "Head spring would be thinner than its minimum - raise the pull or lower the minimum thickness");
assert(z_floor > T + 0.5, "Flange too thin for the groove floor");
assert(pad_y0 > w / 2 + hole_extra / 2 + 0.8, "Stop pads would sit over the hole");
assert(eps_seat <= eps_seat_max + 1e-4, str("Head spring strain when seated ", 100 * eps_seat, " % is above ", 100 * eps_seat_max, " % - use a larger pin, a smaller step or pull, or a thinner spring minimum"));
assert(eps_stop <= eps_once_max + 1e-4, str("Head spring strain when pressed ", 100 * eps_stop, " % is above ", 100 * eps_once_max, " % - use a larger pin, a smaller step or pull, or a thinner spring minimum"));
echo(str("NOTE head spring t0 = ", spring_t0, " mm, stiffness ", k_target, " N/mm, stop pad gap ", pad_gap, " mm"));
echo(str("NOTE pull ", k_target * defl_low, "-", k_target * (defl_low + step_p), " N; thumb press to flat ", k_target * d_stop, " N; strain seated ", 100 * eps_seat, " %, pressed ", 100 * eps_stop, " %"));
echo(str("NOTE landings ", n_pk, " covering ", (n_pk - 1) * step_p, " mm; pin length ", pin_len, " mm; clip ", clip_len, " x ", 2 * y_rail1, " x ", clip_h, " mm"));
echo(str("NOTE shown stack ", S_show, ": landing ", k_show, ", head deflection ", dh_show, " mm, pull ", k_target * dh_show, " N"));
echo("HARDWARE: none");

// ===== Modules =====
module yz_ext(x0, x1) multmatrix([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]) linear_extrude(x1 - x0) children();
module xz_ext(y0, y1) translate([0, y1, 0]) rotate([90, 0, 0]) linear_extrude(y1 - y0) children();

// bar section: x across the flange, y along it; small bevels outer side (+x), big bevels wall side (-x)
module bar2d() polygon([[d / 2 - c_out, -w / 2], [d / 2, -w / 2 + c_out], [d / 2, w / 2 - c_out], [d / 2 - c_out, w / 2],
    [-d / 2 + c_wall, w / 2], [-d / 2, w / 2 - c_wall], [-d / 2, -w / 2 + c_wall], [-d / 2 + c_wall, -w / 2]]);

// head spring in the yz plane; defl = head deflection (view only: middle down by defl, feet on the face).
// The underside meets the face at y = +-a_span (the feet: the beam model's supports), then a 45 deg chamfer.
function zu(y, defl = 0) = abs(y) <= a_span ? -(spring_rise - defl) * (1 - pow(y / a_span, 2)) : -(abs(y) - a_span);
function ztop(y, defl = 0) = abs(y) <= a_span ? -(spring_rise - defl) * (1 - pow(y / a_span, 2)) - _t(y, spring_t0) : -spring_t_min;
module head2d(defl = 0) {
    n = 80;
    ys = concat([-(a_span + foot)], [for (i = [0 : n]) -a_span + i * 2 * a_span / n], [a_span + foot]);
    polygon(concat([for (y = ys) [y, zu(y, defl)]], [for (i = [len(ys) - 1 : -1 : 0]) [ys[i], ztop(ys[i], defl)]]));
    for (s = [-1, 1]) translate([s > 0 ? pad_y0 : -pad_y1, zu(pad_y0, defl) - 0.2])
        square([pad_y1 - pad_y0, -(pad_gap - pad_ratio * defl) - zu(pad_y0, defl) + 0.2]);
    translate([-neck_w / 2, -spring_rise + defl - 0.2]) square([neck_w, spring_rise + neck_z + 0.4]);
}

module groove_cutter(s) {
    y_in = w / 2 - groove_g; y_out = w / 2 + 1;
    xz_ext(s > 0 ? y_in : -y_out, s > 0 ? y_out : -y_in)
        polygon(concat([[d / 2 + 0.5, z_floor]], roof_pts(), [[-d / 2 - 0.5, z_floor]]));
}

// pin in its own frame, free state: head underside z = 0 on the head-side face; defl for the assembled view
module pin_solid(defl = 0) {
    yz_ext(-d / 2, d / 2) head2d(defl);
    translate([0, 0, defl]) difference() {
        union() {
            translate([0, 0, neck_z]) linear_extrude(z_end - end_ch - neck_z) bar2d();
            hull() {
                translate([0, 0, z_end - end_ch - EPS]) linear_extrude(EPS) bar2d();
                translate([0, 0, z_end - EPS]) linear_extrude(EPS) offset(delta = -end_ch) bar2d();
            }
        }
        for (s = [-1, 1]) groove_cutter(s);
    }
}
// print position: lying on its wall-side face (-x) on Z = 0, pin axis along X, head at X = 0
module pin_print() translate([spring_rise + spring_t0, 0, d / 2]) rotate([0, 0, 180]) rotate([0, -90, 0]) pin_solid();

// clip in its own frame = print position: x from the tooth front, bottom (far-face side) on Z = 0
module lip2d() polygon([[0, 0], [rail_len + 0.3, 0], [rail_len + 0.3, lip_body], [tooth_l, lip_body], [tooth_l, lip_h], [0, lip_h]]);
// rectangle x0..x1, y0..y1 with 45 deg corner cuts cf on the two x0 corners and cb on the two x1 corners
module crect(x0, x1, y0, y1, cf, cb) polygon([[x0 + cf, y0], [x1 - cb, y0], [x1, y0 + cb], [x1, y1 - cb], [x1 - cb, y1],
    [x0 + cf, y1], [x0, y1 - cf], [x0, y0 + cf]]);
module clip_solid() {
    difference() {
        union() {
            for (s = [-1, 1]) chamfered_prism(clip_h, chamfer_bottom, 0.6)
                crect(0, rail_len + 0.5, s > 0 ? y_rail0 : -y_rail1, s > 0 ? y_rail1 : -y_rail0, 0.8, 0);
            chamfered_prism(clip_h, chamfer_bottom, 0.6) crect(rail_len, clip_len, -y_rail1, y_rail1, 0, 1);
            for (s = [-1, 1]) xz_ext(s > 0 ? y_lip0 : -y_rail0 - 0.3, s > 0 ? y_rail0 + 0.3 : -y_lip0) lip2d();
        }
        // elephant's-foot chamfer on the lips' inner bottom edges (they run 0.15 mm from the pin core); it stops
        // short of the base, where the lip never faces the pin
        for (s = [-1, 1]) translate([-1, s * y_lip0, 0]) rotate([0, 90, 0]) linear_extrude(rail_len + 0.5)
            polygon([[0.1, -0.5], [0.1, 0.5], [-0.4, 0]]);
    }
}

// test strips: x from the wall surface to the flange's outer edge, holes along y, cut face on Z = 0
strip_w = edge_x - wall_x;
kit_L = 2 * kit_pitch + 26;
kit_holes = [kit_hole_1, kit_hole_2, kit_hole_3];
module hole2d(extra) offset(delta = extra / 2) bar2d();
module strip(t_s, head_bevel, rib, holes, dots, cut_corner) {
    difference() {
        union() {
            translate([wall_x, 0, 0]) chamfered_prism(t_s, chamfer_bottom, 0.4) square([strip_w, kit_L]);
            if (rib) translate([wall_x - 2.5, 0, 0]) chamfered_prism(t_s + 3, chamfer_bottom, 0.4) square([3.5, kit_L]);
        }
        for (i = [0 : 2]) translate([0, 13 + i * kit_pitch, 0]) {
            translate([0, 0, -1]) linear_extrude(t_s + 2) hole2d(holes[i]);
            hull() {   // cut-face bevel 0.3 (both halves, as the app's hole cutter)
                translate([0, 0, -EPS]) linear_extrude(EPS) offset(delta = 0.3) hole2d(holes[i]);
                translate([0, 0, 0.3]) linear_extrude(EPS) hole2d(holes[i]);
            }
            if (head_bevel) hull() {   // 0.6 x 45 deg bevel on the head-side face
                translate([0, 0, t_s - 0.6]) linear_extrude(EPS) hole2d(holes[i]);
                translate([0, 0, t_s]) linear_extrude(EPS) offset(delta = 0.6) hole2d(holes[i]);
            }
            // hole size in tenths of a mm: dots on the top face just after the hole (+y), rows of three
            nd = max(0, round(holes[i] * 10));
            if (dots && nd > 0) for (j = [0 : nd - 1]) let(row = floor(j / 3), nr = min(3, nd - 3 * row))
                translate([(j % 3 - (nr - 1) / 2) * 3, w / 2 + 3.5 + 2.8 * row, t_s - 0.6]) cylinder(d = 1.2, h = 1, $fn = 16);
        }
        if (cut_corner) translate([edge_x, kit_L, t_s / 2]) rotate([0, 0, 45]) cube([4.2, 4.2, t_s + 2], center = true);
    }
}
module strip_a() strip(T, true, false, kit_holes, true, false);
module strip_b() strip(T, false, true, kit_holes, true, false);
module strip_b_thin() strip(T - 0.3, false, true, kit_holes, true, true);
module shim() strip(1.0, false, false, [1, 1, 1], false, false);

// assembled view (installed position): head deflected, pin pulled through, clip seated, flanges as ghosts
module assembled() {
    pin_solid(dh_show);
    translate([x_corner(k_show) + 0.02, 0, S_show - 0.02]) clip_solid();   // 0.02 off the contacts: two bodies
    if ($preview && show_ghosts) %color("silver", 0.35) difference() {
        translate([wall_x, -kit_pitch / 2, 0]) cube([strip_w, kit_pitch, S_show]);
        translate([0, 0, -1]) linear_extrude(S_show + 2) hole2d(hole_extra);
    }
}

// values for the context scene (a `use`d file sees modules and functions, not variables)
function fp_ctx() = [S_show, T, wall_x, edge_x, d, w, dh_show, x_corner(k_show), groove_g, hole_extra, kit_pitch, clip_h];

// ===== Main build =====
if (part == "pin") pin_print();
if (part == "clip") clip_solid();
if (part == "strip_a") strip_a();
if (part == "strip_b") strip_b();
if (part == "strip_b_thin") strip_b_thin();
if (part == "shim") shim();
if (part == "all") {
    echo("CHECK plate expect_bodies=2");
    translate([0, head_len / 2, 0]) pin_print();
    translate([pin_len + 6, 0, 0]) clip_solid();
}
if (part == "kit") {
    echo(str("CHECK plate expect_bodies=", 4 + 2 * kit_n));
    for (i = [0 : 3]) translate([i * (strip_w + 9) - wall_x + 3, 0, 0])
        if (i == 0) strip_a(); else if (i == 1) strip_b(); else if (i == 2) strip_b_thin(); else shim();
    for (j = [0 : kit_n - 1]) {
        translate([j * (pin_len + 4), kit_L + 8 + head_len / 2, 0]) pin_print();
        translate([j * (pin_len + 4), kit_L + 16 + head_len + y_rail1, 0]) clip_solid();
    }
}
if (part == "assembly") {
    echo("CHECK view_only expect_bodies=2");
    assembled();
}
