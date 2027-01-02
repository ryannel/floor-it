//! A pocket pit box and its signal lamp. Each player gets the controls
//! for their own device, even though the pause choice is shared.
use super::{enamel as tin, notebook as note, stationery as paper, *};

pub(super) struct Controls {
    pub(super) gas: &'static str,
    brake: &'static str,
    pub(super) boost: &'static str,
    horn: &'static str,
    lights: &'static str,
    pub(super) recover: &'static str,
    view: &'static str,
    rear: &'static str,
}

pub(super) fn controls(i: usize, pad: bool, fly: bool, single: bool) -> Controls {
    if pad {
        Controls {
            gas: "RT",
            brake: "LT",
            boost: "A",
            horn: "X",
            lights: "Y",
            recover: "LB",
            view: "RB",
            rear: "RS",
        }
    } else if i == 0 {
        Controls {
            gas: if fly {
                "E"
            } else if single {
                "W / Up"
            } else {
                "W"
            },
            brake: if fly { "G" } else { "Shift" },
            boost: "Space",
            horn: "F",
            lights: "H",
            recover: "R",
            view: "C",
            rear: "V",
        }
    } else {
        Controls {
            gas: if fly { "L" } else { "Up" },
            brake: if fly { "M" } else { "J" },
            boost: "K",
            horn: if fly { "J" } else { "L" },
            lights: "Y",
            recover: "U",
            view: "I",
            rear: "O",
        }
    }
}
fn pedals(g: &mut Canvas, left: f32, cy: f32, w: f32, z: f32, c: &Controls) {
    note::hints(
        g,
        left,
        cy,
        w,
        z,
        &[(c.gas, "Gas"), (c.brake, "Brake"), (c.boost, "Boost")],
    );
}

pub(super) fn pause(g: &mut Canvas, r: &Race, i: usize, pad: bool, missing: bool) {
    let cx = g.span * 0.5;
    g.alpha = 0.48;
    g.rect(0., 0., g.span, 1000., INK);
    g.alpha = 1.;
    let w = (g.span - 78.).min(646.);
    let left = cx - w * 0.5;
    let inset = left + 41.;
    let wide = w - 78.;
    let fly = r.course == 3;
    let a = controls(i, pad, fly, r.cpu);
    let z = (w / 585.).min(1.11);
    let keys = input_keys(i, pad, r.cpu);
    let name = if missing { "Pad unplugged" } else { "Pit stop" };
    let start = g.data.len();
    let team = if i == 0 { NAVY } else { BERRY * 0.695 };
    let radius = 36. * z;
    // A red push-button above the lid, with a bright shoulder.
    tin::lip(
        g,
        [cx - radius * 1.23, 42., 2.46 * radius, 86.],
        radius * 0.84,
        BERRY * 1.12,
    );
    tin::press(g, [cx - radius * 1.48, 66., 2.96 * radius, 26.], 10., NAVY);
    g.disc(cx - radius * 0.58, 54., radius * 0.27, LIGHT, BERRY, true);
    tin::tin(g, [left, 78., w, 844.], 57. * z, team, PAPER);
    tin::centre(g, cx, 118., 42. * z, wide - 146. * z, name, PAPER);
    paper::cut(g, paper::FLAG, inset + 39. * z, 138., 90. * z, -0.175);
    checkers(g, left + w - 110. * z, 125., 14. * z, 5, PAPER);
    tin::press(g, [left + 21., 190., w - 42., 222.], 25. * z, PAPER * 1.12);
    for y in [270., 339.] {
        g.rect(inset, y, wide, 1.93, PAPER * 0.594);
    }
    pedals(g, inset, 234., wide, z, &a);
    note::hints(
        g,
        inset,
        303.,
        wide,
        z,
        &[(a.view, "View"), (a.rear, "Rear"), (a.recover, "Recover")],
    );
    let steer = if pad {
        "Stick"
    } else if i == 0 && fly {
        "WASD"
    } else if i == 0 && r.cpu {
        "AD / Arrows"
    } else if i == 0 {
        "A D"
    } else {
        "Arrows"
    };
    let controls = [
        (steer, if fly { "Fly" } else { "Steer" }),
        (a.horn, "Honk"),
        (a.lights, "Lights"),
    ];
    note::hints(
        g,
        inset,
        374.,
        wide,
        z,
        &controls[..if r.course >= 3 { 2 } else { 3 }],
    );
    let tip = if missing {
        "Reconnect or play on the keyboard"
    } else if fly {
        "Climb to clear the furniture"
    } else if r.course == 4 {
        "Release boost to save the rest"
    } else {
        "Turn and tap the brake to drift"
    };
    let size = (wide / g.width(tip, 1.)).min(21.);
    mid(
        g,
        cx,
        433.,
        size,
        tip,
        if missing { BUTTER * 1.25 } else { PAPER },
    );
    tin::press(g, [left + 21., 475., w - 42., 328.], 27. * z, PAPER * 1.092);
    for (j, text) in ["Resume", "Restart race", "Pick a route", "Sound", "Toy box"]
        .iter()
        .enumerate()
    {
        let cy = 514. + j as f32 * 62.;
        if r.pause_choice == j {
            tin::selected(
                g,
                inset - 9.,
                cy,
                wide + 18.,
                55.,
                text,
                if i == 0 { BERRY } else { NAVY },
            );
        } else {
            let h = (wide / g.width(text, 1.)).min(25.);
            g.typeset(
                cx - 0.5 * g.width(text, h),
                cy - h * 0.56,
                h,
                text,
                NAVY,
                0.076,
                1.,
                true,
            );
        }
    }
    let footer = (wide - 57.).min(422.);
    tin::press(
        g,
        [cx - footer * 0.5 - 18., 825., footer + 36., 61.],
        17.,
        PAPER,
    );
    for px in [left + 36. * z, left + w - 36. * z] {
        tin::bolt(g, px, 857., 9. * z);
    }
    note::hints(
        g,
        cx - footer * 0.5,
        855.,
        footer,
        z,
        &[(keys[0], "Select"), (keys[1], "Back")],
    );
    note::tilt(g, start, cx, 500., if i == 0 { -0.013 } else { 0.016 });
}

