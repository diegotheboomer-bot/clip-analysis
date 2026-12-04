// ─────────────────────────────────────────────────────────────────────────
// Hauk Cam case v4 — v3 internals (power bank, Pi tray, cameras 90° apart,
// sealed lid, 1/4" mount, USB-C socket) in a hawk-inspired shell:
//   • beak: sharper nose where the two camera faces meet
//   • brow: the lid sweeps forward over both lenses (rain + glare hood) to a
//     beak point; the lid prints face-down, so the overhang needs no support
//   • skull: big rounded rear corners
//   • airflow: intake slots in the floor (under baffles) + exhaust slots high
//     in the rear wall, under the lid's overhanging "nape" hood. Warm air rises
//     out the back; rain can't fall straight into either.
//   • grip: finger grooves along both sides for lifting it onto the pole
//   • logo engraved in the lid
//
// Print in BLACK ASA (outdoors) or PETG. 3-4 walls, 25% infill. Body upright,
// lid face-down, tray flat. Camera holes and lens from the official Camera Module 3 Wide drawing (21 x 12.5 mm, M2).
// ─────────────────────────────────────────────────────────────────────────

part = "assembly";   // "body", "lid", "tray", "assembly"

// ── Overall ─────────────────────────────────────────────────────────────
cam_angle = 90;
back_w    = 112;     // width of the rear section
back_d    = 110;     // depth of the rear section (+4 mm vs v3 so the rounded rear clears the power bank)
body_h    = 62;      // body height (lid sits on top); +6 for the 19.3 mm power bank
wall      = 3.6;
floor_t   = 3.2;
vr        = 6;       // corner radius at the nose and shoulders (sharper "beak")
rear_r    = 26;      // big rounded rear corners ("skull")
er        = 3;       // edge rounding radius

// ── Lid / seal ──────────────────────────────────────────────────────────
lid_t       = 3.2;
lid_crown   = 1;      // flat top (prints face-down, no supports); the case is tilted so rain runs off
groove_w    = 2.2;    // gasket groove in the body rim
groove_d    = 2.2;    // 2 mm silicone cord sits in this
tongue_w    = 1.2;
tongue_h    = 0.8;    // presses the cord ~30% when the lid is screwed down
insert_d    = 2.6;    // pilot for M3 self-tapping screws (use 4.0 for heat-set inserts)
insert_h    = 12;

// ── Cameras (Camera Module 3 Wide), official mechanical drawing ─────────────────────────────────────────
cam_hole_dx    = 21;
cam_hole_dy    = 12.5;
cam_lens_dy    = 6.15;  // official Wide drawing: lens 14.4 mm and holes 2.0 / 14.5 mm from the edge opposite the ribbon. Camera mounted upright (ribbon down, toward the Pi): lens level with the lower pair, upper pair 12.5 mm above
cam_center_z   = 43.5; // above the power bank (+6 with the thicker bank)
cam_standoff_h = 9.5;   // board face → inner wall
lens_hole_d    = 17;
disc_d         = 25;    // clear acrylic/glass disc, 25 × 2 mm
disc_t         = 2;
brow     = 9;     // lid overhang over the camera faces: the hawk's brow (rain + glare hood over both lenses)
beak     = 9;     // the brow comes to a point at the nose
brow_lip = 6;     // the brow's front edge hangs down this far (a heavy brow ridge; also keeps rain off the lenses)
louvre_z0 = 37;   // bottom of the exhaust openings on the outside
louvre_h  = 10;   // opening height (vertical)
louvre_d  = 9;    // louvre block depth inside the rear wall
nape     = 9;     // lid overhang at the rear: rain hood over the exhaust slots

// ── Power bank (measured 103.4 x 68.4 x 19.3, owner 4 Dec; ports centred on a short end, facing the nose) ───────────────────────────────────────────
bank_l   = 106.5;  // along y
bank_w   = 69;     // along x
bank_t   = 19.8;   // measured 19.3 + 0.5
bank_lift = 6.5;   // rails/pad height under the bank (room for the nut trap)
bank_y0  = -102.2; // rear end of the bank (just in front of the rear wall)
bank_slack = 1.5;  // extra room per side and at the front: the bank can be ~2 mm bigger than listed; pad a loose fit with tape
bank_top = 3.2 + bank_lift + bank_t;   // floor_t + lift + thickness

