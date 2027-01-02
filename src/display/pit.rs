//! The notes tucked inside the box lid. Each player gets the controls
//! for their own device, even though the pause choice is shared.
use super::{notebook as note, stationery as paper, *};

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
    paper::page(g, left, 78., w, 844.);
    paper::tape(g, left + w * 0.21, 81., 139., -0.108);
    paper::cut(
        g,
        note::CAR + r.kit[i].toy as f32,
        left + w - 54.,
        121.,
        145. * z,
        0.12,
    );
    note::title(g, inset, 119., 43. * z, wide - 113., name, note::PENS[i]);
    paper::ruled(g, left + 4., 199., w - 8., 211., 70.);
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
    mid(g, cx, 433., size, tip, note::PENS[i]);
    for (j, text) in ["Resume", "Restart race", "Pick a route", "Sound", "Toy box"]
        .iter()
        .enumerate()
    {
        let y = 490. + j as f32 * 65.;
        if r.pause_choice == j {
            paper::mark(g, inset - 7., y - 18., wide + 14., 60., BUTTER * 1.1);
            paper::cut(g, paper::FLAG, inset + 33., y + 13., 64., -0.094);
        }
        mid(g, cx, y, 25., text, NAVY);
    }
    let footer = wide.min(442.);
    note::hints(
        g,
        cx - footer * 0.5,
        855.,
        footer,
        z,
        &[(keys[0], "Select"), (keys[1], "Back")],
    );
    paper::tape(g, left + w - 38., 905., 128., -0.492);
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
        let a = controls(i, pad, r.course == 3, r.cpu);
        let start = g.data.len();
        note::slip(g, left, cy - 41., w, 82., PAPER * 1.121);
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
        paper::tape(g, left + w - 37., cy - 40., 82. * z, 0.315);
        note::tilt(g, start, cx, cy, if i == 0 { -0.019 } else { 0.024 });
    }
    if r.course == 0 {
        let cy = if stack { 948. } else { 916. };
        let text = "Turn and tap the brake to drift";
        let size = 22_f32.min((room - 75.) / g.width(text, 1.));
        let width = g.width(text, size) + 39.;
        let first = g.data.len();
        note::slip(
            g,
            mx - width * 0.5,
            cy - 22.,
            width,
            48.,
            V::new(1.97, 1.51, 0.49),
        );
        mid(g, mx, cy - size * 0.5, size, text, NAVY);
        note::tilt(g, first, mx, cy, 0.023);
    }
}