pub(super) fn ready(g: &mut Canvas, r: &Race, pads: [bool; 2], mx: f32) {
    let room = (g.span - mx) * 2.;
    let count = r.humans();
    let stack = count == 2 && room < 1020.;
    let w = if stack {
        (room - 74.).min(582.)
    } else {
        ((room - 86.) / count as f32).min(642.)
    };
    for (i, &pad) in pads[..count].iter().enumerate() {
        let cx = if stack || count == 1 {
            mx
        } else {
            mx + (i as f32 - 0.5) * (w + 22.)
        };
        let cy = if stack { 771. + i as f32 * 97. } else { 834. };
        let left = cx - w * 0.5;
        let z = (w / 544.).min(1.10);
        g.gamepad = pad;
        let a = controls(i, pad, r.course == 3, r.cpu);
        let start = g.data.len();
        tin::tin(
            g,
            [left, cy - 41., w, 82.],
            25. * z,
            PAPER * 1.12,
            if i == 0 { NAVY } else { BERRY },
        );
        let extra = if count == 1 { 0. } else { 47. * z };
        if count == 2 {
            paper::cut(
                g,
                note::PIN + i as f32,
                left + 34. * z,
                cy + 3.,
                61. * z,
                -0.062,
            );
        }
        pedals(g, left + 22. * z + extra, cy, w - 45. * z - extra, z, &a);
        note::tilt(g, start, cx, cy, if i == 0 { -0.007 } else { 0.007 });
    }
    if r.course == 0 {
        let cy = if stack { 948. } else { 916. };
        let text = "Turn and tap the brake to drift";
        let size = 22_f32.min((room - 75.) / g.width(text, 1.));
        let width = g.width(text, size) + 39.;
        let first = g.data.len();
        note::label(g, mx - width * 0.5, cy - 22., width, 48., NAVY);
        mid(g, mx, cy - size * 0.5, size, text, PAPER);
        note::tilt(g, first, mx, cy, 0.008);
    }
}