// ── Pi tray (separate print) ────────────────────────────────────────────
tray_t     = 2.5;
tray_post  = [[-46, -56], [46, -56], [-46, -12], [46, -12]];   // clear of the off-centre Pi standoffs
tray_z     = bank_top + 4;              // underside of the tray (4 mm over the bank: a bank up to ~2 mm thicker still fits)

// ── Pi 5 ────────────────────────────────────────────────────────────────
pi_hole_dx = 58;
pi_hole_dy = 49;
pi_standoff = 4;      // on the tray
pi_y        = -33;     // forward: leaves ~15 mm behind the USB-C socket for a right-angle plug
pi_x        = -11.5;   // Pi 5 holes sit 10 mm off-centre on the 85 mm board (+3 mm ports): this centres board + ports (x -44..44)

// ── Mounting ────────────────────────────────────────────────────────────
nut_af   = 11.6;   // 1/4"-20 hex nut (standard 11.1 across flats + slack; the bolt pulls it tight)
nut_h    = 5.6;
bolt_d   = 6.8;
mount_y  = -45;    // under the bank / centre of mass
sock_d   = 21.2;   // waterproof USB-C panel socket: body measured 20.6 mm (+0.6 clearance), flange measured 27.7 mm
sock_x   = 14;     // off-centre so it clears the tether loop, on the flat part of the rear wall
sock_z   = 46;     // above the power bank (+6 with the thicker bank)
$fn = 40;

half     = cam_angle / 2;
nose_len = (back_w / 2) * tan(90 - half);

module plan(inset = 0) {
    offset(r = -inset) hull() {
        offset(r = vr) offset(delta = -vr)
            polygon([[-back_w/2, -back_d/2], [back_w/2, -back_d/2], [back_w/2, 0], [0, nose_len], [-back_w/2, 0]]);
        for (x = [-1, 1]) translate([x * (back_w/2 - rear_r), -back_d + rear_r]) circle(r = rear_r, $fn = 96);
    }
}
module rim_path(w) { difference() { plan(wall/2 - w/2); plan(wall/2 + w/2); } }

// Camera frame: origin at face midpoint on the OUTER surface, z = outward.
module on_face(s) {
    translate([s * back_w / 4, nose_len / 2, cam_center_z])
        rotate([0, 0, s * -half]) rotate([-90, 0, 0])
            translate([0, 0, 0]) children();
}
// The outer surface sits `vr`-rounded; at the face middle it's the plan edge.
module at_outer(s) { on_face(s) children(); }
module at_inner(s) { on_face(s) translate([0, 0, -wall]) children(); }

module rounded_block(h) {
    // plan shape extruded with rounded top/bottom edges
    hull() {
        translate([0, 0, er]) linear_extrude(h - 2 * er) plan();
        linear_extrude(h) plan(er);
    }
}

module lid_screw_xy() {
    for (p = [[-41, -back_d + 14], [41, -back_d + 14],
              [-(back_w/2 - 9), 0], [back_w/2 - 9, 0]])   // front pair at y 0: clear of the Pi (y -61..-5)
        translate(p) children();
}

module body() {
    difference() {
        union() {
            difference() {
                rounded_block(body_h);
                translate([0, 0, floor_t]) linear_extrude(body_h) plan(wall);
            }
            // camera standoffs
            for (s = [-1, 1]) at_inner(s)
                for (x = [-1, 1], y = [-1, 1])
                    translate([x * cam_hole_dx/2, y * cam_hole_dy/2 - cam_lens_dy  /* local +y = down: far pair above the lens, ribbon down */, -cam_standoff_h])
                        cylinder(d = 5, h = cam_standoff_h + 0.6);
            // posts that carry the Pi tray above the power bank
            for (p = tray_post) translate(p) cylinder(d = 7, h = tray_z);
            // power bank bed: two rails + a pad over the nut trap
            for (x = [-1, 1]) translate([x * (bank_w/2 - 8) - 2, bank_y0 + 4, 0]) cube([4, bank_l - 8, floor_t + bank_lift]);
            translate([-13, mount_y - 13, 0]) cube([26, 26, floor_t + bank_lift]);
            // low fences so the bank can't slide (sides + front stop)
            for (x = [-1, 1]) translate([x * (bank_w/2 + bank_slack + 1) - 1, bank_y0 + 10, 0]) cube([2, bank_l - 20, floor_t + bank_lift + 6]);
            // front stop as two corner tabs: the bank's ports (centred on this short end) face the nose,
            // whose empty bottom gives the plugs (~30 mm) and cable bends room below the cameras
            for (x = [-1, 1]) translate([x * (bank_w/2 - 9) - 6, bank_y0 + bank_l + bank_slack, 0]) cube([12, 2, floor_t + bank_lift + 6]);
            // lid screw bosses
            lid_screw_xy() cylinder(d = 9, h = body_h);
            // rain baffles over the vents (either side of the bank): hoods
            // open only at their ends, so splashes can't fly straight in
            for (x = [-1, 1]) translate([x * 44, pi_y, floor_t]) difference() {
                translate([-6, -13, 0]) cube([12, 26, 4.5]);
                translate([-4.5, -15, -0.01]) cube([9, 30, 3]);
            }
            // louvre block behind the exhaust channels (above the power bank, clear of the USB-C socket)
            translate([-29, -back_d + wall - 0.5, louvre_z0 - 2]) cube([28, louvre_d + 0.5, louvre_h + wall + louvre_d + 3.5]);
            // tether loop at the rear
            translate([0, -back_d + 1, 8]) rotate([90, 0, 0])
                difference() { cylinder(d = 14, h = 6); translate([0, 0, -1]) cylinder(d = 7, h = 8); }
        }
        // lens: through hole + outside recess for the clear disc
        for (s = [-1, 1]) at_outer(s) {
            translate([0, 0, -wall - 1]) cylinder(d = lens_hole_d, h = wall + 2);
            translate([0, 0, -disc_t]) cylinder(d = disc_d + 0.4, h = disc_t + 5);
        }
        // camera screw pilots (M2)
        for (s = [-1, 1]) at_inner(s)
            for (x = [-1, 1], y = [-1, 1])
                translate([x * cam_hole_dx/2, y * cam_hole_dy/2 - cam_lens_dy  /* local +y = down: far pair above the lens, ribbon down */, -cam_standoff_h - 1])
                    cylinder(d = 1.8, h = cam_standoff_h);
        // tray screw pilots (M2.5 self-tapping into the print)
        for (p = tray_post) translate([p[0], p[1], tray_z - 8]) cylinder(d = 2.2, h = 9);
        // gasket groove in the rim
        translate([0, 0, body_h - groove_d]) linear_extrude(groove_d + 1) rim_path(groove_w);
        // lid inserts
        lid_screw_xy() translate([0, 0, body_h - insert_h]) cylinder(d = insert_d, h = insert_h + 1);
        // 1/4"-20 nut trap in the pad: slide the nut in from the side
        // (before the bank goes in); the bolt comes up through the floor
        translate([0, mount_y, -1]) cylinder(d = bolt_d, h = floor_t + bank_lift + 2);
        translate([0, mount_y, floor_t + 0.4]) {
            rotate([0, 0, 30]) cylinder(d = nut_af / cos(30), h = nut_h + 0.2, $fn = 6);
            translate([0, -nut_af/2, 0]) cube([20, nut_af, nut_h + 0.2]);
        }
        // intake: slots in the floor beside the bank, under the baffles
        for (x = [-1, 1], i = [-1, 0, 1]) translate([x * 44 + i * 3.2 - 1.25, pi_y - 11, -1]) cube([2.5, 22, floor_t + 2]);
        // exhaust louvres: channels through the rear wall + louvre block that climb 45° going inwards.
        // Warm air rises out through them; wind-blown rain that gets in lands on a floor sloping back
        // outwards and drains out. The lid's nape hood keeps falling rain off the openings.
        for (i = [0:5]) hull() {
            translate([-27 + i * 4.4, -back_d - 1, louvre_z0]) cube([2.6, 0.01, louvre_h]);
            translate([-27 + i * 4.4, -back_d + wall + louvre_d + 0.5, louvre_z0 + wall + louvre_d + 1.5]) cube([2.6, 0.01, louvre_h]);
        }
        // finger grooves along both sides
        for (x = [-1, 1], z = [18, 27, 36]) hull() {
            translate([x * (back_w/2 + 2.6), -70, z]) sphere(r = 3.6, $fn = 24);
            translate([x * (back_w/2 + 2.6), -14, z]) sphere(r = 3.6, $fn = 24);
        }
        // waterproof USB-C panel socket in the rear wall
        translate([sock_x, -back_d + wall + 1, sock_z]) rotate([90, 0, 0]) cylinder(d = sock_d, h = wall + 4);
    }
}

// lid outline: the body outline, swept forward into a brow over both lenses that ends in a beak point,
// and back into a nape hood over the exhaust slots. The sides taper between them, like a hawk's brow line.
module lid_plan(inset = 0) {
    offset(r = -inset) hull() {
        plan();
        intersection() { offset(r = brow) plan(); translate([-back_w, 6]) square([2 * back_w, 200]); }
        translate([0, nose_len + brow + beak]) circle(r = 1.5, $fn = 16);
        translate([0, -nape]) intersection() { plan(); translate([-back_w, -back_d - 1]) square([2 * back_w, 40]); }
    }
}

module lid() {
    difference() {
        union() {
            // flat top with a chamfered edge
            hull() {
                linear_extrude(0.01) lid_plan();
                translate([0, 0, lid_t + lid_crown - 0.01]) linear_extrude(0.01) lid_plan(er);
            }
            // brow ridge: a lip hanging down along the front of the overhang (outside the body, so it
            // can't touch it). Stays above the lenses' field of view: 33° up from the lens centre is clear.
            translate([0, 0, -brow_lip]) linear_extrude(brow_lip + 0.01) intersection() {
                difference() { lid_plan(); lid_plan(3.2); }
                difference() { lid_plan(); offset(r = 1) plan(); }
                translate([-back_w, 2]) square([2 * back_w, 200]);
            }
            // tongue that presses into the gasket
            translate([0, 0, -tongue_h]) linear_extrude(tongue_h + 0.01) rim_path(tongue_w);
        }
        // HAUK logo engraved 0.6 mm into the top (reads from behind the camera)
        translate([0, -62, lid_t + lid_crown - 0.6]) linear_extrude(1)
            resize([62, 0], auto = true) import("../pitchcam/brand/hauk-wordmark-mono.svg", center = true);
        // countersunk M3 screw holes
        lid_screw_xy() {
            translate([0, 0, -5]) cylinder(d = 3.4, h = 20);
            translate([0, 0, lid_t + lid_crown - 3.5]) cylinder(d1 = 3.4, d2 = 7, h = 2.2);
            translate([0, 0, lid_t + lid_crown - 1.31]) cylinder(d = 7, h = 10);
        }
    }
}

module tray() {
    difference() {
        union() {
            translate([-49, pi_y - 27, 0]) cube([98, 54, tray_t]);
            for (x = [-1, 1], y = [-1, 1])
                translate([pi_x + x * pi_hole_dx/2, pi_y + y * pi_hole_dy/2, 0]) cylinder(d = 6, h = tray_t + pi_standoff);
        }
        for (p = tray_post) translate([p[0], p[1], -1]) cylinder(d = 2.9, h = 10);          // M2.5 clearance to the posts
        for (x = [-1, 1], y = [-1, 1])
            translate([pi_x + x * pi_hole_dx/2, pi_y + y * pi_hole_dy/2, 1]) cylinder(d = 2.2, h = 10); // M2.5 Pi screws (official Pi 5 size, holes 2.7)
        // airflow slots
        for (i = [-2:2]) translate([i * 9 - 2, pi_y - 15, -1]) cube([4, 30, 5]);
    }
}

module gasket() {
    // print in TPU (or use 2 mm silicone cord in the groove instead)
    linear_extrude(groove_d + 0.6) rim_path(groove_w - 0.3);
}

if (part == "body") body();
if (part == "lid") lid();
if (part == "gasket") gasket();
if (part == "tray") tray();
if (part == "assembly") {
    color("#1b1d22") body();
    color("#24272e") translate([0, 0, body_h + tongue_h + 0.01]) lid();
    color("#3a3f47") translate([0, 0, tray_z]) tray();
    color("#2a3a55", 0.6) translate([-bank_w/2, bank_y0, floor_t + bank_lift]) cube([bank_w, bank_l, bank_t]);
}
